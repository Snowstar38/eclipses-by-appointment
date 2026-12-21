"""TIC 143047115: physical two-sphere model of the six eclipses, and the two readings of the fade.
The eclipse is at Gaia's conjunction B (true anomaly +23 deg, primary in front): the companion passes behind the limb
of the primary. Model: uniform companion disc (radius r2 = R2/a, share L2 of the light) behind the primary's disc
(r1 = R1/a), projected separation d(t) from a Kepler orbit with Gaia's e and omega; deficit = L2 * covered area share.
Shared r1, r2, L2; one delta = (r_c/a) cos i per sector; one mid-time per eclipse; a quadratic baseline per eclipse
(+-1.0 d), on the 3x3 light curve divided by the neighbour (measure.py, aperture b).
r1 is not measured by a grazing eclipse; it is set from the ellipsoidal wave (semi-amplitude A2 from Gaia's G epoch
photometry, gaia-wave.json; the TESS sectors give 2-4 ppt depending on trend removal) through A2 = alpha q r1^3 sin^2 i (alpha 1.37), with Gaia's mass function for q. r2 is scanned.
Then: (i) inclination reading, cos i per sector at fixed e, omega; (ii) apsidal reading, the same delta per sector from
r_c/a = (1-e^2)/(1-e sin omega) at fixed cos i, the omega turn it needs and the eclipse-timing curve that turn implies,
set against the measured times (both directions of turning: forwards from 293 deg, backwards from 247 deg). Writes geometry.json, geometry-by-epoch.csv and timing.csv.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic143047115/geometry.py"""
import os, sys, json, csv
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import measure as M
P = 13.877354; E0, OM = 0.10275, np.radians(246.84); EE, EOM = 0.0272, 11.7
K1 = 42.856; FM = 1.0361e-7 * K1 ** 3 * 13.873956 * (1 - E0 ** 2) ** 1.5


def overlap(d, r1, r2):
    """share of the small disc (r2) covered by the big one (r1) at centre distance d"""
    d = np.asarray(d, float); out = np.zeros_like(d)
    out[d <= r1 - r2] = 1.0
    m = (d > r1 - r2) & (d < r1 + r2); x = d[m]
    a1 = r2 ** 2 * np.arccos(np.clip((x * x + r2 * r2 - r1 * r1) / (2 * x * r2), -1, 1))
    a2 = r1 ** 2 * np.arccos(np.clip((x * x + r1 * r1 - r2 * r2) / (2 * x * r1), -1, 1))
    a3 = 0.5 * np.sqrt(np.clip((-x + r1 + r2) * (x + r2 - r1) * (x - r2 + r1) * (x + r1 + r2), 0, None))
    out[m] = (a1 + a2 - a3) / (np.pi * r2 * r2)
    return out


def vsky(e=E0, om=OM):
    return 2 * np.pi / P * (1 - e * np.sin(om)) / np.sqrt(1 - e * e)      # a per day at conjunction B


def rc(e=E0, om=OM):
    return (1 - e * e) / (1 - e * np.sin(om))


def load():
    ev = list(csv.DictReader(open(os.path.join(HERE, 'events.csv'))))
    W = []
    for s in (36, 63, 100):
        c = M.curves(s); y = M.series(c, 'b')
        for r in ev:
            if int(r['sector']) != s: continue
            tc0 = float(r['t_mid']); m = np.abs(c['t'] - tc0) < 1.0
            x = c['t'][m] - tc0; B = np.array([x ** k for k in range(3)]).T; Q, _ = np.linalg.qr(B)
            W.append(dict(s=s, n=int(r['cycle']), tc0=tc0, t=c['t'][m], y=y[m], Q=Q, sig=np.std(np.diff(y[m])) / np.sqrt(2)))
    return W, ev


def resid(p, W, r1, r2):
    L2 = p[0]; dl = dict(zip((36, 63, 100), p[1:4])); out = []
    for k, w in enumerate(W):
        tc = w['tc0'] + p[4 + k]; d = np.hypot(dl[w['s']], vsky() * (w['t'] - tc))
        r = w['y'] + L2 * overlap(d, r1, r2); out.append((r - w['Q'] @ (w['Q'].T @ r)) / w['sig'])
    return np.concatenate(out)


def wave():
    """semi-amplitude of the cos(2 phi) wave (minima at conjunctions) per sector, eclipses masked, with a line per orbit"""
    ev = list(csv.DictReader(open(os.path.join(HERE, 'events.csv')))); T0 = float(ev[2]['t_mid']); out = {}
    for s in (36, 63, 100):
        c = M.curves(s); t = c['t']; res = {}
        for a in 'ab':
            y = M.series(c, a); ph = (t - T0) / P; m = np.abs((ph + 0.5) % 1 - 0.5) * P > 0.35
            seg = (np.r_[0, np.cumsum(np.diff(t) > 0.5)])
            cols = [np.cos(4 * np.pi * ph), np.sin(4 * np.pi * ph), np.cos(2 * np.pi * ph), np.sin(2 * np.pi * ph)]
            for g in np.unique(seg): cols += [(seg == g) * 1.0, (seg == g) * (t - t[seg == g].mean())]
            A = np.array(cols).T[m]; co, *_ = np.linalg.lstsq(A, y[m], rcond=None)
            r = y[m] - A @ co; nb = 36; k = len(r) // nb; e = np.std(r[:k * nb].reshape(k, nb).mean(axis=1)) / np.sqrt(k) * np.sqrt(2) * 3
            res[a] = (-co[0] * 1e3, co[1] * 1e3, e * 1e3)       # ellipsoidal: minima at phase 0 and 0.5 -> -cos coefficient
        out[s] = res
    return out


if __name__ == '__main__':
    W, ev = load(); G = {}
    wv = wave(); G['wave_ppt (cos2 semi-amplitude with minima at conjunctions, sin2, rough error) by sector and aperture'] = {s: {a: [round(x, 2) for x in v] for a, v in d.items()} for s, d in wv.items()}
    gw = json.load(open(os.path.join(HERE, 'gaia-wave.json')))           # Gaia G, 94 visits: the clean measure of the wave (gaia_visits.py)
    A2, A2e = gw['wave_semi_amplitude_ppt'] / 1e3, gw['wave_err'] / 1e3; G['wave_adopted_ppt'] = [A2 * 1e3, A2e * 1e3, 'Gaia G; the TESS values above depend on the per-orbit trend removal']
    print('wave', G[list(G)[0]], 'adopted A2', A2, A2e)
    masses = {}
    for m1 in (1.0, 1.3, 1.6, 2.0):
        m2 = 0.5
        for _ in range(60): m2 = (FM * (m1 + m2) ** 2) ** (1 / 3)
        a = ((m1 + m2) * (P / 365.25) ** 2) ** (1 / 3) * 215.03; q = m2 / m1
        r1 = (A2 / (1.37 * q)) ** (1 / 3)
        masses[m1] = dict(m2_min=round(m2, 3), q=round(q, 3), a_rsun=round(a, 2), r1=round(r1, 4), r1_err=round(r1 * A2e / A2 / 3, 4), R1_rsun=round(r1 * a, 2))
    G['f(m)_msun'] = round(FM, 4); G['masses (sin i = 1)'] = masses; print(masses)
    r1 = masses[1.3]['r1']; G['r1_adopted'] = r1
    fits = []
    for r2 in (0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.065):
        best = None
        for L0 in (0.01, 0.02, 0.05):
            for pen in (0.3, 0.6):
                p0 = np.r_[L0, [r1 + r2 - 2 * r2 * x for x in (pen + 0.2, pen, pen - 0.2)], np.zeros(len(W))]
                lo = np.r_[0.002, [r1 - r2 + 1e-4] * 3, [-0.08] * len(W)]; hi = np.r_[0.5, [r1 + r2 - 1e-4] * 3, [0.08] * len(W)]
                f = least_squares(resid, np.clip(p0, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), args=(W, r1, r2), x_scale=np.r_[0.003, [0.003] * 3, [0.005] * len(W)])
                if best is None or f.cost < best.cost: best = f
        f = best; chi2 = 2 * f.cost; n = sum(len(w['t']) for w in W); dof = n - len(f.x) - 3 * len(W)
        try: cov = np.linalg.inv(f.jac.T @ f.jac) * chi2 / dof; err = np.sqrt(np.diag(cov))
        except Exception: err = np.full(len(f.x), np.nan)
        d = f.x[1:4]; row = dict(r2=r2, R2_rsun=round(r2 * masses[1.3]['a_rsun'], 2), L2=round(f.x[0], 4), L2_err=round(err[0], 4), chi2=round(chi2, 1), dof=dof)
        for k, s in enumerate((36, 63, 100)):
            row[f'delta_{s}'] = round(d[k], 5); row[f'delta_{s}_err'] = round(err[1 + k], 5); row[f'cosi_{s}'] = round(d[k] / rc(), 5)
            row[f'incl_{s}'] = round(np.degrees(np.arccos(d[k] / rc())), 3); row[f'covered_{s}'] = round(float(overlap(np.array([d[k]]), r1, r2)[0]), 3)
            row[f'T14_{s}_h'] = round(2 * np.sqrt(max((r1 + r2) ** 2 - d[k] ** 2, 0)) / vsky() * 24, 2)
        row['tc_shift_min'] = [round(x * 1440, 1) for x in f.x[4:]]; row['tc_err_min'] = [round(x * 1440, 1) for x in err[4:]]
        fits.append(row); print(row, flush=True)
    G['fits_by_r2'] = fits
    b = [r for r in fits if r['r2'] == 0.025][0]; G['adopted_r2'] = 0.025   # chi2 is flat in r2 (grazing); 0.025 = 0.78 Rsun, a dwarf of the minimum companion mass
    # timing: model mid-times of the best fit, linear ephemeris, curvature
    tc = np.array([w['tc0'] for w in W]) + np.array(b['tc_shift_min']) / 1440; n = np.array([w['n'] for w in W])
    te = np.hypot(np.array(b['tc_err_min']), [float(r['t_sys_min']) for r in ev]) / 1440
    te = np.maximum(te, 4 / 1440)
    A = np.array([np.ones(6), n]).T; co, *_ = np.linalg.lstsq(A / te[:, None], tc / te, rcond=None); oc = (tc - A @ co) * 1440
    cov = np.linalg.inv((A / te[:, None]).T @ (A / te[:, None]))
    A3 = np.array([np.ones(6), n, n * n]).T; c3, *_ = np.linalg.lstsq(A3 / te[:, None], tc / te, rcond=None); cov3 = np.linalg.inv((A3 / te[:, None]).T @ (A3 / te[:, None]))
    G['ephemeris'] = dict(T0=round(co[0], 5), T0_err=round(np.sqrt(cov[0, 0]), 5), P=round(co[1], 7), P_err=round(np.sqrt(cov[1, 1]), 7), chi2=round(float(np.sum((oc / 1440 / te) ** 2)), 2), dof=4,
                          rms_min=round(float(np.std(oc)), 1), dPdt_d_per_cycle=float(2 * c3[2]), dPdt_err=float(2 * np.sqrt(cov3[2, 2])),
                          P_minus_gaia_d=round(co[1] - 13.873956, 6), P_minus_gaia_sigma=round((co[1] - 13.873956) / np.hypot(0.000953, np.sqrt(cov[1, 1])), 2))
    with open(os.path.join(HERE, 'timing.csv'), 'w') as f:
        f.write('sector,cycle,t_mid_model_btjd,t_err_min,oc_linear_min,t_mid_cosine_btjd\n')
        for k in range(6): f.write(f"{W[k]['s']},{n[k]},{tc[k]:.5f},{te[k] * 1440:.1f},{oc[k]:+.1f},{W[k]['tc0']:.5f}\n")
    print(G['ephemeris'], 'O-C', np.round(oc, 1))
    # readings
    yrs = np.array([2021.19 + 0.02, 2023.21 + 0.02, 2026.09 + 0.02]); d = np.array([b[f'delta_{s}'] for s in (36, 63, 100)]); de = np.array([b[f'delta_{s}_err'] for s in (36, 63, 100)])
    sl = np.polyfit(yrs, d, 1, w=1 / de); G['delta_rate_per_yr'] = round(sl[0], 5)
    ci = d / rc(); inc = np.degrees(np.arccos(ci)); G['inclination_reading'] = dict(cos_i=[round(x, 5) for x in ci], incl_deg=[round(x, 3) for x in inc], di_dt_deg_per_yr=round(np.polyfit(yrs, inc, 1)[0], 3),
        year_delta_reaches_r1_plus_r2=round(yrs[2] + (r1 + b['r2'] - d[2]) / sl[0], 1), T14_h=[b[f'T14_{s}_h'] for s in (36, 63, 100)])
    # apsidal reading: fixed cos i; omega per sector so that delta matches; choose cos i so the sector-36 conjunction is at Gaia's omega
    ci0 = d[0] / rc()
    def om_for(dl, e):
        x = (1 - e * e) * ci0 / dl          # = 1 - e sin om
        s_ = (1 - x) / e
        return np.degrees(np.arcsin(s_)) if abs(s_) <= 1 else np.nan
    aps = {}
    for e in (E0, E0 + EE, E0 + 2 * EE):
        ci0 = d[0] / rc(e); oms = [om_for(x, e) for x in d]       # arcsin branch: -67 deg = 293 deg ... moving toward 0/360 and on
        # timing: conjunction B at true anomaly f = 270 - om; time from periastron; periastron recurs at the anomalistic period
        def tconj_off(omdeg):
            f_ = np.radians(270 - omdeg); Ea = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(f_ / 2), np.sqrt(1 + e) * np.cos(f_ / 2)); Mn = Ea - e * np.sin(Ea)
            return (Mn + np.radians(omdeg)) / (2 * np.pi) * P      # offset of the eclipse from uniform mean longitude, days
        if np.all(np.isfinite(oms)):
            om_m = 360 + np.array(oms) if oms[0] < 0 else np.array(oms)    # e.g. 293 -> 313 -> ... increasing
            off = np.array([tconj_off(x) for x in om_m]); off = np.unwrap(off * 2 * np.pi / P) * P / (2 * np.pi)
            nn = np.array([n[0:2].mean(), n[2:4].mean(), n[4:6].mean()]); lin = off[0] + (off[2] - off[0]) * (nn - nn[0]) / (nn[2] - nn[0])
            rate = (om_m[2] - om_m[0]) / (yrs[2] - yrs[0])
            om_r = (180 - om_m) % 360                     # the mirror branch (same sin omega): periastron turning backwards from Gaia's 247 deg
            offr = np.array([tconj_off(x) for x in om_r]); offr = np.unwrap(offr * 2 * np.pi / P) * P / (2 * np.pi); linr = offr[0] + (offr[2] - offr[0]) * (nn - nn[0]) / (nn[2] - nn[0])
            aps[round(e, 3)] = dict(omega_deg=[round(x, 1) for x in om_m], omega_rate_deg_per_yr=round(rate, 1), apsidal_period_yr=round(360 / rate, 1),
                                    midsector_timing_bend_h=round((off[1] - lin[1]) * 24, 2), backward_branch_omega_deg=[round(x, 1) for x in om_r], backward_branch_bend_h=round((offr[1] - linr[1]) * 24, 2), P_ecl_minus_P_sid_d=round((off[2] - off[0]) / (nn[2] - nn[0]), 5))
        else: aps[round(e, 3)] = dict(omega_deg=[None if not np.isfinite(x) else round(x, 1) for x in oms], note='no omega gives the sector-100 separation at this e and cos i')
    ocs = [oc[0:2].mean(), oc[2:4].mean(), oc[4:6].mean()]
    tm = [np.average(tc[i:i + 2] - (co[0] + co[1] * n[i:i + 2]), weights=te[i:i + 2] ** -2) * 24 for i in (0, 2, 4)]; nn = np.array([n[0:2].mean(), n[2:4].mean(), n[4:6].mean()])
    bend = tm[1] - (tm[0] + (tm[2] - tm[0]) * (nn[1] - nn[0]) / (nn[2] - nn[0])); bend_err = np.sqrt(sum((1 / np.sum(te[i:i + 2] ** -2)) for i in (0, 2, 4))) * 24
    G['apsidal_reading'] = dict(by_e=aps, measured_midsector_timing_bend_h=round(float(bend), 2), measured_bend_err_h=round(float(bend_err), 2))
    print(json.dumps(G['inclination_reading']), json.dumps(G['apsidal_reading']))
    json.dump(G, open(os.path.join(HERE, 'geometry.json'), 'w'), indent=1, default=float)
    with open(os.path.join(HERE, 'geometry-by-epoch.csv'), 'w') as f:
        f.write('sector,year,delta,delta_err,cos_i,incl_deg,covered_share,T14_model_h,r1,r2,L2\n')
        for k, s in enumerate((36, 63, 100)): f.write(f"{s},{yrs[k]:.2f},{d[k]:.5f},{de[k]:.5f},{ci[k]:.5f},{inc[k]:.3f},{b[f'covered_{s}']},{b[f'T14_{s}_h']},{r1},{b['r2']},{b['L2']}\n")

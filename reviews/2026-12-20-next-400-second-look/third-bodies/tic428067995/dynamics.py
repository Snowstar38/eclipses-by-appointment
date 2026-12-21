"""TIC 428067995: what outer orbit explains the eclipse times? Light-travel-time (LTTE) orbits fitted to the 26 TESS eclipse
times of events.csv (sectors 18, 58, 85) together with the 101 Gaia DR4 G visits (2014.7-2020.0), which are fitted directly as
photometry: each trial timing model moves the TESS eclipse profiles (model.json; depth scales and level free) under the visits.
Timing model: primaries T0 + P n + D(t); secondaries the same plus an interval iv0 + iv1 (t - 2885.46) (apsidal motion, linear);
D(t) = a (cos E - e2) + b sqrt(1 - e2^2) sin E, i.e. A = a12 sin i2 / c = hypot(a, b), omega2 = atan2(a, b).
Grid: P2 1.2-60 yr (log), e2 0-0.85, periastron phase 24 steps; at each node (T0, P, a, b, iv0, iv1) by least squares.
Errors on TESS times: events.csv with 0.15 min (primaries) and 1.0 min (secondaries) added in quadrature (within-sector scatter).
Gaia noise: 4.1 ppt per visit (residual scatter of gaia.py). Masses assumed: M1 + M2 = 4.05 Msun (2.8 + 1.25; from the TIC
Teff/radius, r1 and Gaia's K1); the minimum m3 scales roughly as M12^(2/3) for small m3.
Also: no third body (line), a parabola, and the size of the dynamical (P1^2/P2) term for each family.
Writes ltte-grid.csv (best node per P2 and e2), ltte-families.csv, predictions.csv, dynamics-output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic428067995/dynamics.py"""
import os, sys, json, math
import numpy as np, pandas as pd
from scipy.optimize import least_squares, brentq
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import events as EV
STAGE = os.path.join(HERE, '..', '..', '..', '2026-12-20-next-400')
M12 = 4.05; CAU = 173.1446; YR = 365.25; TREF = 2885.46; SIGG = 0.0041
MJ = json.load(open(os.path.join(HERE, 'model.json'))); r1, r2, J = MJ['r1'], MJ['r2'], MJ['J']; ci, ecw0, esw = MJ['epochs'][0]
GX = np.linspace(-0.36, 0.36, 1441)
TP = 1 - EV.flux(GX, 'P', ci, ecw0, esw, r1, r2, J, 1e-4, nsub=1); TS = 1 - EV.flux(GX, 'S', ci, ecw0, esw, r1, r2, J, 1e-4, nsub=1)
E = pd.read_csv(os.path.join(HERE, 'events.csv')); E['flags'] = E['flags'].fillna('')
tn = E.cycle.values.astype(float); tk = (E.kind == 'S').values; tt = E.t_mid.values
te = np.hypot(E.t_err_min.values, np.where(tk, 1.0, 0.15))/1440
v = pd.read_csv(os.path.join(STAGE, 'trial', 'visits.csv'), dtype={'tic': str}); v = v[(v.tic == '428067995') & (v.g_n_obs >= 5)]
gt = Time(v.g_obs_time.values + 2455197.5, format='jd', scale='tcb').tdb.jd - 2457000.0
gf = 10**(-0.4*(v.g_mag.values - np.median(v.g_mag.values)))
log = []


def pr(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); log.append(s)


def kep(M, e):
    Ec = M + e*np.sin(M)
    for _ in range(12): Ec = Ec - (Ec - e*np.sin(Ec) - M)/(1 - e*np.cos(Ec))
    return Ec


def basis(t, P2, e2, ph):
    Ec = kep(2*np.pi*(((t - TREF)/P2 - ph) % 1), e2)
    return np.cos(Ec) - e2, math.sqrt(1 - e2*e2)*np.sin(Ec)


def tess_res(x, node):
    T0, P, a, b, iv0, iv1 = x
    if node is None: D = 0
    else: X, Y = basis(tt, *node); D = a*X + b*Y
    m = T0 + P*tn + D + np.where(tk, iv0 + iv1*(tt - TREF), 0)
    return (tt - m)/te


def gaia_res(x, node, full=False):
    T0, P, a, b, iv0, iv1 = x
    if node is None: D = 0
    else: X, Y = basis(gt, *node); D = a*X + b*Y
    xp = (gt - T0 - D + P/2) % P - P/2; xs = (gt - T0 - D - iv0 - iv1*(gt - TREF) + P/2) % P - P/2
    A = np.vstack([np.ones_like(gt), -np.interp(xp, GX, TP, left=0, right=0), -np.interp(xs, GX, TS, left=0, right=0)]).T
    c = np.linalg.lstsq(A, gf, rcond=None)[0]
    return ((gf - A @ c)/SIGG, c) if full else (gf - A @ c)/SIGG


def res(x, node):
    return np.concatenate([tess_res(x, node), gaia_res(x, node)])


def fit(node, x0=None):
    # TESS-only linear start
    if x0 is None:
        cols = [np.ones_like(tt), tn, np.where(tk, 1.0, 0), np.where(tk, tt - TREF, 0)]
        if node is not None: X, Y = basis(tt, *node); cols += [X, Y]
        A = np.vstack(cols).T/te[:, None]; c = np.linalg.lstsq(A, tt/te, rcond=None)[0]
        x0 = [c[0], c[1], c[4] if node is not None else 0, c[5] if node is not None else 0, c[2], c[3]]
    xs = [1e-3, 1e-6, 3e-3, 3e-3, 1e-3, 1e-6]
    if node is None:
        r = least_squares(lambda y: res([y[0], y[1], 0, 0, y[2], y[3]], None), [x0[0], x0[1], x0[4], x0[5]], x_scale=[1e-3, 1e-6, 1e-3, 1e-6])
        x = [r.x[0], r.x[1], 0, 0, r.x[2], r.x[3]]
    else:
        r = least_squares(res, x0, args=(node,), x_scale=xs, max_nfev=60); x = r.x
    ct = np.sum(tess_res(x, node)**2); cg = np.sum(gaia_res(x, node)**2)
    return x, ct, cg


def m3min(A_d, P2_d):
    a12 = A_d*CAU; f = a12**3/(P2_d/YR)**2
    return a12, f, brentq(lambda m: m**3/(M12 + m)**2 - f, 1e-6, 1e12)


def main():
    x, ct, cg = fit(None); pr(f'no third body (line + linear secondary interval): chi2 TESS {ct:.0f} (26 times, 4 par), Gaia {cg:.1f} (101 visits)')
    lin = x
    # parabola
    A = np.vstack([np.ones_like(tt), tn, tn**2, np.where(tk, 1.0, 0), np.where(tk, tt - TREF, 0)]).T/te[:, None]; c = np.linalg.lstsq(A, tt/te, rcond=None)[0]
    pr(f'parabola: chi2 TESS {np.sum((tt/te - A @ c)**2):.0f}; dP/dn {2*c[2]:.2e} d/cycle')
    P2s = np.exp(np.linspace(math.log(1.2*YR), math.log(60*YR), 56)); rows = []
    for P2 in P2s:
        for e2 in (0.0, 0.3, 0.6, 0.85):
            best = None
            for ph in (np.arange(24)/24 if e2 > 0 else [0.0]):
                node = (P2, e2, ph)
                try: x, ct, cg = fit(node)
                except Exception: continue
                if best is None or ct + cg < best[1] + best[2]: best = (x, ct, cg, ph)
            x, ct, cg, ph = best; A_d = math.hypot(x[2], x[3]); a12, f, m3 = m3min(A_d, P2)
            # dynamical-term amplitude (Borkovits et al. 2015, order of magnitude): (1/2pi) m3/(M12+m3) P1^2/P2 (1-e2^2)^-1.5
            dyn = (1/(2*math.pi))*m3/(M12 + m3)*x[1]**2/P2*(1 - e2**2)**-1.5*1440
            rows.append(dict(P2_yr=P2/YR, e2=e2, peri_phase=ph, T0=x[0], P=x[1], a=x[2], b=x[3], iv0=x[4], iv1=x[5], chi2_tess=ct, chi2_gaia=cg, chi2=ct + cg,
                             A_min=A_d*1440, omega2_deg=math.degrees(math.atan2(x[2], x[3])) % 360, a12sini_AU=a12, f_m3=f, m3_min=m3, dyn_min=dyn,
                             K12_kms=2*math.pi*a12*1.496e8/(P2*86400)/math.sqrt(1 - e2**2)))
        b = min(rows[-4:], key=lambda r: r['chi2']); pr(f"P2 {P2/YR:6.2f} yr: best e2 {b['e2']:.2f} chi2 {b['chi2']:.1f} (TESS {b['chi2_tess']:.1f}, Gaia {b['chi2_gaia']:.1f})  A {b['A_min']:.0f} min  a12 sin i {b['a12sini_AU']:.2f} AU  m3 >= {b['m3_min']:.2f}  K12 {b['K12_kms']:.1f} km/s  dyn ~{b['dyn_min']:.1f} min")
    G = pd.DataFrame(rows); G.to_csv(os.path.join(HERE, 'ltte-grid.csv'), index=False, float_format='%.8g')
    cmin = G.chi2.min(); ok = G[(G.chi2 < cmin + 6.2)]
    pr(f'global minimum chi2 {cmin:.1f}; nodes within delta chi2 6.2 (2 sigma, 2 par): P2 {ok.P2_yr.min():.1f} to {ok.P2_yr.max():.1f} yr; m3_min over them {ok.m3_min.min():.2f} to {ok.m3_min.max():.2f} Msun;'
       f' with m3_min < 6 Msun: P2 {ok[ok.m3_min < 6].P2_yr.min():.1f} to {ok[ok.m3_min < 6].P2_yr.max():.1f} yr')
    # representative families and predictions against the TESS primaries line
    pl = np.polyfit(tn[~tk], tt[~tk], 1, w=1/te[~tk]); PT, TT = pl
    pr(f'reference line for O-C (TESS primaries): T = {TT:.5f} + {PT:.6f} n')
    fam = []
    for lo, hi in ((5.3, 6.0), (6.0, 7.5), (7.5, 9.5), (9.5, 13), (13, 18), (18, 30)):
        g = ok[(ok.P2_yr >= lo) & (ok.P2_yr < hi) & (ok.m3_min < 8)]
        if len(g): fam.append(g.loc[g.m3_min.idxmin()])
    F = pd.DataFrame(fam).reset_index(drop=True); F.insert(0, 'family', [chr(65 + i) for i in range(len(F))])
    F.to_csv(os.path.join(HERE, 'ltte-families.csv'), index=False, float_format='%.8g')
    dates = ['2014-09-01', '2017-06-01', '2026-10-01', '2027-01-15', '2027-07-01', '2027-11-01', '2028-01-15', '2028-07-01', '2028-11-01']
    tb = Time(dates, scale='utc').tdb.jd - 2457000; out = []
    for _, f in F.iterrows():
        node = (f.P2_yr*YR, f.e2, f.peri_phase)
        def D(t):
            X, Y = basis(np.atleast_1d(t), *node); return f.a*X + f.b*Y
        row = dict(family=f.family, P2_yr=round(f.P2_yr, 2), e2=f.e2, m3_min=round(f.m3_min, 2), chi2=round(f.chi2, 1))
        for d, t in zip(dates, tb):
            n = np.round((t - f.T0)/f.P); tm = f.T0 + f.P*n + D(t)[0]
            row[f'OC_{d}'] = round((tm - TT - PT*np.round((tm - TT)/PT))*1440, 1)
        for d, t in zip(('2017-06-01', '2027-01-15', '2028-07-01'), (tb[1], tb[3], tb[7])):
            row[f'gamma_{d}'] = round((D(t + 5)[0] - D(t - 5)[0])/10*299792.458, 1)       # km/s, systemic velocity relative to its mean (+ = receding)
        out.append(row)
    PR = pd.DataFrame(out); PR.to_csv(os.path.join(HERE, 'predictions.csv'), index=False)
    pr(F[['family', 'P2_yr', 'e2', 'peri_phase', 'omega2_deg', 'A_min', 'a12sini_AU', 'f_m3', 'm3_min', 'K12_kms', 'dyn_min', 'chi2_tess', 'chi2_gaia', 'P', 'iv1']].round(4).to_string())
    pr('O-C (min) of primaries against the TESS line, and systemic velocity offset (km/s):'); pr(PR.T.to_string())
    # eclipses Jan-Mar 2027 (primaries; mid-time range over the families)
    t1, t2 = Time(['2027-01-01', '2027-04-01'], scale='utc').tdb.jd - 2457000; ev = []
    for n in range(int((t1 - TT)/PT), int((t2 - TT)/PT) + 2):
        t0 = TT + PT*n
        if not (t1 < t0 < t2): continue
        oc = []
        for _, f in F.iterrows():
            X, Y = basis(np.array([t0]), f.P2_yr*YR, f.e2, f.peri_phase); m = round((t0 - f.T0)/f.P); oc.append((f.T0 + f.P*m + f.a*X[0] + f.b*Y[0] - t0)*1440)
        lo, hi = min(oc), max(oc); mid = t0 + 0.5*(lo + hi)/1440
        u = Time(mid + 2457000, format='jd', scale='tdb').utc
        ev.append(dict(cycle=n, line_btjd=round(t0, 4), oc_min_lo=round(lo), oc_min_hi=round(hi), mid_btjd=round(mid, 4), mid_utc=u.isot[:16],
                       ingress_start_utc=(u - 5.03/24).isot[:16], egress_end_utc=(u + 5.03/24).isot[:16]))
    pd.DataFrame(ev).to_csv(os.path.join(HERE, 'eclipses-2027.csv'), index=False); pr(pd.DataFrame(ev).to_string())
    open(os.path.join(HERE, 'dynamics-output.txt'), 'w').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()

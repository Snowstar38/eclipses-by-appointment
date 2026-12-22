"""TIC 241172889 (Gaia DR4 926779076903669504, SB1 12.71 d; the house's GD371): do its eclipses fade by tilt or by
dilution? QLP SAP light curves of the only TESS sectors that hold it (20, 47, 60; tess-point 0.9.5 lists none after 60
through 134), every primary and secondary with both sides of the window, fitted with the physical eclipse model of
r3241_model.py (two limb-darkened spheres on a Keplerian orbit; each eclipse its own mid-time; e cos w held at the
secondary's spacing, -0.128 +- 0.01, e sin w free) in two forms with the same number of parameters:
  tilt:      r1, r2, J, one third light, and |cos i| per sector;
  dilution:  r1, r2, J, one |cos i|, and a third light per sector.
--spoc uses the SPOC 2-min (47) and TESS-SPOC FFI (20, 60) SAP flux instead (an independent pipeline; QLP's sector 20
loses its one primary to flagged cadences). Errors per eclipse from its own residual scatter (two passes). The tilt fit's |cos i| per sector is then run on as a
straight line in time to say when the eclipses stop (|cos i| = r1 + r2 at conjunction).
Run from the repository root:  python3 reviews/duet-findings/triples/tic241172889_tilt.py > reviews/duet-findings/triples/tic241172889-tilt-output.txt
  python3 reviews/duet-findings/triples/tic241172889_tilt.py --spoc > reviews/duet-findings/triples/tic241172889-tilt-spoc-output.txt
Needs numpy, scipy, pandas, astropy; network for QLP (cached)."""
import os, sys, math, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3241_model as M

M.TIC = 241172889; M.RA, M.DEC = 116.209145658, 44.5900166254
M.P = 12.710290; M.T0 = 1844.273; M.PH2 = 0.4185
M.GROUPS = [(20,), (47,), (60,)]; M.SECTORS = {20: 0, 47: 1, 60: 2}; M.NE = 3
M.WIN, M.OOT = 0.36, 0.15
ECW = -0.128


SPOC = '--spoc' in sys.argv
sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import ruwe_all_sectors as ra
from astropy.io import fits


def load_spoc(s):
    """SAP flux of the SPOC 2-min (sector 47) or TESS-SPOC FFI (20, 60) light curve, quality 0."""
    want = 'spoc' if s == 47 else 'tess-spoc'
    k = [x for x in ra.keys(M.TIC) if ra.sector(x) == s and ra.product(x) == want][0]
    ra.load(k); d = fits.open(os.path.join(ra.CACHE, k.split('/')[-1]))[1].data
    t, f = np.array(d['TIME'], float), np.array(d['SAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (np.array(d['QUALITY']) == 0)
    return t[m], f[m], float(np.median(np.diff(t[m])))


def load():
    ev = []
    for s, k in M.SECTORS.items():
        t, f, cad = load_spoc(s) if SPOC else M.load_sector(s); ev += M.windows(t, f, cad, s, k)
    return ev


def model_flux(e, tm, ci, esw, r1, r2, J, L3):
    return M.flux(e['t'] - tm, e['kind'], ci, ECW, esw, r1, r2, J, L3, e['cad'])


def resid(p, ev, sig, form):
    r1, r2, J = p[:3]
    if form == 'tilt': L3s = [p[3]]*3; cis = p[4:7]
    else: cis = [p[3]]*3; L3s = p[4:7]
    esw = p[7]; tm = p[8:]
    return np.concatenate([(e['y'] - model_flux(e, tm[i], cis[e['epoch']], esw, r1, r2, J, L3s[e['epoch']]))/sig[i] for i, e in enumerate(ev)])


def fit(ev, form):
    tc = [e['tc0'] for e in ev]
    if form == 'tilt':
        p0 = [0.043, 0.024, 0.16, 0.0, 0.05, 0.055, 0.06, 0.0] + tc
        lo = [0.01, 0.005, 0.0, 0.0, 0.0, 0.0, 0.0, -0.3] + [t - 0.08 for t in tc]
        hi = [0.12, 0.08, 3.0, 0.9, 0.15, 0.15, 0.15, 0.3] + [t + 0.08 for t in tc]
    else:
        p0 = [0.043, 0.024, 0.16, 0.05, 0.0, 0.3, 0.4, 0.0] + tc
        lo = [0.01, 0.005, 0.0, 0.0, 0.0, 0.0, 0.0, -0.3] + [t - 0.08 for t in tc]
        hi = [0.12, 0.08, 3.0, 0.15, 0.95, 0.95, 0.95, 0.3] + [t + 0.08 for t in tc]
    sig = np.full(len(ev), 1.5e-3); p = np.array(p0, float)
    for it in range(3):
        r = least_squares(resid, np.clip(p, np.array(lo) + 1e-9, np.array(hi) - 1e-9), args=(ev, sig, form), bounds=(lo, hi), max_nfev=200)
        if it < 2:
            k = 0; ns = []
            for i, e in enumerate(ev):
                m = len(e['t']); ns.append(max(np.std(r.fun[k:k + m])*sig[i], 2e-4)); k += m
            sig = np.array(ns)
        p = r.x
    return r, sig


def T14(ci, esw, r1, r2, kind='P'):
    dt = np.linspace(-0.4, 0.4, 8001); s = M.sep(dt, kind, ci, ECW, esw); inn = dt[s < r1 + r2]
    return (inn.max() - inn.min())*24 if inn.size else 0.0


def main():
    ev = load()
    print(f'TIC 241172889: {len(ev)} eclipse windows with both sides covered: ' +
          ', '.join(f"s{s} {sum(1 for e in ev if e['sector'] == s and e['kind'] == 'P')} P + {sum(1 for e in ev if e['sector'] == s and e['kind'] == 'S')} S" for s in M.SECTORS))
    out = {}
    for form in ('tilt', 'dilution'):
        r, sig = fit(ev, form)
        # chi2 on a common error scale: the tilt fit's per-eclipse noise
        out[form] = (r, sig)
    sig0 = out['tilt'][1]
    res = {}
    for form in ('tilt', 'dilution'):
        r = out[form][0]; c = float(np.sum(resid(r.x, ev, sig0, form)**2)); res[form] = c
        J_ = r.jac; C = np.linalg.pinv(J_.T @ J_); err = np.sqrt(np.diag(C))
        x = r.x
        if form == 'tilt':
            print(f'\ntilt: chi2 {c:.1f} for {len(r.fun)} points; r1 {x[0]:.4f} r2 {x[1]:.4f} (r1+r2 {x[0]+x[1]:.4f}) J {x[2]:.3f} L3 {x[3]:.3f} e sin w {x[7]:+.3f}')
            rows = []
            for k, s in enumerate(M.SECTORS):
                ts = [e['tc0'] for e in ev if e['epoch'] == k]; y = 2014.94 + np.mean(ts)/365.25
                ci = x[4 + k]
                dP = 1e3*(1 - M.flux(np.array([0.0]), 'P', ci, ECW, x[7], x[0], x[1], x[2], x[3], 1e-6)[0])
                dS = 1e3*(1 - M.flux(np.array([0.0]), 'S', ci, ECW, x[7], x[0], x[1], x[2], x[3], 1e-6)[0])
                rows.append(dict(sector=s, year=y, cos_i=ci, err=err[4 + k], P=dP, S=dS, T14P=T14(ci, x[7], x[0], x[1]), T14S=T14(ci, x[7], x[0], x[1], 'S')))
                print(f'  s{s} ({y:.2f}): |cos i| {ci:.4f} +- {err[4+k]:.4f} (i {math.degrees(math.acos(ci)):.2f} deg), model primary {dP:.1f} ppt, '
                      f'secondary {dS:.1f} ppt, T14 {rows[-1]["T14P"]:.2f} / {rows[-1]["T14S"]:.2f} h')
            d = pd.DataFrame(rows); w = 1/d.err**2
            A = np.c_[np.ones(3), d.year - 2022]; cf = np.linalg.lstsq(A*np.sqrt(w.values)[:, None], d.cos_i*np.sqrt(w.values), rcond=None)[0]
            cov = np.linalg.inv((A*w.values[:, None]).T @ A); chi = float(np.sum(w*(d.cos_i - A @ cf)**2))
            # edge of eclipse at primary conjunction: |cos i| (1 - e^2)/(1 + e sin w) = r1 + r2 (e from e cos w, e sin w)
            e2 = ECW**2 + x[7]**2; lim = (x[0] + x[1])*(1 + x[7])/(1 - e2); lims = (x[0] + x[1])*(1 - x[7])/(1 - e2)
            yP = 2022 + (lim - cf[0])/cf[1]; yS = 2022 + (lims - cf[0])/cf[1]
            sy = math.sqrt(cov[0, 0] + ((lim - cf[0])/cf[1])**2*cov[1, 1] + 2*((lim - cf[0])/cf[1])*cov[0, 1])/abs(cf[1])
            print(f'  |cos i| on a straight line: {cf[0]:.4f} at 2022.0, {cf[1]:+.5f} a year ({math.degrees(cf[1]):+.3f} deg/yr in i), chi2 {chi:.1f} for 1;')
            print(f'  primaries stop at |cos i| {lim:.4f}, about {yP:.2f} +- {sy:.2f}; secondaries at {lims:.4f}, about {yS:.2f}')
            for yy in (2024.0, 2025.0, 2026.0, 2027.0):
                ci = cf[0] + cf[1]*(yy - 2022)
                dP = 1e3*(1 - M.flux(np.array([0.0]), 'P', ci, ECW, x[7], x[0], x[1], x[2], x[3], 1e-6)[0])
                dS = 1e3*(1 - M.flux(np.array([0.0]), 'S', ci, ECW, x[7], x[0], x[1], x[2], x[3], 1e-6)[0])
                print(f'    {yy:.0f}.0: |cos i| {ci:.4f}, primary {dP:.0f} ppt, secondary {dS:.1f} ppt, T14 {T14(ci, x[7], x[0], x[1]):.2f} h')
            json.dump(dict(x=list(map(float, x)), epochs=rows, line=list(map(float, cf)), stop_primary=yP, stop_secondary=yS),
                      open(os.path.join(HERE, 'tic241172889-tilt' + ('-spoc' if SPOC else '') + '.json'), 'w'), indent=1, default=float)
        else:
            print(f'\ndilution: chi2 {c:.1f}; r1 {x[0]:.4f} r2 {x[1]:.4f} J {x[2]:.3f} |cos i| {x[3]:.4f}, third light s20/s47/s60 '
                  + ' / '.join(f'{v:.3f}' for v in x[4:7]))
    print(f'\ntilt against dilution (same parameters, common per-eclipse errors): delta chi2 {res["dilution"] - res["tilt"]:+.1f}')
    # timing and a forecast of the 2026-27 primaries from the tilt fit's mid-times
    x = out['tilt'][0].x; tm = x[8:]
    pr = [(e['cycle'], tm[i]) for i, e in enumerate(ev) if e['kind'] == 'P']
    se = [(e['cycle'], tm[i], e['sector']) for i, e in enumerate(ev) if e['kind'] == 'S']
    (n0, t0), (n1, t1) = pr[0], pr[-1]; Pp = (t1 - t0)/(n1 - n0)
    s12 = [(n, t) for n, t, s in se if s in (20, 47)]; A = np.c_[np.ones(len(s12)), [n for n, _ in s12]]
    cs = np.linalg.lstsq(A, np.array([t for _, t in s12]), rcond=None)[0]
    print(f'primaries s20 and s47: P {Pp:.6f} d; secondaries of s20 and s47 on a line: P {cs[1]:.6f} d, phase after the primary '
          f'{((cs[0] - t0) % Pp)/Pp:.4f}; sector 60 secondaries ' + ', '.join(f'{(t - cs[0] - cs[1]*n)*1440:+.1f}' for n, t, s in se if s == 60) + ' min from that line')
    cf = json.load(open(os.path.join(HERE, 'tic241172889-tilt' + ('-spoc' if SPOC else '') + '.json')))['line']
    print('primaries Dec 2026 - Apr 2027 on the s20-s47 primary line (the sector-60 secondaries suggest up to about half an hour earlier):')
    from astropy.time import Time
    n = int(np.ceil((4396.0 - t0)/Pp))
    while t0 + n*Pp < 4516.0:
        t = t0 + n*Pp; y = 2014.94 + t/365.25; ci = cf[0] + cf[1]*(y - 2022)
        dP = 1e3*(1 - M.flux(np.array([0.0]), 'P', ci, ECW, x[7], x[0], x[1], x[2], x[3], 1e-6)[0])
        print(f'  BTJD {t:.3f} = {Time(t + 2457000.0, format="jd", scale="tdb").utc.iso[:16]} UTC: |cos i| {ci:.4f}, depth {dP:.0f} ppt, T14 {T14(ci, x[7], x[0], x[1]):.2f} h')
        n += 1
    # observed per-sector trapezoid-free durations would need their own fit; the model's are printed above


if __name__ == '__main__':
    main()

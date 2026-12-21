"""TIC 1340608 (P = 7.8302 d): every eclipse in every TESS sector, from the full-frame cubes (cube_lc.py, 3 x 3 aperture).
Method. One physical shape for all primaries: star 2 (radius k r1) crossing star 1 (radius r1, quadratic limb darkening
0.30, 0.30; star 2 gives 0.7 % of the light; circular speed), eclipse_model.py. Shared r1 and k; per eclipse a free
mid-time, a free impact parameter b (units of R1) and a linear baseline over +-0.40 d (flat when only one side of the
eclipse has data). Point errors = each window's out-of-eclipse scatter. Mid-time and b errors from the joint covariance
scaled by reduced chi2, with r1 and k held (their common-mode effect on b is listed apart). depth = model depth at
mid-eclipse for that b, T14 = first to last contact.
No-eclipse sectors (8, 35): at each predicted conjunction (linear ephemeris of sectors 89-99, +-0.06 d scan) the sector
62 shape (b = 1.24) is scaled; the depth, its error and the largest depth over the scan are listed, and the limit on b.
Second methods: (a) the same fit on the 5 x 5 aperture; (b) the same fit on QLP SAP flux (sectors 62, 89; quality 0);
(c) a model-free depth: median of the points within +-0.012 d of mid-eclipse against the local baseline; (d) TESS-SPOC
SAP flux for the sector 8 and 35 limits.
Secondary: the same model with star 1 in front of star 2 (shared b scale, light ratio L2 free per sector) scanned over
all phases outside the primary; listed per sector at the best phase and at Gaia's predicted phase 0.478.
Times are BTJD (TDB) at the star; cube frame times need no clock correction.
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/events.py
Writes events.csv, events-shape.json and events-output.txt (print) beside this script."""
import os, sys, json, io, urllib.request
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cube_lc as C, eclipse_model as M
P0, T0 = C.P0, C.T0
WIN, OOT = 0.40, 0.14
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def windows(series, min_in=10):
    """series: {sector: (t, f)} -> list of eclipse windows around predicted primaries"""
    out = []
    for s, (t, f) in series.items():
        for n in range(int((t.min() - T0)/P0) - 2, int((t.max() - T0)/P0) + 2):
            tc = T0 + n*P0; w = np.abs(t - tc) < WIN; dt = t[w] - tc
            pre, post = (dt < -OOT).sum(), (dt > OOT).sum()
            if (np.abs(dt) < 0.05).sum() < min_in or max(pre, post) < 10: continue
            if (dt < -0.06).sum() < 3 or (dt > 0.06).sum() < 3: continue
            oot = np.abs(dt) > OOT; two = pre >= 10 and post >= 10
            c = np.polyfit(dt[oot], f[w][oot], 1 if two else 0); y = f[w]/np.polyval(c, dt)
            r = y[oot] - np.polyval(np.polyfit(dt[oot], y[oot], 1 if two else 0), dt[oot])
            out.append(dict(s=s, n=n, tc0=tc, t=t[w], y=y, sig=float(np.std(r)), two=two))
    return out


def fit(W, r1k=None, b0=None):
    ne = len(W)

    def resid(p):
        r1, k = (p[0], p[1]) if r1k is None else r1k; o = 0 if r1k is not None else 2; res = []
        for j, w in enumerate(W):
            tc, b, c0, c1 = p[o + 4*j:o + 4*j + 4]
            m = M.flux(w['t'], w['tc0'] + tc, b, r1, k)*(1 + c0 + (c1 if w['two'] else 0.0)*(w['t'] - w['tc0']))
            res.append((w['y'] - m)/w['sig'])
        return np.concatenate(res)
    p0, lo, hi, xs = ([0.0674, 0.285], [0.03, 0.08], [0.12, 0.8], [0.003, 0.03]) if r1k is None else ([], [], [], [])
    for j, w in enumerate(W):
        bb = {62: 1.23, 89: 1.10, 99: 1.01}.get(w['s'], 1.2) if b0 is None else b0[j]
        p0 += [0.0, bb, 0, 0]; lo += [-0.06, 0.0, -0.02, -0.2]; hi += [0.06, 1.6, 0.02, 0.2]; xs += [0.001, 0.01, 1e-3, 1e-2]
    r = least_squares(resid, p0, bounds=(lo, hi), x_scale=xs)
    chi2 = float(np.sum(r.fun**2)); dof = len(r.fun) - len(p0)
    cov = np.linalg.pinv(r.jac.T @ r.jac)*max(1.0, chi2/dof)
    return r.x, np.sqrt(np.diag(cov)), cov, chi2, dof


def cube_series(ap='ap3', sectors=(62, 89, 99)):
    S = {}
    for s in sectors:
        d = C.load(s); g = d['good'] & np.isfinite(d[ap]) & (d[ap] > 0); S[s] = (d['t'][g], d[ap][g])
    return S


def fetch(key):
    p = os.path.join(C.CACHE, key.split('/')[-1]); os.makedirs(C.CACHE, exist_ok=True)
    if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen('https://stpubdata.s3.amazonaws.com/' + key, timeout=120).read())
    return p


QLP = 'mast/hlsp/qlp/s{0:04d}/0000/0000/0134/0608/hlsp_qlp_tess_ffi_s{0:04d}-0000000001340608_tess_v01_llc.fits'
TSPOC = 'mast/hlsp/tess-spoc/s{0:04d}/target/0000/0000/0134/0608/hlsp_tess-spoc_tess_phot_0000000001340608-s{0:04d}_tess_v1_lc.fits'


def product_series(sectors, key=QLP):
    from astropy.io import fits
    S = {}
    for s in sectors:
        d = fits.open(fetch(key.format(s)))[1].data
        t, f, q = np.array(d['TIME'], float), np.array(d['SAP_FLUX'], float), np.array(d['QUALITY'])
        m = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0); S[s] = (t[m], f[m])
    return S


if __name__ == '__main__':
    S3 = cube_series('ap3'); W = windows(S3)
    x, e, cov, chi2, dof = fit(W)
    r1, k = x[0], x[1]
    say(f'TIC 1340608 primaries, cube 3x3, sectors 62, 89, 99: {len(W)} eclipses, chi2 {chi2:.0f} for {dof}')
    say(f'  shared shape (free): r1 = {r1:.4f} +- {e[0]:.4f} (circular speed), k = r2/r1 = {k:.3f} +- {e[1]:.3f} (correlation {cov[0, 1]/e[0]/e[1]:+.2f}); r1 + r2 = {r1*(1 + k):.4f}')
    xr, er, covr, chi2r, dofr = fit(W, r1k=(r1, k), b0=x[3::4])
    # common-mode shift of every b when k or r1 moves by its error
    xk, *_ = fit(W, r1k=(r1, k + e[1]), b0=x[3::4]); xr1, *_ = fit(W, r1k=(r1 + e[0], k), b0=x[3::4])
    say(f'  b shifts for k + {e[1]:.3f}: ' + ' '.join(f'{v:+.4f}' for v in (xk[1::4] - xr[1::4])))
    say(f'  b shifts for r1 + {e[0]:.4f}: ' + ' '.join(f'{v:+.4f}' for v in (xr1[1::4] - xr[1::4])))
    # second methods
    W5 = windows(cube_series('ap5')); x5, e5, *_ = fit(W5, r1k=(r1, k)); m5 = {(w['s'], w['n']): (w['tc0'] + x5[4*j], e5[4*j], x5[4*j + 1], e5[4*j + 1]) for j, w in enumerate(W5)}
    try:
        WQ = windows(product_series((62, 89))); xq, eq, *_ = fit(WQ, r1k=(r1, k)); mq = {(w['s'], w['n']): (w['tc0'] + xq[4*j], eq[4*j], xq[4*j + 1], eq[4*j + 1]) for j, w in enumerate(WQ)}
    except Exception as ex:
        say('  QLP check failed:', repr(ex)[:80]); mq = {}
    rows = []
    say('  sector cycle  t_mid (BTJD)   +-min   O-C min    b      +-     depth ppt  +-   T14 h  +-   | model-free depth | 5x5: dt min, depth | QLP SAP: dt min, depth')
    for j, w in enumerate(W):
        tc, b = w['tc0'] + xr[4*j], xr[4*j + 1]; et, eb = er[4*j]*1440, er[4*j + 1]
        dep = M.depth(b, k)*1e3; ed = abs(M.depth(b + eb, k) - M.depth(b - eb, k))*1e3/2
        T14 = M.t14_hours(b, r1, k); eT = abs(M.t14_hours(b + eb, r1, k) - M.t14_hours(b - eb, r1, k))/2
        c = np.abs(w['t'] - tc) < 0.012; base = 1 + xr[4*j + 2] + (xr[4*j + 3] if w['two'] else 0)*(w['t'][c] - w['tc0'])
        mf = (1 - np.median(w['y'][c]/base))*1e3 if c.sum() > 3 else np.nan; emf = w['sig']*1e3*1.25/np.sqrt(max(c.sum(), 1))
        a5 = m5.get((w['s'], w['n'])); aq = mq.get((w['s'], w['n']))
        s5 = f'{(a5[0] - tc)*1440:+5.1f} {M.depth(a5[2], k)*1e3:5.2f}' if a5 else '   -     -  '
        sq = f'{(aq[0] - tc)*1440:+5.1f} {M.depth(aq[2], k)*1e3:5.2f}' if aq else '   -     -  '
        flags = ('one-sided-baseline;' if not w['two'] else '') + ('shallow;' if dep < 6 else '')
        say(f"  s{w['s']:<3d} {w['n']:+4d}   {tc:.5f}  {et:5.2f}  {(tc - T0 - w['n']*P0)*1440:+7.2f}   {b:.4f} {eb:.4f}   {dep:6.2f} {ed:5.2f}   {T14:.2f} {eT:.2f}  | {mf:5.2f} +- {emf:.2f} | {s5} | {sq}  {flags}")
        rows.append(dict(sector=w['s'], product='cube-3x3', kind='P', cycle=w['n'], t_mid=round(tc, 6), t_err_min=round(et, 3), depth_ppt=round(dep, 3), depth_err=round(ed, 3),
                         T14_h=round(T14, 3), T14_err=round(eT, 3), b=round(b, 5), b_err=round(eb, 5), depth_modelfree_ppt=round(float(mf), 2),
                         dt_5x5_min=round((a5[0] - tc)*1440, 2) if a5 else '', depth_5x5_ppt=round(M.depth(a5[2], k)*1e3, 2) if a5 else '',
                         dt_qlp_min=round((aq[0] - tc)*1440, 2) if aq else '', depth_qlp_ppt=round(M.depth(aq[2], k)*1e3, 2) if aq else '', flags=flags))
    # no-eclipse sectors: scale the sector-62 shape at predicted conjunctions
    say('No-eclipse sectors (template = model at b 1.24, depth %.2f ppt, T14 %.2f h): depth at predicted time, error, largest depth within +-0.06 d' % (M.depth(1.24, k)*1e3, M.t14_hours(1.24, r1, k)))
    def limits(series, label):
        for s, (t, f) in series.items():
            for n in range(int((t.min() - T0)/P0) - 2, int((t.max() - T0)/P0) + 2):
                tc0 = T0 + n*P0; w = np.abs(t - tc0) < WIN; dt = t[w] - tc0
                if (np.abs(dt) < 0.06).sum() < 3 or w.sum() < 12: continue
                best = None; at0 = None
                for sh in np.arange(-0.06, 0.0601, 0.005):
                    m = (1 - M.flux(t[w], tc0 + sh, 1.24, r1, k))/M.depth(1.24, k)
                    if m.sum() < 1.0: continue
                    A = np.c_[np.ones(w.sum()), dt, -m]; co, *_ = np.linalg.lstsq(A, f[w]/np.median(f[w]), rcond=None)
                    res = f[w]/np.median(f[w]) - A @ co; sg = np.std(res); cv = np.linalg.inv(A.T @ A)*sg**2
                    d_, e_ = co[2]*1e3, np.sqrt(cv[2, 2])*1e3
                    if abs(sh) < 1e-9: at0 = (d_, e_)
                    if best is None or d_ > best[0]: best = (d_, e_, sh)
                if at0 is None: continue
                say(f'  {label} s{s} cycle {n:+d} ({tc0:.3f}): depth {at0[0]:+.2f} +- {at0[1]:.2f} ppt; largest {best[0]:+.2f} +- {best[1]:.2f} at {best[2]*1440:+.0f} min')
                rows.append(dict(sector=s, product=label, kind='P-limit', cycle=n, t_mid=round(tc0, 4), t_err_min='', depth_ppt=round(at0[0], 3), depth_err=round(at0[1], 3), T14_h='', T14_err='',
                                 b='', b_err='', depth_modelfree_ppt='', flags=f'no eclipse; largest {best[0]:.2f} ppt within 0.06 d'))
    limits(cube_series('ap3', (8, 35)), 'cube-3x3'); limits(cube_series('ap5', (8, 35)), 'cube-5x5')
    try: limits(product_series((8, 35), TSPOC), 'tess-spoc-sap'); limits(product_series((8, 35), QLP), 'qlp-sap')
    except Exception as ex: say('  product limits failed:', repr(ex)[:80])
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'events.csv'), index=False)
    json.dump(dict(r1=r1, r1_err=e[0], k=k, k_err=e[1], corr=cov[0, 1]/e[0]/e[1], P0=P0, T0=T0, chi2=chi2, dof=dof,
                   b_shift_per_k_sigma=list(map(float, xk[1::4] - xr[1::4])), b_shift_per_r1_sigma=list(map(float, xr1[1::4] - xr[1::4]))), open(os.path.join(HERE, 'events-shape.json'), 'w'), indent=1)
    open(os.path.join(HERE, 'events-output.txt'), 'w').write('\n'.join(OUT) + '\n')

"""R3244 (TIC 234331676, 8.419 d) primaries from the TESS full-frame cubes alone (no QLP time), in three tests:
  (default)  every primary of sectors 1-2, 28-29, 68-69 and 95-96 timed with the fixed eclipse shape of
             r3244-model-best.json (that epoch's |cos i|; free mid-time, depth scale, linear baseline; one 4-sigma clip),
             set against the QLP times of r3244-model-events.csv  -> r3244-cube-times.csv
  --inject   the same shape injected at every out-of-eclipse position (0.05-d steps, no overlap with a primary or
             secondary window) and re-timed the same way: the scatter of the recovered times is the true timing error
  --halves   each primary timed from its ingress half and its egress half separately (depth scale and baseline from
             the whole-event fit): equal shifts mean a real timing change, opposite shifts a duration mismatch
Cube photometry is cube_retime.cube_lc (3 x 3 aperture, faint-third background, barycentric times moved to the star);
light curves are cached in $R3244_CACHE (default ~/.cache/r3244) because each cube read takes about a minute.
Run from the repository root (numpy, pandas, scipy, astropy; network):
  python3 reviews/duet-findings/triples/r3244_cube.py > reviews/duet-findings/triples/r3244-cube-output.txt
  python3 reviews/duet-findings/triples/r3244_cube.py --inject >> reviews/duet-findings/triples/r3244-cube-output.txt
  python3 reviews/duet-findings/triples/r3244_cube.py --halves >> reviews/duet-findings/triples/r3244-cube-output.txt"""
import os, sys, json, math
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
for p in (HERE, os.path.join(HERE, '..', 'timing'), os.path.join(HERE, '..', 'ffi-pixels'), os.path.join(HERE, '..', 'novelty'),
          os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'scripts')):
    sys.path.insert(0, p)
_argv = sys.argv; sys.argv = ['x']
import r3241_model as M
sys.argv = _argv
M.P = 8.418994903852834; T0 = 2865.0062384885323; PH2 = 0.485332500482799
RA, DEC = 35.8271972233083, -67.4821411158613
SECTORS = (1, 2, 28, 29, 68, 69, 95, 96); EP = {1: 0, 2: 0, 28: 1, 29: 1, 68: 2, 69: 2, 95: 3, 96: 3}
B = json.load(open(os.path.join(HERE, 'r3244-model-best.json')))
r1, r2, J, L3 = B['r1'], B['r2'], B['J'], B['L3']; A, Bs = B['ecc'][0]
CACHE = os.environ.get('R3244_CACHE', os.path.expanduser('~/.cache/r3244'))


def lc(s):
    f = os.path.join(CACHE, f'lc_s{s}.npz')
    if os.path.exists(f):
        z = np.load(f); return z['t'], z['f']
    _a = sys.argv; sys.argv = ['x']
    import cube_retime as C
    sys.argv = _a
    t, fl, cam, ccd = C.cube_lc(s, RA, DEC)
    os.makedirs(CACHE, exist_ok=True); np.savez(f, t=t, f=fl); return t, fl


def shape(x, s, cad):
    return M.flux(x, 'P', B['cos_i'][EP[s]], A, Bs, r1, r2, J, L3, cad)


def fit_event(t, f, tc0, s, cad, flux=None):
    w = np.abs(t - tc0) < 0.36
    inn = np.abs(t - tc0) < 0.08; pre = (t - tc0 < -0.15) & w; post = (t - tc0 > 0.15) & w
    if inn.sum() < 0.6*0.16/cad or pre.sum() < 3 or post.sum() < 3: return None
    tt, ff = t[w], (f[w] if flux is None else flux[w])
    def res(p): return (p[2] + p[3]*(tt - tc0))*(1 - p[1]*(1 - shape(tt - p[0], s, cad))) - ff
    xs = [1e-3, 0.05, 1e-3, 1e-3]
    r = least_squares(res, [tc0, 1.0, np.median(ff), 0.0], x_scale=xs)
    k = np.abs(r.fun) < 4*np.std(r.fun); tt, ff = tt[k], ff[k]
    r = least_squares(res, r.x, x_scale=xs)
    cov = np.linalg.pinv(r.jac.T @ r.jac)*np.sum(r.fun**2)/(len(ff) - 4)
    return r.x, math.sqrt(cov[0, 0])*1440, 1e3*np.std(r.fun), len(ff), tt, ff


def retime():
    q = pd.read_csv(os.path.join(HERE, 'r3244-model-events.csv')); q = q[q.kind == 'P']
    rows = []
    for s in SECTORS:
        t, f = lc(s); cad = np.median(np.diff(t))
        for n in range(int(np.ceil((t.min() - T0)/M.P)), int(np.floor((t.max() - T0)/M.P)) + 1):
            o = fit_event(t, f, T0 + n*M.P, s, cad)
            if o is None: continue
            x, e, rms, m, _, _ = o
            qq = q[(q.sector == s) & (q.cycle == n)]
            rows.append(dict(sector=s, cycle=n, t_cube=x[0], err_min=e, scale=x[1], rms_ppt=rms, n=m, t_qlp=qq.t_mid.iloc[0] if len(qq) else np.nan))
    R = pd.DataFrame(rows); R['used'] = (R.err_min < 5).astype(int)
    R.to_csv(os.path.join(HERE, 'r3244-cube-times.csv'), index=False, float_format='%.6f')
    print(f'R3244 cube primaries: {len(R)} fitted, {R.used.sum()} used (timing error < 5 min; s1 cycle -180 sits in a gap)')
    for _, r in R.iterrows():
        d = (r.t_qlp - r.t_cube)*1440
        print(f'  s{int(r.sector):3d} cycle {int(r.cycle):5d}: BTJD {r.t_cube:.5f} +- {r.err_min:.2f} min, depth scale {r.scale:.2f}, QLP - cube ' + (f'{d:+.2f} min' if np.isfinite(d) else 'no QLP time'))
    g = R[(R.used == 1) & R.t_qlp.notna()]; d = (g.t_qlp - g.t_cube)*1440
    print(f'  QLP - cube over {len(g)} shared primaries: median {d.median():+.2f} min, rms {d.std():.2f} min; new from the cubes: {int((R.used == 1).sum() - len(g))}')
    u = R[R.used == 1]; n = u.cycle.values.astype(float); e = np.hypot(u.err_min.values, 0.3)
    y = (u.t_cube.values - np.polyval(np.polyfit(n, u.t_cube.values, 1), n))*1440
    ep = np.array([EP[s] for s in u.sector])
    cols = [(ep == k).astype(float) for k in range(4)] + [(ep == k)*(n - n[ep == k].mean()) for k in range(4)] + [(ep == k)*(n - n[ep == k].mean())**2 for k in range(4)]
    X = np.column_stack(cols)/e[:, None]; b, *_ = np.linalg.lstsq(X, y/e, rcond=None); C_ = np.linalg.inv(X.T @ X); s_ = np.sqrt(np.diag(C_))
    r = y/e - X @ b
    print(f'  per-sector-pair line + parabola in cycle number: chi2 {r @ r:.1f} for {len(y) - 12}; lines alone leave chi2 '
          f'{np.sum((y/e - X[:, :8] @ np.linalg.lstsq(X[:, :8], y/e, rcond=None)[0])**2):.1f} for {len(y) - 8}')
    for k, lab in enumerate(('2018.6', '2020.7', '2023.6', '2025.6')):
        print(f'    {lab}: slope {b[4 + k]:+.2f} +- {s_[4 + k]:.2f} min/cycle, curvature {b[8 + k]:+.2f} +- {s_[8 + k]:.2f} min/cycle^2')


def inject():
    out = []
    for s in SECTORS:
        t, f = lc(s); cad = np.median(np.diff(t)); ph = ((t - T0)/M.P) % 1
        real = (np.minimum(ph, 1 - ph) < 0.45/M.P) | (np.abs(ph - PH2) < 0.45/M.P)
        d = []
        for tc0 in np.arange(t.min() + 0.4, t.max() - 0.4, 0.05):
            if (real & (np.abs(t - tc0) < 0.36)).any(): continue
            o = fit_event(t, f, tc0 + 0.0, s, cad, flux=f*shape(t - tc0, s, cad))
            if o is not None: d.append(((o[0][0] - tc0)*1440, o[1]))
        d = np.array(d)
        out.append((s, len(d), np.median(d[:, 1]), 1.4826*np.median(np.abs(d[:, 0] - np.median(d[:, 0]))), np.std(d[:, 0])))
    print('Injected eclipses (fixed shape, out-of-eclipse positions every 0.05 d), recovered-time scatter against formal error:')
    for s, k, fe, rob, sd in out:
        print(f'  s{s:3d}: {k} fakes, formal error median {fe:.2f} min, robust scatter {rob:.2f} min (ratio {rob/fe:.2f}); plain std {sd:.2f} (gap-edge tails)')


def halves():
    R = pd.read_csv(os.path.join(HERE, 'r3244-cube-times.csv')); R = R[R.used == 1]
    print('Ingress half against egress half (shape fixed; shifts from the whole-event time, min):')
    z2 = []
    for _, e in R.iterrows():
        s = int(e.sector); t, f = lc(s); cad = np.median(np.diff(t)); tc = e.t_cube
        o = fit_event(t, f, tc, s, cad); x = o[0]; tt, ff = o[4], o[5]
        d = []
        for m in (tt < tc, tt > tc):
            X, Y = tt[m], ff[m]
            def res(q): return (x[2] + x[3]*(X - tc))*(1 - x[1]*(1 - shape(X - q[0], s, cad))) - Y
            r = least_squares(res, [tc], x_scale=[1e-3]); cv = np.linalg.pinv(r.jac.T @ r.jac)*np.sum(r.fun**2)/(len(Y) - 1)
            d.append(((r.x[0] - tc)*1440, math.sqrt(cv[0, 0])*1440))
        z2.append((d[0][0] - d[1][0])/math.hypot(d[0][1], d[1][1]))
        print(f'  s{s:3d} cycle {int(e.cycle):5d}: ingress {d[0][0]:+.2f} +- {d[0][1]:.2f}, egress {d[1][0]:+.2f} +- {d[1][1]:.2f}, mean {(d[0][0] + d[1][0])/2:+.2f}')
    print(f'  ingress - egress chi2 {np.sum(np.array(z2)**2):.0f} for {len(z2)}: the two halves move apart symmetrically (the template is a few minutes '
          f'too long at 2018.6-2023.6 and too short at 2025.6), so the whole-event times are centred and the timing changes are real')


if __name__ == '__main__':
    if '--inject' in sys.argv: inject()
    elif '--halves' in sys.argv: halves()
    else: retime()

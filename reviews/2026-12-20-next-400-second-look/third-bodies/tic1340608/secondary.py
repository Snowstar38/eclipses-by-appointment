"""TIC 1340608: the secondary eclipse (star 1 in front of star 2), sectors 62, 89, 99, cube 3 x 3 photometry.
(1) Scan: the sector curve divided by a running median (1.0 d, primaries masked), folded on the sector 89-99 primary
ephemeris; a 3-hour box at every phase 0.03-0.97 (step 0.002); depth at the best phase and its significance against the
scatter of the box depths over all phases (secondary-scan.csv).
(2) Model: eclipse_model.py with star 1 in front; the impact parameter of each secondary is the primary's b at that date
(linear in time through the sector's primaries, events.csv) times (1 + e sin w)/(1 - e sin w), its speed the primary's
times (1 - e sin w)/(1 + e sin w); shared light ratio L2 (star 2 / star 1 in the TESS band) and secondary phase; each
window (+-0.40 d) has its own linear baseline. Fits with e sin w = 0 and with e sin w free; then each secondary is
timed on its own with the shared shape (free mid-time, free depth scale) and appended to events.csv (kind S).
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/secondary.py
Writes secondary-output.txt (print), secondary-scan.csv, secondary-fit.json; replaces the kind S rows of events.csv."""
import os, sys, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cube_lc as C, eclipse_model as M
P0, T0 = C.P0, C.T0; WIN, OOT = 0.40, 0.14
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


shape = json.load(open(os.path.join(HERE, 'events-shape.json'))); r1, k = shape['r1'], shape['k']
EV = pd.read_csv(os.path.join(HERE, 'events.csv')); EVP = EV[EV.kind == 'P']
say('Scan (3-h box on the detrended curve)'); rows = []; best = {}
for s in (62, 89, 99):
    d = C.load(s); g = d['good']; t = d['t'][g]; f = d['ap3'][g]/np.median(d['ap3'][g])
    ph = ((t - T0)/P0) % 1.0; mask = (ph < 0.012) | (ph > 0.988)
    nodes = np.arange(t.min(), t.max() + 0.25, 0.25)
    val = np.array([np.median(f[(np.abs(t - x) < 0.5) & ~mask]) if ((np.abs(t - x) < 0.5) & ~mask).sum() > 20 else np.nan for x in nodes])
    y = f/np.interp(t, nodes[np.isfinite(val)], val[np.isfinite(val)]); ok = ~mask; y, php = y[ok], ph[ok]
    sig = 1.4826*np.median(np.abs(y - np.median(y)))
    half = 1.5/24/P0; grid = np.arange(0.03, 0.9701, 0.002); dep = []
    for p in grid:
        i = np.abs(php - p) < half; o = (np.abs(php - p) > 1.5*half) & (np.abs(php - p) < 6*half)
        dep.append((np.median(y[o]) - np.mean(y[i]))*1e3 if i.sum() > 15 else np.nan)
    dep = np.array(dep); sc = 1.4826*np.nanmedian(np.abs(dep - np.nanmedian(dep))); j = np.nanargmax(dep); best[s] = grid[j]
    k2 = np.argmin(np.abs(grid - 0.494))
    say(f'  s{s}: point scatter {sig*1e3:.2f} ppt; box depths over phase scatter {sc:.2f} ppt; deepest {dep[j]:+.2f} ppt at phase {grid[j]:.3f} ({dep[j]/sc:.1f} sigma); at 0.494: {dep[k2]:+.2f} ppt ({dep[k2]/sc:.1f} sigma)')
    rows += [(s, round(p, 3), round(a, 3)) for p, a in zip(grid, dep)]
pd.DataFrame(rows, columns=['sector', 'phase', 'box_depth_ppt']).to_csv(os.path.join(HERE, 'secondary-scan.csv'), index=False)

W = []
for s in (62, 89, 99):
    d = C.load(s); g = d['good']; t = d['t'][g]; f = d['ap3'][g]
    e = EVP[EVP.sector == s]; cb = np.polyfit(e.t_mid, e.b, 1)
    for n in range(int((t.min() - T0)/P0) - 2, int((t.max() - T0)/P0) + 2):
        tc = T0 + (n + 0.494)*P0; w = np.abs(t - tc) < WIN; dt = t[w] - tc
        if (dt < -OOT).sum() < 10 or (dt > OOT).sum() < 10 or (np.abs(dt) < 0.06).sum() < 20: continue
        oot = np.abs(dt) > OOT; c = np.polyfit(dt[oot], f[w][oot], 1); y = f[w]/np.polyval(c, dt)
        W.append(dict(s=s, n=n, tc0=tc, t=t[w], y=y, sig=float(np.std(y[oot])), bp=float(np.polyval(cb, tc))))


def resid(p, es_fixed=None, sel=None):
    L2, dph = p[0], p[1]; es = p[2] if es_fixed is None else es_fixed; res = []
    fb = (1 + es)/(1 - es)
    for j, w in enumerate(W):
        if sel is not None and w['s'] not in sel: continue
        c0, c1 = p[3 + 2*j:5 + 2*j]
        m = M.flux(w['t'], w['tc0'] + dph*P0, w['bp']*fb, r1*fb, k, L2=L2, secondary=True)*(1 + c0 + c1*(w['t'] - w['tc0']))
        res.append((w['y'] - m)/w['sig'])
    return np.concatenate(res)


p0 = [0.006, 0.0, 0.0] + [0, 0]*len(W); lo = [0, -0.02, -0.25] + [-0.02, -0.2]*len(W); hi = [0.05, 0.02, 0.25] + [0.02, 0.2]*len(W)
say(f'Model fits ({len(W)} secondaries: ' + ', '.join(f"s{s} x{sum(w['s'] == s for w in W)}" for s in (62, 89, 99)) + ')')
fits = {}
for label, esf in (('e sin w = 0', 0.0), ('e sin w free', None)):
    r = least_squares(lambda p: resid(p, esf), p0, bounds=(lo, hi), x_scale=[0.002, 0.002, 0.03] + [1e-3, 1e-2]*len(W))
    chi2 = float(np.sum(r.fun**2)); dof = len(r.fun) - len(p0) + (1 if esf is not None else 0)
    cov = np.linalg.pinv(r.jac.T @ r.jac)*max(1, chi2/dof); e = np.sqrt(np.diag(cov))
    r0 = least_squares(lambda p: resid(np.r_[0.0, p], 0.0), p0[1:], bounds=(lo[1:], hi[1:]))
    es = r.x[2] if esf is None else 0.0
    say(f'  {label}: L2 = {r.x[0]*1e3:.2f} +- {e[0]*1e3:.2f} ppt of star 1; secondary phase {0.494 + r.x[1]:.4f} +- {e[1]:.4f} (e cos w = {np.pi/2*(0.494 + r.x[1] - 0.5):+.4f} +- {np.pi/2*e[1]:.4f})'
        + (f'; e sin w = {es:+.3f} +- {e[2]:.3f}' if esf is None else '') + f'; chi2 {chi2:.1f} for {dof}; against no secondary: delta chi2 {np.sum(r0.fun**2) - chi2:.1f}')
    fits[label] = dict(L2=r.x[0], L2_err=e[0], phase=0.494 + r.x[1], phase_err=e[1], esinw=es, esinw_err=float(e[2]) if esf is None else 0.0, chi2=chi2, dof=dof, x=list(map(float, r.x)))
x = np.array(fits['e sin w = 0']['x']); L2 = x[0]; ph2 = fits['e sin w = 0']['phase']
say(f'  per sector (shape of the e sin w = 0 fit, depth scale free):')
for s in (62, 89, 99):
    idx = [j for j, w in enumerate(W) if w['s'] == s]
    num = den = 0.0
    for j in idx:
        w = W[j]; m = 1 - M.flux(w['t'], w['tc0'] + x[1]*P0, w['bp'], r1, k, L2=L2, secondary=True); base = 1 + x[3 + 2*j] + x[4 + 2*j]*(w['t'] - w['tc0'])
        num += np.sum(m*(1 - w['y']/base))/w['sig']**2; den += np.sum(m*m)/w['sig']**2
    bm = np.mean([W[j]['bp'] for j in idx]); dm = (1 - M.flux(np.array([0.0]), 0.0, bm, r1, k, L2=L2, secondary=True)[0])*1e3
    say(f'    s{s}: scale {num/den:+.2f} +- {den**-0.5:.2f}; model mid-depth {dm:.2f} ppt at b {bm:.3f}, T14 {M.t14_hours(bm, r1, k):.2f} h -> measured depth {num/den*dm:.2f} +- {den**-0.5*dm:.2f} ppt')
# individual secondaries: free time and scale
srows = []
say('  individual secondaries (shared shape; free mid-time within +-0.04 d and depth scale):')
for j, w in enumerate(W):
    if w['s'] == 62: continue
    best_ = None
    for sh in np.arange(-0.04, 0.0401, 0.002):
        m = 1 - M.flux(w['t'], w['tc0'] + x[1]*P0 + sh, w['bp'], r1, k, L2=L2, secondary=True)
        A = np.c_[np.ones(len(m)), w['t'] - w['tc0'], -m]; co, *_ = np.linalg.lstsq(A, w['y'], rcond=None); c2 = np.sum((w['y'] - A @ co)**2)/w['sig']**2
        cv = np.linalg.inv(A.T @ A)*w['sig']**2
        if best_ is None or c2 < best_[0]: best_ = (c2, sh, co[2], np.sqrt(cv[2, 2]))
        if abs(sh) < 1e-9: c20 = c2
    shs = np.arange(-0.04, 0.0401, 0.002); c2s = []
    for sh in shs:
        m = 1 - M.flux(w['t'], w['tc0'] + x[1]*P0 + sh, w['bp'], r1, k, L2=L2, secondary=True)
        A = np.c_[np.ones(len(m)), w['t'] - w['tc0'], -m]; co, *_ = np.linalg.lstsq(A, w['y'], rcond=None); c2s.append(np.sum((w['y'] - A @ co)**2)/w['sig']**2)
    c2s = np.array(c2s); inside = shs[c2s < c2s.min() + 1]; et = max((inside.max() - inside.min())/2, 0.002)*1440
    dm = (1 - M.flux(np.array([0.0]), 0.0, w['bp'], r1, k, L2=L2, secondary=True)[0])*1e3
    tm = w['tc0'] + x[1]*P0 + best_[1]; edge = abs(best_[1]) > 0.037
    say(f"    s{w['s']} cycle {w['n']:+d}: {tm:.4f} +- {et:.0f} min, depth {best_[2]*dm:.2f} +- {best_[3]*dm:.2f} ppt, T14 {M.t14_hours(w['bp'], r1, k):.2f} h" + ('  (time at the edge of the scan: not timed)' if edge else ''))
    srows.append(dict(sector=w['s'], product='cube-3x3', kind='S', cycle=w['n'], t_mid=round(tm, 5), t_err_min=round(et, 1), depth_ppt=round(best_[2]*dm, 3), depth_err=round(best_[3]*dm, 3),
                      T14_h=round(M.t14_hours(w['bp'], r1, k), 3), T14_err='', b=round(w['bp'], 4), b_err='', flags='shape from the sector fit; b from the primaries' + ('; time not usable' if edge or best_[2]*dm < 2.5*best_[3]*dm else '')))
EV = pd.concat([EV[EV.kind != 'S'], pd.DataFrame(srows)]).sort_values(['kind', 't_mid'])
EV.to_csv(os.path.join(HERE, 'events.csv'), index=False)
json.dump(fits, open(os.path.join(HERE, 'secondary-fit.json'), 'w'), indent=1)
open(os.path.join(HERE, 'secondary-output.txt'), 'w').write('\n'.join(OUT) + '\n')

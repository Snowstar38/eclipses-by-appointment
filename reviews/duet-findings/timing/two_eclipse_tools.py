"""Shared helpers for timing both eclipses with a template from the star's own finest light curve, integrated over
each product's cadence (used by both_eclipses_retime.py and shallow_sweep_both_eclipses.py): load every product
before sector 100 (no QLP in 14-15), the symmetric-fold time, per-event template times, sector means.
Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
BEST = ['spoc', 'tess-spoc', 'qlp']


def load_all(tic):
    D = {}
    for k in R.keys(tic):
        s = R.sector(k)
        if s >= 100 or (s in (14, 15) and 'qlp' in k): continue
        d = R.load(k)
        if d is None: continue
        prod = 'spoc' if 'tess/public' in k else ('tess-spoc' if 'tess-spoc' in k else 'qlp')
        D[(s, prod)] = (d[0], d[1] / np.nanmedian(d[1]))
    return D


def sym_min(t, f, Tc, P, w):
    bb = None
    for d in np.arange(-0.02 * P, 0.02 * P, 0.0002):
        p = ((t - Tc - d) / P + 0.5) % 1 - 0.5; m = np.abs(p) < w
        if m.sum() < 8: continue
        o = np.argsort(p[m]); pp, fq = p[m][o], f[m][o]; cc = np.mean((fq - np.interp(-pp, pp, fq)) ** 2)
        if bb is None or cc < bb[0]: bb = (cc, d)
    return None if bb is None else Tc + bb[1]


def retime(P, D, tkey, T0, sec, half):
    t, f = D[tkey]; ph = ((t - T0) / P) % 1
    def template(c):
        p = ((ph - c + 0.5) % 1) - 0.5; m = np.abs(p) < half * 2.5
        b = np.arange(-half * 2.5, half * 2.5 + 1e-9, half / 25); i = np.digitize(p[m], b)
        y = np.array([np.median(f[m][i == j]) if np.any(i == j) else np.nan for j in range(1, len(b))]); x = (b[1:] + b[:-1]) / 2
        g = np.isfinite(y); x, y = x[g], y[g]
        return x, y / np.median(y[np.abs(x) > half * 1.6])
    TP = {0.0: template(0.0), sec: template(sec)}
    def model(dt, c, cad):
        x, y = TP[c]; return np.mean([np.interp((dt + s) / P, x, y) for s in np.linspace(-cad / 2, cad / 2, 7)], axis=0)
    def fe(tt, ff, tc, c, cad, sh):
        mod = model(tt - tc - sh, c, cad); X = np.vstack([mod - 1, np.ones_like(mod), tt - tc]).T
        co = np.linalg.lstsq(X, ff, rcond=None)[0]; return np.sum((ff - X @ co) ** 2), co[0]
    rows = []; W = half * 2 * P
    for (s, prod), (t, f) in sorted(D.items()):
        cad = np.median(np.diff(t))
        for n in range(int(np.floor((t.min() - T0) / P)), int(np.ceil((t.max() - T0) / P)) + 1):
            for c in (0.0, sec):
                tc = T0 + (n + c) * P; m = np.abs(t - tc) < W
                if m.sum() < max(6, 1.2 * W / cad) or np.sum(np.abs(t[m] - tc) < W / 4) < 1: continue
                tt, ff = t[m], f[m]
                g = [(fe(tt, ff, tc, c, cad, sh), sh) for sh in np.arange(-0.02, 0.02, 0.0002)]
                (chi, sc), sh = min(g, key=lambda q: q[0][0]); s2 = chi / (m.sum() - 4)
                cu = (fe(tt, ff, tc, c, cad, sh - 4e-4)[0] + fe(tt, ff, tc, c, cad, sh + 4e-4)[0] - 2 * chi) / 4e-4 ** 2 / s2
                if cu > 0 and 0.5 < sc < 1.5 and abs(sh) < 0.019:
                    rows.append(dict(sector=s, product=prod, cycle=n, eclipse='pri' if c == 0 else 'sec', btjd=round(tc + sh, 6),
                                     oc_min=round(sh * 1440, 3), err_min=round(np.sqrt(2 / cu) * 1440, 3)))
    return pd.DataFrame(rows)


def means(ev):
    S = []
    for (s, prod, e), d in ev.groupby(['sector', 'product', 'eclipse']):
        d = d[d.err_min < 10]
        if len(d) < 2: continue
        med = np.median(d.oc_min); d = d[np.abs(d.oc_min - med) < 5 * max(1.4826 * np.median(np.abs(d.oc_min - med)), 0.3)]
        w = 1 / np.maximum(d.err_min, 0.2) ** 2; m = np.sum(w * d.oc_min) / w.sum()
        S.append(dict(sector=s, product=prod, eclipse=e, n=len(d), btjd=d.btjd.mean(), oc=m, err=max(1 / np.sqrt(w.sum()), d.oc_min.std() / np.sqrt(len(d)))))
    return pd.DataFrame(S)



def setup(tic, P, half):
    """load, choose the template light curve (finest cadence, most points), epoch from fold symmetry, secondary phase"""
    D = load_all(tic)
    cand = [k for k in D if k[1] == 'spoc'] or [k for k in D if k[1] == 'tess-spoc'] or list(D)
    k = max(cand, key=lambda k: len(D[k][0]) / np.median(np.diff(D[k][0])))
    t, f = D[k]; T0 = sym_min(t, f, t[np.nanargmin(f)], P, half * 3)
    bb = None
    for c in np.arange(0.15, 0.85, 0.0005):
        p = ((t - T0) / P - c + 0.5) % 1 - 0.5; m = np.abs(p) < half * 0.4
        if m.sum() >= 5 and (bb is None or np.median(f[m]) < bb[0]): bb = (np.median(f[m]), c)
    return D, k, T0, round(bb[1], 4)

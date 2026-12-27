"""What single red dwarfs look like to SPHEREx: absolute light (mJy at 10 pc) at 102 colours as a smooth function of the 2.0-2.3 um magnitude, from the nearby stars of singles.csv.
Run from the repository root:  python3 reviews/duet-findings/spherex/library.py   (after singles.py light and depths.py singles; writes library.npz and library-stars.csv)"""
import os, sys, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/')
GRID = np.r_[np.geomspace(.75, 3.80, 69), np.geomspace(3.845, 4.98, 34)]


def spectrum(um, f, e=None, g=GRID):
    """a star's light on the grid: tricube-weighted straight line in log light within a channel's width, with outliers dropped"""
    lu, y = np.log(um), np.log(np.clip(f, 1e-6, None)); w0 = np.ones(len(y)); out = np.full(len(g), np.nan)
    for it in range(3):
        for i, x in enumerate(np.log(g)):
            h = .034 if g[i] < 3.82 else .016; d = lu - x; w = np.clip(1 - np.abs(d / h) ** 3, 0, 1) ** 3 * w0
            if (w > .05).sum() < 2: out[i] = np.nan; continue
            S = w.sum(); mx = (w * d).sum() / S; my = (w * y).sum() / S; v = (w * (d - mx) ** 2).sum(); b = (w * (d - mx) * (y - my)).sum() / v if v > 1e-9 else 0; out[i] = my - b * mx
        ok = np.isfinite(out)
        if ok.sum() < 60: return np.full(len(g), np.nan)
        r = y - np.interp(lu, np.log(g[ok]), out[ok]); s = 1.4826 * np.median(np.abs(r)); w0 = (np.abs(r) < 4 * max(s, .01)).astype(float)
    return out


def kmag(L):
    """absolute 2.0-2.3 um magnitude (Vega, 667 Jy) of a log-light spectrum on the grid"""
    k = (GRID > 2.0) & (GRID < 2.31); return -2.5 * np.log10(np.exp(L[..., k]).mean(-1) / 667e3)


if __name__ == '__main__':
    R = pd.read_parquet(C + 'ratio-singles.parquet'); s = pd.read_csv(D + '/singles.csv').set_index('source_id'); L, I = [], []
    for r, g in R.groupby('row_id'):
        g = g[g.r.abs() < .2]
        if len(g) < 120: continue
        o = spectrum(g.um.values, g.a2.values / g['corr'].values)
        if np.isfinite(o).mean() < .8: continue
        L.append(o - 2 * np.log(s.parallax[r] / 100)); I.append(r)
    L = np.array(L); L = np.array([np.interp(np.arange(len(GRID)), np.flatnonzero(np.isfinite(q)), q[np.isfinite(q)]) for q in L]); MK = kmag(L); t = s.loc[I].assign(MK=MK, n=1); G = t.MG.values; ks = np.arange(3.0, 9.51, .1); T = []
    fit = np.ones(len(t), bool)
    for it in range(3):
        T = []
        for m in ks:
            w = np.exp(-.5 * ((MK - m) / .35) ** 2) * fit; X = np.c_[np.ones(len(MK)), MK - m, (MK - m) ** 2]; W = (X * w[:, None]).T; T.append(np.linalg.solve(W @ X + np.eye(3) * 1e-6, W @ L)[0])
        T = np.array(T); mod = np.array([[np.interp(a, ks, T[:, j]) for j in range(len(GRID))] for a in MK]); z = L - mod; rms = np.sqrt((z ** 2).mean(1)); fit = rms < 2.5 * np.median(rms)
    print(len(t), 'stars', fit.sum(), 'kept; typical misfit', np.median(rms).round(3)); np.savez_compressed(D + '/library.npz', grid=GRID.astype('f4'), mk=ks.astype('f4'), loglight=T.astype('f4')); t.assign(rms=rms, kept=fit).round(4).to_csv(D + '/library-stars.csv'); print(np.histogram(MK[fit], np.arange(1, 11)))
    sc = 1.4826 * np.median(np.abs(z[fit & (MK > 4.5) & (MK < 8)]), 0); print('star-to-star scatter by colour', sc.round(3)[::6])

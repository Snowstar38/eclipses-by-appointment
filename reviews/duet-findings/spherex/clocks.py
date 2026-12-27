"""Do the catalogue's eclipses keep their appointments in SPHEREx's images of April 2025 to November 2026?
Each row's images inside the foretold primary (clock, length and depth of infrared/neo-clock.csv, a trapezoid 35% flat as deep as tabled, no shift allowed) give the depth over the tabled one.  A control set asks the same of windows at 13 other phases of the same images.
A second table gives each deep row its time shift and the slope of its depth with colour.
Run from the repository root:  python3 reviews/duet-findings/spherex/clocks.py > reviews/duet-findings/spherex/clocks-output.txt   (writes clocks.csv)"""
import os, sys, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/')


def trap(x, f=.35): return np.clip((.5 - np.abs(x)) / (.5 * (1 - f)), 0, 1)


R = pd.read_parquet(C + 'ratio.parquet'); T = pd.read_csv(C + 'targets.csv').set_index('row_id')
R = R[(R.neff > 2.5) & (R.sc < .12)].copy(); R['miss'] = 1 - np.exp(R.r); R['err'] = np.maximum(R.sc, np.hypot(R.e / R.f.clip(1e-6), .01)) * np.sqrt(1 + 1 / R.neff); O = []
for r, g in R.groupby('row_id', sort=False):
    q = T.loc[r]; W = q.T_h / 24 / q.P; y, e, um = g.miss.values, g.err.values, g.um.values; same = np.r_[True, np.abs(np.diff(g.t.values)) > 1e-3]

    def amp(x):
        m = q.depth * trap(x); k = (m > 0) & (y > -.5) & (np.abs(y) < 5 * e + 1.6 * q.depth); s = (m[k] ** 2 / e[k] ** 2).sum(); return ((m[k] * y[k] / e[k] ** 2).sum() / s, s ** -.5, k.sum()) if s > 0 else (np.nan, np.nan, 0)
    x = g.x1.values; a, ae, n = amp(x); o = dict(row_id=r, P=q.P, T_h=q.T_h, depth=q.depth, n=n, amp=a, amp_e=ae, late=(g.t.max() - q['T0']))
    free = [f for f in np.arange(.06, .95, .07) if min(abs(f - 1), f) > 1.2 * W and abs(((f - (q.sp if q.sp == q.sp else .5) + .5) % 1) - .5) > 1.2 * W]; c = [amp(((g.ph.values - f + .5) % 1 - .5) / W)[:2] for f in free]; o['ctl'] = np.nanmedian([v[0] for v in c]) if c else np.nan; o['ctl_hit'] = np.mean([v[0] > .5 and v[0] / v[1] > 3 for v in c if v[0] == v[0]]) if c else np.nan
    if ae < .12:
        m = lambda s: q.depth * trap(x - s); G = np.arange(-.6, .61, .02); w = np.abs(x) < 1.3; ch = [np.minimum(((y[w] - a * m(s)[w]) / e[w]) ** 2, 25).sum() for s in G]; i = int(np.argmin(ch)); ok = G[np.array(ch) < ch[i] + max(1, ch[i] / max(w.sum() - 1, 1))]; o.update(shift_min=G[i] * q.T_h * 60, shift_e=max(np.ptp(ok) / 2, .01) * q.T_h * 60)
        k = (m(0) > .3 * q.depth) & (np.abs(y) < 5 * e + 1.6 * q.depth)
        if k.sum() > 6:
            X = np.c_[m(0)[k], m(0)[k] * np.log(um[k] / 2)] / e[k, None]; M = X.T @ X
            if np.linalg.cond(M) < 1e6: b = np.linalg.solve(M, X.T @ (y[k] / e[k])); V = np.linalg.inv(M); c2 = ((y[k] / e[k] - X @ b) ** 2).sum() / (k.sum() - 2); o.update(slope=b[1] / b[0], slope_e=V[1, 1] ** .5 / b[0] * max(1, c2) ** .5, nslope=k.sum())
    O.append(o)
z = pd.DataFrame(O); z.round(5).to_csv(D + '/clocks.csv', index=False); conf = pd.read_csv('catalogue/systems-table.csv', low_memory=False).drop_duplicates('row_id').set_index('row_id').confidence; z['conf'] = z.row_id.map(conf)
print(len(z), 'rows with light;', (z.n > 0).sum(), 'with an image inside a foretold primary;', int(z.n.sum()), 'images')
t = z[(1 / z.amp_e > 7)]; seen = (t.amp / t.amp_e > 4) & (t.amp > .4)
for c, g in t.groupby('conf'): s = seen[g.index]; print(f'{c}: {len(g)} rows whose eclipse should pass 7 sigma, {s.sum()} seen on time ({s.mean():.3f}); depth over the tabled one, middle {g.amp.median():.2f} (half in {g.amp.quantile(.25):.2f}-{g.amp.quantile(.75):.2f}); the same test at other phases passes {g.ctl_hit.mean():.4f}')
print('not seen:'); print(t[~seen].sort_values('amp').drop(columns=['ctl_hit']).round(3).to_string())
h = z[z.shift_e < 15]; print(len(h), 'rows timed to 15 min: middle', round(h.shift_min.median(), 1), 'scatter', round(1.4826 * np.median(np.abs(h.shift_min - h.shift_min.median())), 1), 'min; over 4 sigma and 10 min:'); print(h[(h.shift_min.abs() > 4 * h.shift_e) & (h.shift_min.abs() > 10)].round(3).to_string())

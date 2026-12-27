"""Proposed periods put to SPHEREx, which had no part in any of them: does the light drop at the times of the proposed clock or of the tabled one?
Every proposal of ledger.csv that moves a period by less than 5% (columns *period*), host-table/tabled-periods.csv and infrared/periods.csv; one test a period.  Both clocks start from the same TESS eclipse; both are scanned over +-half an eclipse; the depth is free between 0.4 and 1.5 of the tabled one.
Run from the repository root:  python3 reviews/duet-findings/spherex/periods.py > reviews/duet-findings/spherex/periods-output.txt   (writes periods.csv)"""
import os, sys, re, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/'); F = D + '/../'


def trap(x, f=.35): return np.clip((.5 - np.abs(x)) / (.5 * (1 - f)), 0, 1)


T = pd.read_csv(C + 'targets.csv').set_index('row_id'); P = {}
l = pd.read_csv(F + 'ledger.csv')
for r in l[l.column.fillna('').str.contains('period_d|period_days')].itertuples():
    m = re.match(r'\s*(\d+\.\d+)', str(r.proposed))
    if m and r.id in T.index: P[r.id, 'ledger'] = (float(m[1]), None)
for f, a, b, t0 in (('host-table/tabled-periods.csv', 'row', 'P', 'T0'), ('infrared/periods.csv', 'row_id', 'P', 't2'), ('host-table/period-corrections.csv', 'review_id', 'corrected_period_days', None)):
    d = pd.read_csv(F + f)
    for r in d.to_dict('records'):
        if r[a] in T.index: P[r[a], f.split('/')[1]] = (float(r[b]), float(r[t0]) if t0 else None)
R = pd.read_parquet(C + 'ratio.parquet'); R = R[(R.sc < .12) & R.row_id.isin({k[0] for k in P})]; G = dict(list(R.groupby('row_id'))); import depths as Q; O = []


def score(g, p, t0, q):
    """refit the star's own light with this clock's eclipses left out, then the gain in chi2 of the best depth over none, and that depth"""
    x = ((g.t.values - t0) / p + .5) % 1 - .5; w = q.T_h / 24 / p; g = g.assign(out=(np.abs(x) > .75 * w) & (g.x2.abs() > .62)); z = Q.star(g); y = 1 - np.exp(z.r.values); e = np.maximum(z.sc.values, np.hypot(g.e / g.f.clip(1e-6), .01)) * np.sqrt(1 + 1 / z.neff.clip(1).values); best = (-1e9, 0, 0, 0)
    for s in np.arange(-.5, .51, .05):
        m = q.depth * trap(x / w - s); k = (m > .02 * q.depth) & (z.neff.values > 2.5) & np.isfinite(y) & np.isfinite(e)
        if k.sum() < 1: continue
        for a in (.4, .6, .8, 1, 1.25, 1.5): gain = (np.minimum((y[k] / e[k]) ** 2, 36) - np.minimum(((y[k] - a * m[k]) / e[k]) ** 2, 36)).sum(); best = max(best, (gain, a, int(k.sum()), s))
    return best


S = {}
for (r, src), v in sorted(P.items(), key=lambda k: k[0][1] != 'ledger'): S.setdefault(r, (src, *v))
for r, (src, p, t0) in sorted(S.items()):
    q = T.loc[r]
    if r not in G or abs(p / q.P - 1) > .05 or abs(p / q.P - 1) < 1e-7: continue
    a, b = score(G[r], p, t0 or q['T0'], q), score(G[r], q.P, t0 or q['T0'], q); O.append(dict(row_id=r, source=src, P_table=q.P, P=p, off_h=(4100 - (t0 or q['T0'])) / q.P * (p - q.P) * 24, T_h=q.T_h, depth=q.depth, gain=a[0], amp=a[1], n=a[2], gain_table=b[0], amp_table=b[1], n_table=b[2]))
z = pd.DataFrame(O); z.round(6).to_csv(D + '/periods.csv', index=False); t = z[(z.off_h.abs() > .6 * z.T_h) & (z[['gain', 'gain_table']].max(axis=1) > 16)]
print(len(z), 'proposals with light;', len(t), 'whose two clocks part by over 0.6 of an eclipse by 2026 and where either finds one (chi2 gain over 16):', (t.gain > t.gain_table + 12).sum(), 'for the proposed clock,', (t.gain_table > t.gain + 12).sum(), 'for the table'); print(t.sort_values(['source', 'row_id']).round(4).to_string(index=False))

"""Candidate periods left open by infrared/joint_period.py put to SPHEREx: every row whose tabled clock finds less than 0.55 of its eclipse here is tried at the periods ZTF and NEOWISE picked alone and together.
A candidate counts when it gains 25 in chi2, 16 more than the table, in images of both focal planes; `chance` is how often 400 random periods as far from the table do as well.
Run from the repository root:  python3 reviews/duet-findings/spherex/candidates.py > reviews/duet-findings/spherex/candidates-output.txt   (after clocks.py)"""
import os, sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/'); sys.path.insert(0, D); import depths as Q
T = pd.read_csv(C + 'targets.csv').set_index('row_id'); J = pd.read_csv(D + '/../infrared/joint-period.csv').drop_duplicates('row_id').set_index('row_id'); K = pd.read_csv(D + '/clocks.csv').set_index('row_id')


def score(g, y, e, p, q, cap=36, full=False):
    """gain of an eclipse of 0.6-1.4 times the tabled depth at this clock, over none; shifts to 0.2 of its length"""
    x = (((g.t.values - q['T0']) / p + .5) % 1 - .5) * p * 24 / q.T_h; best = (0, 0, 0, None)
    for s in (-.2, 0, .2):
        m = q.depth * np.clip((.5 - np.abs(x - s)) / .325, 0, 1); k = (m > .02 * q.depth) & np.isfinite(y)
        if not k.any(): continue
        n0 = np.minimum((y[k] / e[k]) ** 2, cap).sum()
        for a in (.6, .8, 1, 1.2, 1.4):
            v = n0 - np.minimum(((y[k] - a * m[k]) / e[k]) ** 2, cap).sum()
            if v > best[0]: best = (v, a, k.sum(), k)
    return best


def one(a):
    r, g = a; q = T.loc[r]; j = J.loc[r]; y = 1 - np.exp(g.r.values); y[(g.neff.values < 2) | (g.sc.values > .15)] = np.nan; e = np.maximum(g.sc.values, np.hypot(g.e / g.f.clip(1e-6), .01)) * np.sqrt(1 + 1 / g.neff.clip(1).values); O = []; tab = score(g, y, e, q.P, q)[0]
    for nm in ('P_joint', 'P_neo', 'P_ztf'):
        p = j[nm]
        if not p == p or abs(p / q.P - 1) < 1e-7: continue
        v, a, n, k = score(g, y, e, p, q)
        if v < 25 or v < tab + 16: continue
        d = g.det.values[k]; hit = (y[k] / e[k] > 2.5); two = hit[d < 4].any() and hit[d > 3].any(); rng = np.random.default_rng(3); w = max(abs(p - q.P), 1e-9); R = q.P + rng.uniform(-1.5, 1.5, 400) * w; ch = np.mean([score(g, y, e, z, q)[0] >= v for z in R]); O.append(dict(row_id=r, which=nm, P_table=q.P, P=p, off_h=(g.t.values[k].mean() - q['T0']) / q.P * (p - q.P) * 24, T_h=q.T_h, depth=q.depth, gain=v, gain_table=tab, amp=a, n=n, visits=len(set(np.round(g.t.values[k] / (q.T_h / 24)))), two=two, chance=ch, agree=j.agree))
    return O


if __name__ == '__main__':
    R = pd.read_parquet(C + 'ratio.parquet'); L = [r for r in J.index if r in K.index and not K.amp.get(r, 0) > .55]; G = [(r, g) for r, g in R[R.row_id.isin(L)].groupby('row_id')]
    with ProcessPoolExecutor(4) as ex: z = pd.DataFrame(sum(ex.map(one, G, chunksize=5), []))
    l = pd.read_csv(D + '/../ledger.csv'); had = set(l[l.column.fillna('').str.contains('period_d')].id); z['ledger'] = z.row_id.isin(had); z.round(7).to_csv(D + '/candidates.csv', index=False); print(len(G), 'rows tried;', z.row_id.nunique(), 'with a candidate that SPHEREx backs'); print(z.sort_values(['ledger', 'row_id']).round(5).to_string(index=False))

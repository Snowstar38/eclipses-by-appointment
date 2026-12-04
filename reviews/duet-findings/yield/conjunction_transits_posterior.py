"""Per-event conjunction fits for the unfound G 11.5-12 orbits that the mass-function-conditioned model ranks highest
and no earlier pass searched.

Targets: the 30 unaccepted fresh-band orbits with the highest p_post (inclination-prior.csv, flat q <= 1) that are
not in fresh-band-research-list.csv and not among the 200 that conjunction_transits.py fits. Same machinery as
conjunction_transits.py (the search's saved windows, QLP SAP_FLUX on 30-min bins, a box of free centre within the
window's half-width and duration 0.5-1.5 of the predicted, 40 random null boxes per sector), except that the
duration may reach 4.5 d and the quadratic baseline spans the box plus 2 d on each side, since most of these
are giants with predicted eclipses of 1-5 d.
Run from the repository root (needs numpy, pandas, astropy; downloads QLP files to ~/.cache/eba-tess):
python3 reviews/duet-findings/yield/conjunction_transits_posterior.py
Writes conjunction-transits-posterior.csv and conjunction-transits-posterior-output.txt here. With arguments START N it
takes ranks START+1 to START+N (conjunction-transits-posterior-31-90.csv and -output.txt: `... 30 60`).
"""
import os, sys, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E
import conjunction_transits as C

HERE = 'reviews/duet-findings/yield'


def best_long(t, y, tc, half, Ds):
    res = None
    for t0 in np.arange(tc - half, tc + half + 1e-9, 0.02):
        for D in Ds:
            sel = np.abs(t - t0) < D/2 + 2.0
            tt, yy = t[sel], y[sel]
            if np.sum(np.abs(tt - t0) < D/2) < 0.7*D/(np.median(np.diff(tt)) or 1): continue
            if np.sum((tt - t0) < -D/2) < 20 or np.sum((tt - t0) > D/2) < 20: continue
            dep, e, g, rms, n = E.boxfit(tt, yy, t0, D)
            if res is None or g*np.sign(dep) > res[2]*np.sign(res[0]):
                res = (dep, e, g, rms, n, t0, D)
    return res


def targets(n=30, start=0):
    p = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv'), dtype={'tic': str})
    y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'), dtype={'tic': str})
    rl = set(pd.read_csv(os.path.join(HERE, 'fresh-band-research-list.csv'), dtype={'tic': str}).tic)
    q = y[y.accepted.isna() & ~y.tic.isin(rl) & (y.significance >= 20) & (y.group != 'long (>30 h)')]
    done = set(q.sort_values('p_det', ascending=False).head(200).tic)
    m = y.merge(p[['tic', 'p_post flat q, q <= 1']], on='tic')
    m = m[m.accepted.isna() & ~m.tic.isin(rl) & ~m.tic.isin(done)]
    return m.sort_values('p_post flat q, q <= 1', ascending=False).iloc[start:start + n]


def one(row):
    tic = int(row.tic); a, keys = C.meta(tic)
    if a is None: return tic, None
    lcs = {}
    for k in keys:
        try:
            s = int(k.split('/s00')[1][:2]) if '/s00' in k else int(k.split('/s0')[1][:3])
            L = C.load(k)
            if L is not None: lcs[s] = L
        except Exception:
            pass
    D0 = row.dur_h/24; Ds = np.unique(np.clip(np.linspace(0.5*D0, 1.5*D0, 7), 4/24, 4.5))
    ev, null = [], []; rng = np.random.default_rng(tic % 2**32)
    for w in a['windows']:
        if w['sector'] not in lcs: continue
        t, y, bk = lcs[w['sector']]
        if np.sum(np.abs(t - w['tc']) < w['hw']) < 10: continue
        r = best_long(t, y, w['tc'], w['hw'], Ds)
        if r is None: continue
        sel = np.abs(t - r[5]) < r[6]/2 + 2
        ev.append(dict(kind=w['kind'], sector=w['sector'], t=r[5], dur_h=r[6]*24, depth=r[0]*1e3, gain=r[2],
                       bkg=E.boxfit(t[sel], bk[sel], r[5], r[6])[0]))
    for s, (t, y, bk) in lcs.items():
        h = min(np.median([w['hw'] for w in a['windows']]), 1.5)
        for c in rng.uniform(t.min() + 1, t.max() - 1, 40):
            if any(abs(c - w['tc']) < w['hw'] + h + 0.5 for w in a['windows']): continue
            if np.sum(np.abs(t - c) < h) < 10: continue
            r = best_long(t, y, c, h, Ds)
            if r: null.append(r[0]*1e3)
    return tic, (ev, null)


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0; n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    q = targets(n, start); tag = '' if start == 0 else f'-{start + 1}-{start + n}'
    with cf.ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(one, [r for _, r in q.iterrows()]))
    rows = []
    for _, r in q.iterrows():
        tic = int(r.tic); x = res.get(tic)
        if not x: continue
        ev, null = x
        n99 = np.percentile(null, 99) if len(null) >= 10 else np.nan
        out = dict(tic=tic, giant=r.giant, group=r.group, significance=round(r.significance, 1), P=r.P, M2=r.M2,
                   pred_depth=round(r.depth_ppt, 1), pred_dur=round(r.dur_h, 1), p_det=r.p_det,
                   p_post=r['p_post flat q, q <= 1'], n_null=len(null), null99=round(n99, 2))
        for k in 'AB':
            e = [v for v in ev if v['kind'] == k]
            hit = [v for v in e if v['depth'] > max(n99, 1.0) and abs(v['bkg']) < 200]
            out['n_' + k] = len(e); out['hits_' + k] = len(hit)
            out['depths_' + k] = ' '.join('%.1f' % v['depth'] for v in e)
            out['times_' + k] = ' '.join('%.2f' % v['t'] for v in hit)
            ts = np.array([v['t'] for v in hit])
            out['spread_' + k] = round(np.ptp(((ts - ts[0] + r.P/2) % r.P) - r.P/2), 2) if len(ts) >= 2 else np.nan
        out['find'] = ''.join(k for k in 'AB' if out['hits_' + k] >= 2)
        rows.append(out)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(HERE, f'conjunction-transits-posterior{tag}.csv'), index=False, lineterminator='\n')
    pd.set_option('display.width', 250)
    with open(os.path.join(HERE, f'conjunction-transits-posterior{tag}-output.txt'), 'w') as f:
        print(d[['tic', 'giant', 'significance', 'P', 'M2', 'pred_depth', 'pred_dur', 'p_det', 'p_post', 'n_A', 'n_B', 'null99',
                 'depths_A', 'depths_B', 'hits_A', 'hits_B', 'spread_A', 'spread_B', 'find']].to_string(index=False), file=f)
        keep = d[((d.hits_A >= 2) & (d.spread_A < 0.5)) | ((d.hits_B >= 2) & (d.spread_B < 0.5))]
        print(f'\n{len(d)} stars; expected finds: {q.p_det.sum():.2f} isotropic, {q["p_post flat q, q <= 1"].sum():.2f} conditioned on f; '
              f'stars with two or more events above the null: {(d.find != "").sum()}; of these, events within 0.5 d of one Gaia period: '
              f'{keep.tic.tolist()}', file=f)


if __name__ == '__main__':
    main()

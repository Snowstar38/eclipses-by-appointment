"""Per-event conjunction fits for the next 40 unfound G 11.5-12 orbits by detection chance (significance >= 20, not
long, not accepted, not in fresh-band-research-list.csv; ranked by p_det in fresh-band-yield.csv).
For every window the faint-band appointment search placed (its saved centre tc and half-width hw, in
appointment-results/<tic>.json of the final-night cohorts), a box of free centre within +-hw and free duration
(0.5-1.5 of the predicted, at least 4 h, at most 48 h) is fitted with a quadratic baseline over +-(hw + 2 d) to QLP
SAP_FLUX on 30-min bins (the fitting of yield/tic195525295_events.py). The null is the same fit at 40 random centres
per sector, with the centre free over min(median hw, 1.5 d), clear of every window by 0.5 d. A conjunction kind is a find when two or more of its events reach a
depth above the star's null 99th percentile and above 1 ppt; the strongest single events are listed too.
Needs numpy, pandas, astropy; downloads about 100 MB to ~/.cache/eba-tess. Run from the repository root; writes
yield/conjunction-transits.csv and prints to yield/conjunction-transits-output.txt. With arguments START N it takes
ranks START+1 to START+N instead (yield/conjunction-transits-41-100.csv and -output.txt: `... 40 60`; ranks 101-200: `... 100 100`)."""
import os, sys, json, glob, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
from astropy.io import fits
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E

Y = 'reviews/duet-findings/yield/fresh-band-yield.csv'; RL = 'reviews/duet-findings/yield/fresh-band-research-list.csv'
NIGHT = 'reviews/2026-11-05-final-night/'
S3 = 'https://stpubdata.s3.amazonaws.com/'


def targets(n=40, start=0):
    y = pd.read_csv(Y); r = pd.read_csv(RL)
    q = y[y.accepted.isna() & ~y.tic.isin(r.tic) & (y.significance >= 20) & (y.group != 'long (>30 h)')]
    return q.sort_values('p_det', ascending=False).iloc[start:start + n]


def meta(tic):
    for f in sorted(glob.glob(NIGHT + '**/appointment-results/%d.json' % tic, recursive=True)):
        a = json.load(open(f)); pop = os.path.join(f.split('appointment-results')[0], 'population.json')
        p = json.load(open(pop))['targets'].get(str(tic), {})
        return a, [k.replace('mast:HLSP/', 'mast/hlsp/') for _, k in p.get('qlp_all', p.get('qlp', []))]
    return None, []


def load(k):
    f = os.path.join(E.CACHE, k.split('/')[-1])
    if not os.path.exists(f):
        os.makedirs(E.CACHE, exist_ok=True); urllib.request.urlretrieve(S3 + k, f)
    d = fits.open(f)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    t = np.array(d['TIME'][m], float); y = np.array(d['SAP_FLUX'][m], float); bk = np.array(d['SAP_BKG'][m], float)
    if len(t) < 50: return None
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    t, y, bk = (np.bincount(b, v)[ok] / nb[ok] for v in (t, y, bk))
    return t, y / np.median(y) - 1, bk - np.median(bk)


def one(row):
    tic = int(row.tic); a, keys = meta(tic)
    if a is None: return tic, None
    lcs = {}
    for k in keys:
        try:
            s = int(k.split('/s00')[1][:2]) if '/s00' in k else int(k.split('/s0')[1][:3])
            L = load(k)
            if L is not None: lcs[s] = L
        except Exception:
            pass
    D0 = row.dur_h / 24; Ds = np.unique(np.clip(np.linspace(0.5 * D0, 1.5 * D0, 9), 4 / 24, 2.0))
    ev, null = [], []
    rng = np.random.default_rng(tic % 2 ** 32)
    for w in a['windows']:
        if w['sector'] not in lcs: continue
        t, y, bk = lcs[w['sector']]
        win = np.abs(t - w['tc']) < w['hw'] + 2.0
        if np.sum(np.abs(t - w['tc']) < w['hw']) < 10: continue
        r = E.best(t[win], y[win], w['tc'], half=w['hw'], Ds=Ds)
        if r is None: continue
        sel = np.abs(t - r[5]) < 3
        ev.append(dict(kind=w['kind'], sector=w['sector'], tc=w['tc'], hw=w['hw'], t=r[5], dur_h=r[6] * 24, depth=r[0] * 1e3, gain=r[2],
                       bkg=E.boxfit(t[sel], bk[sel], r[5], r[6])[0]))
    for s, (t, y, bk) in lcs.items():
        h = min(np.median([w['hw'] for w in a['windows']]), 1.5)
        for c in rng.uniform(t.min() + 1, t.max() - 1, 40):
            if any(abs(c - w['tc']) < w['hw'] + h + 0.5 for w in a['windows']): continue
            win = np.abs(t - c) < h + 2.0
            if np.sum(np.abs(t - c) < h) < 10: continue
            r = E.best(t[win], y[win], c, half=h, Ds=Ds)
            if r: null.append(r[0] * 1e3)
    return tic, (ev, null)


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0; n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    q = targets(n, start)
    with cf.ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(one, [r for _, r in q.iterrows()]))
    rows = []
    for _, r in q.iterrows():
        tic = int(r.tic); x = res.get(tic)
        if not x: print(tic, 'no data'); continue
        ev, null = x
        n99 = np.percentile(null, 99) if len(null) >= 10 else np.nan
        out = dict(tic=tic, group=r.group, P=r.P, e=r.e, pred_depth=round(r.depth_ppt, 1), pred_dur=round(r.dur_h, 1), p_det=r.p_det, n_events=len(ev), n_null=len(null), null99=round(n99, 2))
        for k in 'AB':
            e = [v for v in ev if v['kind'] == k]
            hit = [v for v in e if v['depth'] > max(n99, 1.0) and abs(v['bkg']) < 200]
            out['n_' + k] = len(e); out['hits_' + k] = len(hit)
            out['depths_' + k] = ' '.join('%.1f' % v['depth'] for v in e)
            out['times_' + k] = ' '.join('%.2f' % v['t'] for v in hit)
        out['find'] = ''.join(k for k in 'AB' if out['hits_' + k] >= 2)
        for k in 'AB':                       # do the hits keep one period? spread of their cycle phase, in days
            ts = np.array([float(x) for x in out['times_' + k].split()]) if out['times_' + k] else np.array([])
            out['spread_' + k] = round(np.ptp(((ts - ts[0] + r.P / 2) % r.P) - r.P / 2), 2) if len(ts) >= 2 else np.nan
        rows.append(out)
    d = pd.DataFrame(rows); d['rank'] = range(start + 1, start + 1 + len(d))
    d.to_csv('reviews/duet-findings/yield/conjunction-transits%s.csv' % ('' if start == 0 else '-%d-%d' % (start + 1, start + n)), index=False)
    pd.set_option('display.width', 250)
    print(d[['tic', 'group', 'P', 'pred_depth', 'pred_dur', 'p_det', 'n_A', 'n_B', 'null99', 'depths_A', 'depths_B', 'hits_A', 'hits_B', 'spread_A', 'spread_B', 'find']].to_string(index=False))
    keep = d[((d.hits_A >= 2) & (d.spread_A < 0.5)) | ((d.hits_B >= 2) & (d.spread_B < 0.5))]
    print('\nexpected finds (sum of p_det): %.2f; stars with two or more events above the null: %d; of these, events within 0.5 d of one period (Gaia P): %s' % (
        q.p_det.sum(), (d.find != '').sum(), keep.tic.tolist()))


if __name__ == '__main__':
    main()

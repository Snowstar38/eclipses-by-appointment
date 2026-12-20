"""QLP's clock in every sector to 98, frame by frame against the full-frame cubes.
For up to two stars per camera per sector (stars with a QLP sector mean in the timing sweeps, timing/etv-sweep-*-sectors.csv
and timing/additions-etv-sectors.csv; camera and CCD from tess-point) the QLP TIME column is set against the cube frames of
the same CCD, whose mid-times (TSTART+TSTOP)/2 are barycentric at the CCD's reference pixel (CRVAL1/2 of the mid-sector
WCS), moved to the star's direction with the low-precision solar position. Where the QLP light curve and the cube hold the
same number of frames the match is frame for frame; otherwise QLP's CADENCENO is laid on the cube's index at the shift
that minimises the median absolute difference, and 'aligned' says so; that match cannot tell a whole-frame offset, so its
offset is wrapped to within half a cadence. Given sector numbers, only those are re-run and their rows replaced.
Writes qlp-clock-audit.csv; prints qlp-clock-audit-output.txt.
Run from the repository root: python3 reviews/duet-findings/timing/qlp_clock_audit.py (numpy, pandas, tess-point; network)."""
import os, sys, glob, importlib, concurrent.futures as cf
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels')); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
sys.path.insert(0, os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'scripts'))
from time_offsets import positions  # noqa: E402
import qlp_lc as Q, wcsmeta as WM, pix as X, eclib as E  # noqa: E402
TC = importlib.import_module('tess_cube')
from tess_stars2px import tess_stars2px_function_entry as t2p  # noqa: E402
os.chdir(ROOT)
pos, rid = positions(); r2t = {v: k for k, v in rid.items()}
D = pd.concat([pd.read_csv(f) for f in glob.glob(HERE + '/etv-sweep-*-sectors.csv')]); D = D[D['product'] == 'qlp']; D['tic'] = D.review_id.map(r2t)
A = pd.read_csv(HERE + '/additions-etv-sectors.csv', dtype={'tic': str}); A = A[A.oc_min.notna() & (A.source == 'qlp')]
S = pd.concat([D[['review_id', 'tic', 'sector']], A[['review_id', 'tic', 'sector']]]).dropna().drop_duplicates(['tic', 'sector'])
SECTORS = [int(a) for a in sys.argv[1:]] or list(range(1, 99))
jobs = []
for s in SECTORS:
    per = {}
    for _, r in S[S.sector == s].sample(frac=1, random_state=1).iterrows():
        if r.tic not in pos: continue
        ra, dec = pos[r.tic]; o = t2p(int(r.tic), ra, dec, trySector=s)
        if not (len(o[3]) and o[3][0] == s): continue
        c, d = int(o[4][0]), int(o[5][0])
        if per.get(c, 0) >= 2: continue
        per[c] = per.get(c, 0) + 1; jobs.append((r.review_id, r.tic, s, c, d, ra, dec))
_W, _T = {}, {}


def cube(s, c, d):
    k = (s, c, d)
    if k not in _T:
        try:
            L = X.layout(s, c, d); LL = TC.layout(L['url']); TT = TC.times(L['url'], LL)
            _T[k] = ((TT['TSTART'] + TT['TSTOP']) / 2, TT['BARYCORR']); _W[k] = WM.meta(k)[1]
        except Exception as ex: _T[k] = None; print('cube', k, repr(ex)[:120], flush=True)
    return _T[k], _W.get(k)


def one(j):
    rv, tic, s, c, d, ra, dec = j
    base = dict(review_id=rv, tic=tic, sector=s, camera=c, ccd=d)
    p = Q.fetch(s, int(tic))
    if not p: return dict(base, note='no QLP')
    lc = Q.read(p, cols=('TIME', 'CADENCENO')); tq, cad = lc['TIME'], lc['CADENCENO']
    T, w = cube(s, c, d)
    if T is None or not w or 'CRVAL1' not in w: return dict(base, note='no cube')
    tc, bc = T
    tcs = tc + (E.bary_delay(tc, ra, dec) - E.bary_delay(tc, w['CRVAL1'], w['CRVAL2']))
    if len(tq) == len(tcs):
        dt = (tq - tcs) * 86400; how = 'frame'
    else:
        idx0 = (cad - cad[0]).astype(int); best = None
        for k in range(-60, 61):
            ii = idx0 + k; ok = (ii >= 0) & (ii < len(tcs))
            if ok.sum() < 0.5 * len(tq): continue
            dd = (tq[ok] - tcs[ii[ok]]) * 86400; m = np.nanmedian(np.abs(dd))
            if best is None or m < best[0]: best = (m, k)
        if best is None: return dict(base, note=f'lengths {len(tq)} {len(tcs)}')
        ii = idx0 + best[1]; ok = (ii >= 0) & (ii < len(tcs)); dt = np.full(len(tq), np.nan); dt[ok] = (tq[ok] - tcs[ii[ok]]) * 86400; how = 'aligned'
    g = np.isfinite(dt); h = len(dt) // 2
    return dict(base, match=how, n=int(g.sum()), median_s=float(np.nanmedian(dt)), first_half_s=float(np.nanmedian(dt[:h])),
                second_half_s=float(np.nanmedian(dt[h:])), p05_s=float(np.nanpercentile(dt, 5)), p95_s=float(np.nanpercentile(dt, 95)),
                cadence_s=float(np.nanmedian(np.diff(tcs)) * 86400), barycorr_ref_s=float(np.nanmedian(bc) * 86400),
                roemer_star_s=float(-E.bary_delay(np.nanmedian(tc), ra, dec) * 86400))


keys = sorted({(j[2], j[3], j[4]) for j in jobs})
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(lambda k: cube(*k), keys))
with cf.ThreadPoolExecutor(8) as ex: R = pd.DataFrame(list(ex.map(one, jobs)))
out = os.path.join(HERE, 'qlp-clock-audit.csv')
if sys.argv[1:] and os.path.exists(out):                     # re-run of some sectors: replace their rows
    old = pd.read_csv(out, dtype={'tic': str}); R = pd.concat([old[~old.sector.isin(SECTORS)], R])
# a CADENCENO alignment cannot tell whole frames: wrap its offset into half a cadence either side
al = R['match'] == 'aligned'
for c in ('median_s', 'first_half_s', 'second_half_s'):
    R.loc[al, c] = (R.loc[al, c] + R.loc[al, 'cadence_s'] / 2) % R.loc[al, 'cadence_s'] - R.loc[al, 'cadence_s'] / 2
R.loc[al, ['p05_s', 'p95_s']] = np.nan
R = R.sort_values(['sector', 'camera', 'ccd'])
R.to_csv(out, index=False, float_format='%.2f')
pd.set_option('display.width', 220); pd.set_option('display.max_rows', 500)
G = R.dropna(subset=['median_s']).groupby('sector').agg(n=('median_s', 'size'), match=('match', lambda x: ','.join(sorted(set(x)))),
    med=('median_s', 'median'), lo=('median_s', 'min'), hi=('median_s', 'max'), drift=('first_half_s', 'median'))
G['drift'] = R.dropna(subset=['median_s']).groupby('sector').apply(lambda q: np.median(q.second_half_s - q.first_half_s), include_groups=False)
print('QLP minus cube (s) per sector, over its stars:'); print(G.round(1).to_string())
bad = R[(R.median_s.abs() > 10)]
print(f'\nstar-sectors off by more than 10 s: {len(bad)}'); print(bad.round(1).to_string(index=False))

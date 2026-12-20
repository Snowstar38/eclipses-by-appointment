"""QLP's sector 80 clock, cadence by cadence, against the full-frame cubes of the same frames.
For each star the QLP light curve's TIME column (mast/hlsp/qlp on the public bucket) is matched to the cube frame of the same index (both hold every frame)
of of the star's camera and CCD (tess-point), whose mid-time (TSTART+TSTOP)/2 is barycentric at the CCD's reference
pixel (CRVAL1/2 of the mid-sector WCS) and is moved to the star's direction with the low-precision solar position.
The difference QLP - cube is the QLP clock error at that cadence. Stars: every system with a QLP sector mean in
sectors 79-81 in the timing sweeps (timing/etv-sweep-*-sectors.csv, timing/additions-etv-sectors.csv), plus the same
sweep stars in sectors 78 and 82 as controls. Writes qlp-s80-clock.csv; prints qlp-s80-clock-output.txt.
Run from the repository root: python3 reviews/duet-findings/timing/qlp_s80_clock.py (numpy, pandas, tess-point; network)."""
import os, sys, glob, json, concurrent.futures as cf
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
sys.path.insert(0, os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'scripts'))
from time_offsets import positions  # noqa: E402
import qlp_lc as Q, wcsmeta as WM, pix as X, eclib as E  # noqa: E402
from tess_stars2px import tess_stars2px_function_entry as t2p  # noqa: E402

os.chdir(ROOT)
pos, rid = positions(); r2t = {v: k for k, v in rid.items()}
T = os.path.join(HERE, '')
D = pd.concat([pd.read_csv(f) for f in glob.glob(T + 'etv-sweep-*-sectors.csv')])
D = D[D['product'] == 'qlp']; D['tic'] = D.review_id.map(r2t)
A = pd.read_csv(T + 'additions-etv-sectors.csv', dtype={'tic': str}); A = A[A.oc_min.notna() & (A.source == 'qlp')]
X_ = pd.concat([D[['review_id', 'tic', 'sector']], A[['review_id', 'tic', 'sector']]]).dropna().drop_duplicates(['tic', 'sector'])
SECT = [78, 79, 80, 81, 82]
jobs = []
for s in SECT:
    sub = X_[X_.sector == s]
    if s != 80: sub = sub.head(14)
    for _, r in sub.iterrows():
        if r.tic not in pos: continue
        ra, dec = pos[r.tic]
        o = t2p(int(r.tic), ra, dec, trySector=s)
        if len(o[3]) and o[3][0] == s: jobs.append((r.review_id, r.tic, s, int(o[4][0]), int(o[5][0]), ra, dec))

_W, _T = {}, {}


def wcs(s, c, d):
    k = (s, c, d)
    if k not in _W: _W[k] = WM.meta(k)[1]
    return _W[k]


def ctimes(s, c, d):
    k = (s, c, d)
    if k not in _T:
        import importlib; TC = importlib.import_module('tess_cube')
        L = X.layout(s, c, d); LL = TC.layout(L['url']); TT = TC.times(L['url'], LL)
        _T[k] = ((TT['TSTART'] + TT['TSTOP']) / 2, TT['BARYCORR'])
    return _T[k]


def one(j):
    rv, tic, s, c, d, ra, dec = j
    p = Q.fetch(s, int(tic))
    if not p: return None
    lc = Q.read(p, cols=('TIME', 'CADENCENO'))
    tq = lc['TIME']
    w = wcs(s, c, d); tc, bc = ctimes(s, c, d)
    if len(tq) != len(tc): return dict(review_id=rv, tic=tic, sector=s, camera=c, ccd=d, n=0, note=f'lengths {len(tq)} {len(tc)}')
    tcs = tc + (E.bary_delay(tc, ra, dec) - E.bary_delay(tc, w['CRVAL1'], w['CRVAL2']))
    dt = (tq - tcs) * 86400
    ok = np.isfinite(dt); h = len(dt) // 2
    rm = -E.bary_delay(np.nanmedian(tc), ra, dec) * 86400
    return dict(review_id=rv, tic=tic, sector=s, camera=c, ccd=d, n=int(ok.sum()), median_s=float(np.median(dt[ok])),
                first_half_s=float(np.nanmedian(dt[:h])), second_half_s=float(np.nanmedian(dt[h:])),
                spread_s=float(np.nanpercentile(dt, 95) - np.nanpercentile(dt, 5)), barycorr_ref_s=float(np.nanmedian(bc) * 86400),
                roemer_star_s=float(rm))


# cube time tables once per camera-CCD, serially, then stars in parallel
for k in sorted({(j[2], j[3], j[4]) for j in jobs}): wcs(*k); ctimes(*k)
with cf.ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(one, jobs) if r]
R = pd.DataFrame(R).sort_values(['sector', 'camera', 'ccd'])
R.to_csv(os.path.join(HERE, 'qlp-s80-clock.csv'), index=False, float_format='%.2f')
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 300)
print(R.round(1).to_string(index=False))
print('\nmedian QLP minus cube (s), frame by frame (same frame count), by sector and camera:')
print(R.groupby(['sector', 'camera']).median_s.agg(['count', 'median', 'min', 'max']).round(1).to_string())
s80 = R[(R.sector == 80) & (R.n > 0)]
A = np.vstack([np.ones(len(s80)), s80.roemer_star_s]).T; c, *_ = np.linalg.lstsq(A, s80.median_s, rcond=None)
print(f'\nsector 80, {len(s80)} stars: QLP - cube = {c[0]:.1f} + {c[1]:.3f} x Roemer delay (s), rms {np.sqrt(np.mean((s80.median_s - A @ c) ** 2)):.1f} s; '
      f'first-half minus second-half median {np.median(s80.first_half_s - s80.second_half_s):+.1f} s')

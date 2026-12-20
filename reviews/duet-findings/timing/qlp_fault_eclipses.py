"""The eclipses' own view of QLP's sector 80 and sector 85 clock faults, with no cube involved.
Sector 80: QLP sector means of every system in the timing sweeps (etv-sweep-*-sectors.csv, primaries and secondaries,
and additions-etv-sectors.csv as uncorrected QLP: the s80 correction is taken back out), by camera (tess-point), against
the same sweeps' SPOC and TESS-SPOC sector means in s80 and QLP's in s79 and s81.
Sector 85: for every December 19 addition with QLP eclipse times in s85 (fold review phot.json), each event's residual from
a line through its other sectors; the second-orbit (BTJD > 3623.44) mean minus the first-orbit mean, by camera and CCD.
Prints qlp-fault-eclipses-output.txt. Run from the repository root (numpy, pandas, tess-point)."""
import os, sys, glob, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from time_offsets import positions, correction_min  # noqa: E402
from tess_stars2px import tess_stars2px_function_entry as t2p  # noqa: E402
pos, rid = positions(); r2t = {v: k for k, v in rid.items()}


def cam(tic, s):
    if tic not in pos: return 0, 0
    o = t2p(int(tic), *pos[tic], trySector=s)
    return (int(o[4][0]), int(o[5][0])) if len(o[3]) and o[3][0] == s else (0, 0)


D = pd.concat([pd.read_csv(f) for f in glob.glob(HERE + '/etv-sweep-*-sectors.csv')]).drop_duplicates(['review_id', 'sector', 'kind', 'product'])
D['tic'] = D.review_id.map(r2t)
A = pd.read_csv(HERE + '/additions-etv-sectors.csv', dtype={'tic': str}); A = A[A.oc_min.notna()].assign(kind='pri', product=A.source)
A80 = A[(A.sector == 80) & (A['product'] == 'qlp')].copy()
A80['oc_min'] = [o + float(correction_min([80], [b], *pos[t], tic=t)[0]) for o, b, t in zip(A80.oc_min, A80.btjd, A80.tic)]   # back to raw QLP
X = pd.concat([D[['review_id', 'tic', 'sector', 'kind', 'product', 'oc_min', 'err_min']], A80[['review_id', 'tic', 'sector', 'kind', 'product', 'oc_min', 'err_min']],
               A[(A.sector.isin([79, 81])) & (A['product'] == 'qlp')][['review_id', 'tic', 'sector', 'kind', 'product', 'oc_min', 'err_min']]])
X = X[(X.err_min < 1.5) & X.sector.isin([79, 80, 81])].dropna(subset=['tic']).drop_duplicates(['tic', 'sector', 'kind', 'product'])
X['camera'] = [cam(t, s)[0] for t, s in zip(X.tic, X.sector)]
print('Sector means (min) from each system\'s own line, median by camera (count):')
for (s, p), q in X.groupby(['sector', 'product']):
    g = q.groupby('camera').oc_min.agg(['count', 'median'])
    print(f'  s{s} {p:9s} ' + '  '.join(f'cam {c}: {r["median"]:+.2f} ({int(r["count"])})' for c, r in g.iterrows() if c))
H = pd.read_csv(os.path.join(HERE, '..', '..', '2026-12-19-dr4-adjudication', 'host-stars.csv'), dtype={'tic': str}).set_index('tic')
rows = []
for f in glob.glob(os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'stars', '*', 'phot.json')):
    tic = f.split(os.sep)[-2]
    if tic not in H.index: continue
    d = json.load(open(f)); ev = pd.DataFrame(d['events'], columns=d['events_columns']); ev = ev[ev.used == 1]
    e = ev[(ev.sector == 85) & (ev.source == 'qlp')]; o = ev[ev.sector != 85]
    if e.empty or len(o) < 4: continue
    w = 1 / np.maximum(o.time_err_d, 1e-5) ** 2; c = np.polyfit(o.cycle, o.time_btjd, 1, w=np.sqrt(w))
    r = (e.time_btjd - np.polyval(c, e.cycle)) * 1440; er = e.time_err_d * 1440; late = e.time_btjd > 3623.44
    if late.all() or not late.any(): continue
    wa, wb = 1 / er[~late] ** 2, 1 / er[late] ** 2
    cc = cam(tic, 85)
    rows.append(dict(review_id=H.loc[tic].review_id, camera=cc[0], ccd=cc[1], diff_min=np.sum(wb * r[late]) / wb.sum() - np.sum(wa * r[~late]) / wa.sum(),
                     err_min=float(np.hypot(wa.sum() ** -0.5, wb.sum() ** -0.5))))
G = pd.DataFrame(rows); G = G[G.err_min < 1.5]
print('\nSector 85, second-orbit minus first-orbit eclipse residual (min), additions with both:')
print(G.sort_values(['camera', 'ccd']).round(2).to_string(index=False))
for cset, lab in (((2, 4), 'cameras 2 and 4'), ((1, 3), 'cameras 1 and 3')):
    q = G[G.camera.isin(cset)]; w = 1 / q.err_min ** 2
    print(f'{lab}: {len(q)} stars, weighted mean {np.sum(w * q.diff_min) / w.sum():+.2f} +- {w.sum() ** -0.5:.2f} min')

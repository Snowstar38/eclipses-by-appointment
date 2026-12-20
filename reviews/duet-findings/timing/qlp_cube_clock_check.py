"""Check of qlp_cube_clock.py against Fable 5's TESS-SPOC re-times of QLP's sector 14-15 eclipses (s1415-tspoc-times.csv):
for each re-timed star-sector, the cube clock error at each event time against the eclipse-based error (QLP minus TESS-SPOC).
Prints qlp-cube-clock-check-output.txt. Run from the repository root (network)."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qlp_cube_clock as C  # noqa: E402
from time_offsets import positions  # noqa: E402
pos, rid = positions()
t = pd.read_csv(os.path.join(HERE, 's1415-tspoc-times.csv'), dtype={'tic': str}); t = t[t.flag == 'ok']
rows = []
for (tic, s), q in t.groupby(['tic', 'sector']):
    if tic not in pos: continue
    m = C.measure(tic, int(s), *pos[tic])
    if not m: continue
    tab = {(tic, int(s)): [(r['t_from'], r['t_to'], r['tmid_btjd'], r['offset_s'], r['slope_s_per_d']) for r in m]}
    cube = C.correction_s(tab, tic, s, q.t_mid_listed.values); m = m[0]
    w = 1 / q.err_s.values ** 2; ecl = np.sum(w * -q.shift_s.values) / w.sum(); ecl_e = w.sum() ** -0.5
    rows.append(dict(review_id=rid.get(tic), tic=tic, sector=int(s), camera=m['camera'], n_events=len(q), cube_s=float(np.mean(cube)), eclipse_s=ecl, eclipse_err_s=ecl_e))
R = pd.DataFrame(rows); R['diff_s'] = R.eclipse_s - R.cube_s
pd.set_option('display.width', 200); print(R.round(1).to_string(index=False))
g = R[R.eclipse_err_s < 30]
print(f'\n{len(g)} star-sectors with eclipse errors < 30 s: eclipse minus cube median {g.diff_s.median():+.1f} s, rms {np.sqrt(np.mean(g.diff_s ** 2)):.1f} s, '
      f'chi2 {np.sum((g.diff_s / g.eclipse_err_s) ** 2):.1f} for {len(g)}; QLP error itself spans {R.cube_s.min():+.0f} to {R.cube_s.max():+.0f} s')

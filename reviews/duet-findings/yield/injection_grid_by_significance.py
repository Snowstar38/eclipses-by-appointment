"""The injection grid's recovery of shallow, day-long eclipses split by Gaia orbit significance and by giant flag:
does the search lose more of the 3-6 ppt, 10-30 h eclipses on weak orbits, where the fresh-band shortfall sits?

Reads injection-grid.csv (injection_recovery.py grid mode: 160 targets x depth-duration cells, covered injections).
Recovery is the appointment cuts or the dip harvest ('either'). Run from the repository root:
python3 reviews/duet-findings/yield/injection_grid_by_significance.py  (writes injection-grid-by-significance-output.txt)"""
import pandas as pd
HERE = 'reviews/duet-findings/yield/'
d = pd.read_csv(HERE + 'injection-grid.csv')
d['either'] = d.ap_pass | d.bulk_flag
d['sig'] = pd.cut(d.significance, [0, 15, 30, 1e9], labels=['<15', '15-30', '>=30'])
OUT = []
for dur in ([20], [10, 20, 30]):
    q = d[d.grid_dur.isin(dur) & d.grid_depth.isin([3, 6])]
    t = q.groupby(['giant', 'sig'], observed=True).agg(targets=('tic', 'nunique'), injections=('either', 'size'),
                                                       appointment=('ap_pass', 'mean'), either=('either', 'mean')).round(2)
    OUT.append(f'3 and 6 ppt, durations {dur} h:\n' + t.to_string())
open(HERE + 'injection-grid-by-significance-output.txt', 'w').write('\n\n'.join(OUT) + '\n'); print('\n\n'.join(OUT))

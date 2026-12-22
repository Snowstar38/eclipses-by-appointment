"""TESS sectors from 100 on that hold the changing systems of Triples and the timing triples of the December 20 additions (Timing) (tess-point 0.9.5, pointings through sector 134),
from each row's catalogue position (catalogue/systems-table.csv) and, for TIC 241172889, which is not a catalogue row,
its QLP header position.
Run from the repository root:  python3 reviews/duet-findings/triples/next_tess_sectors.py > reviews/duet-findings/triples/next-tess-sectors-output.txt
Needs pandas and tess-point (pip install tess-point)."""
import pandas as pd
from tess_stars2px import tess_stars2px_function_entry as f

ROWS = ['R2347', 'R3241', 'R3244', 'R2916', 'R2502', 'R3227', 'R952', 'R692', 'R417', 'A110', 'R012', 'R752', 'R3285',
        'R3271', 'R3143', 'R3099', 'R2946', 'R3091', 'R3117', 'R3124', 'R3164', 'R2958', 'R3072', 'R3197', 'R3048', 'R3215']
c = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
pos = [(r, int(c.loc[r, 'tic']), float(c.loc[r, 'ra_deg']), float(c.loc[r, 'dec_deg'])) for r in ROWS]
pos.append(('TIC 241172889', 241172889, 116.209145658, 44.5900166254))
print('System, TIC: TESS sectors 100-134 (tess-point 0.9.5)')
for name, tic, ra, dec in pos:
    out = f(tic, ra, dec)
    s = sorted(set(int(x) for x in out[3] if 100 <= int(x) <= 134))
    print(f"  {name} (TIC {tic}): {', '.join(map(str, s)) if s else 'none'}")

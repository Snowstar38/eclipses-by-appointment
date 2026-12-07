"""Full-frame pixel checks of TIC 143328896 (conjunction A, sectors 7, 61, 62), TIC 231922372 (conjunction A, sectors 7, 34, 87) and TIC 236899970 (conjunction B, sectors
18, 56, 84) with longbox_pixel_check.py's method, on the dips that giant-long-box-events.csv lists for those sectors.
Run from the repository root: python3 reviews/duet-findings/yield/pixel_check_more.py (writes pixel-check-more-output.txt;
SPOC full-frame cutouts from MAST's public bucket, tens of minutes)."""
import os, sys, importlib.util, pandas as pd
HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('pc', HERE + 'longbox_pixel_check.py'); pc = importlib.util.module_from_spec(spec)
sys.argv = sys.argv[:1]; spec.loader.exec_module(pc)
JOBS = {143328896: (['A'], [7, 61, 62]), 236899970: (['B'], [18, 56, 84]), 231922372: (['A'], [7, 34, 87])}
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
orig = pd.read_csv
for tic, (kinds, secs) in JOBS.items():
    r = g[g.tic == tic].iloc[0]; pc.COORD[tic] = (r.ra, r.dec); pc.KINDS[tic] = kinds
    def rc(p, *a, tic=tic, secs=secs, **k):
        d = orig(p, *a, **k)
        if 'giant-long-box-events' in str(p): d = d[~((d.tic == tic) & ~d.sector.isin(secs))]
        return d
    pc.pd.read_csv = rc
    pc.run(tic)
pc.pd.read_csv = orig
open(HERE + 'pixel-check-more-output.txt', 'w').write('\n'.join(pc.OUT) + '\n')

"""The full-frame-image census on TESS's own clocks for the probable rows still unplaced.

census_extension.py ran the census only on rows no outside check had tested; rows that the house's ASAS-SN pass or an
earlier census on the sheet's clock had tested without placing were left out. Here every row still unplaced after
novelty/gaia_epoch_unplaced.py, with a QLP box fold there (novelty/gaia-epoch-unplaced.csv: P_tess, t0_btjd, width_h),
goes through neighbour_census.one() unchanged in up to four sectors with a predicted primary (2026 sectors 99-110
first, then the latest archival ones; sectors from tess-point, positions from ffi_wcs.py). Verdicts as in
census_extension.py's summary, a little stricter: on target where the target aperture reaches z >= 5 in two sectors
(or z >= 10 in one) and the eclipse is not off target in every sector where the difference peak is significant;
tentative at z >= 5 in one sector only; saturated for targets brighter than T 6.8, whose difference peaks follow the
bleed column.

Run from the repository root:
  python3 reviews/duet-findings/ffi-pixels/census_unplaced.py census [workers]
  python3 reviews/duet-findings/ffi-pixels/census_unplaced.py summary
Writes census-unplaced.csv, census-unplaced-stars.csv and census-unplaced-output.txt here; work files in
$TMPDIR/nb-census-unplaced. Needs numpy, pandas, tess-point (network)."""
import os, sys, glob
import numpy as np, pandas as pd
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import census_extension as CE, neighbour_census as NC
WORK = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'nb-census-unplaced'); NC.WORK = WORK
OUT = []
# unplaced after every other check, Gaia's epochs and A40's cube included (novelty/probable_checks.py before this census)
UNPLACED = 'A3 A53 C23 R217 R254 R678 R716 R723 R755 R769 R798 R855 R938 R1539 R1754 R1853 R1863 R1875'.split()
def P_(s=''): print(s, flush=True); OUT.append(s)

def rows():
    pc = pd.read_csv(os.path.join(HERE, '..', 'novelty', 'probable-checks.csv'))
    un = set(UNPLACED)
    g = pd.read_csv(os.path.join(HERE, '..', 'novelty', 'gaia-epoch-unplaced.csv'))
    g = g[g.row_id.isin(un) & g.P_tess.notna()].rename(columns={'row_id': 'review_id'})
    t = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))
    for k in ('primary_depth_ppt', 'tess_mag'): t[k] = pd.to_numeric(t[k], errors='coerce')
    tic = pc.set_index('review_id').tic
    g = g.merge(t[['row_id', 'ra_deg', 'dec_deg', 'tess_mag', 'primary_depth_ppt']], left_on='review_id', right_on='row_id')
    g['tic'] = g.review_id.map(tic); g['P'] = g.P_tess; g['t0'] = g.t0_btjd
    return g

def census(nw):
    g = rows(); jobs = []
    with Pool(nw) as pool: pl = pool.map(CE.placements, [(r, r) for _, r in g.iterrows()])
    for (_, r), rr in zip(g.iterrows(), pl):
        p = pd.DataFrame(rr)
        if not len(p): continue
        p = pd.concat([p[p['sample'] == '2026'].sort_values('sector', ascending=False),
                       p[p['sample'] == 'arch'].sort_values('sector', ascending=False)]).head(4)
        z = pd.Series(dict(P=r.P, t0=r.t0, primary_duration_h=r.width_h, primary_depth_ppt=r.primary_depth_ppt, tess_mag=r.tess_mag))
        jobs += [(pd.Series(q), z) for q in p.to_dict('records')]
    P_(f'rows {len(g)}; star-sectors {len(jobs)}')
    os.makedirs(WORK, exist_ok=True)
    with Pool(nw) as pool:
        for k, _ in enumerate(pool.imap_unordered(NC.one, jobs, chunksize=1)): print(k, len(jobs), flush=True)

def summary():
    g = rows().set_index('review_id')
    d = pd.concat([pd.read_csv(f) for f in glob.glob(f'{WORK}/*.csv')], ignore_index=True).sort_values(['review_id', 'sector'])
    d.to_csv(os.path.join(HERE, 'census-unplaced.csv'), index=False, float_format='%.5f')
    d['zt'] = d.tgt_ppt/d.tgt_err; d['zp'] = d.peak_ppt/d.peak_err
    d['off'] = (d.peak_dist >= 1.5) & (d.peak_over_tgt >= 3) & (d.zp >= 5) & (d.peak_ppt >= 3*d.tgt_ppt)
    P_(f'rows {len(g)}; star-sectors {len(d)}, with an eclipse window covered {int((d.n_ecl > 0).sum())}')
    out = []
    for rid, x in d.groupby('review_id'):
        x = x[x.n_ecl > 0]; r = g.loc[rid]; seen = x[x.zp >= 5]
        if r.tess_mag < 6.8 and len(seen): v = 'saturated'      # difference peaks along the bleed column, not a neighbour
        elif ((x.zt >= 5).sum() >= 2 or (x.zt >= 10).any()) and not (len(seen) and seen.off.all()): v = 'on target'
        elif (x.zt >= 5).any() and not (len(seen) and seen.off.all()): v = 'tentative'
        elif len(seen) and seen.off.all(): v = 'off target'
        else: v = 'not seen'
        P_(f'  {rid}: {v}; P {r.P:.6f} t0 {r.t0:.4f} box {r.width_h:.1f} h, QLP {r.tess_depth_ppt:.1f} ppt (table {r.primary_depth_ppt}); ' +
           '; '.join(f's{int(s.sector)} tgt {s.tgt_ppt:.1f}+-{s.tgt_err:.1f} (n {int(s.n_ecl)}) peak {s.peak_dist:.1f}px x{s.peak_over_tgt:.1f} {s.peak_ppt:.1f}+-{s.peak_err:.1f}' for s in x.itertuples()))
        out.append(dict(review_id=rid, verdict=v, P=r.P, t0=r.t0, D_h=r.width_h, n_sectors=len(x), max_target_z=x.zt.max()))
    pd.DataFrame(out).to_csv(os.path.join(HERE, 'census-unplaced-stars.csv'), index=False, float_format='%.6f')
    open(os.path.join(HERE, 'census-unplaced-output.txt'), 'w').write('\n'.join(OUT) + '\n')

if __name__ == '__main__':
    a = sys.argv; {'census': lambda: census(int(a[2]) if len(a) > 2 else 8), 'summary': summary}[a[1]]()

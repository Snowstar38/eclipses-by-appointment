"""Eclipse timing of the 82 clean proper-motion-walk candidates (gaia-geometry/epoch-acceleration-82.csv) that no earlier
sweep timed in four or more sectors, so that every Gaia DR4 epoch acceleration among them can be set against the eclipse
times (gaia-geometry/pm_walk_accel_los.py).
Each is timed as etv_sweep_untimed.py times its rows: ruwe_all_sectors.run (SPOC, TESS-SPOC and QLP light curves from
MAST's public bucket, one template per target, best product per sector), listing the bucket only in the target's own
sectors (tess-point, to sector 110). QLP is left out in sectors 14, 15, 80, 83, 85 and from 100 on (clock faults,
time_offsets.py). Per sector: primary O-C means (ruwe_all_sectors.sector_means).
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root (four workers):
  python3 reviews/duet-findings/timing/epoch_accel_timing.py
Writes timing/epoch-accel-etv-sectors.csv and epoch-accel-etv.csv. With the argument 'renamed', times the 23 renamed
same-star candidates of gaia-geometry/pm-walk-candidates-revised.csv instead and writes epoch-accel-renamed-etv*.csv."""
import os, sys, io, glob, contextlib, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
import etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P
OUT = 'reviews/duet-findings/timing/'
BADQLP = {14, 15, 80, 83, 85}


RENAMED = len(sys.argv) > 1 and sys.argv[1] == 'renamed'
TAG = 'epoch-accel-renamed-etv' if RENAMED else 'epoch-accel-etv'


def targets():
    if RENAMED:   # the 23 renamed same-star walk candidates (gaia-geometry/pm_walk_renamed.py), not in the epoch test yet
        F = pd.read_csv('reviews/duet-findings/gaia-geometry/pm-walk-candidates-revised.csv')
        a = F[F.renamed & F.same_star & ~(F.acc | F.outer | F.timing | F.bit11) & ~(F.dG.abs() > 0.3)]
    else:
        a = pd.read_csv('reviews/duet-findings/gaia-geometry/epoch-acceleration-82.csv')
    timed = set()
    for f in glob.glob(OUT + '*etv*sectors.csv'):
        if os.path.basename(f).startswith('epoch-accel'): continue
        d = pd.read_csv(f)
        if not {'review_id', 'btjd'} <= set(d.columns): continue
        if 'kind' in d: d = d[d.kind == 'pri']
        g = d.groupby('review_id').btjd.agg(['size', 'min', 'max'])
        timed |= set(g[(g['size'] >= 4) & (g['max'] - g['min'] > 365)].index)
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[t.row_id.isin(a.row_id) & ~t.row_id.isin(timed)].copy()
    for c in ('eclipse_period_d', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna()]
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    g = sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x)))
    t['sectors'] = t.tic.astype(int).map(g)
    t = t[t.sectors.notna()]
    return t[t.sectors.map(len) >= 4]


def one(row):
    rid, tic, P = row.row_id, int(row.tic), float(row.eclipse_period_d)
    try:
        ks = [k for k in U.keys_in(tic, row.sectors) if not (R.product(k) == 'qlp' and R.sector(k) in BADQLP)]
        R.keys = lambda _t, _k=ks: _k
        with contextlib.redirect_stdout(io.StringIO()):
            ev, eph = R.run(rid, tic, P)
        if ev is None:
            return rid, None, 'no light curves or no events'
        sm = R.sector_means(ev); sm = sm[sm.kind == 'pri'].sort_values('btjd')
        sm.insert(0, 'review_id', rid)
        return rid, (sm, eph, len(ev)), ''
    except Exception as x:
        return rid, None, f'error: {x}'


def main():
    t = targets(); print(f'{len(t)} targets with >= 4 TESS sectors', flush=True)
    rows, secs = [], []
    with cf.ProcessPoolExecutor(4) as ex:
        for rid, res, note in ex.map(one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); print(f'  {rid}: {note}', flush=True); continue
            sm, eph, nev = res; secs.append(sm)
            rows.append(dict(review_id=rid, n_sectors=len(sm), n_events=nev, P_fit=eph['P'], note=''))
            print(f'  {rid}: {len(sm)} sectors, {nev} events', flush=True)
    pd.concat(secs).to_csv(OUT + TAG + '-sectors.csv', index=False, float_format='%.6g')
    pd.DataFrame(rows).to_csv(OUT + TAG + '.csv', index=False, float_format='%.6g')


if __name__ == '__main__':
    main()

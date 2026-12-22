"""Eclipse timing of the accepted systems with a primary of 100 ppt or more that no timing file here covers yet. Most
were left out because the earlier sweeps asked for a tabled TESS magnitude, which 613 such rows lack. Targets: a tabled
period, primary depth >= 100 ppt, four or more TESS sectors to 110 (tess-point), no row in any timing/*sweep*, *sectors* or
etv-summary file. Each is timed as etv_sweep_untimed.py times its rows (ruwe_all_sectors.run: SPOC, TESS-SPOC and QLP
from MAST's public bucket; QLP left out in sectors 14, 15, 80, 83, 85 and from 100, time_offsets.py), with the same
sector-level statistics (reduced chi2 about a line and a parabola with a 0.5-min floor, the lone-sector check).
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root (six workers):
  python3 reviews/duet-findings/timing/etv_sweep_deep_untimed.py > reviews/duet-findings/timing/etv-sweep-deep-untimed-output.txt
Writes timing/etv-sweep-deep-untimed-sectors.csv and etv-sweep-deep-untimed.csv. With the argument band30 it times the
30-100 ppt rows instead and writes etv-sweep-band30-untimed*.csv (> etv-sweep-band30-untimed-output.txt); band10 the
10-30 ppt rows (etv-sweep-band10-untimed*.csv)."""
import os, sys, io, glob, contextlib, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
import etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P
OUT = 'reviews/duet-findings/timing/'
ARG = sys.argv[1] if len(sys.argv) > 1 else ''
LO, HI = {'band30': (30, 100), 'band10': (10, 30)}.get(ARG, (100, 1e9))   # primary depth range, ppt
TAG = f'etv-sweep-{ARG}-untimed' if ARG in ('band30', 'band10') else 'etv-sweep-deep-untimed'
BADQLP = {14, 15, 80, 83, 85}


def targets():
    timed = set()
    for f in glob.glob(OUT + '*sweep*.csv') + glob.glob(OUT + '*sectors*.csv') + [OUT + 'etv-summary.csv']:
        if 'untimed' in f and ('deep' in f or 'band30' in f or 'band10' in f): continue
        try: d = pd.read_csv(f, dtype=str)
        except Exception: continue
        for c in ('review_id', 'row_id', 'tic'):
            if c in d: timed |= set(d[c].dropna())
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[~t.row_id.isin(timed) & ~t.tic.isin(timed)].copy()
    for c in ('eclipse_period_d', 'primary_depth_ppt', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna() & (t.primary_depth_ppt >= LO) & (t.primary_depth_ppt < HI)]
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
        if ev is None: return rid, None, 'no light curves or no events'
        sm = R.sector_means(ev); sm = sm[sm.kind == 'pri'].sort_values('btjd'); sm.insert(0, 'review_id', rid)
        return rid, (sm, eph, len(ev)), ''
    except Exception as x:
        return rid, None, f'error: {x}'


def main():
    t = targets(); print(f'{len(t)} targets: accepted, depth {LO:g}-{HI:g} ppt, period tabled, >= 4 sectors, in no timing file here', flush=True)
    rows, secs = [], []
    with cf.ProcessPoolExecutor(6) as ex:
        for rid, res, note in ex.map(one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); continue
            sm, eph, nev = res; secs.append(sm); n = len(sm)
            if n < 3:
                rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], note='fewer than 3 sectors timed')); continue
            c1, d1, _ = U.chi_fit(sm, 1); c2, d2, cq = U.chi_fit(sm, 2) if n >= 4 else (np.nan, 0, [0, 0, 0])
            oc = sm.oc_min.values; med = np.median(oc)
            lone = n >= 4 and any(abs(oc[i] - med) > 10 and abs(oc[i-1] - med) < 3 and abs(oc[i+1] - med) < 3 for i in range(1, n - 1))
            rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], span_yr=(sm.btjd.max() - sm.btjd.min())/365.25,
                             range_min=float(oc.max() - oc.min()), chi2r_lin=c1/max(d1, 1), chi2r_quad=c2/max(d2, 1) if d2 else np.nan,
                             quad_coef_min=float(cq[2]) if n >= 4 else np.nan, lone_jump=bool(lone), note=''))
    pd.concat(secs).to_csv(OUT + TAG + '-sectors.csv', index=False, float_format='%.6g')
    D = pd.DataFrame(rows); D.to_csv(OUT + TAG + '.csv', index=False, float_format='%.6g')
    ok = D[D.chi2r_lin.notna()]
    print(f'timed in 3+ sectors: {len(ok)}; reduced chi2 about a line (0.5-min floor) > 4: {(ok.chi2r_lin > 4).sum()}, > 20: {(ok.chi2r_lin > 20).sum()}; '
          f'with >= 4 sectors and not one lone sector: {((ok.chi2r_lin > 4) & (ok.n_sectors >= 4) & ~ok.lone_jump.astype(bool)).sum()}')
    pd.set_option('display.width', 200)
    print(ok[ok.chi2r_lin > 4].sort_values('chi2r_lin', ascending=False)[['review_id', 'n_sectors', 'span_yr', 'range_min', 'chi2r_lin', 'chi2r_quad', 'lone_jump']].round(2).to_string(index=False))
    print(f"\nnot timed: {D.note.str.startswith('error').sum()} errors, {(D.note == 'no light curves or no events').sum()} without events, {(D.note == 'fewer than 3 sectors timed').sum()} in under 3 sectors")


if __name__ == '__main__':
    main()

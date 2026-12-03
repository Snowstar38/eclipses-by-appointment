"""Where do the timing sweeps' "secondaries" sit? The sweeps (etv_sweep_*.py, via ruwe_all_sectors.run) take the
secondary as the deepest box at orbital phase 0.1-0.9 and fit each one inside a window of w = 2.2 box durations
either side. If that phase lies within w + half a box of the primary, the "secondary" window holds the primary's
flank and its times follow the primaries whatever the stars do, so a secondary-against-primary slope near +1 says
nothing about light travel. This reruns every sweep system whose secondaries were read as following the primaries
(slope 0.5-1.5 over 3+ sectors with both, reduced chi2 above 3 about a line), and those whose entries rest on
secondaries moving apart from the primaries (EXTRA), records the secondary phase, box
duration and clearance, and, where the clearance is negative, refits with the secondary searched only where it
clears the primary (run(..., sec_clear=True)) and reports the slope again.
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root:
  python3 reviews/duet-findings/timing/sec_phase_audit.py > reviews/duet-findings/timing/sec-phase-audit-output.txt
Writes timing/sec-phase-audit.csv."""
import os, sys, io, glob, contextlib, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R, etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P

H = 'reviews/duet-findings/timing/'
# systems whose entries rest on secondaries moving apart from the primaries (apsidal motion, or eclipses that part)
EXTRA = ['R1150', 'R1222', 'R1341', 'R066', 'R793', 'R1605', 'R1394', 'R1337', 'R1602']


def slope(sm):
    p = sm[sm.kind == 'pri'].set_index('sector'); s = sm[sm.kind == 'sec'].set_index('sector')
    j = p.index.intersection(s.index)
    if len(j) < 3 or np.ptp(p.loc[j, 'oc_min'].values) < 1e-6:
        return np.nan, len(j)
    return float(np.polyfit(p.loc[j, 'oc_min'].values, s.loc[j, 'oc_min'].values, 1)[0]), len(j)


def one(row):
    rid, tic, P = row.review_id, int(row.tic), float(row.P_fit)
    out = dict(review_id=rid, sweep=row.src, P=P, slope_sweep=row.sec_vs_pri_slope)
    try:
        ks = U.keys_in(tic, row.sectors); R.keys = lambda _t, _k=ks: _k
        for tag, clear in (('', False), ('_clear', True)):
            with contextlib.redirect_stdout(io.StringIO()):
                ev, eph = R.run(rid, tic, P, sec_clear=clear)
            if ev is None:
                out['note'] = 'no events'; return out
            w = 2.2 * eph['D']; g = eph['sec_phase']
            out[f'sec_phase{tag}'] = g; out[f'sec_snr{tag}'] = eph['sec_snr']; out['box_d'] = eph['D']
            out[f'clear_d{tag}'] = min(g, 1 - g) * eph['P'] - (w + 0.5 * eph['D'])
            sm = R.sector_means(ev); out[f'slope{tag}'], out[f'n_both{tag}'] = slope(sm)
            if not clear and out['clear_d'] >= 0:
                break
        return out
    except Exception as x:
        out['note'] = f'error: {x}'; return out


def main(workers=8):
    rows = []
    for f in glob.glob(H + 'etv-sweep-*.csv'):
        if 'sectors' in f or 'candidates' in f:
            continue
        d = pd.read_csv(f)
        if 'P_fit' in d:
            for c in ('sec_vs_pri_slope', 'n_both', 'chi2r_lin'):
                if c not in d:
                    d[c] = np.nan
            d['src'] = os.path.basename(f); rows.append(d)
    d = pd.concat(rows)
    d = d[(d.sec_vs_pri_slope.between(0.5, 1.5) & (d.n_both >= 3) & (d.chi2r_lin > 3)) | d.review_id.isin(EXTRA)]
    d = d.drop_duplicates('review_id').copy()
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)[['row_id', 'tic', 'ra_deg', 'dec_deg']]
    d = d.merge(t, left_on='review_id', right_on='row_id', how='left')
    o = T2P(d.tic.astype(int).values, d.ra_deg.astype(float).values, d.dec_deg.astype(float).values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    d['sectors'] = d.tic.astype(int).map(sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x))))
    with cf.ProcessPoolExecutor(workers) as ex:
        res = pd.DataFrame(list(ex.map(one, [r for _, r in d.iterrows()])))
    res.to_csv(H + 'sec-phase-audit.csv', index=False, float_format='%.5g')
    pd.set_option('display.width', 220)
    print(f'{len(res)} sweep systems: {len(res) - res.review_id.isin(EXTRA).sum()} read as secondaries following primaries, '
          f'and {res.review_id.isin(EXTRA).sum()} whose entries rest on secondaries moving apart ({", ".join(r for r in EXTRA if r in set(res.review_id))})')
    bad = res[res.clear_d < 0]
    print(f'secondary window overlaps the primary in {len(bad)}:')
    print(bad[['review_id', 'P', 'box_d', 'sec_phase', 'clear_d', 'slope_sweep', 'slope', 'sec_phase_clear', 'sec_snr_clear',
               'slope_clear', 'n_both_clear']].to_string(index=False))
    print('\nclear of the primary:')
    print(res[res.clear_d >= 0][['review_id', 'P', 'box_d', 'sec_phase', 'clear_d', 'slope_sweep', 'slope', 'n_both']].to_string(index=False))
    if 'note' in res:
        print('\nnotes:'); print(res[res.note.notna()][['review_id', 'note']].to_string(index=False))


if __name__ == '__main__':
    main()

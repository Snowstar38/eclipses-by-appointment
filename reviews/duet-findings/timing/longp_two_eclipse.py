"""The long-period systems of the shallow-band sweep (etv-sweep-shallow.csv) that it leaves untested: R716, P006,
R772, R095, P025, R720 and R746 (17-47 d, one or two eclipses per sector), timed again with secondaries kept
(etv_sweep_band30.one, i.e. ruwe_all_sectors.run on every sector tess-point lists up to 110), and P004.
For each: per-sector primary and secondary O - C means, the sector-level reduced chi-square of the primaries about
a line and a parabola (0.5 min floor), and the two-eclipse test where both kinds are timed in three or more
sectors (slope of secondary against primary sector means: light travel gives +1, apsidal motion about -1).
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root; writes
timing/longp-two-eclipse-sectors.csv and prints what is kept in longp-two-eclipse-output.txt."""
import os, sys, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etv_sweep_band30 as B
import etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P

OUT = 'reviews/duet-findings/timing/'
IDS = ['R716', 'P006', 'R772', 'R095', 'P025', 'R720', 'R746', 'P004']


def rows():
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[t.row_id.isin(IDS)].copy()
    for c in ('eclipse_period_d', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c])
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    g = sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x)))
    t['sectors'] = t.tic.astype(int).map(g)
    return t


if __name__ == '__main__':
    t = rows(); allm = []
    with cf.ProcessPoolExecutor(8) as ex:
        res = list(ex.map(B.one, [r for _, r in t.iterrows()]))
    for rid, r, note in sorted(res, key=lambda z: IDS.index(z[0])):
        if r is None:
            print(f'{rid}: {note}'); continue
        sm, eph, nev = r; allm.append(sm)
        p = sm[sm.kind == 'pri']; s = sm[sm.kind == 'sec']
        line = f"{rid}: P {eph['P']:.6f} d, {nev} events; primaries in {len(p)} sectors"
        if len(p) >= 3:
            c1, d1, _ = U.chi_fit(p, 1); line += f", reduced chi2 line {c1 / max(d1, 1):.1f}"
            if len(p) >= 4:
                c2, d2, _ = U.chi_fit(p, 2); line += f", parabola {c2 / max(d2, 1):.1f}"
        sl, nb = B.slope(sm)
        line += f"; secondaries in {len(s)} sectors" + (f", slope sec/pri {sl:+.2f} over {nb}" if nb >= 3 else '')
        print(line)
        j = p.merge(s, on='sector', suffixes=('_p', '_s'))
        for _, x in sm.sort_values(['btjd']).iterrows():
            print(f"    s{int(x.sector):3d} {x.kind} {x['product']:9s} n={int(x.n)} O-C {x.oc_min:+7.2f} +- {x.err_min:.2f} min")
    pd.concat(allm).to_csv(OUT + 'longp-two-eclipse-sectors.csv', index=False, float_format='%.6g')

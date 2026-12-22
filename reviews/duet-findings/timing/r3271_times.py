"""R3271 (TIC 410837445) and R3278 (TIC 455306634): December 20 additions held at probable because their TESS clocks sit
4.1 and 4.0 sigma from Gaia DR4's SB1 periods, and whose primary times depart from a line in the house's orbit recheck
(timing chi2 303 for 23 and 191 for 14). Are those departures a third body's, as R3244's are?
Times: the house's per-eclipse primary times (reviews/2026-12-20-orbit-recheck/timing/stars/<TIC>.json, 'events',
good == True) against its own linear ephemeris (P, T0 there). Per sector: weighted mean O-C, its formal error, and the
scatter of the sector's eclipses against their formal errors (chi2 per eclipse inside the sector). Fits to the sector
means: a line (the ephemeris refitted) and a parabola, with each sector's error inflated by the square root of its
own within-sector reduced chi2 where that exceeds 1. A third body moves whole sectors; underestimated per-eclipse
errors scatter eclipses inside a sector. Clock check: the per-sector O-C of the other additions within 8 deg on the sky
(timing/additions-etv-sectors.csv, positions from catalogue/systems-table.csv) in the same sectors, whose medians a
clock fault would move along with R3271's.
Run from the repository root:  python3 reviews/duet-findings/timing/r3271_times.py > reviews/duet-findings/timing/r3271-times-output.txt
Needs numpy, pandas, scipy."""
import os, json
import numpy as np, pandas as pd
from scipy.stats import chi2 as C2
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
STARS = (('R3271', 410837445), ('R3278', 455306634))


def sectors(tic):
    d = json.load(open(os.path.join(ROOT, '2026-12-20-orbit-recheck', 'timing', 'stars', f'{tic}.json')))
    ev = pd.DataFrame(d['events']); ev = ev[ev.good].copy()
    ev['oc'] = (ev.tc - (d['T0'] + ev.n*d['P']))*1440; ev['e'] = ev.et*1440
    out = []
    for s, g in ev.groupby('sector'):
        w = g.e**-2; m = np.sum(w*g.oc)/np.sum(w); err = np.sqrt(1/np.sum(w))
        rchi = float(np.sum(((g.oc - m)/g.e)**2)/(len(g) - 1)) if len(g) > 1 else np.nan
        out.append(dict(sector=int(s), n=len(g), btjd=float(g.tc.mean()), oc=m, err=err, rchi_in=rchi))
    return d, ev, pd.DataFrame(out)


def fit(t, y, e, deg):
    X = np.vander(t, deg + 1); W = 1/e
    c = np.linalg.lstsq(X*W[:, None], y*W, rcond=None)[0]
    r = (y - X @ c)/e; return float(np.sum(r**2)), len(t) - deg - 1, c


def main():
    for name, tic in STARS:
        d, ev, s = sectors(tic)
        print(f'{name} (TIC {tic}): P {d["P"]:.6f} d (DR4 SB1 {d["P_gaia_list"]}), {len(ev)} primaries in {len(s)} sectors; '
              f'house line chi2 {d["timing_chi2"]:.1f} for {d["timing_dof"]}')
        for _, r in s.iterrows():
            print(f'   s{int(r.sector):3d}  n {int(r.n)}  BTJD {r.btjd:6.0f}  O-C {r.oc:+6.1f} +- {r.err:.1f} min  within-sector chi2/dof {r.rchi_in:.1f}')
        inflate = np.sqrt(np.maximum(1.0, s.rchi_in.fillna(1.0)))
        t = (s.btjd.values - 3000)/365.25
        for lab, e in (('formal errors', s.err.values), ('errors x sqrt(within-sector chi2/dof)', s.err.values*inflate.values)):
            c1, d1, _ = fit(t, s.oc.values, e, 1); c2, d2, cq = fit(t, s.oc.values, e, 2)
            print(f'   sector means, {lab}: line chi2 {c1:.1f}/{d1} (p {C2.sf(c1, d1):.1e}), parabola {c2:.1f}/{d2} (p {C2.sf(c2, d2):.1e}, '
                  f'curvature {2*cq[0]:+.2f} min/yr^2); range of means {s.oc.max() - s.oc.min():.1f} min')
        if name == 'R3271': clock(tic, s)
        print()


def clock(tic, s):
    cat = pd.read_csv(os.path.join(ROOT, '..', 'catalogue', 'systems-table.csv')).set_index('tic')
    sec = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'additions-etv-sectors.csv'))
    ra, de = np.radians(cat.loc[tic, ['ra_deg', 'dec_deg']].astype(float).values)
    q = sec[sec.tic.isin(cat.index) & (sec.tic != tic) & sec.oc_min.notna()].copy()
    a2 = np.radians(cat.loc[q.tic, 'ra_deg'].values.astype(float)); d2 = np.radians(cat.loc[q.tic, 'dec_deg'].values.astype(float))
    q['sep'] = np.degrees(np.arccos(np.clip(np.sin(de)*np.sin(d2) + np.cos(de)*np.cos(d2)*np.cos(ra - a2), -1, 1)))
    q = q[q.sep < 8]
    print('   clock check, additions within 8 deg in the same sectors (median O-C, min):')
    for _, r in s.iterrows():
        g = q[q.sector == r.sector]
        print(f'     s{int(r.sector):3d}: R3271 {r.oc:+6.1f}; {len(g)} neighbours, median {g.oc_min.median():+.2f}' if len(g) else f'     s{int(r.sector):3d}: no neighbour')


if __name__ == '__main__':
    main()

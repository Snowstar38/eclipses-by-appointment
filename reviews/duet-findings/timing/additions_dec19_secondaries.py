"""The December 19 additions whose eclipse times depart from a line (additions-etv-sweep.csv: p_line < 1e-3, not from
one sector) and which that sweep could not test with secondaries (corr_pri_sec empty): do their secondaries move with
the primaries (light travel) or against them (apsidal motion)?
The method and functions of additions_dec20_secondaries.py, with each star's ephemeris, T14 and secondary phase from
the fold review (reviews/2026-12-19-dr4-fold-review/stars/<TIC>/phot.json: P, T0, T14_h, secondary_fit), for stars
whose secondary the fold review detected. QLP SAP flux, every sector to 98 that tess-point (0.9.5.post1) puts the star in, less QLP's clock-fault sectors 14, 15, 80, 83 and 85
(an offset there moves both eclipses alike and would read as light travel).
Run from the repository root:  python3 reviews/duet-findings/timing/additions_dec19_secondaries.py > reviews/duet-findings/timing/additions-dec19-secondaries-output.txt
Needs numpy, pandas, scipy, astropy, tess-point."""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import additions_dec20_secondaries as S
from tess_stars2px import tess_stars2px_function_entry
ROOT = os.path.join(HERE, '..', '..')
FR = os.path.join(ROOT, '2026-12-19-dr4-fold-review', 'stars')
CAT = pd.read_csv(os.path.join(ROOT, '..', 'catalogue', 'systems-table.csv')).set_index('tic')
BADCLOCK = {14, 15, 80, 83, 85}     # QLP clock faults (time_offsets.py): a sector's offset would move both eclipses alike


def main():
    sw = pd.read_csv(os.path.join(HERE, 'additions-etv-sweep.csv'))
    todo = sw[(sw.p_line < 1e-3) & ~sw.lone & sw.corr_pri_sec.isna()]
    print(f'December 19 timing departures without a secondary test in the sweep: {len(todo)}')
    res = []
    for _, r in todo.iterrows():
        f = os.path.join(FR, str(r.tic), 'phot.json')
        if not os.path.exists(f): print(f'\n{r.review_id}: no fold-review file'); continue
        d = json.load(open(f))
        sf = d.get('secondary_fit') or {}
        if not d.get('secondary_detected') or not sf.get('phase'):
            print(f'\n{r.review_id} (TIC {r.tic}): no secondary detected in the fold review'); continue
        c = CAT.loc[int(r.tic)]
        obs = tess_stars2px_function_entry(int(r.tic), float(c.ra_deg), float(c.dec_deg))[3]
        secs = sorted(set(int(x) for x in obs if int(x) <= 98 and int(x) not in BADCLOCK))
        L = S.light(int(r.tic), secs)
        if L is None: print(f'\n{r.review_id}: no QLP light curve'); continue
        t, y, s = L; P, T0, T14 = d['P'], d['T0'], d['T14_h']/24; ph2 = sf['phase']
        wp = S.windows(t, y, s, P, T0, T14, 0.0); wsec = S.windows(t, y, s, P, T0, T14, ph2)
        if len(wp) < 3 or len(wsec) < 3: print(f'\n{r.review_id} (TIC {r.tic}): too few windows'); continue
        sp, pp = S.sector_times(wp, T14); ss, ps = S.sector_times(wsec, T14)
        common = [k for k in pp if k in ps]
        print(f'\n{r.review_id} (TIC {r.tic}): P {P:.5f}, secondary phase {ph2:.4f} ({sf.get("depth_ppt", 0):.1f} ppt); {len(common)} sectors with both')
        for k in common:
            print(f'   s{k:3d}: primary {pp[k][0]:+6.1f} +- {pp[k][1]:.1f} ({pp[k][2]}), secondary {ps[k][0]:+6.1f} +- {ps[k][1]:.1f} ({ps[k][2]})')
        for k in sorted(set(pp) ^ set(ps)):
            a, b = pp.get(k), ps.get(k)
            print(f'   s{k:3d}: ' + (f'primary {a[0]:+6.1f} +- {a[1]:.1f} ({a[2]}) only' if a else f'secondary {b[0]:+6.1f} +- {b[1]:.1f} ({b[2]}) only'))
        if len(common) < 3: continue
        x = np.array([pp[k][0] for k in common]); ex = np.array([pp[k][1] for k in common])
        yv = np.array([ps[k][0] for k in common]); ey = np.array([ps[k][1] for k in common])
        def chi(a):
            e2 = ey**2 + (a*ex)**2; b = np.sum((yv - a*x)/e2)/np.sum(1/e2)
            return float(np.sum((yv - a*x - b)**2/e2))
        grid = np.linspace(-3, 3, 601); c = np.array([chi(a) for a in grid]); ab = grid[c.argmin()]; ok = grid[c <= c.min() + 1]
        rng = x.max() - x.min()
        print(f'   a {ab:+.2f} ({ok.min():+.2f} to {ok.max():+.2f}), chi2 {c.min():.1f}; at +1 {chi(1.0):.1f}, at -1 {chi(-1.0):.1f}, '
              f'{len(common) - 1} dof; primary range {rng:.1f} min')
        res.append((r.review_id, ab, ok.min(), ok.max(), chi(1.0) - c.min(), chi(-1.0) - c.min(), rng, len(common)))
    print('\nSummary (a: light travel +1, apsidal -1; delta chi2 of each against the best a):')
    for rid, ab, lo, hi, d1, dm1, rng, n in res:
        verdict = 'light travel' if d1 < 4 and dm1 > 9 else ('apsidal' if dm1 < 4 and d1 > 9 else 'undecided')
        print(f'  {rid:6s} a {ab:+.2f} ({lo:+.2f} to {hi:+.2f})  d(+1) {d1:6.1f}  d(-1) {dm1:7.1f}  {n} sectors, primary range {rng:.1f} min: {verdict}')


if __name__ == '__main__':
    main()

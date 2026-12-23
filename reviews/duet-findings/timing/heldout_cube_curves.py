"""Out-of-sample test of the timing departures of the additions (additions-etv-sweep.csv, additions-dec20-etv-sweep.csv:
line p < 1e-3 beyond any one sector) on TESS full-frame cube sectors 99-111 that the house's per-eclipse times do not hold.
For each row, timing/cube_vs_lc_sectors.py <row> <sectors> times the light curves' sector means (timing/ruwe_all_sectors)
and the cube sectors listed, among them at least one sector timed both ways, which gives the cube-minus-light-curve offset for
each eclipse kind. The light-curve primary means are then fitted with a line and with a parabola, and each cube-only
sector's primaries (moved by the offset, its error added, a 0.5-min floor) are predicted from both: a departure that is a
third body's slow light travel keeps to the parabola for a year past the data, one that was noise or a blend need not.
Rows: the six departures with cube-only sectors (R2923, R3011, R3006, R2672, R2586, R2242), and as controls six rows whose
times keep to a line (R2885, R2525, R2414 in sectors 100-101 on cameras 3-4; R2936, R2922, R2939 in sector 111 on camera 3),
timed the same way; and the catalogue's own sweep departures (timing/etv-sweep-*-sectors.csv, line p < 1e-3 on their
primaries, median sector error < 2 min) with cube sectors 99-111 that no earlier 2026 timing here holds (ffi-times*.csv,
ffi-ltt-2026.csv, ffi-heldout-2026.csv, triples/catalogue-s111.csv), calibrated on their last two light-curve sectors.
Both eclipse kinds, where the light curves give three or more sector means.
Run from the repository root:  python3 reviews/duet-findings/timing/heldout_cube_curves.py > reviews/duet-findings/timing/heldout-cube-curves-output.txt"""
import os, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = ['R2923', 'R3011', 'R3006', 'R2672', 'R2586', 'R2242']
MAIN = ['A167', 'R1728', 'R1903', 'R3474', 'A153', 'R1121', 'R1469', 'R1705', 'R1826', 'R1477', 'R1831', 'R1973', 'R1975', 'R1988', 'R3431', 'A110', 'A151', 'A41', 'R025', 'R066', 'R788', 'R793', 'R833', 'R1150', 'R716', 'P026']   # the catalogue's own departures (etv-sweep-*-sectors.csv) with untimed cube sectors 99-111
CONTROLS = ['R2885', 'R2525', 'R2414', 'R2936', 'R2922', 'R2939']   # steady rows (line p > 0.05) on the same cameras and sectors
SW = pd.concat([pd.read_csv(os.path.join(HERE, 'additions-etv-sweep.csv')), pd.read_csv(os.path.join(HERE, 'additions-dec20-etv-sweep.csv'))])
SW = SW.drop_duplicates('review_id').set_index('review_id')


def wls(X, y, s):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, y/s, rcond=None)
    cov = np.linalg.pinv(A.T @ A); return c, float(np.sum(((y - X @ c)/s)**2)), cov


def run(rows, label):
    tot = {'line': [], 'parabola': []}
    print(f'== {label}')
    for row in rows:
        f = os.path.join(HERE, f'{row.lower()}-cube-vs-lc.csv')
        if not os.path.exists(f): print(f'{row}: no cube timing file'); continue
        D = pd.read_csv(f)
        sw = SW.loc[row] if row in SW.index else None
        head = f'{row}: P {sw.P:.5f} d, sweep range {sw.range_min:.1f} min over {sw.span_yr:.1f} yr, line p {sw.p_line:.1g}' if sw is not None else row
        if len(D) and D.depth_ppt.notna().any():
            head += f'; cube trapezoids ' + ', '.join(f'{k} {g.depth_ppt.median():.0f} ppt {g.t14_h.median():.2f} h' for k, g in D[D.depth_ppt.notna()].groupby('kind'))
        print(head)
        for kind in ('pri', 'sec'):
            g = D[D.kind == kind]
            ov = g[g['diff'].notna()]
            lc = g[g.lc_oc.notna()].sort_values('lc_btjd'); new = g[g.lc_oc.isna() & g.cube_oc.notna()].sort_values('btjd')
            if ov.empty or new.empty or len(lc) < 3: continue
            w = 1/ov.diff_err**2; off = float(np.sum(w*ov['diff'])/w.sum()); oe = float(1/np.sqrt(w.sum()))
            if len(ov) > 1:
                c2 = float(np.sum(w*(ov['diff'] - off)**2)); oe *= math.sqrt(max(1, c2/(len(ov) - 1)))
            t = lc.lc_btjd.values; y = lc.lc_oc.values; s = np.hypot(lc.lc_err.values, 0.5)
            tm = t.mean(); x = (t - tm)/365.25
            print(f'  {kind}: cube - light curve {off:+.2f} +- {oe:.2f} min from sectors {sorted(ov.sector.astype(int))}; '
                  f'light-curve sectors {list(lc.sector.astype(int))}')
            for name, X in (('line', np.column_stack([np.ones_like(x), x])), ('parabola', np.column_stack([np.ones_like(x), x, x*x]))):
                if len(x) <= X.shape[1]: continue
                c, chi, cov = wls(X, y, s)
                parts = []
                for _, r in new.iterrows():
                    xn = (r.btjd - tm)/365.25; Xn = np.array([1, xn] + ([xn*xn] if X.shape[1] == 3 else []))
                    pred = float(Xn @ c); pe = float(np.sqrt(Xn @ cov @ Xn)*math.sqrt(max(1, chi/(len(x) - X.shape[1]))))
                    obs = r.cube_oc - off; oerr = math.hypot(math.hypot(r.cube_err, oe), 0.5)
                    z = (obs - pred)/math.hypot(oerr, pe); tot[name].append(z)
                    parts.append(f's{int(r.sector)} {obs:+.1f}+-{oerr:.1f} vs {pred:+.1f}+-{pe:.1f} (z {z:+.1f})')
                extra = f', quadratic term {c[2]:+.2f} min/yr^2' if X.shape[1] == 3 else ''
                print(f'    {name}: chi2 {chi:.1f} for {len(x) - X.shape[1]}{extra}; held out ' + '; '.join(parts))
    for k, v in tot.items():
        v = np.array(v)
        if len(v): print(f'  all held-out sector means, {k}: {len(v)}, chi2 {np.sum(v**2):.1f}, |z| > 3 in {int(np.sum(np.abs(v) > 3))}')


run(ROWS, 'timing departures')
run(CONTROLS, 'controls')
run(MAIN, "the catalogue's own departures")

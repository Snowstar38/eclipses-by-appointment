"""The two catalogue rows with a Gaia DR4 eclipsing-binary period but no tabled eclipse period, R136 and R760, in TESS:
box search (novelty/dr4_eb_period_check.py's test) at Gaia's SB1 period, the review's dip interval and DR4's EB period.
Needs numpy, pandas, astropy. Run from the repository root; prints to novelty/dr4-eb-no-period-output.txt."""
import importlib.util, numpy as np
spec = importlib.util.spec_from_file_location('chk', 'reviews/duet-findings/novelty/dr4_eb_period_check.py')
chk = importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)
ROWS = [('R136', 101779765, [('Gaia SB1', 3.587826860), ('DR4 EB', 1 / 1.8686203292592665), ('2 x DR4 EB', 2 / 1.8686203292592665)]),
        ('R760', 95244521, [('review dip interval', 0.33959), ('2 x review', 0.67918), ('DR4 EB', 1 / 2.9447479174009294), ('Gaia SB1', 58.827422)])]
for name, tic, periods in ROWS:
    t, y, used = chk.lightcurve(tic)
    print(f'{name} TIC {tic}: sectors {used}, {len(t)} points, rms {1e3 * 1.4826 * np.median(np.abs(y - np.median(y))):.2f} ppt')
    for lab, P in periods:
        z, p, dep, D, Q, ph, (ns, nc) = chk.test(t, y, P)
        print(f'   {lab:20s} P {P:.6f} d: best {Q:.6f}, z {z:.1f}, p_trial {p:.3f}, depth {1e3 * dep:.1f} ppt (box {D:.3f} d); {ns} of {nc} covered events reach half the deepest')

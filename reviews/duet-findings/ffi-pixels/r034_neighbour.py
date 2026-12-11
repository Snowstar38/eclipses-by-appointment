"""R034 (TIC 119301005): which star makes each of the dips in its sector-87 QLP light curve?

R034's QLP light in sector 87 holds two sets of dips: its own 17-h eclipses, alternating every 4.14810 d (the ETV
sweep's 8.29621-d period; a line through fourteen trapezoid-fitted QLP eclipse times of sectors 6, 33 and 87), and
6-h, 22-25-ppt dips every 1.221689 d (seven in sector 87, a line through their times leaving 2.4 min at most).
For each set, in sector 87's FFI cube (neighbour_check.cube, 21 x 21 px, quality 0), the mean difference image
(out - in; in |t - T| < 0.3 D, out D/2 + 0.03 to D/2 + 0.3 d, as neighbour_census.py) is measured: depth in the
target's 1.6-px aperture, the brightest difference pixel, and the 2-D Gaussian centre of asassn_neighbours.cen on
5 x 5 px round the target pixel (round the brightest pixel for the 1.22-d set), as sky offsets from the target.
Then the long eclipses' sector-111 time (triples/catalogue-s111.csv) against the same line.

Run from the repository root (network; numpy, scipy, pandas). Writes r034-neighbour-output.txt here."""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import neighbour_check as NC, neighbour_census as N
from asassn_neighbours import cen
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)
RA, DEC = 100.499622, -11.331519
SETS = [('17-h eclipses, one parity', 8.29620, 1475.34063, 0.70), ('17-h eclipses, the other parity', 8.29620, 1475.34063 + 4.14810, 0.70),
        ('6-h dips', 1.221689, 3666.68284, 0.25)]
t, fl, rc, wcs, (r0, c0) = NC.cube(87, RA, DEC); ref = np.array(rc) + np.array([r0, c0])


def sky(p):
    a = NC.sky(wcs, RA, DEC, np.array(p) + np.array([r0, c0])); b = NC.sky(wcs, RA, DEC, ref); return a[0] - b[0], a[1] - b[1]


for name, P, T0, D in SETS:
    w = 0.3 * D; acc = 0; n = 0
    for c, i, o in N.epochs(t, P, T0, w, D):
        acc = acc + fl[:, :, o].mean(axis=2) - fl[:, :, i].mean(axis=2); n += 1
    d = acc / n; td, te, ne = N.depth(t, N.ap(fl, rc, 1.6), P, T0, w, D)
    j = np.unravel_index(np.argmax(d), d.shape); pk = sky(j)
    g = cen(d, j if np.hypot(j[0] - rc[0], j[1] - rc[1]) > 1.5 else rc); gc = sky(g)
    pd_, pe, _ = N.depth(t, N.ap(fl, j, 1.0), P, T0, w, D)
    P_(f'{name} (P {P}, {ne} events): target aperture {td:.1f} +- {te:.1f} ppt; brightest difference pixel {np.hypot(j[0] - rc[0], j[1] - rc[1]):.1f} px from the '
       f'target (E {pk[0]:+.0f}", N {pk[1]:+.0f}"), its 1-px aperture {pd_:.1f} +- {pe:.1f} ppt; difference centre E {gc[0]:+.1f}", N {gc[1]:+.1f}"')
s = pd.read_csv(os.path.join(HERE, '..', 'triples', 'catalogue-s111.csv')); s = s[s.row_id == 'R034'].iloc[0]
n = round((s.t_btjd - 1475.34063) / 4.14810); pred = 1475.34063 + n * 4.14810
P_(f'sector 111: eclipse at {s.t_btjd:.4f} ({s.depth_ppt:.1f} ppt) is {(s.t_btjd - pred) * 1440:+.0f} min from the 4.14810-d line (half-cycle {n}); '
   f'the switch search\'s refined period {s.P} puts it {s.offset_min:+.0f} min off')
open(os.path.join(HERE, 'r034-neighbour-output.txt'), 'w').write('\n'.join(OUT) + '\n')

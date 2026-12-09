"""Vet the switch candidates of switch_search.py: for each 'off' sector, is the predicted window covered, and is an
eclipse of the 'on' depth anywhere else in the sector (an ephemeris error rather than a missing eclipse)?

For every sector of a candidate: the fraction of the predicted T14 window (+-0.5 T14) covered by 30-min bins, and
a box of the central half of T14 slid over the whole sector (the same detrending as the search, nothing masked),
giving the deepest dip, its time and its offset from the nearest predicted mid-eclipse. Also the secondary
(phase 0.5 +- 0.15 searched) is not separated here.
Run from the repository root:  python3 reviews/duet-findings/triples/switch_vet.py ROW_ID [ROW_ID ...]
Writes switch-vet-output.txt (appends) next to this script.
"""
import importlib.util, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location('ss', os.path.join(HERE, 'switch_search.py'))
ss = importlib.util.module_from_spec(sp); sp.loader.exec_module(ss)

def vet(rid, L):
    d = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv')); g = d[d.row_id == rid]
    if not len(g): return
    r = ss.rows().set_index('row_id').loc[rid]
    tic, P, T0, W = int(g.tic.iloc[0]), g.P_fit.iloc[0], g.T0.iloc[0], g.T14_h.iloc[0] / 24
    short = W < 0.6
    L.append(f'{rid} TIC {tic}: P {P:.6f} d, T0 {T0:.4f}, T14 {W*24:.2f} h')
    meas = g.set_index('sector')
    for s in sorted(meas.index):
        p = ss.fetch(tic, int(s)); t, y = ss.load(p, short)
        yb = y - ss.runmed(t, y, max(4 * W, 0.75))
        ok = np.isfinite(yb); t, yb = t[ok], yb[ok]
        n0, n1 = np.ceil((t.min() - T0) / P), np.floor((t.max() - T0) / P)
        cov = []
        for n in np.arange(n0 - 1, n1 + 2):
            tc = T0 + n * P
            if tc < t.min() - W or tc > t.max() + W: continue
            exp = W / (30 / 1440); got = np.sum(np.abs(t - tc) < W / 2)
            cov.append(f'{tc:.2f}:{got/exp:.0%}')
        hw = max(W / 4, 1 / 48); best = (0, None)
        for tc in np.arange(t.min() + W, t.max() - W, 1 / 48):
            a = np.abs(t - tc) < hw; b = (np.abs(t - tc) > W) & (np.abs(t - tc) < 2.5 * W)
            if a.sum() >= 2 and b.sum() >= 6:
                dep = np.mean(yb[b]) - np.mean(yb[a])
                if dep > best[0]: best = (dep, tc)
        off = '' if best[1] is None else f'{((best[1]-T0)/P + .5) % 1 - .5:+.3f} in phase'
        L.append(f'  s{int(s)}: depth at ephemeris {meas.loc[s,"depth_ppt"]:.1f} ± {meas.loc[s,"err_ppt"]:.1f} ppt; '
                 f'window coverage {" ".join(cov)}; deepest box in sector {best[0]*1e3:.1f} ppt at {best[1] if best[1] is None else round(best[1],2)} ({off})')

L = []
for rid in sys.argv[1:]: vet(rid, L)
print('\n'.join(L))
open(os.path.join(HERE, 'switch-vet-output.txt'), 'a').write('\n'.join(L) + '\n')

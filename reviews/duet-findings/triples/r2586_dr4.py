"""R2586 (TIC 394578194, 5.84 d): its eclipse times with TESS's 2026 cube sectors 100-101, which jump +11 to +16 min
after six years of sector means within +-3 min, against Gaia DR4's Orbital solution for the star (dr4-additions-outer-orbits.csv:
P 2,304 +- 176 d, e 0.35, T_p BTJD 1369.5 = 936.875 + t_periastron (DR4 counts from J2017.5), omega 185.7, i 86.2, a0 2.30 mas at parallax 2.70 mas, so a
photocentre light-travel half-amplitude of about 7 min) and against free light travel.
Input: timing/r2586-cube-vs-lc.csv (timing/cube_vs_lc_sectors.py R2586 65,93,100,101): light-curve sector means for
sectors 11-93 and cube means for 100-101 moved by each kind's cube-minus-light-curve offset (sectors 65 and 93), primaries
and secondaries together with one secondary offset. 0.5-min floor.
Models: a line; line + DR4's photocentre curve at k = +1, -1 and k free (k < 0: the pair moves opposite the photocentre, a
luminous third star); line + DR4's shape with its periastron time and k free; DR4's elements with the period also free
within its error (1,950-2,650 d) and e free (0-0.8); a line plus circular light travel on a grid of 300-6,000 d.
Run from the repository root:  python3 reviews/duet-findings/triples/r2586_dr4.py > reviews/duet-findings/triples/r2586-dr4-output.txt"""
import os, sys, math, itertools
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dr4_outer_ltt import delay, wls
G = pd.read_csv(os.path.join(HERE, 'dr4-additions-outer-orbits.csv')).set_index('row_id').loc['R2586']
R = dict(P_out=float(G.period), e=float(G.eccentricity), t_peri_btjd=936.875 + float(G.t_periastron), omega=float(G.arg_periastron),
         i=float(G.inclination), a0_mas=float(G.semi_major_axis), plx=float(G.parallax))
D = pd.read_csv(os.path.join(HERE, '..', 'timing', 'r2586-cube-vs-lc.csv'))
P = float(pd.read_csv(os.path.join(HERE, '..', '..', '..', 'catalogue', 'systems-table.csv')).set_index('row_id').loc['R2586', 'eclipse_period_d'])
T, Y, S, K, SEC = [], [], [], [], []
for kind in ('pri', 'sec'):
    g = D[D.kind == kind]; ov = g[g['diff'].notna()]
    w = 1/ov.diff_err**2; off = float(np.sum(w*ov['diff'])/w.sum()); oe = float(1/np.sqrt(w.sum()))
    print(f'{kind}: cube - light curve {off:+.2f} +- {oe:.2f} min (sectors {sorted(ov.sector.astype(int))})')
    lc = g[g.lc_oc.notna()]; cb = g[g.lc_oc.isna() & g.cube_oc.notna()]
    T += list(lc.lc_btjd) + list(cb.btjd); Y += list(lc.lc_oc) + list(cb.cube_oc - off)
    S += list(lc.lc_err) + list(np.hypot(cb.cube_err, oe)); K += [kind]*(len(lc) + len(cb)); SEC += list(lc.sector) + list(cb.sector)
t = np.array(T); y = np.array(Y); s = np.hypot(np.array(S), 0.5); sec = (np.array(K) == 'sec').astype(float)
o = np.argsort(t); t, y, s, sec = t[o], y[o], s[o], sec[o]; SEC = np.array(SEC)[o]
n = np.round((t - t.min())/P); X0 = np.column_stack([np.ones_like(t), n, sec])
yr = 2014.0 + (t + 2457000 - 2456658.5)/365.25
print('points: ' + ' '.join(f'{"S" if q else "P"}{int(c)} {a:.2f} {b:+.1f}+-{e:.1f}' for q, c, a, b, e in zip(sec, SEC, yr, y, s)))
print(f'DR4 photocentre light travel: half-amplitude {R["a0_mas"]/R["plx"]*8.3167*math.sin(math.radians(R["i"])):.1f} min x (1 + e cos ...)')
_, cl, _ = wls(X0, y, s); print(f'line (and a secondary offset): chi2 {cl:.1f} for {len(t) - 3}')
L = delay(t, R)
for k in (1.0, -1.0):
    _, c, _ = wls(X0, y - k*L, s); print(f'line + DR4 at k = {k:+.0f}: chi2 {c:.1f}')
cc, ck, se = wls(np.column_stack([X0, L]), y, s); print(f'line + DR4, k free: chi2 {ck:.1f} for {len(t) - 4} at k {cc[-1]:+.2f} +- {se[-1]:.2f}')
best = (np.inf,)
for f in np.arange(0, 1, 0.005):
    Lf = delay(t, dict(R, t_peri_btjd=R['t_peri_btjd'] + f*R['P_out'])); c, chi, _ = wls(np.column_stack([X0, Lf]), y, s)
    if chi < best[0]: best = (chi, f, c[-1])
print(f'DR4 shape, periastron time and k free: chi2 {best[0]:.1f} for {len(t) - 5} at a shift of {best[1]*R["P_out"]:.0f} d with k {best[2]:+.2f}')
best = (np.inf,)
for Pq, e in itertools.product(np.arange(1950, 2651, 25), np.arange(0, 0.81, 0.05)):
    for f in np.arange(0, 1, 0.02):
        Lf = delay(t, dict(R, P_out=Pq, e=e, t_peri_btjd=R['t_peri_btjd'] + f*Pq))
        for om in (R['omega'], R['omega'] + 180):
            Lo = delay(t, dict(R, P_out=Pq, e=e, omega=om, t_peri_btjd=R['t_peri_btjd'] + f*Pq))
            c, chi, _ = wls(np.column_stack([X0, Lo]), y, s)
            if chi < best[0]: best = (chi, Pq, e, f*Pq, om % 360, c[-1])
print(f'DR4 omega (either branch) with P 1,950-2,650 d, e 0-0.8, periastron time and k free: chi2 {best[0]:.1f} for {len(t) - 7} '
      f'at P {best[1]:.0f} e {best[2]:.2f} shift {best[3]:.0f} d omega {best[4]:.0f} k {best[5]:+.2f} '
      f'(half-amplitude {abs(best[5])*R["a0_mas"]/R["plx"]*8.3167:.1f} min)')
prof = []
for P3 in np.r_[np.arange(300, 2000, 10), np.arange(2000, 6001, 50)]:
    bb = np.inf
    for ph in np.arange(0, 1, 0.01):
        c, chi, _ = wls(np.column_stack([X0, np.sin(2*np.pi*(t/P3 - ph))]), y, s); bb = min(bb, chi)
    prof.append((P3, bb))
prof = np.array(prof); i = int(np.argmin(prof[:, 1]))
ok = prof[prof[:, 1] < prof[i, 1] + 4][:, 0]
print(f'circular light travel: best P3 {prof[i, 0]:.0f} d chi2 {prof[i, 1]:.1f} for {len(t) - 5}; within +4: '
      + ', '.join(f'{a:.0f}' for a in ok[:12]) + (' ...' if len(ok) > 12 else ''))
print('  best chi2 by range: ' + '; '.join(f'{a}-{b} d {prof[(prof[:, 0] >= a) & (prof[:, 0] < b), 1].min():.1f}'
                                          for a, b in ((300, 800), (800, 1500), (1500, 2700), (2700, 6001))))

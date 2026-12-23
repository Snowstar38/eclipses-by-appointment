"""R1996 (TIC 143345010, Gaia DR4 6688232101079712256, 2.670-d pair, 73-ppt primaries): its eclipse-timing swing is the
light travel of Gaia DR4's outer orbit (house census dr4-outer-ltte.csv: Orbital solution of significance 52.7,
P 1398.8 d, e 0.335, omega 161.5, i 116.2, a0 1.435 mas, parallax 4.010 mas, periastron BTJD 1275.7).
Sector means from dr4_outer_ltt.py (dr4-outer-ltt-sectors.csv: primaries and secondaries, sectors 13, 27, 67, 94).
Tests: (1) DR4's curve at k = 1 (dark third body, no free parameter beyond the line and the secondaries' offset);
(2) k free; (3) a parabola instead; (4) the outer period scanned with DR4's other elements held, k free, to see whether
the TESS times alone pick DR4's period; (5) the third body's mass for a range of pair masses; (6) the 2027 offset.
python3 r1996_dr4.py   (numpy, pandas; run from this folder)"""
import os, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sm = pd.read_csv(os.path.join(HERE, 'dr4-outer-ltt-sectors.csv')); sm = sm[sm.row_id == 'R1996']
r = pd.read_csv(os.path.join(HERE, 'dr4-outer-ltte.csv')).set_index('row_id').loc['R1996'].to_dict()
P1 = 2.66955856
def delay(t, P=r['P_out'], tp=r['t_peri_btjd'], e=r['e'], om=r['omega']):
    M = 2*np.pi*(np.asarray(t, float) - tp)/P; E = M.copy()
    for _ in range(80): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return r['a0_mas']/r['plx']*(1 - e*np.cos(E))*np.sin(nu + math.radians(om))*math.sin(math.radians(r['i']))*8.3167
t = sm.btjd.values; y = sm.oc_min.values; s = np.hypot(sm.err_min.values, 0.5); n = np.round((t - t[0])/P1)
sec = (sm.kind.values == 'sec').astype(float); one = np.ones_like(t)
def wls(X, yy=y):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, yy/s, rcond=None); res = (yy - X @ c)/s
    return c, float(res @ res), np.sqrt(np.diag(np.linalg.pinv(A.T @ A))), res*s
print('R1996 sector means (min): ' + '; '.join(f'{k[0].upper()}{int(q)} {v:+.2f}+-{e:.2f}' for k, q, v, e in zip(sm.kind, sm.sector, y, sm.err_min)))
B = [one, n, sec]
c0, ch0, *_ = wls(np.column_stack(B))
c1, ch1, _, res1 = wls(np.column_stack(B), y - delay(t))
ck, chk, sek, _ = wls(np.column_stack(B + [delay(t)]))
cq, chq, *_ = wls(np.column_stack(B + [n**2]))
dof = len(t) - 3
print(f'line: chi2 {ch0:.1f} ({dof} dof); DR4 curve at k = 1: chi2 {ch1:.1f} ({dof} dof), residuals ' + ' '.join(f'{v:+.2f}' for v in res1))
print(f'k free: k = {ck[-1]:.2f} +- {sek[-1]:.2f}, chi2 {chk:.1f} ({dof - 1} dof); parabola: chi2 {chq:.1f} ({dof - 1} dof)')
print('outer period scanned (DR4 e, omega, i, a0 held; periastron moved to keep DR4 periastron epoch phase), k free:')
for f in (0.5, 0.7, 0.85, 0.95, 1.0, 1.05, 1.15, 1.3, 1.6, 2.0):
    best = None
    for dt in np.linspace(0, 1, 60, endpoint=False):
        L = delay(t, P=r['P_out']*f, tp=r['t_peri_btjd'] + dt*r['P_out']*f)
        cc, chh, ss, _ = wls(np.column_stack(B + [L]))
        if best is None or chh < best[0]: best = (chh, cc[-1], dt)
    print(f'  P_out {r["P_out"]*f:7.1f} d: best chi2 {best[0]:5.1f} (k {best[1]:+.2f}, periastron phase moved {best[2]:.2f})')
for M12 in (1.6, 2.0, 2.4):
    for kk in (ck[-1] - sek[-1], ck[-1], ck[-1] + sek[-1]):
        ap = kk*r['a0_mas']/r['plx']; m3 = 0.3
        for _ in range(300): M = M12 + m3; a2 = (M*(r['P_out']/365.25)**2)**(1/3); m3 = ap/a2*M
        print(f'  pair {M12} Msun, k {kk:.2f}: m3 {m3:.2f} Msun, outer a {a2:.2f} au, pair reflex K {2*math.pi*ap*1.496e8/(r["P_out"]*86400)/math.sqrt(1 - r["e"]**2)*math.sin(math.radians(r["i"])):.1f} km/s')
for date, bt in (('2027-01-01', 4496.5), ('2027-07-01', 4677.5), ('2028-01-01', 4861.5)):
    print(f'  light travel at {date}: {float(delay([bt])[0]):+.2f} min (TESS sectors spanned {delay(t).min():+.2f} to {delay(t).max():+.2f})')
nul = np.array([wls(np.column_stack(B), y - delay(t, tp=r['t_peri_btjd'] + f*r['P_out']))[1] for f in (np.arange(1000) + 0.5)/1000])
print(f'DR4 curve at k = 1 with its outer phase shifted at random: {(nul <= ch1).mean()*100:.1f}% of 1000 shifts fit as well '
      f'(median chi2 {np.median(nul):.0f})')
# the pair's systemic velocity on DR4's orbit at the fitted size (receding positive: d(delay)/dt in light-minutes per day)
LM = 299792.458*60   # km per light-minute
print(f'pair systemic velocity on DR4\'s orbit at k = {ck[-1]:.2f}, about its mean (km/s; a check for DR4\'s epoch velocities, 2014.6-2020.0):')
for yr in np.arange(2014.75, 2020.01, 0.5):
    bt = (yr - 2017.5)*365.25 + 936.875
    v = ck[-1]*float(delay([bt + 0.5])[0] - delay([bt - 0.5])[0])*LM/86400
    print(f'  {yr:.2f}: {v:+.2f}')

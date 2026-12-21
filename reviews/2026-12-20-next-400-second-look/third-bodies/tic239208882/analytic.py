"""TIC 239208882: masses from the eclipse model and Gaia's K1, the apsidal rate that general relativity and tides can give,
the measured changes of e cos w / e sin w between sectors, and the analytic scalings that bound the third body.
Reads epochs.csv and events.csv (events.py). Run from the repository root:
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/analytic.py > .../analytic-output.txt"""
import os, math, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ep = pd.read_csv(os.path.join(HERE, 'epochs.csv')); ev = pd.read_csv(os.path.join(HERE, 'events.csv'))
P = 17.1057; K1 = 20.42; e = 0.245
print('masses (no spectroscopic temperature is staged; star 1 is taken on the main sequence, M ~ R in solar units near 1 Msun):')
for prod, g in ep.groupby('product'):
    r1, r2 = g.r1.iloc[0], g.r2.iloc[0]; rho = 0.01342/(P**2*r1**3)          # (1 + q) rho_1 in solar units
    for q in (0.28,):
        rho1 = rho/(1 + q)
        # M1 = R1 (solar) main sequence -> rho1 = M1^-2 ; then a from Kepler, R1 = r1 a
        M1 = rho1**-0.5; a = (P/365.25)**(2/3)*(M1*(1 + q))**(1/3)*215.03; R1 = r1*a; M1b = rho1*R1**3
        print(f'  {prod}: r1 {r1:.4f} r2 {r2:.4f} -> (1+q) rho1 = {rho:.2f} rho_sun; with q = {q}: rho1 {rho1:.2f}; main sequence M1 ~ {M1:.2f} Msun, a = {a:.1f} Rsun, R1 = {R1:.2f}, R2 = {r2*a:.2f} Rsun')
fm = 1.0361e-7*K1**3*P*(1 - e*e)**1.5
print(f'Gaia K1 {K1} km/s with the photometric e = {e}: f(m) = {fm:.4f} Msun; ', end='')
for M1 in (0.9, 1.0, 1.1, 1.2):
    m2 = 0.3
    for _ in range(50): m2 = (fm*(M1 + m2)**2)**(1/3)
    print(f'M1 {M1} -> M2 {m2:.3f} (q {m2/M1:.3f});', end=' ')
print('\n  an M dwarf of 0.27-0.30 Msun has R ~ 0.28-0.31 Rsun, as R2 = k R1 = 0.273 R1 gives for R1 ~ 1.0-1.1: adopted M1 = 1.00, M2 = 0.28 Msun, a = 0.141 au')
M1, M2 = 1.0, 0.28; M = M1 + M2; a = (P/365.25)**(2/3)*M**(1/3)
gr = 6*math.pi*M*9.8706e-9/(a*(1 - e*e))        # GM_sun/c^2 = 9.8706e-9 au ; rad per orbit
r1 = ep.r1.mean(); k2 = 0.01; f = (1 + 1.5*e*e + e**4/8)/(1 - e*e)**5
tide = 2*math.pi*15*k2*(M2/M1)*r1**5*f          # rad per orbit, tidal term of star 1 (rotational term is of the same order)
print(f'apsidal advance per year: general relativity {math.degrees(gr)*365.25/P:.4f} deg, tides of star 1 (k2 = {k2}) {math.degrees(tide)*365.25/P:.5f} deg  -> apsidal period > {360/(math.degrees(gr + 2*tide)*365.25/P):.0f} yr')
print('\nmeasured geometry by sector and product:')
for prod, g in ep.groupby('product'):
    g = g.sort_values('sector'); t = g.btjd.values
    print(f'  {prod}: e cos w ' + ' '.join(f'{v:+.4f}' for v in g.ecosw) + ' | e sin w ' + ' '.join(f'{v:+.3f}' for v in g.esinw) + ' | e ' + ' '.join(f'{v:.4f}' for v in g.e) + ' | w ' + ' '.join(f'{v:.1f}' for v in g.w_deg)
          + f' | dw s46->s72 {g.w_deg.values[2]-g.w_deg.values[0]:+.1f} deg in {(t[2]-t[0])/365.25:.2f} yr; d(e cos w) s46->s49 {g.ecosw.values[1]-g.ecosw.values[0]:+.4f} in {t[1]-t[0]:.0f} d, s49->s72 {g.ecosw.values[2]-g.ecosw.values[1]:+.4f} in {t[2]-t[1]:.0f} d')
d1 = 0.0107; print(f'\nat w ~ 185 deg the eclipse times depend on e, not w: dt_primary = +(P/pi) de, dt_secondary = -(P/pi) de; de = -{d1} gives -{P/math.pi*d1*1440:.0f} and +{P/math.pi*d1*1440:.0f} min,')
print('  which is the observed pattern between s46 and s49 (primaries -66/-81 min early against the s46-s72 line, secondaries +86 min): the pair lost 0.0107 of eccentricity in 85 d and regained half by s72')
print(f'  GR + tides cannot change e at all; a coplanar circular third body changes e each outer orbit by about (15/8) e (m3/M)(P1/P2)^2 x O(1):')
for P2 in (100, 150, 250, 400):
    print(f'    P2 {P2} d: need (m3/M) ~ {0.0053/(15/8*e*(P/P2)**2):.2f} for an amplitude of 0.005 (M = m1 + m2 + m3)', end='')
    print(f'; secular apsidal rate per (m3/M) = 0.1: {math.degrees(0.75*0.1*P/P2**2*2*math.pi)*365.25:.1f} deg/yr; dynamical delay amplitude per (m3/M) = 0.1: {0.1*P*P/P2/(2*math.pi)*1440:.0f} min')
print('  so the outer orbit must be short (roughly P2 < 400 d) and either massive or eccentric (periastron passages kick e by (1 - e2)^-3 more)')

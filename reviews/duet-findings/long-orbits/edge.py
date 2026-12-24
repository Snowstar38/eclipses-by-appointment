"""The circularisation edge of the long-orbit additions (R3504-R3858), with the giants' sizes from their eclipses and from Gaia.
Gaia: R1 from DR3 parallax, G, GSP-Phot extinction and temperature (else the RVS template's, else BP-RP); M1 1.4 Msun for
M_G < 3, a main-sequence L^(1/4) law below; M2 from DR4's e and K1 (host-stars.csv) at sin i = 1; Roche lobe at the mean
separation (Eggleton). Eclipses: sin(pi T14/P), the summed radii over a for a central eclipse on a circular orbit (T14 from
times.csv); an eccentric orbit moves it between sqrt((1-e)/(1+e)) and its inverse. Second-eclipse phases from
secondaries-events.csv where the detection is strong (S/N >= 20) and the two lengths are within 1.6: e cos w = pi/2 (phase - 0.5).
Writes edge.csv.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/edge.py > reviews/duet-findings/long-orbits/edge-output.txt
Needs numpy, pandas, scipy."""
import os
import numpy as np, pandas as pd
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); LA = os.path.join(HERE, '..', '..', '2026-12-23-long-appointments')
h = pd.read_csv(os.path.join(LA, 'host-stars.csv'))
t = pd.read_csv(os.path.join(HERE, 'times.csv')); t = t[t.kind == 'reference'].groupby('tic').T_h.first()
g = pd.read_csv(os.path.join(HERE, 'gaia-dr3-rows.csv')).set_index('source_id')
h = h.join(t, on='tic').join(g.drop(columns=['ra', 'dec']), on='gaia_dr3')
h = h[h.parallax / h.parallax_error > 10].copy()
h['MG'] = h.phot_g_mean_mag + 5*np.log10(h.parallax/100) - h.ag_gspphot.fillna(0)
c = h.phot_bp_mean_mag - h.phot_rp_mean_mag - h.ebpminrp_gspphot.fillna(0)
h['Teff'] = h.teff_gspphot.fillna(h.rv_template_teff).fillna(5040/(0.4929 + 0.5092*c - 0.0353*c*c))
x = h.Teff - 5772; bc = 0.06 + 6.731e-5*x - 6.647e-8*x**2 + 2.859e-11*x**3 - 7.197e-15*x**4
h['R1'] = np.sqrt(10**(-0.4*(h.MG + bc - 4.74)))*(5772/h.Teff)**2
h['f'] = 1.0361e-7*h.dr4_K1**3*h.period_days*(1 - h.dr4_e**2)**1.5
h['M1'] = np.where(h.MG < 3, 1.4, np.clip(10**(-0.1*(h.MG - 4.7)), 0.6, 1.4))
h['M2'] = [brentq(lambda m: m**3/(M + m)**2 - f, 1e-3, 80) for f, M in zip(h.f, h.M1)]
h['a'] = 215.03*((h.M1 + h.M2)*(h.period_days/365.25)**2)**(1/3)
q = (h.M1/h.M2)**(1/3); h['fill'] = h.R1/h.a/(0.49*q*q/(0.6*q*q + np.log(1 + q)))
h['ecl'] = np.sin(np.pi*h.T_h.fillna(h.duration_h)/24/h.period_days); h['gaia_r1'] = h.R1/h.a
s = pd.read_csv(os.path.join(HERE, 'secondaries-events.csv')); s = s[s.sector.notna() & (s.good == 1) & (s.sn >= 20)]
r = []
for tic, k in s.groupby('tic'):
    w = 1/(k.err_min**2 + 25); r.append((tic, k.ph.iloc[0] + (w*k.oc_min).sum()/w.sum()/1440/k.P.iloc[0], (1/w.sum())**.5/1440/k.P.iloc[0], k.D_h.iloc[0], len(k), k.sn.iloc[0]))
h = h.join(pd.DataFrame(r, columns=['tic', 'phase2', 'ephase2', 'T2_h', 'n2', 'sn2']).set_index('tic'), on='tic')
bad = ~(h.T2_h/h.T_h).between(1/1.6, 1.6); h.loc[bad, ['phase2', 'ephase2', 'T2_h', 'n2', 'sn2']] = np.nan
h['ecosw'] = np.pi/2*(h.phase2 - 0.5); h['e_ecosw'] = np.pi/2*h.ephase2
print(f'{len(h)} rows with a parallax over 10 sigma')
def tab(col, b):
    for iv, k in h.groupby(pd.cut(h[col], b), observed=True):
        print(f'  {str(iv):14s} n {len(k):3d}  median e {k.dr4_e.median():.2f}  e < 0.05 {(k.dr4_e < .05).mean():.2f}  e < 0.1 {(k.dr4_e < .1).mean():.2f}  median P {k.period_days.median():.0f} d')
print('Gaia radius over the Roche lobe:'); tab('fill', [0, .1, .15, .2, .265, .3, .4, 2])
print('eclipse length, sin(pi T14/P):'); tab('ecl', [0, .03, .05, .08, .1, .13, .15, .32])
lo = h[(h.dr4_e < .1) & (h.gaia_r1 > .05)]; z = lo.ecl/lo.gaia_r1
print(f'eclipse over Gaia size, {len(lo)} near-circular rows with R1/a > 0.05: median {z.median():.2f}, 16-84% {z.quantile(.16):.2f}-{z.quantile(.84):.2f}')
cols = ['review_id', 'tic', 'period_days', 'dr4_e', 'fill', 'ecl', 'gaia_r1', 'R1', 'Teff', 'MG', 'phase2', 'ecosw', 'e_ecosw', 'T_h', 'T2_h', 'dr4_solution']
big = h[(h.fill > .3) | (h.ecl > .15)].sort_values('dr4_e'); print(f'\nbeyond 0.3 of the lobe, or eclipse length above 0.15: {len(big)}, {int((big.dr4_e < .1).sum())} with e < 0.1'); print(big[cols].round(4).to_string(index=False))
k = h[(h.dr4_e > .1) & (h.ecosw.abs() < .01) & (np.abs(h.T2_h/h.T_h - 1) < .15)]
print('\nDR4 e above 0.1 while the eclipses are half an orbit apart and equally long:'); print(k[cols].round(4).to_string(index=False))
c = h[(h.ecosw.abs() < .02) & (h.fill > .25)]; print(f'\nsecond eclipse measured beyond 0.25 of the lobe with |e cos w| < 0.02: {len(c)} rows, median |e cos w| {c.ecosw.abs().median():.4f}, largest {c.ecosw.abs().max():.4f}')
h[cols + ['M1', 'M2', 'a']].round(5).to_csv(os.path.join(HERE, 'edge.csv'), index=False)

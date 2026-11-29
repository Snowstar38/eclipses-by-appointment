"""Masses and radii of the low-mass companions from companion-fits.csv (fit_companions.py):
companion-light correction, quality cuts, and R2/M2 against the single-M-dwarf rule R/M ~ 1.
Usage: python companion_radii.py companion-fits.csv"""
import sys
import numpy as np, pandas as pd
d = pd.read_csv(sys.argv[1])
h, c, kB = 6.626e-34, 2.998e8, 1.381e-23
def bt(T):     # photon-weighted blackbody over 600-1000 nm
    l = np.linspace(600e-9, 1000e-9, 300)
    return np.trapezoid(l / l**5 / (np.exp(h * c / (l * kB * T)) - 1), l)
def teff_md(m):  # approximate main-sequence Teff for 0.1-0.9 Msun
    return np.interp(m, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9], [2900, 3200, 3350, 3500, 3700, 3900, 4250, 4800, 5300])
l2, k3 = [], []
for _, r in d.iterrows():
    k = r.k_corr; T1 = r.teff if np.isfinite(r.teff) else 5800
    for _ in range(5):
        R2 = k * r.R1_dyn
        f = (R2 / r.R1_dyn)**2 * bt(teff_md(r.m2)) / bt(T1)
        L = f / (1 + f); k = r.k_corr / np.sqrt(1 - L)
    l2.append(L); k3.append(k)
d['l2_tess'] = l2; d['k_final'] = k3
d['R2'] = d.k_final * d.R1_dyn; d['R2_over_M2'] = d.R2 / d.m2
# quality: well-measured shape, not grazing (b + k < 1 keeps the full chord), dwarf host on both radii
q = (d.b + d.k_final < 0.95) & (d.k_err / d.k < 0.02) & (d.R1_dyn < 1.4) & (d.R1_ratio.between(0.75, 1.3)) & (d.m2 < 0.75) & (d.m2 > 0.08) & (d.contratio < 0.2)
d['clean'] = q
print(f'{len(d)} fitted; {q.sum()} clean (non-grazing, k to 2%, dwarf host whose fitted and TIC radii agree to 0.75-1.3, TIC contamination ratio < 0.2)')
c_ = d[q]
print('companion light in TESS: median %.3f, max %.3f' % (c_.l2_tess.median(), c_.l2_tess.max()))
bins = [0.08, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75]
print(f"{'M2 bin':>10} {'n':>3} {'median R2/M2':>12} {'16-84%':>12} {'sem':>5}")
for lo, hi in zip(bins[:-1], bins[1:]):
    s = c_[(c_.m2 >= lo) & (c_.m2 < hi)].R2_over_M2
    if len(s): print(f'{lo:.2f}-{hi:.2f} {len(s):3d} {s.median():12.3f} {s.quantile(.16):6.3f}-{s.quantile(.84):5.3f} {1.2533*s.std()/np.sqrt(len(s)):5.3f}')
s = c_.R2_over_M2
print(f'all clean: median R2/M2 = {s.median():.3f} (16-84% {s.quantile(.16):.3f}-{s.quantile(.84):.3f}, sem {1.2533*s.std()/np.sqrt(len(s)):.3f})')
s3 = (c_.k * c_.R1_dyn / np.sqrt(1 - c_.l2_tess)) / c_.m2
print(f'without the contamination-ratio correction: median R2/M2 = {s3.median():.3f}')
# same with TIC radius for the host
s2 = (c_.k_final * c_.r1_tic) / c_.m2
print(f'with the TIC host radius instead: median R2/M2 = {s2.median():.3f}')
print('Rows with TIC contamination ratio >= 0.2 (raw SAP dilution uncertain), median R2/M2 = %.2f over %d' % (d[d.contratio >= 0.2].R2_over_M2.median(), (d.contratio >= 0.2).sum()))
qq = (d.b + d.k_final < 0.95) & (d.k_err / d.k < 0.03) & (d.m2 > 0.08) & (d.m2 < 0.75) & (d.R1_ratio.between(0.7, 1.4))
print('Dilution test on well-fitted rows (b + k < 0.95, k to 3%, host radii within 0.7-1.4):')
for lo, hi in [(0, 0.05), (0.05, 0.2), (0.2, 0.5), (0.5, 1), (1, 20)]:
    s_ = d[qq & (d.contratio >= lo) & (d.contratio < hi)]
    if len(s_): print(f'  TIC contamination {lo}-{hi}: n={len(s_)} R2/M2 with TIC correction {s_.R2_over_M2.median():.3f}, without {(s_.R2_over_M2 / np.sqrt(1 + s_.contratio)).median():.3f}')
print('outliers (R2/M2 > 1.6 or < 0.6) among all fitted with k to 2%:')
for _, r in d[(d.k_err / d.k < 0.02) & ((d.R2_over_M2 > 1.6) | (d.R2_over_M2 < 0.6))].sort_values('R2_over_M2').iterrows():
    print(f"  {r.review_id} ({r.tier}) P={r.P:.3f} M2={r.m2:.3f} R2={r.R2:.3f} R2/M2={r.R2_over_M2:.2f} b={r.b:.2f} k={r.k_final:.3f} R1dyn={r.R1_dyn:.2f} R1tic={r.r1_tic:.2f} contratio={r.contratio:.2f}")
d.to_csv(sys.argv[1].replace('.csv', '-radii.csv'), index=False)

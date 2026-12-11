"""What the faint giants' companions are, from the eclipse fits of giant_eclipse_fit.py (giant-eclipse-fits.csv).
Clean fits: k and a/R1 each to better than 20%.
- The companion's surface gravity needs no stellar radius or mass: g2 = 2 pi sqrt(1 - e^2) K1 / (P (R2/a)^2 sin i), with
  K1 from Gaia DR4 and R2/a = k / (a/R1) from the eclipses.
- The giant's density is 3 pi (a/R1)^3 / (G P^2 (1 + q)); its gravity follows with M1 = 1.4 Msun (g goes as M1^(1/3))
  and q from DR4's mass function at the fitted inclination; compared with Gaia DR3 GSP-Phot log g, which shares no
  data with the eclipses. R1 from the density against R1 from the parallax (no extinction) is printed too.
- The companion's temperature from its surface brightness against the giant's in g and in r (blackbody, separately).
Limb darkening test: EBA_LD_DU=0.1 python3 .../giant_eclipse_fit.py writes giant-eclipse-fits-ld+0.1.csv, read here if present.
Run from the repository root: python3 reviews/duet-findings/faint-giants/giant_companions.py
Writes giant-companions.csv and giant-companions-output.txt here."""
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/faint-giants/'
G, DAY, MSUN, RSUN = 6.674e-11, 86400.0, 1.989e30, 6.957e8
OUT = []
def P_(s=''): print(s); OUT.append(str(s))

d = pd.read_csv(HERE + 'giant-eclipse-fits.csv')
T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
d['logg_gspphot'] = T.loc[d.source_id, 'logg_gspphot'].values
P = d.P * DAY; r2 = d.k / d.aR; si = np.sin(np.radians(d.inc))
d['logg2'] = np.log10(2 * np.pi * np.sqrt(1 - d.e ** 2) * d.k1 * 1e3 / (P * r2 ** 2 * si) * 100)
d['logg2_err'] = np.hypot(2 * d.k_err / d.k, 2 * d.aR_err / d.aR) / np.log(10)
q = d.m2_min / si / 1.4
rho = 3 * np.pi * d.aR ** 3 / (G * P ** 2) / (1 + q)
d['logg1'] = np.log10(G * (1.4 * MSUN) ** (1 / 3) * (4 * np.pi / 3 * rho) ** (2 / 3) * 100)
d['logg1_err'] = 2 * d.aR_err / d.aR / np.log(10)
d['R1_eclipse'] = (1.4 * MSUN / (4 / 3 * np.pi * rho)) ** (1 / 3) / RSUN
d['clean'] = (d.k_err / d.k < 0.2) & (d.aR_err / d.aR < 0.2)
c = d[d.clean]
P_(f'fits: {len(d)}; clean (k and a/R1 to 20%): {len(c)}; median reduced chi2 {d.chi2r.median():.3f}')
dl = c.logg1 - c.logg_gspphot; mad = 1.4826 * np.median(np.abs(dl - dl.median()))
P_(f'giant log g, eclipses (M1 = 1.4) minus GSP-Phot: median {dl.median():+.3f}, robust scatter {mad:.3f} (n {dl.notna().sum()})')
for M1 in (1.0, 2.0):
    alt = c.logg1 + np.log10(M1 / 1.4) / 3
    P_(f'  with M1 = {M1}: median {(alt - c.logg_gspphot).median():+.3f}')
x = c.R1_eclipse / c.R1
P_(f'R1 from the density over R1 from the parallax (no extinction): median {x.median():.3f}, 16-84% {np.percentile(x, 16):.2f}-{np.percentile(x, 84):.2f}')
P_(f'companion log g: median {c.logg2.median():.2f}, 16-84% {np.percentile(c.logg2, 16):.2f}-{np.percentile(c.logg2, 84):.2f}; '
   f'below 3.5: {(c.logg2 < 3.5).sum()}, 3.5-4.0: {((c.logg2 >= 3.5) & (c.logg2 < 4)).sum()}, 4.0 and above: {(c.logg2 >= 4).sum()}')
P_(f'companion temperature: g {c.T2_g.median():.0f} K, r {c.T2_r.median():.0f} K (median); T2_g/T2_r median {np.median(c.T2_g / c.T2_r):.3f}; '
   f'T2/T1 median {np.median(np.sqrt(c.T2_g * c.T2_r) / c.T1):.2f}; hotter than the giant in both bands: {((c.T2_g > c.T1) & (c.T2_r > c.T1)).sum()} of {len(c)}')
P_(f'companion radius k R1 (parallax R1): median {c.R2.median():.2f} Rsun; with R1 from the density: {(c.k * c.R1_eclipse).median():.2f} Rsun')
import os
if os.path.exists(HERE + 'giant-eclipse-fits-ld+0.1.csv'):
    b = pd.read_csv(HERE + 'giant-eclipse-fits-ld+0.1.csv').set_index('source_id').loc[c.source_id]
    lg = np.log10(2 * np.pi * np.sqrt(1 - b.e ** 2) * b.k1 * 1e3 / (b.P * DAY * (b.k / b.aR) ** 2 * np.sin(np.radians(b.inc))) * 100)
    P_(f'limb darkening u1 + 0.1 in both bands (giant-eclipse-fits-ld+0.1.csv): companion log g changes by {np.median(lg.values - c.logg2.values):+.3f}, '
       f'a/R1 by {np.median(np.log10(b.aR.values / c.aR.values)):+.3f} dex, T2 by {np.median(b.T2_g.values - c.T2_g.values):+.0f} K (g), {np.median(b.T2_r.values - c.T2_r.values):+.0f} K (r)')
P_()
cols = ['source_id', 'P', 'e', 'inc', 'k', 'aR', 'logg2', 'logg2_err', 'logg1', 'logg1_err', 'logg_gspphot', 'R1', 'R1_eclipse', 'T1', 'T2_g', 'T2_r', 'clean']
P_(d[cols].round(3).to_string(index=False))
d[cols].to_csv(HERE + 'giant-companions.csv', index=False, float_format='%.5g')
open(HERE + 'giant-companions-output.txt', 'w').write('\n'.join(OUT) + '\n')

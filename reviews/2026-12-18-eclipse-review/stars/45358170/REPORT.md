# TIC 45358170 (R1970)

**Tier:** confirmed. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 6.785741436 +- 3.03e-07 d, T0 = BTJD 3230.491411; primary 162.4 ppt, 23 events; secondary 84.4 ppt at phase 0.4539; sectors 9|35|36|62|89|99|111.

**Interpretation.** Two rounded eclipses on an eccentric orbit. The s35 raw difference has a broad bootstrap distribution (7.73 arcsec offset, 1.3 sigma). Excluding it leaves six offsets below 0.53 arcsec. Subtracting a sky pedestal in s36 restores the small-aperture box depth from 32 to 141 ppt.

**Evidence.** Custom TESScut apertures, 43110 cadences. Blind 0.5-30 d BLS peak 6.785718 d. 23 primary timings give 6.78574144 +/- 3e-07 d, rms 0.51 min. Odd/even depths 162.4 +/- 1.1 and 162.6 +/- 0.7 ppt, timing residuals -0.04 +- 0.23 and +0.02 +- 0.06 min. Secondary at 0.4539 (84.4 ppt), consistent with two eclipses per spectroscopic orbit. Gaussian difference-image offsets in arcsec (formal sigma) s9 0.24 (0.8), s35 7.73 (1.3), s36 0.52 (1.5), s62 0.41 (1.2), s89 0.24 (0.7), s99 0.26 (0.6), s111 0.35 (1.3). No capable Gaia DR3 neighbour within 60 arcsec (39 tested, least required G-band depth 916%). QLP SAP sectors 9, 99 folded at the TESScut ephemeris recover 6 primary events, 139.7 ppt box depth. Only TESScut times enter the fit.

**Orbit comparison.** Gaia DR4 SB1 5432388027414573696, P 6.7855380 d, e 0.148. TESS minus Gaia period +2.21 sigma. Conjunction A phase residual +0.00523 +/- 0.00254 (20,000 covariance draws, projected at the Gaia epoch). B predicted at 0.4615 +/- 0.0047.

**Prior evidence.** MAST has SPOC or TESS-SPOC DV products for this TIC. Kostov+2025 table 2 flags TIC 45358170. SIMBAD TYC 7694-201-1 (*), no linked bibliography. No prior eclipser in VSX, Prsa+2022, IJspeert+2021/2024, Gaia DR3 VEB or variability classifier, Kostov+2025 tables 3-4, Schanche+2019, TOI/CTOI, the paper or ASAS-SN.

**Plots:** [check.png](check.png) · [diff_s09.png](diff_s09.png) · [diff_s111.png](diff_s111.png) · [diff_s35.png](diff_s35.png) · [diff_s36.png](diff_s36.png) · [diff_s62.png](diff_s62.png) · [diff_s89.png](diff_s89.png) · [diff_s99.png](diff_s99.png) · [fold_tesscut.png](fold_tesscut.png)

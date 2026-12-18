# TIC 245052728 (R1980)

**Tier:** confirmed. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 12.571882275 +- 1.68e-06 d, T0 = BTJD 2795.871913; primary 149.3 ppt, 8 events; secondary 93.9 ppt at phase 0.6943; sectors 11|37|64|99.

**Interpretation.** Eccentric pair with a flat secondary and two depth levels. In s37 both central depths are reduced by one third near the CCD edge. The timing fit uses separate event amplitudes. Intrinsic depth changes are not established.

**Evidence.** Custom TESScut apertures, 24213 cadences. Blind 0.5-30 d BLS peak 12.572003 d. 8 primary timings give 12.57188227 +/- 1.7e-06 d, rms 0.41 min. Odd/even depths 120.1 +/- 10.9 and 118.8 +/- 10.8 ppt, timing residuals +0.22 +- 0.19 and -0.18 +- 0.17 min. Secondary at 0.6943 (93.9 ppt), consistent with two eclipses per spectroscopic orbit. Gaussian difference-image offsets in arcsec (formal sigma) s11 1.00 (0.9), s37 0.69 (1.0), s64 0.07 (0.3), s99 1.45 (1.7). No capable Gaia DR3 neighbour within 60 arcsec (77 tested, least required G-band depth 453%). QLP SAP sectors 11, 99 folded at the TESScut ephemeris recover 4 primary events, 145.8 ppt box depth. Only TESScut times enter the fit.

**Orbit comparison.** Gaia DR4 SB1 6068029683855341184, P 12.5711332 d, e 0.353. TESS minus Gaia period +1.85 sigma. Conjunction A phase residual +0.00184 +/- 0.00552 (20,000 covariance draws, projected at the Gaia epoch). B predicted at 0.6931 +/- 0.0020.

**Prior evidence.** No SPOC or TESS-SPOC DV product found on MAST. VSX neighbours at 42.26 and 45.59 arcsec are a ROT star and a faint 0.306161 d eclipser. Neither can supply the primary. Kostov+2025 table 2 flags TIC 245052728. SIMBAD TYC 8649-1171-1 (*), no linked bibliography. No prior eclipser in VSX, Prsa+2022, IJspeert+2021/2024, Gaia DR3 VEB or variability classifier, Kostov+2025 tables 3-4, Schanche+2019, TOI/CTOI, the paper or ASAS-SN.

**Plots:** [check.png](check.png) · [diff_s11.png](diff_s11.png) · [diff_s37.png](diff_s37.png) · [diff_s64.png](diff_s64.png) · [diff_s99.png](diff_s99.png) · [fold_tesscut.png](fold_tesscut.png)

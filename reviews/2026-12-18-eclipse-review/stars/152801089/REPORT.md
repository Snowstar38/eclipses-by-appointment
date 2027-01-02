# TIC 152801089 (R1976)

**Published first as an eclipsing binary by Liu et al. 2026; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

**Tier:** confirmed. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 6.223030834 +- 1.7e-06 d, T0 = BTJD 3329.3135; primary 215.9 ppt, 19 events; secondary 100.3 ppt at phase 0.4272; sectors 36|46|63|90|91.

**Interpretation.** Eccentric pair. A likely comoving companion (Gaia DR3 3581581856725369856, separation 2.25 arcsec at J2016.0, G 15.32) is unresolved in TESS. It would require a 792% eclipse in the G-band flux model, so it cannot explain the primary.

**Evidence.** Custom TESScut apertures, 34374 cadences. Blind 0.5-30 d BLS peak 6.223081 d. 19 primary timings give 6.22303083 +/- 1.7e-06 d, rms 0.86 min. Odd/even depths 215.3 +/- 1.3 and 215.2 +/- 1.7 ppt, timing residuals -0.00 +- 0.29 and +0.00 +- 0.26 min. Secondary at 0.4272 (100.3 ppt), consistent with two eclipses per spectroscopic orbit. Gaussian difference-image offsets in arcsec (formal sigma) s36 0.30 (0.4), s46 0.18 (0.7), s63 0.32 (0.6), s90 0.32 (0.6), s91 0.09 (0.2). No capable Gaia DR3 neighbour within 60 arcsec (7 tested, least required G-band depth 792%). QLP SAP sectors 36, 91 folded at the TESScut ephemeris recover 7 primary events, 214.0 ppt box depth. Only TESScut times enter the fit.

**Orbit comparison.** Gaia DR4 SB1 3581581856725370112, P 6.2228185 d, e 0.140. TESS minus Gaia period +2.06 sigma. Conjunction A phase residual -0.00978 +/- 0.00489 (20,000 covariance draws, projected at the Gaia epoch). B predicted at 0.4225 +/- 0.0034.

**Prior evidence.** MAST has SPOC or TESS-SPOC DV products for this TIC. Kostov+2025 table 2 flags TIC 152801089, 952651682. SIMBAD UCAC2 28199569 (PM*), three RAVE data releases only. No prior eclipser in VSX, Prsa+2022, IJspeert+2021/2024, Gaia DR3 VEB or variability classifier, Kostov+2025 tables 3-4, Schanche+2019, TOI/CTOI, the paper or ASAS-SN.

**Plots:** [check.png](check.png) · [diff_s36.png](diff_s36.png) · [diff_s46.png](diff_s46.png) · [diff_s63.png](diff_s63.png) · [diff_s90.png](diff_s90.png) · [diff_s91.png](diff_s91.png) · [fold_tesscut.png](fold_tesscut.png)

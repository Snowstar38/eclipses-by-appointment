# TIC 293081694 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.2539604 +- 1e-07 d, T0 = BTJD 3521.50686; primary 18.2 ppt, 100 events; secondary 4.9 ppt at phase 0.50164; sectors 10|36|63|90|100|101.

**Interpretation.** Close, circular (e = 0.01) binary with discrete eclipses on strong ellipsoidal and reflection light: a narrow (1.7 h, 0.06 in phase) V-shaped 18.2 ppt primary at Gaia DR4 conjunction A and a 4.9 ppt secondary at 0.502, over an 18 ppt peak-to-peak wave (cos 2phi -5.7 ppt, cos phi -3.4 ppt). Mass function 0.080 Msun, so a ~0.65 Msun companion.

**Evidence.** Known recovery, light check. Own TESScut aperture photometry, 6 sectors (s10-s101; 46,900 cadences), detrended with a 0.3-d running median to follow the wave. BLS top peak 1.2540 d. 100 primaries timed: T0 BTJD 3521.50686 +- 0.00004, P 1.2539604 +- 0.0000001 d, O-C rms 0.57 min; odd/even depths 18.13 +- 0.08 vs 18.38 +- 0.08 ppt (2.2 sigma), times equal (+0.00 +- 0.09 vs -0.00 +- 0.07 min). Secondary 4.9 ppt at phase 0.50164 +- 0.00012 (107 events). The raw per-sector folds show the same wave and narrow eclipses in all six sectors. No difference images (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 3484461101291673984: P 1.2539640 +- 0.0000056 d (TESS-Gaia -0.6 sigma), e 0.014 +- 0.017, K1 85.2 km/s; primary on conjunction A, dphi +0.0038 +- 0.0039 (the search's full-covariance MC on its QLP ephemeris: +0.0046 [+0.0001, +0.0094]); secondary at 0.5016 against conjunction B's predicted 0.5053 +- 0.0039.

**Prior evidence.** Prsa+2022 (J/ApJS/258/16): P 1.2561019 +- 0.0000205 d, BJD0 2458571.57522, morph 0.659, sector 10 only. IJspeert+2024 obaf-eb1, score 3: SPOC y1 1.25374, SPOC y3 1.25394, QLP y3 1.25384, QLP y1 1.25734 d (score 0). Gaia DR4 vari_classifier_result SOLARLIKE (0.926). SIMBAD HD 101420 '*'; 1RXS J114011.1-271543 lies 16" away. Not in VSX (60"), Kostov+2025 tables 2-4, Gaia DR3 or DR4 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, TOI/CTOI, or the paper's catalogue.

**Catalogue corrections.** Prsa+2022 P 1.2561019 d is wrong: the period is 1.2539604 +- 0.0000001 d (0.00214 d shorter). IJspeert+2024 QLP year-1 period 1.25734 d is wrong. Gaia DR4 vari_classifier_result SOLARLIKE (0.926): it is an eclipsing binary.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

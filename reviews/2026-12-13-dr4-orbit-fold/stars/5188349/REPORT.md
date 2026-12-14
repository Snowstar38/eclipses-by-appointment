# TIC 5188349 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.5896092 +- 1.5e-06 d, T0 = BTJD 3231.49109; primary 314.5 ppt, 11 events; secondary 168.0 ppt at phase 0.5984; sectors 7|33|87.

**Interpretation.** Detached eccentric (e 0.59) double-lined binary (Gaia DR4 SB2, K1 99.6 / K2 120.4 km/s) with apsidal motion: 314 ppt primary and 168 ppt secondary, the secondary moving from phase 0.5999 (2019) to 0.5937 (2025).

**Evidence.** TESS-SPOC PDCSAP s7 (30 min) and s33 (10 min), independent of QLP, plus QLP SAP s87 (200 s) for a 2025 epoch. Blind BLS (0.6-30 d, TESS-SPOC) top peak 5.5895 d. Eleven primaries over s7-s87 fitted individually: P 5.5896092 +- 0.0000015 d, T0 3231.49109 +- 0.00019 BTJD, O-C rms 1.2 min (chi2r 12). Odd/even 316.6 +- 0.6 vs 314.9 +- 2.3 ppt (TESS-SPOC); secondary 168 ppt (11 events). Secondary-minus-primary separation 0.59992 +- 0.00023 (s7), 0.59844 +- 0.00019 (s33), 0.59374 +- 0.00033 (s87), and the secondaries' period, 5.5895149 +- 0.0000058 d, is 8 s shorter than the primaries': apsidal motion. Known recovery: no difference images or external second look.

**Gaia DR4 orbit.** Gaia DR4 SB2 3107627164739964928: P 5.587249 +- 0.000115 d, e 0.590 +- 0.019, w 76.9 deg. TESS - Gaia = +0.00236 d = +20.5 sigma, not the 63-d scan alias (|1/P_Gaia - 1/P_TESS| = 7.6e-5 d^-1). Carried back 207 cycles to the Gaia epoch, the TESS primary falls dphi -0.039 +- 0.002 from conjunction A (w-T_p correlated MC); the fold's mcconj gave +0.0025 because it counted cycles with Gaia's period. The eclipse separation 0.594-0.600 matches Gaia's conjunction B minus A, 0.603 +- 0.015.

**Prior evidence.** Gaia DR3 vari_eclipsing_binary (I/358/veb; Mowlavi+2023, cited by SIMBAD, which types HD 54909 EB*): frequency 0.448800 d^-1 (P 2.2282 d), two-Gaussian model. IJspeert+2024 (J/A+A/691/A242) obaf-eb1, score 4: P 5.589726 / 5.589481 d (SPOC y1/y3) and 5.585463 / 5.589950 d (QLP y1/y3), t0 1493.136 (on this primary). VSX GDS_J0710383-040253, type VAR; ASAS-SN variables (II/366) type VAR, P 459.62 d. Michigan HD spectral type F2/3+A/F (composite). Not in Prsa+2022, Kostov+2025 tables 2-4, Schanche+2019, TOI/CTOI or the eclipses-by-appointment catalogue (5" and git grep).

**Limitation.** Known recovery: light-detail check only (no difference images, no external second look).

**Catalogue corrections.** Gaia DR3 vari_eclipsing_binary period 2.2282 d (frequency 0.448800 d^-1) is wrong: P = 5.589609 d. VSX type VAR and ASAS-SN VAR at 459.6 d should be EA, P 5.589609 d. The Gaia DR4 SB2 period 5.587249 +- 0.000115 d is 20 sigma shorter than the eclipse period, possibly biased by the apsidal motion.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

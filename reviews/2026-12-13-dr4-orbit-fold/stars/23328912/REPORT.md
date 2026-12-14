# TIC 23328912 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.5640139 +- 3e-07 d, T0 = BTJD 2648.13315; primary 7.1 ppt, 37 events; secondary 1.2 ppt at phase 0.481; sectors 9|36|63|90.

**Interpretation.** Detached eclipsing binary with an A primary (Teff 8700-9400 K) and a low-mass companion (Gaia DR4 SB1, e 0.09, K1 22.6 km/s, f(m) 0.003 Msun): a 7.1 ppt V-shaped primary (2.2 h) at conjunction A, a 1.2 ppt flat-bottomed secondary at phase 0.481 (conjunction B), and a ~2 ppt ellipsoidal wave with minima at the conjunctions. The discrete eclipses are much narrower than the wave, so this is not an ellipsoidal-only variable.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (23-28 px), s9, s36, s63, s90 (of 8 available), 27,046 cadences. Blind BLS (0.8-15 d) top peak 2.5640 d (1.2820 and 5.1280 are aliases). 37 primaries timed: T0 2648.13315 +- 0.00011 BTJD, P 2.5640139 +- 0.0000003 d, O-C rms 2.1 min. Odd/even depths 7.04 +- 0.05 vs 7.11 +- 0.07 ppt, times -0.13 +- 0.54 vs +0.23 +- 0.32 min: no doubling. Secondary 1.19 +- 0.02 ppt (1.2-h box) at phase 0.481 in all four sectors (1.07-1.21 ppt), flat-bottomed and as long as the primary, on the minimum of the wave (the wave contributes at most ~0.3 ppt over the box). ASAS-SN target pass: nothing at this depth (archive silence). No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); onsilicon.py: every cutout on the science array.

**Gaia DR4 orbit.** Gaia DR4 SB1 5400811359135470848: P 2.564062 +- 0.000081 (TESS-Gaia -0.6 sigma), e 0.093 +- 0.038, w 244 +- 21 deg; primary on conjunction A, dphi -0.003 +- 0.012 (MC with corr(w,Tp) +0.996); conjunction B predicted at phase 0.477 +- 0.013, secondary observed at 0.481.

**Prior evidence.** Prsa+2022 (J/ApJS/258/16): P 2.5640164 +- 0.0000039 d, BJD0 1571.2499, morph 0.520. IJspeert+2024 obaf-eb1, score 4: SPOC y1 2.56407, QLP y1 2.56415, SPOC y3 5.12852, QLP y3 5.12793 d. Not in VSX (60"), Gaia DR3 VEB, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, ExoFOP TOI/CTOI, or the paper's accepted-systems (5") or repo grep. SIMBAD HD 97024, type '*'.

**Limitation.** Known recovery: no difference images or second look (not required for a recovery). TIC contamination 0.015.

**Catalogue corrections.** IJspeert+2024 SPOC y3 5.12852 d and QLP y3 5.12793 d are twice the period. Prsa+2022's 2.5640164 d agrees (0.6 sigma).

**Plots:** [fold_tesscut.png](fold_tesscut.png)

# TIC 9209932 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.045393 +- 1e-05 d, T0 = BTJD 3538.7877; primary 3.64 ppt, 13 events; secondary 2.4 ppt at phase 0.4981; sectors 2|29|69|96.

**Interpretation.** Circular twin SB2 (K1 79.3, K2 81.9 km/s) with ellipsoidal light (~0.5% peak to peak, minima at the eclipses) and two unequal grazing eclipses, 3.6 and 2.4 ppt, one at each conjunction.

**Evidence.** Own 15x15 TESScut aperture photometry (19-24 px), s2, s29, s69, s96, 22,306 cadences, detrended with a 0.5-d running median to remove the ellipsoidal wave. Blind BLS (3-7.6 d) top peak 3.5227 d (P/2), 7.0454 d second. At P/2, 26 eclipses alternate in depth (template scale 3.3 vs 2.75 ppt, 4 sigma), so the period is the orbital one: 13 primaries give T0 3538.7877 +- 0.0010 BTJD, P 7.045393 +- 0.000009 d (O-C rms 8.5 min). Trapezoids: primary 3.64 +- 0.31 ppt (T14 4.0 h), secondary 2.40 +- 0.08 ppt (T14 3.1 h) at phase 0.4981. The raw flux carries a ~0.5% peak-to-peak wave at P/2 with its minima on the eclipses (ellipsoidal). Known recovery: no difference images.

**Gaia DR4 orbit.** Gaia DR4 SB2 2392498960867962112: P 7.045362 +- 0.000076 (TESS-Gaia +0.4 sigma), e 0.002 +- 0.004, w 179 deg; deeper eclipse on conjunction A, dphi -0.0008 on this ephemeris (search fold's correlated MC: +0.0001 [-0.0010, +0.0011]); shallower eclipse at phase 0.4981, on conjunction B (e cos w -0.002).

**Prior evidence.** Prsa+2022 tess-ebs: P 3.5225329 d, morph 0.45 (sector 2). IJspeert+2024 obaf-eb1, score 4: SPOC y1 7.0414, SPOC y3 3.5223, QLP y1 7.0510, QLP y3 3.5232 d. Not in VSX, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and repo grep). SIMBAD HD 221198, type '*'.

**Catalogue corrections.** Prsa+2022 P 3.5225329 d and IJspeert+2024 SPOC/QLP y3 periods 3.5223/3.5232 d are half the orbital period (the eclipses are unequal, and the Gaia DR4 SB2 orbit is 7.04536 d); IJspeert+2024 y1 periods 7.0414 (SPOC) and 7.0510 d (QLP) are imprecise. True P 7.045393 d.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

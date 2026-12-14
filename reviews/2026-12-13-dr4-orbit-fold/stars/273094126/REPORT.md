# TIC 273094126 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.1272677 +- 2e-06 d, T0 = BTJD 3126.2552; primary 161.8 ppt, 9 events; secondary 39.5 ppt at phase 0.48796; sectors 19|59|86.

**Interpretation.** Detached binary with an A-type primary (TIC Teff 10220 K): V-shaped 162 ppt primary at Gaia DR4 conjunction A and a 39.5 ppt secondary at phase 0.4880 (e cos w about -0.019), flat out of eclipse.

**Evidence.** Own 15x15 TESScut aperture photometry (21-26 px apertures), sectors 19, 59, 86, 19,145 cadences. Blind BLS (0.6-20 d) top peak 7.1274 d (3.5637 = P/2 and 14.25 = 2P are aliases). 9 primaries fitted with the folded template: P 7.1272677 +- 0.0000007 d (formal; quoted error covers the secondary's own 7.1272712 +- 0.0000023), T0 3126.25520 +- 0.00005 BTJD, O-C rms 0.2 min. Odd/even depths 161.83 +- 0.21 vs 161.80 +- 0.28 ppt, times -0.07 +- 0.09 vs +0.13 +- 0.08 min. Secondary 39.5 ppt per event (box 36.0 +- 0.1) at phase 0.48796 +- 0.00008, 7 events, in all three sectors (box 35.6-36.1 ppt): the eclipses are unequal, so the period is not 3.56 d. Known recovery: no difference images or second look run.

**Gaia DR4 orbit.** Gaia DR4 SB1 272152531155940992: P 7.127012 +- 0.000379 d (TESS-Gaia +0.7 sigma), e 0.014 +- 0.017. Primary on conjunction A, dphi -0.002 (kit, TESS ephemeris carried to the Gaia epoch); the fold's covariance MC gives +0.003 [-0.006, +0.019] (~0.3 sigma). The kit's uncorrelated MC (sigma 0.27) is meaningless at e ~ 0.01. Conjunction B predicted at phase 0.493; secondary at 0.488.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2, P 3.550225 d (SPOC year 2) and 3.550580 d (QLP year 2). Not in VSX, Prsa+2022, Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD TYC 3732-531-1, type *.

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.013).

**Catalogue corrections.** IJspeert+2024 period 3.550225 d (SPOC y2) / 3.550580 d (QLP y2) is wrong: the true period is 7.1272677 d (unequal eclipses, 162 and 40 ppt), and the listed value is 0.4% off even as a half period.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [fold_twomask.png](fold_twomask.png)

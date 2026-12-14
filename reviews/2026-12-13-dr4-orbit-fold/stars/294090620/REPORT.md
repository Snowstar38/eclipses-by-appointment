# TIC 294090620 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 8.0442477 +- 1.3e-06 d, T0 = BTJD 3040.52082; primary 5.1 ppt, 11 events; no secondary measured; sectors 34|35|61|88.

**Interpretation.** B9V primary with a transiting very-low-mass star (Grieves+2021) on the Gaia DR4 SB1 orbit (K1 5.2 km/s): a 5.1 ppt, ~4.5 h eclipse at conjunction A, no secondary.

**Evidence.** Light-detail recovery check on SPOC 2-min PDCSAP, sectors 34, 35, 61, 88, 65,680 cadences. Blind BLS (0.6-30 d) top peak 8.0442 d (16.09 and 4.02 d are aliases). 11 eclipses timed with the folded template: T0 3040.52082 +- 0.00011 BTJD, P 8.0442477 +- 0.0000013 d, O-C rms 0.6 min. Odd/even depths 5.08 +- 0.04 vs 5.13 +- 0.05 ppt: no period doubling. Box depth (0.18 d) 4.78 ppt; at phase 0.500 0.056 +- 0.018 ppt and at Gaia's conjunction-B phase 0.555 -0.01 ppt, so no secondary above ~0.06 ppt. Flat out-of-eclipse light. No difference images or second look (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 5702441891516232064 (the only solution for the source): P 8.04736 +- 0.00192 (TESS-Gaia -1.6 sigma), e 0.161 +- 0.108, w 317 +- 31 deg; eclipse on conjunction A, dphi +0.020 +- 0.033 (gaiatie_corr, full DR4 covariance); conjunction B predicted at phase 0.555, nothing there. The fold's correlated MC gave -0.014 [-0.049,+0.019].

**Prior evidence.** TOI-587.01, TFOPWG disposition FP ('low-mass stellar companion from RVs'), P 8.04424 d. Grieves+2021 (A&A 652, A127, SIMBAD-cited) publish HD 74162 as a B9V star with a transiting companion near the hydrogen-burning mass limit; Sperauskas-type verification of its Gaia DR3 SB1 solution with the transiting secondary in 2023AJ....166..225S. IJspeert+2024 obaf-eb1, score 4 (SPOC y1 8.0503, SPOC y3 8.0402, QLP y1 8.0417, QLP y3 8.0442 d). SPOC TCEs with DV reports in s34, s35, s61, s88 and multi-sector runs to s36, s65, s96. Not in IJspeert+2021 eb-cat, VSX (only a 35" DSCT-type Gaia label on a G 14 star), Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Kostov+2025, Schanche+2019, SB9, WDS or the paper's catalogue (none within 5"; git-grep hits only in shared TOI lists). All cone queries answered.

**Plots:** [fold_SPOC.png](fold_SPOC.png) · [fold_raw.png](fold_raw.png)

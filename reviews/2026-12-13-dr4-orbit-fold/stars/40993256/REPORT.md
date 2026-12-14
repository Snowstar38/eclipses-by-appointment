# TIC 40993256 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 10.4767607 +- 1.7e-06 d, T0 = BTJD 2943.91461; primary 45.2 ppt, 8 events; secondary 44.9 ppt at phase 0.3464; sectors 14|41|54|75.

**Interpretation.** Detached eccentric eclipsing binary of two near-equal eclipses (45.2 and 44.9 ppt, phase separation 0.346) on the Gaia DR4 AstroSpectroSB1 orbit of an A0 star (Teff 9800).

**Evidence.** Own 15x15 TESScut aperture photometry (21-28 px), sectors 14, 41, 54, 75. The s81 cutout is off the CCD science pixels (column 2121), so it was dropped. Blind BLS (1-25 d) top peak 10.4768 d (20.95 = 2P). 8 primaries timed: P 10.4767607 +- 0.0000017 d, O-C rms 0.27 min. Epoch 2943.91461 BTJD from a symmetric trapezoid fit to the folded primary; the kit template's centring offset was -9.1 min. Odd/even depths 46.07 +- 0.24 vs 45.87 +- 0.13 ppt, times +0.21 +- 0.14 vs -0.15 +- 0.12 min. Secondary at phase 0.3464, seen in every sector. Minima against the out-of-eclipse baseline: 45.2 +- 0.1 and 44.9 +- 0.1 ppt. Trapezoid fits: T14 4.78 and 4.96 h, T23 0.97 and 1.12 h. ASAS-SN on this ephemeris: V (2015-2018) primary -22 ppt at 11 sigma (null p99 7.9; compressed near saturation), g weak (2.8 sigma). Known recovery: no difference images (TIC contamination ratio 0.11).

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 2045284080887639552: P 10.476675 +- 0.000511 (TESS-Gaia +0.2 sigma), e 0.353 +- 0.034, w 327.8 +- 3.5 deg; the T0 eclipse is on conjunction B, dphi -0.013 +- 0.007 (omega-T_peri correlated MC, rho +0.97); conjunction A predicted at phase 0.322 +- 0.013, eclipse observed at 0.346 (1.9 sigma). Tension: the near-equal eclipse widths and depths point to e sin w near 0, not Gaia's -0.19 +- 0.03; with e sin w ~ 0 the spacing gives e cos w ~ 0.24 (Gaia 0.30). Not modelled.

**Prior evidence.** IJspeert+2024 obaf-eb1 eclipsing-binary candidate, score 4, but with no correct period: SPOC y2 14.1093, QLP y2 14.1044, SPOC y4 20.9539 (= 2P), QLP y4 373.53 d. VSX lists the Gaia DR3 source as ACV|roAm|roAp|SXARI (Gaia classifier). Not in Prsa+2022, Gaia DR3 VEB, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD BD+31 3666, type '*'.

**Catalogue corrections.** IJspeert+2024 periods 14.109 / 14.104 d (SPOC/QLP y2) and 373.5 d (QLP y4) are wrong, and 20.954 d (SPOC y4) is 2P: P is 10.4767607 d. VSX type ACV|roAm|roAp|SXARI (from Gaia DR3) is wrong: an eclipsing binary (EA).

**Plots:** [fold_tesscut.png](fold_tesscut.png)

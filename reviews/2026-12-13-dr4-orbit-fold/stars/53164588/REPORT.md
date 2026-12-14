# TIC 53164588 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.8198663 +- 1.7e-06 d, T0 = BTJD 1985.27529; primary 8.6 ppt, 11 events; no secondary measured; sectors 6|33.

**Interpretation.** Detached eclipsing binary with a hot (Teff 13400) late-B primary on the Gaia DR4 SB1 orbit (e 0.06): 8.6 ppt primary at conjunction A, about 3 h long; no secondary.

**Evidence.** Own 15x15 TESScut aperture photometry (23 px), sectors 6 and 33. The other two TESScut sectors are unusable: s87 is off the CCD science pixels (column 2131), and the partial s111 has every frame quality-flagged (bit 2048). Blind BLS (1-20 d) top peak 3.8198 d (7.640 = 2P, 1.910 = P/2). 11 eclipses timed: P 3.8198663 +- 0.0000017 d, O-C rms 0.8 min; the 187-cycle gap between sectors is unambiguous, and Gaia's P agrees. Epoch 1985.27529 BTJD from a symmetric trapezoid fit to the folded primary; the kit template's centring offset was +4.8 min. Odd/even depths 8.53 +- 0.08 vs 8.47 +- 0.14 ppt, times -0.20 +- 0.32 vs +0.19 +- 0.30 min. T14 2.95 h. No secondary: -0.02 +- 0.04 ppt at the predicted conjunction-B phase 0.47 and -0.05 +- 0.04 ppt at 0.5 (0.1-d box). ASAS-SN on this ephemeris: V (2012-2018) -12.7 ppt at 4.4 sigma, g (2018-2026) -10.5 ppt at 6.3 sigma (null p99 2.5 and 3.2). Known recovery: no difference images (TIC contamination ratio 0).

**Gaia DR4 orbit.** Gaia DR4 SB1 3104098728840621184: P 3.819606 +- 0.000272 (TESS-Gaia +1.0 sigma), e 0.06 +- 0.04, w 154 +- 39 deg; primary on conjunction A, dphi -0.006 +- 0.014 (omega-T_peri correlated MC, rho +1.00); conjunction B predicted at phase 0.47 +- 0.02, no eclipse there.

**Prior evidence.** IJspeert+2024 obaf-eb1 eclipsing-binary candidate, score 2, at slightly wrong periods (QLP y1 3.8222, QLP y3 3.8206 d). Not in VSX (60"), Prsa+2022, Gaia DR3 VEB, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD HD 47555, type '*'.

**Catalogue corrections.** IJspeert+2024 periods 3.8222 d (QLP y1) and 3.8206 d (QLP y3) are off; P is 3.8198663 d.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

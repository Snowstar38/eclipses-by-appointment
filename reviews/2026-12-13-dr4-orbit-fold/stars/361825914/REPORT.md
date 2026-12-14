# TIC 361825914 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.1433445 +- 1.7e-06 d, T0 = BTJD 2715.5039; primary 63.5 ppt, 16 events; secondary 2.7 ppt at phase 0.5; sectors 9|36|63.

**Interpretation.** Eclipsing binary with an SPB primary (B8/9V, V 7.75): 63.5 ppt primary and 2.7 ppt secondary at phase 0.500, on the Gaia DR4 SB1 orbit. The eclipses sit on beating g-mode pulsations (1.85, 1.90, 2.02, 1.62, 2.08 c/d; up to 10 ppt semi-amplitude).

**Evidence.** Own 15x15 TESScut aperture photometry (24-25 px), sectors 9, 36, 63 (s90's cutout is off the CCD science pixels, row 2070). The raw light curve shows deep discrete eclipses every 4.14 d on +-2% beating pulsations, which wreck a running-median detrend. 25 sinusoids were fitted per sector outside eclipse windows and divided out (out-of-eclipse scatter 10-12 ppt -> 0.35-0.51 ppt). On the prewhitened flux: blind BLS (1-20 d) top peak 4.1434 d (8.287 = 2P, 2.072 = P/2); 16 eclipses timed, P 4.1433445 +- 0.0000017 d, O-C rms 1.2 min. Epoch 2715.50390 BTJD from a symmetric trapezoid fit to the folded primary; the kit template's centring offset was -9.4 min. Odd/even depths 63.52 +- 0.29 vs 63.41 +- 0.24 ppt, times +0.25 +- 0.47 vs -0.26 +- 0.39 min. Secondary 2.7 +- 0.03 ppt at phase 0.499-0.501. Known recovery: no difference images (TIC contamination ratio 0.015). No second look run: ASAS-SN's light curve is cached (star 98676227) but was not folded, for time.

**Gaia DR4 orbit.** Gaia DR4 SB1 5250639373831719424: P 4.143517 +- 0.000197 (TESS-Gaia -0.9 sigma), e 0.15 +- 0.04, w 274 +- 19 deg; primary on conjunction A, dphi +0.010 +- 0.020 (omega-T_peri correlated MC, rho +0.99); conjunction B predicted at 0.507 +- 0.032, secondary observed at 0.500.

**Prior evidence.** IJspeert+2024 obaf-eb1 eclipsing-binary candidate, score 3 (QLP y3 4.1457, score 0). VSX: NSV 18243, type SPB, P 0.527302 d. ASAS-SN variables (II/366): ASASSN-V J093927.34-631518.2, type VAR, P 270.16 d. Not in Prsa+2022, Gaia DR3 VEB, Kostov+2025, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD HD 84001 (HIP 47400), type '*'.

**Catalogue corrections.** VSX type SPB (NSV 18243) is incomplete: an eclipsing binary (EA) with an SPB component, P 4.1433445 d (0.5273 d is a pulsation period). ASAS-SN variables' VAR, P 270.16 d is wrong.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

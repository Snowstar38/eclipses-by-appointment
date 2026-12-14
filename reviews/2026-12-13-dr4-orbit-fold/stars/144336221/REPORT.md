# TIC 144336221 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.9718734 +- 5e-07 d, T0 = BTJD 3006.19555; primary 3.8 ppt, 41 events; secondary 0.84 ppt at phase 0.5; sectors 2|29|69|105.

**Interpretation.** Ellipsoidal binary with shallow eclipses on the Gaia DR4 SB1 orbit (e=0.015): a discrete ~3.8 ppt primary notch at conjunction A and a 0.84 ppt secondary at phase 0.500, on a two-minima ellipsoidal wave of a few ppt; all depths are diluted by the 4.1" companion HD 222896B in the aperture.

**Evidence.** Known recovery, light detail. Own 15x15 TESScut aperture photometry (21-23 px, includes B), s2, s29, s69, s105, 23,683 cadences. The raw light curve shows the ellipsoidal wave with a sharp notch at every primary conjunction in every sector; the wave was removed with a 0.3 d running median before timing. BLS (1.5-5 d) top peak 1.9719 d. 41 primaries timed: T0 3006.19555 +- 0.00016 BTJD, P 1.9718734 +- 0.0000003 d, O-C rms 2.3 min. Odd/even depths 3.79 +- 0.18 vs 3.92 +- 0.04 ppt, times +0.21 +- 0.58 vs -0.25 +- 0.37 min. Secondary 0.84 +- 0.02 ppt (0.04 d box) at phase 0.500 in all four sectors (0.69-0.93). TIC contamination ratio 0.50 (from B). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 6531558875305002112: P 1.971877 +- 0.000015 (TESS-Gaia -0.2 sigma), e 0.015 +- 0.010, K1 71.6 km/s; primary on conjunction A, dphi -0.003 (gaiatie's MC sigma of 0.115 is inflated by independent w/T_peri draws at e = 0.015; the fold pipeline's correlated MC gives -0.0035 [-0.0074, +0.0006]); secondary at 0.500 on conjunction B (predicted at phase 0.498 from the primary). DR4 also lists a 98.0 d astrometric Orbital solution for the source.

**Prior evidence.** Prsa+2022 tess-ebs: P 1.9711675 +- 0.00074 d (s28-29), BJD0 1355.99 +- 0.27, morph 0.832. IJspeert+2024 obaf-eb1, score 2: P 1.97174 (SPOC y3), 1.97191 d (QLP y3). Not in VSX, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (no hits). SIMBAD HD 222896A, type '*', in the visual pair HD 222896 (WDS 23448-4515 = COO 260: AB 4.1", mags 9.41/10.11; AC 27.6", 13.63).

**Limitation.** Known recovery, light detail only. The depths apply to the A+B blend (B 4.1" away, unresolvable in TESS pixels); the Gaia SB1 tie puts the eclipses on A's orbit.

**Catalogue corrections.** Prsa+2022 P 1.9711675 d (two sectors) is 0.0007 d short; P 1.9718734 d.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

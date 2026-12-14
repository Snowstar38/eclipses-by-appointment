# TIC 99270298 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.065974 +- 5e-06 d, T0 = BTJD 1942.09668; primary 1.46 ppt, 13 events; secondary 0.42 ppt at phase 0.498; sectors 22|48.

**Interpretation.** Known eclipsing binary with an A0V primary on the Gaia DR4 SB1 orbit: a V-shaped 1.46 ppt, ~1.5 h primary (grazing) at conjunction B and a shallow ~0.4 ppt dip at phase 0.498, on a ~0.7 ppt peak-to-peak ellipsoidal wave (minima at both conjunctions). The primary is a discrete notch far narrower than the wave.

**Evidence.** Known recovery, light detail: QLP SAP_FLUX s22/48 (run_star_lc.py). Blind BLS (0.7-30 d) top peak 1.5329 d = P/2 (3.0660 the fourth peak); the kit's blind run failed at that P/2 with a 0.5 d box, so the eclipses were timed at the catalogued period. 13 eclipses: T0 1942.09668 +- 0.00024 BTJD, P 3.0659738 +- 0.0000050 d, O-C rms 2.8 min. Odd/even depths 1.32 +- 0.07 vs 1.45 +- 0.06 ppt (1.4 sigma). Dip at phase 0.498 0.42 +- 0.04 ppt (0.04 d box), sitting on the ellipsoidal minimum; not separated from the wave in this light-detail check. No difference images or second look. TIC contamination ratio 3e-6.

**Gaia DR4 orbit.** Gaia DR4 SB1 765325445154497152 (one solution): P 3.065966 +- 0.000205 (TESS-Gaia +0.04 sigma), e 0.020 +- 0.061, K1 19.0 km/s; primary on conjunction B, dphi -0.002 +- 0.018 (gaiatie_corr); conjunction A predicted at phase 0.493.

**Prior evidence.** IJspeert+2024 obaf-eb1: QLP year-2 3.06570 d, SPOC year-4 3.06588 d (also SPOC year-2 4.6099 d and QLP year-4 3.06649 d at score 0; total score 2). Not in IJspeert+2021 eb-cat. TESS-SPOC TCE in s48. Not in VSX, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 98152 (A0V), type '*', 32 references, none on variability. All cone queries answered.

**Limitation.** Known recovery: light-detail check only (no difference images); the 0.4 ppt secondary is not separated from the ellipsoidal minimum.

**Plots:** [fold_QLP.png](fold_QLP.png)

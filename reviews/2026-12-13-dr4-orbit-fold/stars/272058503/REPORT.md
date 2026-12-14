# TIC 272058503 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.7352718 +- 5e-07 d, T0 = BTJD 2587.56079; primary 13.7 ppt, 28 events; secondary 0.62 ppt at phase 0.635; sectors 10|37|64|100.

**Interpretation.** Eccentric (Gaia e 0.25) binary with an A-type primary (TIC Teff 8339 K): flat-bottomed (total) 13.7 ppt primary at Gaia DR4 conjunction A, 0.62 ppt secondary at phase 0.635 on conjunction B, and a periastron brightening (heartbeat-like, ~5 ppt peak to trough) about 0.17 in phase before the primary, where the Gaia orbit puts periastron (-0.18 +- 0.03).

**Evidence.** Own 15x15 TESScut aperture photometry (21-24 px apertures), sectors 10, 37, 64, 100, 26,689 cadences. Blind BLS (0.6-15 d) top peak 3.7353 d (7.4705 = 2P, 1.8676 = P/2). 28 primaries fitted with the folded template: P 3.7352718 +- 0.0000002 d, T0 2587.56079 +- 0.00003 BTJD, O-C rms 0.9 min; per-sector mean O-C -0.6, -0.3, -0.2, +0.1 min (s100 FFI timing shows no barycentric offset). Depth 13.7 ppt, ~5 h, flat-bottomed. Odd/even depths 13.70 +- 0.06 vs 13.74 +- 0.06 ppt, times +0.00 +- 0.24 vs -0.05 +- 0.23 min. Secondary 0.62 +- 0.02 ppt at phase 0.635, in every sector (0.57-0.68 ppt); the kit's best secondary box (phase 0.892) is the pre-eclipse decline after the periastron hump, not an eclipse. Known recovery: no difference images or second look run.

**Gaia DR4 orbit.** Gaia DR4 SB1 6076123532553079808: P 3.735177 +- 0.000172 d (TESS-Gaia +0.5 sigma), e 0.248 +- 0.039, w 2.1 +- 11.7 deg. Primary on conjunction A, dphi +0.015 +- 0.045 (kit MC); fold covariance MC +0.017 [+0.002, +0.032]. Conjunction B predicted at phase 0.641 +- 0.054; secondary observed at 0.635.

**Prior evidence.** Prsa+2022 tess-ebs: P 3.7355485 +- 0.0001971 d, BJD0 1571.556962, morph 0.499, sectors 10-11. IJspeert+2024 obaf-eb1, score 4: P 3.728467 (SPOC y1), 3.732511 (QLP y1), 7.488152 (SPOC y3), 7.443314 d (QLP y3). Not in VSX, Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD HD 108670 = HIP 60932, type *.

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.022).

**Catalogue corrections.** IJspeert+2024 year-3 periods 7.488152 (SPOC) and 7.443314 d (QLP) are about twice the true 3.7352718 d (and off even as doubles); its year-1 values 3.728467 / 3.732511 d are 0.0068 / 0.0028 d short. Prsa+2022's 3.7355485 +- 0.0002 d is 0.00028 d long (1.4 sigma).

**Plots:** [fold_tesscut.png](fold_tesscut.png)

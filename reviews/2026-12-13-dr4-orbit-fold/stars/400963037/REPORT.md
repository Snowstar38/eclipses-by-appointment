# TIC 400963037 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 10.6134741 +- 3e-06 d, T0 = BTJD 3070.43105; primary 35.3 ppt, 12 events; no secondary measured; sectors 10|11|37|64|100.

**Interpretation.** Highly eccentric (Gaia e 0.55) binary with a hot primary (G 7.75, BP-RP 0.0): V-shaped 35 ppt primary at Gaia DR4 conjunction A, followed within a day by a heartbeat-like dip-and-hump (about -8 / +5 ppt) from periastron passage. No secondary is detected at conjunction B, which the eccentric geometry allows. Low-level (+-0.3 ppt) out-of-eclipse ripple.

**Evidence.** Own 15x15 TESScut aperture photometry (22-25 px apertures), sectors 10, 11, 37, 64, 100, 27,830 cadences. Blind BLS (0.6-25 d) top peak 10.6134 d (21.227 = 2P, 5.307 = P/2). 12 primaries fitted with the folded template: P 10.6134741 +- 0.0000028 d, T0 3070.43105 +- 0.00010 BTJD, O-C rms 2.1 min (the heartbeat and ripple inflate the scatter). Depth 35.3 ppt (34.3-38.3 per event), ~6 h, V-shaped. Odd/even depths 35.73 +- 0.48 vs 35.45 +- 0.51 ppt, times -0.9 +- 0.8 vs +0.1 +- 0.4 min. Secondary: none above the out-of-eclipse ripple. Box depths of 0.36-0.47 ppt turn up at any trial phase 0.20-0.34, and binned residuals swing +-0.3-0.4 ppt; the kit's best secondary box (phase 0.036) is the heartbeat dip. Known recovery: no difference images or second look run.

**Gaia DR4 orbit.** Gaia DR4 SB1 6072583272595523200: P 10.612763 +- 0.001250 d (TESS-Gaia +0.6 sigma), e 0.549 +- 0.076, w 140.8 +- 4.2 deg. Primary on conjunction A, dphi -0.020 +- 0.025 (kit MC); fold covariance MC -0.015 [-0.035, +0.005]. Conjunction B predicted at phase 0.242 +- 0.041: no eclipse there above ~0.5 ppt.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2, P 10.611588 (QLP y1) and 10.612640 d (QLP y3). Not in VSX (only a G 12.6 'L' neighbour at 52"), Prsa+2022, Kostov+2025 tables 3-4 (table 2 only for the Tmag 13.9 neighbour TIC 400963009 at 25"), Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD HD 107424 = HIP 60243, type *.

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.0).

**Plots:** [fold_tesscut.png](fold_tesscut.png)

# TIC 389070884 (known recovery, not counted)

**Tier:** probable. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 8.5841799 +- 3.2e-06 d, T0 = BTJD 3112.92241; primary 7.8 ppt, 7 events; secondary none ppt at phase -; sectors 12|39|66|93.

**Interpretation.** Grazing eclipse of the G1V star HD 158142 A by its low-mass spectroscopic companion (DR4 SB1, f(m) 0.032 Msun, m2 >~0.4 Msun): V-shaped 7.8 ppt, 2 h primary at conjunction A, no detectable secondary. The bound visual companion HD 158142B (1.7") is not excluded by pixels.

**Evidence.** Own 2.5-px aperture photometry from 15x15 TESScut cutouts, sectors 12, 39, 66, 93 (s12 30-min frames give no usable event). Blind BLS on s93 (0.5-12.6 d) peaks at 8.5838 d; refined 8.584185 d on all sectors; 6 fitted eclipse times (a seventh, in s39, failed my fit and was dropped; SPOC times it on ephemeris) give P = 8.5841799 +- 0.0000032 d, O-C rms 0.47 min. Depth 7.1 ppt (box) in my aperture, 7.8 ppt crowding-corrected in SPOC 2-min PDCSAP (CROWDSAP 0.94; 7.7-8.0 per sector), per-event 8.5-9.0 ppt (Gaussian peak); V-shaped, ~2 h. Odd/even 7.29/7.04 ppt (2.4 sigma) mine, 7.89/7.64 SPOC, with odd and even events falling in different sectors; O-C odd/even +0.28/-0.02 min; a doubled period is excluded by the Gaia RV period itself (8.58398 d). No secondary: -0.13 +- 0.03 ppt at the predicted conjunction B (phase 0.438), 0.09 +- 0.06 ppt at 0.5. Difference images (2-D Gaussian fit) in s39, s66, s93 put the deficit 0.63-1.37" from the target (<=0.6 sigma with a 0.1 px floor) and 11.2-12.2" from Gaia DR3 5961980580463139072 (G 13.25, 11.1", needs 64%), excluding it at 5.0-5.3 sigma with floor (12.5-17.6 statistical); the deficit is 1.7-3.0" from the bound companion 5961980584769122048 (G 12.68, 1.7", needs 38%), only 0.8-1.4 sigma. Second look: SPOC 2-min light curves of s12, 39, 66, 93 (10 events) show the eclipse at 7.2-7.4 ppt (central box), every event within 1 min of my ephemeris; TESS-SPOC agrees. ASAS-SN (saturated, ~40-50 ppt rms) cannot see 8 ppt.

**Gaia DR4 orbit.** DR4 SB1 P 8.583980 +- 0.000128 (P_ecl - P_Gaia +0.0002 d, 1.6 sigma), e 0.136, omega 135.3 deg, K1 33.3 km/s: eclipse - conjunction A = +0.31 h (dphi +0.0015); batch correlated MC +0.0034 [+0.0016, +0.0052].

**Prior evidence.** TOI-911.01 (TESS disposition PC, TFOPWG APC, P 8.5841806 d; ExoFOP comment 'TFOP APC/SB1; V-shaped'); Prsa+2022 TESS EB catalogue (J/ApJS/258/16, P 8.5425301, morph 0.66). Not in VSX (only faint unrelated variables at 35-38"), IJspeert+2024, Gaia DR3 VEB/vclassre, ASAS-SN variables, Kostov+2025 t3/t4, Schanche+2019, CTOI, or the paper's accepted systems (git grep hits only its copies of the TOI table). SIMBAD: HD 158142, G1V; HD 158142B at 2.7".

**Limitation.** Bound companion HD 158142B (Gaia DR3 5961980584769122048, G 12.68, 1.7", common proper motion and parallax) could host the eclipse at 38% depth and cannot be separated by TESS pixels; the host is argued only from the eclipse falling on conjunction A of A's own DR4 RV orbit at the RV period.

**Catalogue corrections.** Prsa+2022 P 8.5425301 d wrong; true 8.5841799 d (as TOI-911.01).

**Plots:** [asassn_fold.png](asassn_fold.png) · [diff_s39.png](diff_s39.png) · [diff_s66.png](diff_s66.png) · [diff_s93.png](diff_s93.png) · [fold.png](fold.png) · [spoc_fold.png](spoc_fold.png)

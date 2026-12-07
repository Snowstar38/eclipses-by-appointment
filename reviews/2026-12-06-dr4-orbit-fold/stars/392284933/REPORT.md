# TIC 392284933 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 18.155845 +- 4e-06 d, T0 = BTJD 3772.26454; primary 59.0 ppt, 7 events; secondary none ppt at phase -; sectors 11|12|65|99|100|101|102.

**Interpretation.** Detached eccentric B9.5IV binary (Gaia DR4 SB1, e 0.45): a single 59-ppt, 8.5-h V/U-shaped primary eclipse per 18.156-d orbit at conjunction A; no secondary (the eccentric geometry allows only one eclipse).

**Evidence.** Own aperture photometry from 15x15 TESScut cutouts (r=2 px, local background) in sectors 11, 12, 65, 99-102 (s38 dropped: miscalibrated, strongly negative columns run through the target PSF in that cutout, which also explains QLP's 6-ppt s38 depth). Blind BLS over 0.5-40 d (8.4e5 frequencies) peaks at 18.15590 d (peak/median power 11). Seven fully covered primaries fitted individually with a fixed trapezoid template give P = 18.155845 +- 0.000004 d, T0 = BTJD 3772.26454 +- 0.00016, O-C rms 0.5 min. Per-event depths 58.2-59.5 ppt; odd 59.20 (n=3) vs even 58.75 ppt (n=4), event scatter 0.4-0.5 ppt, mean odd/even O-C -0.27 vs +0.24 min: no sign of a doubled period. Secondary search: no dip above 0.26 ppt anywhere (scan robust sd 0.09 ppt); 0.14 ppt at the conj-B phase 0.731. Difference images (OOT minus in-eclipse), deficit position fitted with the target's own out-of-eclipse image as an empirical PRF (2-D Gaussian fit in brackets): s12 (2 events) 0.9" from the target, 2.2 sigma (Gaussian 0.9", 1.3 sigma); s65 (1 event) 0.9", 2.8 sigma (1.4"); s100 (2 events) 2.1", 4.5 sigma (1.8"); s101 and s102 single events 2.0" and 2.3". All are a tenth of a pixel, the size of PRF-model systematics; the deficit scales to 49-51 ppt of the target's image. No Gaia DR3 source within 60" can make the dip: the brightest neighbour (G 11.59 at 46") would need a 115% eclipse; nearest sources (G 16-17 at 8-15") need >6000%. Second look: TESS-SPOC PDCSAP s65 shows the eclipse at the predicted time (-0.1 min) with 63 ppt fitted depth.

**Gaia DR4 orbit.** Eclipse at conjunction A (primary behind): dphi +0.0071, uncorrelated MC 68% [+0.0018, +0.0125] (round 1 correlated MC +0.0068 [+0.0029, +0.0107]); conj B at -0.269, where nothing is seen. P_ecl - P_Gaia = -0.00015 d (-0.1 sigma).

**Prior evidence.** IJspeert+2024 (J/A+A/691/A242 obaf-eb1) lists TIC 392284933 as an eclipsing-binary candidate (score 1.0); that table carries no period (round 1 reported the catalogue's QLP-y3 value 0.706 d and no SPOC period). Not in VSX, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 t3/t4, ASAS-SN variables, Schanche+2019, TOI/CTOI, or the eclipses-by-appointment catalogue (5" and git grep). SIMBAD: HD 127145, B9.5IV, otype *.

**Catalogue corrections.** If IJspeert+2024 attaches the QLP-y3 0.706 d period to it, that is wrong; true P = 18.155845 d.

**Plots:** [bls.png](bls.png) · [diff_s100.png](diff_s100.png) · [diff_s101.png](diff_s101.png) · [diff_s102.png](diff_s102.png) · [diff_s12.png](diff_s12.png) · [diff_s65.png](diff_s65.png) · [fold.png](fold.png) · [second_look.png](second_look.png)

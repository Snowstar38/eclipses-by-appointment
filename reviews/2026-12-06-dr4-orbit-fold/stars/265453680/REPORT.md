# TIC 265453680 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.811232 +- 5e-07 d, T0 = BTJD 3024.09345; primary 60.6 ppt, 11 events; secondary 3.04 ppt at phase 0.49997; sectors 6|33|87.

**Interpretation.** Detached circular A0V + low-mass dwarf binary: flat-bottomed 61-ppt primary (T14 5.2 h, total) and 3.0-ppt occultation at phase 0.5000 of equal duration, consistent with a ~0.5 Rsun M dwarf transiting a 2 Rsun A star (f(m) 0.022 Msun).

**Evidence.** Own aperture photometry from 15x15 TESScut cutouts (r=2 px, local background), sectors 6, 33, 87. Blind BLS over 0.5-40 d (7.3e5 frequencies) peaks at 5.81125 d (peak/median 8.6; next peaks are its aliases). Eleven primaries fitted individually: P = 5.811232 +- 0.0000005 d, T0 = BTJD 3024.09345 +- 0.00007, O-C rms 0.4 min. Trapezoid depth 60.6 ppt, T14 5.22 h, T12 1.3 h; per-event 59.9-61.2 ppt; odd 60.28 (n=6) vs even 60.92 ppt (n=5), event scatter 0.4-0.5 ppt, mean O-C +0.21 vs -0.09 min. Secondary: 3.04 +- 0.04 ppt at phase 0.49997 +- 0.00012, T14 5.31 h, present in every sector (3.07/3.24/2.95 ppt) - P is not doubled. Difference images (OOT minus in-eclipse), deficit position fitted with the target's own out-of-eclipse image as an empirical PRF, jackknife errors (2-D Gaussian fit in brackets): s6 (3 events) 0.5" from the target, 1.1 sigma (1.3", 2.4 sigma); s33 (4 events) 0.6", 1.1 sigma (1.3", 1.3 sigma); s87 (4 events) 0.4", 0.9 sigma (0.9", 1.2 sigma); the deficit scales to 59 ppt of the target's image. No Gaia DR3 source within 60" can make the dip: brightest neighbour G 12.68 at 43" would need 283%; the only source within 10" (G 19.09 at 4.7") would need >1000%. Second look: TESS-SPOC PDCSAP s6 (4 events) and s33 (4 events) fold on the TESScut ephemeris with 61-63 ppt depth and centres -0.7 and -0.1 min from prediction.

**Gaia DR4 orbit.** Eclipse at conjunction A: dphi -0.0004 (round-1 MC with covariance -0.0017 [-0.0041, +0.0004]; uncorrelated MC is meaningless at e 0.009 because omega is unconstrained). Secondary at 0.5 agrees with e ~ 0. P_ecl - P_Gaia = -0.000033 d (-0.3 sigma).

**Prior evidence.** Gaia DR3 vari_eclipsing_binary and vari_classifier (ECL), frequency 0.107739 /d = P 9.2817 d; VSX entry 'Gaia DR3 3122021833524056832' type E with that period; SIMBAD HD 43756 EB*, A0V; IJspeert+2024 OBAF EB list (score 4.0). Not in Prsa+2022, Kostov+2025 t3/t4, ASAS-SN variables, Schanche+2019, TOI/CTOI, or the eclipses-by-appointment catalogue (5" and git grep).

**Catalogue corrections.** VSX and Gaia DR3 vari_eclipsing_binary period 9.2817 d wrong; true 5.811232 d.

**Plots:** [bls.png](bls.png) · [diff_s06.png](diff_s06.png) · [diff_s33.png](diff_s33.png) · [diff_s87.png](diff_s87.png) · [fold.png](fold.png) · [second_look.png](second_look.png)

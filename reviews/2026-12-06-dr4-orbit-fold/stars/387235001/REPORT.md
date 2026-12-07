# TIC 387235001 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 6.6206552 +- 1.65e-05 d, T0 = BTJD 2547.38264; primary 111 ppt, 21 events; secondary 27 ppt at phase 0.6056; sectors 33|44|45|46|71|72.

**Interpretation.** Detached eccentric eclipsing binary (B8 primary, HD 56868) on the Gaia DR4 SB1 orbit (e 0.19): 111 ppt primary, 27 ppt secondary at phase 0.606. Primary and secondary eclipse times swing together by ~25 min peak to peak between sectors, a light-travel-time signature of a likely third body.

**Evidence.** Own 2.5-px aperture photometry from 15x15 TESScut cutouts, sectors 33, 44, 45, 46, 71, 72 (the s7 cutout had no quality-0 frames; TESS-SPOC covers s7). Blind BLS on s44-46 (0.7-20 d) peaks at 6.6205 d (others are its 2x, 1/2x, 3x aliases); refined 6.62067 d on all sectors; 21 fitted eclipse times give a mean P = 6.6206552 +- 0.0000165 d. O-C is not linear: per-sector means -14.5 (s33), +6.5, +8.7, +10.0 (s44-46), -0.3, -1.4 min (s71-72), confirmed in TESS-SPOC (s7 -14.9, s33 -13.0, s44-46 +6.3..+10.4, s72 -1.2 min); secondary times follow the primaries with a near-constant offset (28-33 min), so the shifts are common-mode (light-travel time), not apsidal. Primary depth 110.8 ppt (median of 21 events, range 109.5-112.4), odd/even 110.4/110.8 ppt: not a doubled period. Secondary 27 ppt at phase 0.6056 (eccentric). No Gaia DR3 source within 60" can produce the eclipse (brightest neighbour G 15.44 would need >4000%). Difference images (2-D Gaussian fit, bootstrap over events) in s33, s44, s45, s46, s71, s72 put the deficit 0.15-0.84" from the target (<=2.7 sigma statistical, <=0.4 sigma with a 0.1 px floor). Second look: ASAS-SN Sky Patrol g (8161 points, 10 cameras) folded on this ephemeris shows the primary at 87 +- 4 ppt (25 sigma) and V at 76 +- 8 ppt (10 sigma); TESS-SPOC FFI light curves (s7, 33, 44, 45, 46, 72) show it at 87-90 ppt (central-window box) at the same times.

**Gaia DR4 orbit.** Primary on conjunction A of the DR4 SB1 orbit (P 6.62014 +- 0.00085, e 0.19 +- 0.04, omega 8.9 deg): dphi +0.001, campaign correlated MC -0.0033 [-0.016, +0.010]; secondary near the predicted conjunction B (observed 0.606, predicted 0.618). P_ecl - P_Gaia +0.6 sigma.

**Prior evidence.** IJspeert+2024 OBAF EB candidate (J/A+A/691/A242 obaf-eb1, no period). Not in VSX (60"), Prsa+2022, Gaia DR3 VEB/vclassre, ASAS-SN variables, Kostov+2025 t3/t4, Schanche+2019, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD: HD 56868, B8.

**Plots:** [asassn_fold.png](asassn_fold.png) · [diff_s33.png](diff_s33.png) · [diff_s44.png](diff_s44.png) · [diff_s45.png](diff_s45.png) · [diff_s46.png](diff_s46.png) · [diff_s71.png](diff_s71.png) · [diff_s72.png](diff_s72.png) · [etv.png](etv.png) · [fold.png](fold.png) · [spoc_fold.png](spoc_fold.png)

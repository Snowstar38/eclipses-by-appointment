# TIC 147563142 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 19.430779 +- 6.5e-05 d, T0 = BTJD 2921.68766; primary 278.0 ppt, 10 events; secondary 250.0 ppt at phase 0.2476; sectors 14|20|21|40|41|47|60|74.

**Interpretation.** Known eccentric (e 0.43) double-lined eclipsing binary (Gaia DR4 AstroSpectroSB2, M sin^3 i 1.64 and 1.48 Msun) in the B component of the visual pair STF 1350: 278 ppt primary at conjunction B and 250 ppt secondary at conjunction A (phase 0.2476). The pixels put both on B, not on the equally bright A at 10.3".

**Evidence.** TESS-SPOC PDCSAP s14-s74, 8 sectors (29,308 cadences), own detrending. Blind BLS (0.6-30 d) top peak 19.4305 d. 10 primaries: P 19.430779 +- 0.000065 d, T0 2921.68766 BTJD, O-C rms 7.9 min; 278 ppt (PDCSAP, deblended), odd/even 278.2 +- 2.9 vs 277.5 +- 3.7 ppt. Secondary at phase 0.24764 +- 0.00011, 250 ppt, 9 events. Because the TIC contamination ratio is 0.94 and VSX puts the variable on A, the host was checked in pixels: TESScut difference images (diffplus.py) in s40, s41, s47, s60, s74 put the deficit 0.28-0.94" (0.2-2.3 sigma) from B and exclude A (G 8.16 at 9.7", needs 29%) at 21, 30, 29, 29 and 9 sigma (pix/diff_s*.png). Light check otherwise; no second look.

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB2 1068346971415274880: P 19.430750 +- 0.000190 d (TESS-Gaia +0.14 sigma), e 0.430 +- 0.003, w 344.7 +- 0.4 deg, K1/K2 60.9/67.3 km/s, i 95 +- 23 deg. Primary on conjunction B, dphi -0.0026 +- 0.0008; secondary at 0.2476 against conjunction A predicted at 0.2448 +- 0.0010 (gaiatie_corr, full covariance at the Gaia epoch). Both eclipses sit within 0.003 phase of the two conjunctions of this eccentric orbit, so they belong to it; the opposite-signed residuals say DR4's e cos w is slightly off. One DR4 solution.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 4 (year-4 periods SPOC 19.43086 / QLP 19.43144 d; year-2 4.858 / 4.864 d), and the same table lists the visual companion TIC 147563141 (HD 82285, 10.3") at 19.4313 d, the blended signal. TESS-SPOC threshold-crossing events with DV reports in s40, s41, s47, s60, s74. VSX has only NSV 4527 at 10.3", placed on component A (HD 82285), no type. WDS STF 1350 AB (10.3", F4V+F6V). Not in Prsa+2022, Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, IJspeert+2021 eb-cat, TOI/CTOI or the paper's accepted systems (none within 5", no git grep hit). SIMBAD BD+67 597B (HIP 46960), F5, type '*'; component A is 'V*' only through NSV 4527.

**Limitation.** Known recovery, light check only: no second look.

**Catalogue corrections.** The eclipsing binary is STF 1350 B (BD+67 597B, TIC 147563142), not A: VSX's NSV 4527 sits on HD 82285 (A, TIC 147563141) and IJspeert+2024's obaf-eb1 row for TIC 147563141 is the blend. IJspeert's year-2 periods (4.858 / 4.864 d) are wrong.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

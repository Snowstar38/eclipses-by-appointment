# TIC 456425391 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 8.8457348 +- 2.6e-06 d, T0 = BTJD 2409.42835; primary 6.66 ppt, 11 events; no secondary measured; sectors 12|38|39|65.

**Interpretation.** Detached eclipsing binary HD 137023 (A0V) on its Gaia DR4 SB1 orbit (e 0.086). A 6.7 ppt primary falls at conjunction A, with no secondary (<~0.1 ppt). A bound G 13.4 companion sits 2.3" away (same parallax and proper motion). It could in principle make the dip but cannot be separated in TESS pixels. The tie to the target's own RV orbit favours the target.

**Evidence.** Light detail (known recovery; no difference images). TESS-SPOC PDCSAP s12, s38, s39, s65 (20,094 cadences), independent of QLP. BLS top peak 8.8458 d; 17.69, 4.42 and 26.54 d are aliases. 11 primaries fitted individually: T0 2409.42835 +- 0.00007 BTJD, P 8.8457348 +- 0.0000026 d, O-C rms 0.6 min. Depth 6.66 ppt (per event 6.48-6.83). Odd/even 6.60 +- 0.07 vs 6.66 +- 0.07 ppt, times -0.00 +- 0.22 vs +0.02 +- 0.28 min: not doubled, so IJspeert's 17.69-17.70 d is 2P. No secondary: at the predicted conjunction-B phase 0.470 the box depth is 0.04 +- 0.04 ppt in SPOC 2-min, and in TESS-SPOC the best box near it is 0.12 +- 0.04 ppt, inconsistent between sectors. Second look: SPOC 2-min PDCSAP s99-s102 folded on this ephemeris gives 11 eclipses at 6.45-7.18 ppt (fold 6.84 ppt), mean O-C +0.13 min about 190 cycles later, its own P 8.845744 +- 0.000039 d. The search's QLP fold (P 8.845717, 4.9 ppt, t0 1631.0038) agrees in phase.

**Gaia DR4 orbit.** Gaia DR4 SB1 5824987620724477440: P 8.8454537 +- 0.0002938 (TESS-Gaia +0.96 sigma), e 0.086 +- 0.009, w 121 +- 6 deg, K1 48.4 km/s. The primary is on conjunction A, dphi +0.0019. The kit's uncorrelated Monte Carlo gives +-0.020; the search's correlated MC (w-T_p correlation +0.994) gives a 68% half-width of 0.0036. Conjunction B is predicted at phase 0.470, with no secondary there.

**Prior evidence.** IJspeert+2024 (J/A+A/691/A242) obaf-eb1 EB candidate, score 3, periods 17.70302 d (SPOC y1) and 17.68909 d (SPOC y3), both twice the true period, and 1.93314 d (QLP y1) and 26.53686 d (QLP y3). SPOC 2-min DV (s99-s102): TCE P 8.84561 d, 6.6 ppt, never promoted to TOI. Not in VSX (none within 60"), Prsa+2022, IJspeert+2021, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" cone and git grep). SIMBAD HD 137023, '*', A0V.

**Limitation.** Bound companion Gaia DR3 5824987620724477568 (G 13.39, 2.3", parallax 2.01 vs 1.97 mas) could host the eclipse (it would need 26%) and cannot be separated by TESS pixels. Only the conjunction tie to the target's RV orbit points to the target. Difference images were not run (known recovery).

**Catalogue corrections.** IJspeert+2024 periods 17.70302 and 17.68909 d (SPOC y1, y3) are twice the true period; QLP y1 1.93314 d and QLP y3 26.53686 d are wrong. P = 8.8457348 +- 0.0000026 d.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

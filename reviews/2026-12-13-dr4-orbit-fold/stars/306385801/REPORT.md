# TIC 306385801 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.0183866 +- 1.2e-06 d, T0 = BTJD 2641.8231; primary 14.8 ppt, 13 events; secondary 0.33 ppt at phase 0.5; sectors 10|11|37|63|64.

**Interpretation.** A-type NGC 3532 member with a low-mass eclipsing companion on the Gaia DR4 SB1 orbit (K1 13.2 km/s, f(M) 1.7e-3 Msun, so M2 ~0.2-0.3 Msun): a 14.8 ppt, ~4 h eclipse at conjunction A, and a marginal 0.33 ppt secondary at phase 0.500.

**Evidence.** Light-detail recovery check on TESS-SPOC PDCSAP, sectors 10, 11 (30 min), 37 (10 min), 63, 64 (200 s), 27,486 cadences. Blind BLS (0.6-30 d) top peak 7.0184 d (14.037 and 3.509 d are its aliases). 13 eclipses timed with the folded template: T0 2641.82310 +- 0.00010 BTJD, P 7.0183866 +- 0.0000012 d, O-C rms 0.45 min (chi2r 0.86). Odd/even depths 15.02 +- 0.06 vs 14.85 +- 0.07 ppt (1.8 sigma, mixed cadences), so no period doubling, and the SB1 orbit at 7.017 d fixes P. Flat out-of-eclipse light (no ellipsoidal or reflection wave above ~0.2 ppt). Secondary: 0.33 +- 0.05 ppt at phase 0.500 (box 0.15 d, scatter from random boxes), 0.09 ppt at Gaia's conjunction-B phase 0.514. No difference images or second look (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 5338645555866749952 (the only solution for the source): P 7.01688 +- 0.00116 (TESS-Gaia +1.3 sigma), e 0.071 +- 0.049, w 276 +- 79 deg; eclipse on conjunction A, dphi -0.008 +- 0.023 (gaiatie_corr, full DR4 covariance); conjunction B predicted at phase 0.514 +- 0.022 after the eclipse, where the marginal secondary sits at 0.500. The fold's correlated MC gave +0.010 [-0.028,+0.032].

**Prior evidence.** IJspeert+2021 eb-cat (SIMBAD-cited, A&A 652, A120) lists HD 96565 with eclPer 14.03395 d, eclScore 0.63. IJspeert+2024 obaf-eb1, score 4 (SPOC y1 14.0434 d, SPOC y3 6.9985 d, QLP y1 14.0338 d). Also CTOI 306385801.01 (user disposition PC, 7.01780 d), TESS-SPOC TCEs with DV reports (s37, s63, s64, s56-s69), and PATHOS planet-candidate papers (Nardiello+2020 MNRAS 495, 4924; 2021 MNRAS 505, 3767; SIMBAD PATHOS-20b 'Pl?'). VSX has only the Gaia DR3 classifier label ACV|roAm|roAp|SXARI. Not in Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI list or the paper's catalogue (none within 5"; the only git-grep hit is a wide-cone neighbour listing in reviews/2026-11-24-mixed-method-154). Kostov+2025 table 2 holds only the 23.2" neighbour TIC 306385779. SIMBAD HD 96565, A, NGC 3532 member. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2021 eclPer 14.034 d and IJspeert+2024 SPOC y1 14.043 d / QLP y1 14.034 d are 2P; P = 7.01839 d. IJspeert+2024's SPOC y3 6.9985 d is 0.28% short. VSX's Gaia classifier label (ACV|roAm|roAp|SXARI) should be an eclipsing type.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_raw.png](fold_raw.png)

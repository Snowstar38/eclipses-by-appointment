# TIC 141663326 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 6.6553373 +- 4e-07 d, T0 = BTJD 2313.56546; primary 6.9 ppt, 11 events; secondary 1.9 ppt at phase 0.5882; sectors 11|102|103.

**Interpretation.** Detached A-type (Teff ~8200 K) binary on the Gaia DR4 SB1 orbit: a 6.9 ppt, ~2.6 h V-shaped primary at conjunction A and a 1.9 ppt secondary at phase 0.588 (conjunction B), so the orbit is slightly eccentric (e cos w ~0.14).

**Evidence.** Light-detail recovery on SPOC 2-min PDCSAP, s11, s102, s103, 42,013 cadences. Blind BLS (0.7-20 d) top peak 6.6553 d (3.3277 and 13.3106 d are aliases). 11 primary eclipses timed individually with the folded template: T0 2313.56546 +- 0.00007 BTJD, P 6.6553373 +- 0.0000004 d, O-C rms 0.75 min (chi2r 1.4). Odd/even depths 6.83 +- 0.07 vs 6.85 +- 0.09 ppt and times -0.19 +- 0.18 vs +0.06 +- 0.37 min: consecutive eclipses are identical, and the secondary is at a different phase and depth, so P is the orbital period. Secondary at phase 0.5882 +- 0.0001 (10 events timed), 1.55 ppt in a 0.06 d box (1.55, 1.55, 1.57 ppt in s11, s102, s103; template depth ~1.9 ppt), 21 times the box-to-box spread. Known recovery: no difference images (TIC contamination ratio 0.045). Search fold (QLP) 6.655326 d, 4.8 ppt.

**Gaia DR4 orbit.** Gaia DR4 SB1 6003554218926635136 (only DR4 orbit row for the source; RUWE 6.1): P 6.65365 +- 0.00082 d (TESS-Gaia +2.1 sigma; |1/P_Gaia - 1/P_TESS| = 4e-5 d^-1, not the 1/63 d alias), e 0.074 +- 0.077, w 354 +- 50 deg, K1 23.5 km/s; primary on conjunction A, dphi -0.029 +- 0.024 (gaiatie_corr; fold MC -0.007 [-0.031, +0.017]); conjunction B predicted at phase 0.576 +- 0.018 after the primary, the secondary is seen at 0.588 (0.7 sigma).

**Prior evidence.** Prsa+2022 tess-ebs: P 6.6546536 +- 0.0006114 d, BJD0 1601.445281, morph 0.198. IJspeert+2024 obaf-eb1, score 4: SPOC y1 6.653236, SPOC y3 6.653876, QLP y1 6.660954, QLP y3 6.655110 d. SPOC 2-min TCEs in s11, s102 and s103 and a TESS-SPOC s38 TCE (DV reports). VSX has only the Gaia DR3 classifier label ACV|roAm|roAp|SXARI. Not in IJspeert+2021 eb-cat (local copy), Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 135173, type '*'. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** Prsa+2022's 6.6546536 d is 0.00068 d short (1.1 sigma of its own error); 11 eclipses over s11-s103 give 6.6553373 +- 0.0000004 d. Secondary eclipse at phase 0.588 (1.9 ppt) for the record.

**Plots:** [fold_SPOC.png](fold_SPOC.png)

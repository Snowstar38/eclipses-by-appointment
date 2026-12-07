# TIC 143924219 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.8200982 +- 1e-07 d, T0 = BTJD 3360.10672; primary 23.0 ppt, 37 events; secondary 1.3 ppt at phase 0.5007; sectors 1|28|68|102|105.

**Interpretation.** Detached F-type + low-mass (f(m) 0.015 Msun, M2 >~ 0.35 Msun) single-lined binary: 23 ppt, 2.8 h moderately grazing primary eclipse at Gaia conjunction A and a 1.3 ppt secondary at phase 0.5007 (near-circular, e cos w ~ 0.001); weak ellipsoidal/reflection out of eclipse.

**Evidence.** Own 2.5-px aperture photometry on 15x15 TESScut cutouts, s1, 28, 68, 102, 105 (s95 cutout is empty). Blind BLS (0.5-13 d) on s68 alone gives 2.82028 d; 37 individually fitted eclipse times give P = 2.8200982 +- 0.0000001 d, rms O-C 1.4 min (chi2r 1.5). Doubled period excluded: odd/even depths 23.15 +- 0.03 vs 23.14 +- 0.04 ppt, odd/even O-C +0.46/-0.02 min, consecutive cycles eclipsed; secondary found by a blind phase scan at 0.5007, 1.31 +- 0.03 ppt (box), 1.75 ppt trapezoid. Per-sector central depth 20.2-21.0 ppt, steady (the round-1 QLP s102 drop is a QLP artefact). Difference images (2-D Gaussian fit to out-minus-in, sigma = event/frame bootstrap plus 0.2 px floor): s1 (9 ev): deficit 1.1" from the target (0.2 sigma); nearest Gaia source G 15.50 at 6" is 7" (1.3 sigma) away; s28 (7 ev): deficit 0.3" from the target (0.1 sigma); nearest Gaia source G 15.50 at 6" is 6" (1.5 sigma) away; s68 (6 ev): deficit 0.1" from the target (0.0 sigma); nearest Gaia source G 15.50 at 6" is 6" (1.5 sigma) away; s102 (7 ev): deficit 0.3" from the target (0.1 sigma); nearest Gaia source G 15.50 at 6" is 6" (1.5 sigma) away; s105 (8 ev): deficit 0.9" from the target (0.2 sigma); nearest Gaia source G 15.50 at 6" is 7" (1.6 sigma) away. No Gaia DR3 source within 60" can make the dip (the easiest, G 15.50 at 6.2", would need 1241%), so the 6" pair cannot be separated by pixels but is ruled out by flux. Second look: SPOC 2-min PDCSAP s1, 28, 68, 102, 105 folded on this ephemeris: depth 23.4 ppt, 37 eclipses all within +-1.2 min (median +0.2 min), secondary 1.32 +- 0.01 ppt at phase 0.5007.

**Gaia DR4 orbit.** Primary at DR4 SB1 conjunction A: dphi = +0.0010 (+0.07 h at Gaia epoch; MC +0.0034 [+0.0011, +0.0059], chance window 0.010); P_ecl - P_Gaia = +0.000039 d (2.0 sigma); Gaia e cos w 0.0035 consistent with the secondary at 0.5007.

**Prior evidence.** Prsa+2022 TESS EB catalogue (J/ApJS/258/16: P 2.8201001, BJD0 1326.8158, morph 0.376); IJspeert+2024 OBAF EB candidates (J/A+A/691/A242, score 4); ExoFOP CTOI 143924219.01 and .02 (sector 1, PC, P 2.818 and 2.815). SIMBAD HD 210330, SB*. Not in VSX, Gaia DR3 VEB/vclassre, ASAS-SN variables, Kostov+2025 tables 2-4, Schanche+2019, SB9, the paper's accepted-systems (5") or repo grep; no K2/Kepler coverage.

**Catalogue corrections.** ExoFOP CTOI 143924219.01/.02 (planet candidates, P 2.818/2.815) are this eclipsing binary; true P 2.8200982 d.

**Plots:** [diff_s01.png](diff_s01.png) · [diff_s102.png](diff_s102.png) · [diff_s105.png](diff_s105.png) · [diff_s28.png](diff_s28.png) · [diff_s68.png](diff_s68.png) · [fold.png](fold.png) · [second_look.png](second_look.png)

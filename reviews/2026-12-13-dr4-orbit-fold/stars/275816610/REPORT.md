# TIC 275816610 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.9976542 +- 1.4e-06 d, T0 = BTJD 2923.69192; primary 25.3 ppt, 21 events; secondary 0.72 ppt at phase 0.4795; sectors 14|15|41|54|55|75|81|82.

**Interpretation.** Detached, near-circular late-B/early-A (Teff ~9300 K) binary on the Gaia DR4 SB1 orbit: a 25.3 ppt, ~7 h, round-bottomed primary at conjunction A and a 0.72 ppt secondary at phase 0.4795 (conjunction B).

**Evidence.** Light-detail recovery on TESS-SPOC PDCSAP, 8 sectors (s14, s15 30-min; s41, s54, s55 10-min; s75, s81, s82 200-s), 41,202 cadences. Blind BLS (0.7-20 d) top peak 7.9976 d (15.9953 and 3.9988 d are its aliases). 21 primary eclipses timed individually with the folded template: T0 2923.69192 +- 0.00011 BTJD, P 7.9976542 +- 0.0000014 d (error scaled by sqrt(chi2r 2.9)), O-C rms 1.6 min. Consecutive eclipses are equal (s41 cycles -62/-61/-60: 25.19, 25.26, 25.25 ppt; s54-s55 cycles -19 to -13 all 24.8-26.3 ppt); odd/even depths 25.46 +- 0.42 vs 25.43 +- 0.75 ppt and times +0.05 +- 0.46 vs -0.13 +- 0.21 min, and the secondary at phase 0.4795 appears in every sector (0.50-1.01 ppt in a 0.2 d box; 0.72 +- 0.02 ppt combined), so the period is 7.998 d, not 16.0 d. Known recovery: no difference images (TIC contamination ratio 0.22). Search fold (QLP) 7.997668 d, 23.1 ppt.

**Gaia DR4 orbit.** Gaia DR4 SB1 2058865003675261696 (only DR4 orbit row for the source): P 7.99770 +- 0.00090 d (TESS-Gaia -0.05 sigma), e 0.059 +- 0.068, w 266 +- 70 deg, K1 20.8 km/s; primary on conjunction A, dphi +0.014 +- 0.019 (gaiatie_corr; fold MC +0.008 [-0.020, +0.030]); conjunction B predicted at phase 0.483 +- 0.023 after the primary, the secondary is seen at 0.4795.

**Prior evidence.** IJspeert+2021 eb-cat: eclPer 15.99831 d, eclScore 0.848 (local copy). IJspeert+2024 obaf-eb1, score 4: SPOC y2 15.997955, SPOC y4 7.997698, QLP y2 15.999903, QLP y4 7.998250 d. TESS-SPOC TCEs in s41, s54, s55, s75, s81, s82 (DV reports). VSX has only the Gaia DR3 classifier label ACV|roAm|roAp|SXARI. Kostov+2025 table 2 lists two neighbours at 21" and 23" (TIC 275816692, 275816546), not the target. Not in Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 228339, type '*'. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2021 eb-cat 15.99831 d and IJspeert+2024's year-2 periods (15.99795, 15.99990 d) are twice the orbital period: consecutive eclipses are equal, a 0.72 ppt secondary sits at phase 0.4795 of 7.99765 d in every sector, and the Gaia DR4 SB1 period is 7.99770 d.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

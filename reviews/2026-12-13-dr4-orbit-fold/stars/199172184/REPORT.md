# TIC 199172184 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.9651909 +- 1e-06 d, T0 = BTJD 3377.64646; primary 30.8 ppt, 20 events; secondary 18.6 ppt at phase 0.5; sectors 14|41|55|75|82.

**Interpretation.** Detached circular eclipsing binary (late-B/A primary, Teff 10800) on the Gaia DR4 SB1 orbit: 30.8 ppt primary and 18.6 ppt secondary at phase 0.500, both ~4.4 h long. The secondary is deep enough that the companion must be a hot star, though Gaia solved the orbit single-lined.

**Evidence.** Own 15x15 TESScut aperture photometry (23-25 px), 5 sectors s14-s82 (all on silicon). Blind BLS (1-20 d) picks P/2 = 2.98258 d. Per-event depths alternate between 34-36 and 21-22 ppt, so the period is 2x that. Searched over 4-8 d: 5.9652 d. 20 primaries timed: T0 3377.64646 +- 0.00006 BTJD, P 5.9651909 +- 0.0000010 d, O-C rms 0.6 min. At this period odd/even depths are 30.70 +- 0.22 vs 30.56 +- 0.22 ppt, times -0.01 +- 0.25 vs +0.02 +- 0.14 min. Minima against the out-of-eclipse baseline: primary 30.8 +- 0.1 ppt, secondary 18.6 +- 0.1 ppt at phase 0.500 (16.0-17.0 ppt per sector in a 0.1-d box); both FWHM 2.9 h. Difference images were run despite the known status because a capable G 11.93 Gaia source sits 9.5" away (needs 27%) and is also in IJspeert's EB list. s75 and s82 put the deficit 1.32" (1.1 sigma) and 0.47" (1.0 sigma) from the target, and 8.6" (6.7 sigma) and 10.0" (20.6 sigma) from the neighbour: the eclipse is on the target. ASAS-SN on this ephemeris is weak at G 9.7 (V 2 in-eclipse points at -39 ppt; g -37 ppt at 3.0 sigma). Epoch from a symmetric trapezoid fit to the folded primary (the kit template's centring offset was +1.1 min).

**Gaia DR4 orbit.** Gaia DR4 SB1 2056334722476777216: P 5.96485 +- 0.00059 (TESS-Gaia +0.6 sigma), e 0.09 +- 0.05, w 20 +- 36 deg; primary on conjunction A, dphi +0.028 +- 0.015 (omega-T_peri correlated MC, rho +1.00); secondary at 0.500 against conjunction B predicted at 0.525 +- 0.017. The queue's 'conj B' attribution came from its half-period fold, whose t0 was the secondary eclipse.

**Prior evidence.** IJspeert+2024 obaf-eb1 eclipsing-binary candidate, score 4, at the right period. IJspeert also lists the 9.4" neighbour TIC 199172175 (Gaia DR3 2056334718174686720, G 11.9) in obaf-eb1 at P 5.9652-5.9654 (score 2); the difference images show that entry is this star's eclipse blended in. VSX lists the Gaia DR3 source as ACV|roAm|roAp|SXARI (Gaia classifier) and the neighbour as DSCT|GDOR|SXPHE. Not in Prsa+2022, Gaia DR3 VEB, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD TYC 2693-1525-1, type '*'.

**Catalogue corrections.** VSX type ACV|roAm|roAp|SXARI (from Gaia DR3) is wrong: an eclipsing binary (EA), P 5.9651909 d. IJspeert+2024's obaf-eb1 entry for the 9.4" neighbour TIC 199172175 is this star's eclipse blended in; the neighbour is not the eclipser.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

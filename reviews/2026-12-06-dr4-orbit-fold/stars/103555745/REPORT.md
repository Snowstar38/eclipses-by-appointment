# TIC 103555745 (known recovery, not counted)

**Tier:** probable. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.5973464 +- 9e-07 d, T0 = BTJD 3503.79603; primary 13.6 ppt, 22 events; secondary 0.58 ppt at phase 0.571; sectors 9|10|36|63|90|99|100|110.

**Interpretation.** Detached eccentric eclipsing binary on the Gaia DR4 SB1 orbit (13.6 ppt flat-bottomed primary at conjunction A, 0.58 ppt secondary at phase 0.571) inside the 0.1" visual pair B 1158. The depths and the secondary fit an A star with a ~0.6 Rsun companion; Gaia's K1 of 6.3 km/s is too small for that, probably because the blended pair dilutes the RVs.

**Evidence.** Own 15x15 TESScut aperture photometry (23-30 px), 8 sectors s9-s110 (scattered-light ramps in s36 cut), 56,167 cadences. Blind BLS (1-30 d) top peak 7.5974 d (15.19, 3.80 are aliases). 22 primaries timed: T0 3503.79603 +- 0.00011 BTJD, P 7.5973464 +- 0.0000009 d, O-C rms 0.9 min. Odd/even depths 13.66 +- 0.03 vs 13.68 +- 0.04 ppt, times -0.02 +- 0.30 vs +0.01 +- 0.23 min: no doubling. Secondary 0.58 +- 0.01 ppt at phase 0.571, seen in all 8 sectors (0.41-0.76 ppt). Difference images in s10, s36, s63, s90, s100, s110 (2-4 events each): deficit 0.6", 3.8", 1.2", 2.3", 5.7", 2.4" from the target (1.0, 2.2, 0.9, 1.4, 1.7, 1.6 sigma). No Gaia DR3 source within 60" is capable; the nearest to capable, G 13.28 at 41.1" (needs 109%), is excluded at 14-40 sigma in every sector. Second look: TESS-SPOC PDCSAP (s9, s10, s36, s63) folded on this ephemeris: 11 eclipses, depth 14.1 ppt, mean O-C +1.1 min, own P 7.5973434. Gaia DR3 G epoch photometry (65 epochs) is inconclusive: scatter 5.8 ppt, one noisy-flagged point in eclipse.

**Gaia DR4 orbit.** Gaia DR4 SB1 5368031545959405440: P 7.59793 +- 0.00053 (TESS-Gaia -1.1 sigma), e 0.23 +- 0.03, w 315 +- 8 deg; primary on conjunction A, dphi +0.030 +- 0.036; conjunction B predicted at 0.605, secondary observed at 0.571 (about 1 sigma in e cos w). K1 6.3 km/s is in tension with the depths.

**Prior evidence.** IJspeert+2024 (J/A+A/691/A242) obaf-eb1 EB candidate, score 4, P 7.5972 (SPOC y3; 15.19 and 7.574 in other years). VSX lists the Gaia DR3 source as ACV|roAm|roAp|SXARI with no period. Kostov+2025 table 2 lists the neighbour TIC 103555750 (25", Tmag 14.6), likely this star's leaked signal. Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue. SIMBAD HD 91036, type '**'; WDS 10297-4352 (B 1158), 0.1-0.2" pair, mags 9.3/9.6.

**Limitation.** The eclipsing star can't be picked out within the 0.1-0.2" visual pair B 1158 (WDS 10297-4352, delta-m 0.3), which also has no separate Gaia DR3 source. Depth and Gaia K1 apply to the blend.

**Catalogue corrections.** VSX type ACV|roAm|roAp|SXARI (from Gaia DR3 classification) is wrong; it is an eclipsing binary (EA), P 7.5973464 d. IJspeert+2024 SPOC y1 / QLP y3 periods 15.19 d are twice the true period, and QLP y1 7.574 d is wrong.

**Plots:** [diff_s10.png](diff_s10.png) · [diff_s100.png](diff_s100.png) · [diff_s110.png](diff_s110.png) · [diff_s36.png](diff_s36.png) · [diff_s63.png](diff_s63.png) · [diff_s90.png](diff_s90.png) · [fold_tesscut.png](fold_tesscut.png) · [gaia_epoch.png](gaia_epoch.png) · [secondary_tesscut.png](secondary_tesscut.png) · [secondlook_TESS-SPOC.png](secondlook_TESS-SPOC.png)

# TIC 299222138 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 12.761533 +- 6e-06 d, T0 = BTJD 2979.79209; primary 23.5 ppt, 17 events; secondary none ppt at phase -; sectors 15|40|41|53|55|74|80|82.

**Interpretation.** Detached eccentric (e=0.39) double-lined A-type binary seen at one conjunction only: 23.5 ppt primary at Gaia DR4 conjunction B, no eclipse at conjunction A (phase 0.631).

**Evidence.** Own 15x15 TESScut aperture photometry (20-23 px apertures), 8 sectors s15-s82, 49,250 cadences. Blind BLS (1-30 d) top peak 12.7616 d (others are its aliases). 17 primary eclipses fitted individually with the folded template: linear ephemeris T0 2979.79209 +- 0.00009 BTJD, P 12.7615325 +- 0.0000022 d (formal; quoted error inflated to 6e-6 to cover the TESS-SPOC fit 12.7615381 and round-1 QLP 12.761550), O-C rms 0.5 min. Odd/even depths 23.64 +- 0.08 vs 23.46 +- 0.08 ppt (1.6 sigma), odd/even times +0.09 +- 0.24 vs -0.10 +- 0.10 min: no period doubling. No secondary: 0.04 +- 0.02 ppt at the Gaia-predicted conjunction-A phase 0.631, and the best box anywhere is a primary-wing residual. Difference images (PRF-shaped Gaussian fit to out-minus-in, registered on the direct image) in s41, s55, s74, s82, 2 events each: deficit 0.12" (0.4 sigma), 0.06" (0.1 sigma), 0.54" (1.4 sigma), 0.10" (0.2 sigma) from the target. No Gaia DR3 source within 60" is capable (brightest neighbour G 15.56 at 48.6" would need a 1400% dip). Second look: TESS-SPOC PDCSAP (11 sectors) folded on this ephemeris recovers all 21 covered eclipses, depth 23.5 ppt, per-event depth scatter 0.14 ppt, mean O-C -0.27 min.

**Gaia DR4 orbit.** Gaia DR4 SB2 2129450871330733056 (flags 0): P 12.761691 +- 0.000135 (TESS-Gaia -1.2 sigma), e 0.388, w 239.8 deg; primary on conjunction B, dphi +0.0002 +- 0.0006; conjunction A predicted at phase 0.631, no eclipse there.

**Prior evidence.** IJspeert+2024 (J/A+A/691/A242) obaf-eb1 EB candidate, score 4, period 12.7616 d (QLP y4 / SPOC y4). Not in VSX, Prsa+2022, Gaia DR3 VEB, Kostov+2025 (only the 48.6" neighbour TIC 299222160 is listed there), ASAS-SN variables, Schanche+2019, Kepler EB catalogue, SB9, TOI/CTOI, or the paper's catalogue; SIMBAD HD 181277 type '*'.

**Plots:** [diff_s41.png](diff_s41.png) · [diff_s55.png](diff_s55.png) · [diff_s74.png](diff_s74.png) · [diff_s82.png](diff_s82.png) · [fold_tesscut.png](fold_tesscut.png) · [secondlook_TESS-SPOC.png](secondlook_TESS-SPOC.png)

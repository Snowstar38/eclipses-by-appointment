# TIC 92628706 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 18.4051161 +- 3.1e-06 d, T0 = BTJD 3259.74087; primary 293.99 ppt, 7 events; secondary 19.07 ppt at phase 0.63253; sectors 1|28|68|95.

**Interpretation.** Detached, highly eccentric F7V SB2 (Gaia DR4 e 0.495, K1/K2 61.8/62.9 km/s): 294 ppt primary at conjunction A and 19 ppt secondary at conjunction B, phase 0.6325.

**Evidence.** Own aperture photometry from TESScut 15x15 cutouts (sectors 1, 28, 68, 95). The blind BLS (0.5-30 d) ranks 9.2026 d first and 18.4042 d second; the 9.2 d alias puts every other event on an empty window (-0.11 ppt at phase 0.5 of 18.4 d), so 7 timed primary events in 4 sectors give P 18.405116 +- 0.000003 d (rms O-C 0.5 min), depth 294.0 +- 0.2 ppt (T14 4.3 h), odd/even 294.4 +- 0.3 vs 293.3 +- 0.3 ppt with within-sector pairs agreeing to -3.5, +0.3, +0.2 ppt (the 2.7 sigma fixed-shape difference follows the per-sector drift 298 -> 292 ppt), odd-even timing +0.4 min; secondary 19.07 +- 0.05 ppt, T14 6.0 h, at phase 0.63253 +- 0.00001. Difference images (Gaussian fit to the deficit, offsets from the fitted direct image) in 3 sectors put the deficit 1.2" (1.0 sigma, s1), 2.9" (2.5 sigma, s28) and 1.1" (0.9 sigma, s95) from the target; none of the 5 Gaia DR3 sources within 60" is capable (the brightest, G 16.4 at 56", would need >100%). Second look: SPOC 2-min PDCSAP (s1, 28, 68, 95) folded on this ephemeris gives 302.6 +- 0.1 ppt, 6 events 301.8-303.2 ppt, and the secondary at phase 0.6325, 23.1 +- 0.2 ppt.

**Gaia DR4 orbit.** SB2 P 18.405140 +- 0.000171 (TESS -0.1 sigma); primary at conjunction A, dphi -0.0003; secondary at phase 0.63253 vs predicted conjunction B 0.6350 (-1.1 h, within the soft e/omega errors)

**Prior evidence.** Prsa+2022 TESS-EBs (P 18.4050167 d, morph 0.032, primary only) and IJspeert+2024 OBAF EB catalogue list TIC 92628706. Not in VSX, Gaia DR3 VEB, Kostov+2025 t3/t4, ASAS-SN variables, Schanche+2019 or ExoFOP TOI/CTOI; SIMBAD HD 200187, SB*, F7V. The paper's repo excluded it as a known catalogue identity (period-free all-parent-dispositions: historical_identity_exclusion) and its Gaia rows carry a DR3 SB2 period of 27.062577 d; not in accepted-systems.csv.

**Catalogue corrections.** Gaia DR3 SB2 orbit period 27.062577 d (as carried in the paper's Gaia rows) wrong; true 18.405116 d (Gaia DR4 18.405140). Prsa+2022 lists no secondary; secondary at phase 0.6325, 19 ppt.

**Plots:** [diff_s01.png](diff_s01.png) · [diff_s28.png](diff_s28.png) · [diff_s95.png](diff_s95.png) · [fold.png](fold.png) · [second.png](second.png)

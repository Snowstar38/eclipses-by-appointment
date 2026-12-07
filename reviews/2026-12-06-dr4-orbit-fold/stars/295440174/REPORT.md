# TIC 295440174 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.1279713 +- 4.8e-06 d, T0 = BTJD 3001.94968; primary 11.8 ppt, 26 events; secondary 0.3 ppt at phase 0.4475; sectors 9|10|35|36|62|63|89|90.

**Interpretation.** Eclipsing binary, not a planet: HD 81261 (A0V(m), Teff ~9500 K) eclipsed by an M dwarf (Gaia DR4 SB1 K1 15.3 km/s -> m2 ~0.23 Msun for M1 ~2.2 Msun) in a 7.128 d orbit with e ~0.1; the 0.3 ppt secondary at phase 0.4475 is the expected M-dwarf/A-star surface-brightness ratio and sits where Gaia's e, omega put it.

**Evidence.** Own TESScut 15x15 aperture photometry (r=2.5 px) in 8 sectors (9, 10, 35, 36, 62, 63, 89, 90): blind BLS top peak 7.12776 d; 26 eclipse times give P 7.1279713(48) d, O-C rms 2.0 min; odd/even Gaussian depths 14.14+/-0.04 / 14.18+/-0.05 ppt, 2P-fold box 11.75/11.72 ppt; secondary 0.28-0.30 ppt at phase 0.444-0.4475 (none at 0.5), so P is not 2P. Difference images (pixel-integrated Gaussian fits) in s9 (3 events), s36, s63, s90 (4 each): deficit 1.2", 0.2", 0.6", 0.3" from the fitted target (<=1.5 sigma). No Gaia DR3 source within 60" is capable (brightest other, G 14.49 at 49.5", would need 263%; G 15.06 at 7.3" would need ~450%); five capable stars at 76-110" (G 11.5-12.9) lie 76-111" from the deficit (>95 sigma). Second look: SPOC 2-min PDCSAP s35, 36, 62, 63, 89, 90 and TESS-SPOC s9 fold on the ephemeris with 11.2-12.0 ppt box depths and the secondary present at 0.4475 in all seven (0.14-0.48 ppt).

**Gaia DR4 orbit.** Primary on conjunction A, dphi -0.0045 (MC [-0.031, +0.019]); secondary on conjunction B +0.0031; P_TESS 0.0 sigma from Gaia 7.127979(128); observed secondary 0.4475 vs predicted 0.440 (round 1).

**Prior evidence.** IJspeert+2024 OBAF eclipsing-binary candidate (J/A+A/691/A242, score 4; SPOC/QLP periods 14.257 and 7.1278 d); ExoFOP CTOI 295440174.01 (PC, 2025-04-24, from TCE, P 7.12829 d, 12.4 mmag). Not in VSX at the target, Prsa+2022, Gaia DR3 VEB, ASAS-SN, Kostov+2025 or the EBA catalogue.

**Catalogue corrections.** CTOI 295440174.01 is an eclipsing binary (secondary eclipse, 15 km/s SB1 orbit), not a planet candidate. Round 1 missed the IJspeert+2024 listing.

**Plots:** [diff_s09.png](diff_s09.png) · [diff_s36.png](diff_s36.png) · [diff_s63.png](diff_s63.png) · [diff_s90.png](diff_s90.png) · [fold.png](fold.png) · [secondlook.png](secondlook.png)

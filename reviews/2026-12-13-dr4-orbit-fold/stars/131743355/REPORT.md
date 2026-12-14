# TIC 131743355 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 6.5604266 +- 1.4e-06 d, T0 = BTJD 3199.69133; primary 4.0 ppt, 17 events; no secondary measured; sectors 34|35|61|62|88|109.

**Interpretation.** Known grazing eclipsing binary: an A0/1V star on the Gaia DR4 SB1 orbit (K1 47.4 km/s, f(M) 0.072 Msun, so the companion is a star of >~0.7 Msun) shows a 4.0 ppt, ~1.5 h V-shaped eclipse at conjunction A and no secondary. The eclipse belongs to this orbit: same period (+1.8 sigma) and on conjunction A at 1.5 sigma with the full DR4 covariance.

**Evidence.** Known recovery, light detail. SPOC 2-min PDCSAP s34/s35/s61/s62/s88/s109 (100,781 cadences), run through the kit's pipeline-LC analysis: blind BLS (0.6-30 d) top peak 6.56043 d (13.121, 19.681, 3.280 d are aliases); 17 eclipses timed with the folded template, T0 3199.69133 +- 0.00016 BTJD, P 6.5604266 +- 0.0000014 d, O-C rms 0.9 min. Odd/even depths 3.87 +- 0.10 vs 4.01 +- 0.06 ppt (1.2 sigma); no secondary (best box 0.15 ppt at phase 0.654, snr 3, i.e. none; nothing at Gaia's conjunction B, phase 0.509). V-shaped, flat out of eclipse. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 5537419940819841664: P 6.560254 +- 0.000094 d (TESS - Gaia +1.8 sigma), e 0.036 +- 0.008, omega 54.8 deg; eclipse on conjunction A, dphi +0.0038 +- 0.0026 (1.5 sigma, full DR4 covariance, TESS ephemeris projected to Gaia's T_p); conjunction B at phase 0.509, no eclipse there. The stars.json mcconj 2.9 sigma used the search's ephemeris. A second DR4 row for the source (OrbitalAlternative, P 6.55877 d) is not the folded one.

**Prior evidence.** IJspeert+2024 obaf-eb1 (score 4; SPOC y1 19.67995, SPOC y3 13.12003, QLP y1 45.92197, QLP y3 13.11843 d, all multiples of 6.5604 d). ExoFOP TOI-583.01, TFOPWG PC, P 6.5604227 d, comment 'v-shaped'; SPOC TCEs (55 DV products); SIMBAD HD 64805 (A0/1V), 9 references including the TESS Triple-9 planet-candidate catalogue (2022MNRAS.513..102C). Not in VSX (the two VSX entries within 60" are other stars: a DSCT|GDOR|SXPHE at 28.6", G 14.3, and an S at 46.6"), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, or the paper's catalogue (none within 5"; git grep finds the TIC only in copied TOI lists). All queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's obaf-eb1 periods (13.12, 19.68, 45.92 d) are 2, 3 and 7 times the true period 6.5604266 d. TOI-583.01 (TFOPWG PC) is a grazing stellar eclipsing binary on the Gaia DR4 SB1 orbit, not a planet candidate.

**Plots:** [fold_SPOC.png](fold_SPOC.png)

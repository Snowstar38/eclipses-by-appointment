# TIC 392488783 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.9412526 +- 6e-07 d, T0 = BTJD 2911.7783; primary 13.5 ppt, 20 events; secondary 1.1 ppt at phase 0.502; sectors 19|59|73.

**Interpretation.** Known detached eclipsing binary on the Gaia DR4 SB1 orbit: 13.5 ppt primary at conjunction A, 1.1 ppt secondary at phase 0.502, mild out-of-eclipse wave. The eclipses belong to this orbit: same period (-0.2 sigma); the 2.7 sigma primary offset from conjunction A is what Gaia's marginal eccentricity (0.015 +- 0.008) does to the predicted conjunctions, since the observed secondary at 0.502 says the orbit is circular.

**Evidence.** Known recovery, light detail. TESS-SPOC PDCSAP s19/s59/s73 (18,072 cadences) through the kit's pipeline-LC analysis: blind BLS (0.6-30 d) top peak 2.94124 d (1.4706 and 5.8825 d aliases); 20 eclipses timed, T0 2911.77830 +- 0.00010 BTJD, P 2.9412526 +- 0.0000006 d, O-C rms 0.68 min. Odd/even depths 13.56 +- 0.06 vs 13.50 +- 0.06 ppt; secondary 1.13 ppt at phase 0.502 (snr 9 against the phase-scan spread), so P is not doubled and the secondary is a different, shallower eclipse. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 488216324179547008 (single DR4 solution): P 2.9412565 +- 0.0000225 d (TESS - Gaia -0.2 sigma), e 0.015 +- 0.008, omega 170 +- 25 deg; primary on conjunction A, dphi -0.0068 +- 0.0025 (2.7 sigma, full DR4 covariance); Gaia's conjunctions are 0.490 apart because of its e cos(omega) = -0.015, but the observed secondary is at 0.502; the primary's offset from the mean of the two predicted conjunctions is ~+0.002, so for a circular orbit it lies on the conjunction.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2 (SPOC y2 2.9395951 d, QLP y2 5.8826661 d). SPOC/TESS-SPOC TCEs (18 DV products). SIMBAD BD+64 403 (F8), type '*', 2 references (stellar-diameter catalogues). Not in VSX (60"), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5"; no git-grep hit). All queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's QLP y2 period 5.88267 d is twice the true period; their SPOC y2 period 2.93960 d is 0.0017 d short. True P 2.9412526 d, with a 1.1 ppt secondary at phase 0.502.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

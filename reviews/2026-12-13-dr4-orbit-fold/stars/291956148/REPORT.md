# TIC 291956148 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 11.771167 +- 4e-05 d, T0 = BTJD 2886.78257; primary 55.9 ppt, 4 events; secondary 10.0 ppt at phase 0.344; sectors 18|58|85.

**Interpretation.** Known detached eccentric (e = 0.24) Am-star eclipsing binary on the Gaia DR4 SB1 orbit: 56 ppt, ~11 h primary at conjunction A and a flat-bottomed (total) 10 ppt secondary at phase 0.344, where Gaia's conjunction B falls (0.352). The eclipses belong to this orbit.

**Evidence.** Known recovery, light detail. TESS-SPOC PDCSAP s18/s58/s85 (19,516 cadences) through the kit's pipeline-LC analysis: blind BLS (0.6-30 d) top peak 11.77115 d; 4 primaries timed, T0 2886.78257 +- 0.00027 BTJD, P 11.771167 +- 0.000040 d (chi2r 22, O-C rms 6 min; the 30-min s18 event and segment-edge systematics dominate). Odd/even depths 56.2 vs 56.2 ppt. Secondary 10.0 ppt, flat-bottomed, ~12 h, at phase 0.344 (snr 58). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 345924813575458944 (single DR4 solution): P 11.77059 +- 0.00037 d (TESS - Gaia +1.6 sigma), e 0.238 +- 0.013, omega 161.0 +- 1.4 deg; primary on conjunction A, dphi +0.0057 +- 0.0031 (1.8 sigma, full DR4 covariance); conjunction B predicted at phase 0.352 after the primary, secondary observed at 0.344. The stars.json mcconj 2.9 sigma used the search's ephemeris.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2 (SPOC y2 3.9530876 d, QLP y2 11.8853232 d). TESS-SPOC TCEs (12 DV products). SIMBAD BD+41 387, type Pe*, spectral type kA3hA5mA8 (Am), 3 references (diameter catalogues, a CP1/CP2 classification). VSX has only ZTF J020032.07+421936.3 (EW, 0.9137 d) at 45.7", a different star. Not in Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue (none within 5"; no git-grep hit). All queries answered.

**Catalogue corrections.** IJspeert+2024's periods 3.95309 d (SPOC y2) and 11.88532 d (QLP y2) are wrong; true P 11.771167 d, eccentric, secondary at phase 0.344.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

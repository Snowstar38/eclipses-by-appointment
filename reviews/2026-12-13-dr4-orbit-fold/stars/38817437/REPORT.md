# TIC 38817437 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.9192276 +- 1e-06 d, T0 = BTJD 3757.29521; primary 22.2 ppt, 10 events; secondary 1.3 ppt at phase 0.5; sectors 51|91.

**Interpretation.** Known detached eclipsing binary on the Gaia DR4 SB1 orbit: 22 ppt, ~1.7 h primary at conjunction A and a 1.3 ppt secondary at phase 0.500. The eclipse belongs to this orbit (period -1.1 sigma; the 2.6 sigma offset from conjunction A is Gaia's marginal eccentricity, as the secondary at 0.500 shows). The star has a comoving G 8.25 companion 31" away (Gaia DR3 6334788968727757824, same parallax and proper motion), the source of the TIC contamination ratio 2.06.

**Evidence.** Known recovery, light detail. QLP SAP s51/s91 (7,772 cadences; TESS-SPOC has s51 only, too few points for the timing step) through the kit's pipeline-LC analysis: blind BLS (0.6-30 d) top peak 1.91921 d (0.9596 and 3.8384 d aliases); 10 eclipses timed, T0 3757.29521 +- 0.00009 BTJD, P 1.9192276 +- 0.0000010 d, O-C rms 0.41 min. Odd/even depths 22.1 +- 0.3 vs 22.2 +- 0.2 ppt; secondary 1.3 ppt at phase 0.500 (snr 7). Because the 31" comoving G 8.25 companion could make the dip by flux alone (needs 2.8%), difference images were run on own TESScut cutouts (both on silicon) with this ephemeris: s51 0.24" (0.3 sigma, 5 events) and s91 1.12" (1.2 sigma, 10 events) from the target, and 31.2" / 31.7" (46 / 34 formal sigma) from the companion: the dip is on the target.

**Gaia DR4 orbit.** Gaia DR4 SB1 6334789037447236096: P 1.9192395 +- 0.0000108 d (TESS - Gaia -1.1 sigma), e 0.019 +- 0.008, omega 192 +- 22 deg; primary on conjunction A, dphi -0.0072 +- 0.0028 (2.6 sigma, full DR4 covariance); Gaia's e cos(omega) = -0.018 puts conjunction B 0.4885 after A, while the secondary is at 0.500, so the orbit is circular and the primary lies ~0.002 from the mean of the two predicted conjunctions. A second DR4 row (OrbitalAlternative, P 1.919122 d) is not the folded one.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 1 (SPOC y4 1.9190921 d; QLP y4 15.354 d with score 0). No SPOC/TESS-SPOC TCE found (dvcheck: 0 DV products). SIMBAD BD-04 3827 (HIP 74353, G0), type '*', 20 references, none on variability (Hipparcos, RAVE, uvby, comoving-pair and wide-binary papers). Not in VSX (60"), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue (none within 5"; no git-grep hit). All queries answered.

**Catalogue corrections.** IJspeert+2024's QLP y4 period 15.354 d (score 0) is wrong; true P 1.9192276 d (their SPOC y4 1.919092 d is close).

**Plots:** [fold_QLP.png](fold_QLP.png)

# TIC 266395331 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.2395557 +- 2.5e-06 d, T0 = BTJD 3009.58933; primary 11.9 ppt, 13 events; secondary 0.24 ppt at phase 0.5; sectors 19|59|86.

**Interpretation.** Known detached A-type eclipsing binary on the Gaia DR4 SB1 orbit (e 0.050 +- 0.018): an 11.9 ppt, ~5 h U-shaped primary at conjunction A and a 0.24 ppt secondary at phase 0.50. The same light curve carries a second, unrelated eclipse signal, P 3.04897 d, 7 ppt V-shaped primaries (~2.5 h) and ~3 ppt at phase 0.5, in all three sectors; a TESScut difference image (s59) puts it on the target too (0.45", 1.2 sigma; the two capable Gaia sources, at 17" and 50", excluded at 30 and 84 sigma), so HD 25319 is probably a 2+2 quadruple.

**Evidence.** Light check on QLP SAP_FLUX, sectors 19, 59, 86 (17,310 cadences). Blind BLS (0.7-30 d) top peak 5.2396 d (2.6198 and 10.4791 are its aliases). 13 primaries timed with the recentred template: T0 3009.58933 +- 0.00029 BTJD, P 5.2395557 +- 0.0000025 d (timing errors floored at half their median), O-C rms 1.9 min. Odd/even depths 11.65 +- 0.20 vs 11.92 +- 0.12 ppt: no period doubling, and the SB1 orbit fixes P. Secondary 0.24 +- 0.025 ppt at phase 0.50 (0.15-0.2 d boxes, after masking the 3.049 d signal's eclipses); the kit's free search was captured by that second signal (0.774). Difference images were not needed (known recovery) but s59 and s86 put the 5.24 d eclipse 1.5" (2.8 sigma) and 0.6" (0.8 sigma) from the target.

**Gaia DR4 orbit.** Gaia DR4 SB1 247158570267760512 (only DR4 solution for the source): P 5.239694 +- 0.000106 d (TESS-Gaia -1.30 sigma), e 0.050 +- 0.018, w 109 +- 19 deg, K1 16.2 km/s. Primary on conjunction A, dphi -0.012, MC through the full DR4 covariance median -0.011 [-0.015, -0.007] (3.0 sigma, but inside the eclipse half-duration of 0.017 phase); the fold's mcconj -0.016 [-0.021, +0.979] (p 0.32). Conjunction B predicted 0.502 +- 0.006 after the primary; secondary observed at 0.50.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2: per pipeline-year periods SPOC y2 5.236609, QLP y2 5.243515 d. Not in VSX (only ASASSN-V J040327.34+483330.6, an SR variable 50" away), IJspeert+2021 eb-cat, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 tables 2-4, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, Giacalone+2025, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 25319, A5, type '*', 8 references; one is Jordi+1997 (uvby photometry of eclipsing binaries), whose table does not list HD 25319 (it is probably a comparison star for IQ Per, 0.7 deg away). All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's SPOC y2 period 5.236609 d is 0.0029 d short and QLP y2 5.243515 d 0.0040 d long; P 5.2395557 +- 0.0000025 d. Not catalogued anywhere checked: a second eclipsing signal at P 3.04897 d on the same star.

**Plots:** [fold_QLP.png](fold_QLP.png)

# TIC 302872137 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 16.917687 +- 2e-06 d, T0 = BTJD 2592.61122; primary 165.3 ppt, 4 events; secondary 17.7 ppt at phase 0.5001; sectors 6|33|87.

**Interpretation.** Known detached eclipsing binary with an A0 primary on the Gaia DR4 AstroSpectroSB1 orbit: a 165 ppt, ~8 h primary at conjunction A and a flat-bottomed (total) 17.7 ppt secondary at phase 0.5001; circular, flat out of eclipse.

**Evidence.** Known recovery, light detail: QLP SAP_FLUX s6/33/87 (run_star_lc.py). Blind BLS (0.7-30 d) top peak 16.9177 d (8.4588 is P/2). 4 primaries timed (s6, two in s33, s87): T0 2592.61122 +- 0.00003 BTJD, P 16.9176873 +- 0.0000006 d (formal; quoted error inflated to 2e-6), O-C rms 0.05 min; the s33 pair (16.918 d) and Gaia's period (+-0.005 d over 43 cycles) fix the cycle count. Secondary centred at phase 0.5001, 17.7 ppt, flat-bottomed; primary and secondary depths differ, so P is not 8.46 d. No difference images or second look (not required for a recovery). TIC contamination ratio 0.05.

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 3330712675232520064 (one solution): P 16.91417 +- 0.00509 (TESS-Gaia +0.69 sigma), e 0.033 +- 0.071, K1 30.0 km/s; primary on conjunction A, dphi +0.010 +- 0.013 (gaiatie_corr); conjunction B predicted at phase 0.496, secondary observed at 0.5001.

**Prior evidence.** IJspeert+2021 eb-cat: no period (eclPer -1), eclScore 0.93. IJspeert+2024 obaf-eb1: SPOC year-3 8.46063 d and QLP year-3 8.46121 d (half the true period), score 4. No TCE. Not in VSX, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 43874 (A0), type '*', 5 references including IJspeert+2021. All cone queries answered.

**Limitation.** Known recovery: light-detail check only (no difference images).

**Catalogue corrections.** IJspeert+2024 obaf-eb1 period 8.461 d is half the true 16.917687 d; IJspeert+2021 gives no period.

**Plots:** [fold_QLP.png](fold_QLP.png)

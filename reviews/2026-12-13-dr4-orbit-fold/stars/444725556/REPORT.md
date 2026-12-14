# TIC 444725556 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.8400661 +- 1.1e-06 d, T0 = BTJD 3350.80849; primary 98.0 ppt, 7 events; no secondary measured; sectors 58|78|85|86.

**Interpretation.** Known eccentric (e 0.49) double-lined eclipsing binary (Gaia DR4 SB2, M sin^3 i 1.81 and 1.06 Msun): a single 98 ppt, ~4.5 h eclipse per orbit at conjunction B, near periastron; no secondary at conjunction A (near apastron).

**Evidence.** TESS-SPOC PDCSAP s58, s78, s85, s86 (30,908 cadences), own detrending. Blind BLS (0.6-30 d) top peak 7.8402 d (15.6800 d next). 7 primaries: P 7.8400661 +- 0.0000011 d, T0 3350.80849 BTJD, O-C rms 0.37 min, 98 ppt; odd/even 98.9 +- 1.2 vs 98.4 +- 0.2 ppt, so the period is 7.84 d, not IJspeert's 15.68 d. No secondary: the free search's best (0.34 ppt at phase 0.166) comes from one sector, and a 2.4 h box at Gaia's conjunction A (phase 0.366) fits -0.16 +- 0.03 ppt. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB2 513020791111192704: P 7.840488 +- 0.000163 d (TESS-Gaia -2.6 sigma; |1/P_G - 1/P_T| 7e-6 /d, not the 1/63 d alias), e 0.494 +- 0.010, w 292.6 +- 1.3 deg, K1/K2 64.9/110.3 km/s, RUWE 1.73. Eclipse on conjunction B, dphi -0.0004 +- 0.0012 (gaiatie_corr, full covariance at the Gaia epoch); conjunction A at phase 0.366, no eclipse. The stars.json MC-inconsistency came from carrying Gaia's long period over 110 cycles. One DR4 solution.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2, at QLP year-2/year-4 periods 15.67993 / 15.68256 d (twice the true period). TESS-SPOC threshold-crossing events with DV reports in s58, s78, s85, s86. Not in VSX (only a YSO at 29"), Prsa+2022, Kostov+2025 tables 2-4, WDS, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, IJspeert+2021 eb-cat, TOI/CTOI or the paper's accepted systems (none within 5", no git grep hit). SIMBAD BD+64 215, B5, type '*'.

**Limitation.** Known recovery, light check only: no difference images or second look.

**Catalogue corrections.** IJspeert+2024's periods (15.680 / 15.683 d) are twice the true 7.8400661 d.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

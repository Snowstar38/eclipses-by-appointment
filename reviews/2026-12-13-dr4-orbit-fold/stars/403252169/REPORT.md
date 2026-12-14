# TIC 403252169 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.787733 +- 3e-06 d, T0 = BTJD 3194.22754; primary 159.1 ppt, 17 events; secondary 7.4 ppt at phase 0.504; sectors 14|40|54|80|81.

**Interpretation.** Known detached eclipsing binary with an A0 primary on the Gaia DR4 SB1 orbit: a 159 ppt, ~6.5 h primary at conjunction A and a flat-bottomed (total) 7.4 ppt secondary at phase 0.504, flat out of eclipse.

**Evidence.** Known recovery, light detail: QLP SAP_FLUX s14/40/54/80/81 (run_star_lc.py). Blind BLS (0.7-30 d) top peak 4.7877 d (9.5755 and 2.3938 are aliases). 17 eclipses timed: T0 3194.22754 +- 0.00025 BTJD, P 4.7877330 +- 0.0000023 d, O-C rms 1.8 min. Odd/even depths 158.8 +- 0.5 vs 159.3 +- 0.5 ppt. Secondary centred at phase 0.5040 (mirror-symmetry centre of the folded dip), 7.4 +- 0.04 ppt in a 0.08 d box, flat-bottomed. No difference images or second look (not required for a recovery). TIC contamination ratio 0.

**Gaia DR4 orbit.** Gaia DR4 SB1 2023476195457529984 (one solution): P 4.787411 +- 0.000494 (TESS-Gaia +0.65 sigma), e 0.035 +- 0.081, K1 31.1 km/s; primary on conjunction A, dphi -0.021 +- 0.022 (gaiatie_corr, full covariance); conjunction B predicted at phase 0.499, secondary observed at 0.504.

**Prior evidence.** IJspeert+2021 eb-cat: eclPer 4.78691 d, eclScore 0.94, primary depth 0.124. IJspeert+2024 obaf-eb1: QLP year-2 period 4.78914 d and year-4 9.57565 d (score 2). TESS-SPOC TCEs in s80 and s81. Not in VSX, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). SIMBAD HD 179986 (A0), type '*', 7 references including IJspeert+2021. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Known recovery: light-detail check only (no difference images).

**Catalogue corrections.** IJspeert+2021 eclPer 4.78691 d is 0.00082 d short of the TESS 4.787733 d; IJspeert+2024 QLP year-2 4.78914 d is 0.0014 d long and year-4 9.5756 d is 2P.

**Plots:** [fold_QLP.png](fold_QLP.png)

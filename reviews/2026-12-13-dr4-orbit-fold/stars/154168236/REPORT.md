# TIC 154168236 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.249925 +- 8e-06 d, T0 = BTJD 2103.03672; primary 3.5 ppt, 18 events; no secondary measured; sectors 7|8|34|88.

**Interpretation.** Known eclipsing binary with a B9 giant primary on the Gaia DR4 SB1 orbit (e 0.20): a V-shaped 3.5 ppt, ~3.5 h primary at conjunction A, right at periastron; no secondary. The dip is far narrower than a periastron heartbeat on this orbit would be.

**Evidence.** Known recovery, light detail: QLP SAP_FLUX s7/8/34/88 (run_star_lc.py). Blind BLS (0.7-30 d) top peak 4.2499 d (2.1249 and 8.4999 are aliases). 18 eclipses timed: T0 2103.03672 +- 0.00151 BTJD, P 4.2499248 +- 0.0000074 d, O-C rms 9.4 min (shallow dip). Odd/even depths 3.24 +- 0.09 vs 3.24 +- 0.10 ppt. No secondary: 0.08 +- 0.03 ppt at Gaia's conjunction-B phase 0.4935 (0.1 d box) and at most 0.14 ppt within +-0.03 of it; the free search's best (phase 0.076) is at snr 4. A ~1 ppt wave sits out of eclipse. No difference images or second look (not required for a recovery). TIC contamination ratio 0.11.

**Gaia DR4 orbit.** Gaia DR4 SB1 5697926064125130880 (one solution): P 4.249855 +- 0.000442 (TESS-Gaia +0.16 sigma), e 0.201 +- 0.085, w 97 +- 26 deg, K1 12.6 km/s; primary on conjunction A, dphi -0.010 +- 0.022 (gaiatie_corr); conjunction B at phase 0.4935, no eclipse there.

**Prior evidence.** IJspeert+2021 eb-cat: eclPer 4.24696 d, eclScore 0.44, primary depth 0.0027. IJspeert+2024 obaf-eb1: SPOC year-1 8.49955 d, SPOC year-3 4.25047 d, QLP year-1 8.50046 d, QLP year-3 8.50217 d (score 4). No TCE. Not in VSX (only a 55" ROT star), Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 67332 (B9III), type '*', 6 references including IJspeert+2021. All cone queries answered.

**Limitation.** Known recovery: light-detail check only (no difference images).

**Catalogue corrections.** IJspeert+2021 eclPer 4.24696 d is 0.0030 d short of the TESS 4.249925 d; IJspeert+2024 lists 8.50 d (2P) in three of its four light curves.

**Plots:** [fold_QLP.png](fold_QLP.png)

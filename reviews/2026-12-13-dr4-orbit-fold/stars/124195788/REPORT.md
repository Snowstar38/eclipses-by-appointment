# TIC 124195788 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.9085058 +- 7e-07 d, T0 = BTJD 2677.76911; primary 29.3 ppt, 16 events; secondary 9.8 ppt at phase 0.5162; sectors 6|33|87.

**Interpretation.** Slightly eccentric late-B binary with two discrete eclipses on a ~16 ppt ellipsoidal wave: 29 ppt primary at Gaia DR4 conjunction A, 9.8 ppt secondary at phase 0.5162 (e cos w ~0.025).

**Evidence.** Known recovery, light detail. Own 15x15 TESScut aperture photometry (22-25 px), s6, s33, s87, 13,801 cadences (s7 and s111 are off the science pixels). Blind BLS (0.5-20 d) top peak 3.9085 d (1.9543 = P/2). Divided by a per-segment polynomial plus four orbital harmonics fitted out of eclipse (oot rms 0.51 ppt). 16 primaries timed: T0 2677.76911 +- 0.00008 BTJD, P 3.9085058 +- 0.0000004 d (chi2r 1.7), O-C rms 0.52 min; 16 secondaries give P 3.9085065 +- 0.0000009 (0.7 sigma). Odd/even depths 29.32 +- 0.07 vs 29.37 +- 0.07 ppt, times +0.08 +- 0.12 vs -0.09 +- 0.24 min. Secondary 9.8 ppt at phase 0.51621 +- 0.00006, the same in all sectors. No difference images or second look (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 3100729584695916160: P 3.9084241 +- 0.0001186 d (TESS-Gaia +0.7 sigma), e 0.103 +- 0.065, w 339 +- 43 deg, K1 51.0 km/s. Primary on conjunction A, dphi +0.025 +- 0.025 (Monte Carlo through the DR4 covariance, corr(w,Tp) +0.998, TESS period; the kit's uncorrelated MC gives +-0.18). Conjunction B predicted at 0.561 (-0.046/+0.010) from A; secondary observed at 0.516.

**Prior evidence.** IJspeert+2021 EB table: eclPer 3.91213 d, score 0.48, primary 18 ppt, secondary 6.3 ppt (cited by SIMBAD, 2021A&A...652A.120I). IJspeert+2024 obaf-eb1 (and tessobaf), score 2: P 3.912146 (QLP y1), 3.912582 d (QLP y3). Kostov+2025 table 2 lists only the 29.0" neighbour TIC 124195783 (Tmag 14.1); VSX only ZTF J065607.75-070659.8 (BY, r~15.3) at 29.2". Not in Prsa+2022. Not in Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). Cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu). SIMBAD HD 51194, B9II/III, type '*', 6 references.

**Limitation.** Known recovery, light detail only (no difference images or second look).

**Catalogue corrections.** IJspeert+2021 (3.91213 d) and IJspeert+2024 (3.91215, 3.91258 d) periods are 0.0036-0.0041 d long; the eclipses give 3.9085058 d.

**Plots:** [fold_full.png](fold_full.png) · [fold_tesscut.png](fold_tesscut.png)

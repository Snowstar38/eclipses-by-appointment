# TIC 316284935 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 9.6027436 +- 1.35e-05 d, T0 = BTJD 3671.2134; primary 29.0 ppt, 6 events; secondary 3.0 ppt at phase 0.5049; sectors 11|65|99.

**Interpretation.** Known detached eclipsing binary on the Gaia DR4 SB1 orbit. Primary eclipse at conjunction A, shallow secondary at phase 0.505. The host is a magnetic Si Ap star whose 3.28 d rotational modulation (about 2.5% in QLP SAP) sits under the eclipses.

**Evidence.** Pipeline light-curve fold (known recovery): QLP SAP_FLUX, s11 (30 min), s65 (200 s), s99 (600 s), 18,249 cadences, 1 d running-median detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 9.6027 d (19.2054 and 4.8014 are its aliases). 6 eclipses timed with the folded template: T0 3671.21340 +- 0.00086 BTJD, P 9.6027436 +- 0.0000135 d (error scaled by sqrt(chi2r 31)), O-C rms 6.7 min (the two 30-min s11 events scatter most). Adding the frozen-barycentre QLP sectors 100-101 (10 events) gives P 9.6027583 +- 0.0000096 d, the same within 1 sigma. Odd/even depths 28.7 +- 0.9 vs 27.8 +- 2.0 ppt. Secondary at phase 0.5049 (68 min after half), 3.0 ppt box (3.9 ppt template), free-search snr 6. QLP SAP depth varies by sector (about 34, 31 and 25-28 ppt in s11, s65, s99), so 29 ppt is a fold average. Second reduction: TESS-SPOC s65 PDCSAP folded on this ephemeris: 3 eclipses, 33.8 ppt, mean O-C +2.2 +- 0.6 min. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 5864956895656088448 (only row for the source): P 9.602654 +- 0.002839 d (TESS-Gaia +0.03 sigma), e 0.034 +- 0.091, w 59 +- 138 deg; primary on conjunction A, dphi +0.0135 +- 0.025 (gaiatie_corr full-covariance MC, 0.5 sigma); conjunction B predicted 0.498 +- 0.028 after the primary, secondary observed at 0.505. A moderate tie: the near-circular orbit's w is unconstrained, so it rests on the 0.03% period match and the +-0.025 conjunction phase.

**Prior evidence.** IJspeert+2021 eb-cat: TIC 316284935, eclPer 9.61985 d, eclScore 0.638. IJspeert+2024 obaf-eb1: PerQLPy1 9.619846 d, t0 1606.619, score 1. VSX: HD 117692 type ACV, P 3.2798 d (Si Ap star; no eclipse type). ASAS-SN variables (II/366): VAR, P 765.5 d, at 1.7". TESS-SPOC s65 DV reports (a TCE). SIMBAD HD 117692, type a2*, B9/A0II(pSi), 11 references incl. IJspeert+2021. Not in Prsa+2022, Gaia DR3 VEB, Kostov+2025, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2021 and IJspeert+2024 give 9.61985 d, 0.18% long; the eclipse period is 9.6027436 d. VSX lists HD 117692 only as ACV (3.2798 d); the 9.6027 d eclipses (EA) are not in VSX.

**Plots:** [fold_QLP_5sectors.png](fold_QLP_5sectors.png) · [fold_QLP_s11-65-99.png](fold_QLP_s11-65-99.png)

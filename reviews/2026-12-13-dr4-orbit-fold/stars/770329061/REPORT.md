# TIC 770329061 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 12.7542894 +- 1.36e-05 d, T0 = BTJD 3131.05367; primary 95.8 ppt, 6 events; secondary 12.4 ppt at phase 0.4994; sectors 34|35|88.

**Interpretation.** Known detached eclipsing binary in the 2.2" visual pair HD 63602 AB (JSP 190; common parallax 1.33/1.31 mas and proper motion). The Gaia DR4 SB1 orbit of component B (12.7566 d) matches the eclipse period and puts the primary on its conjunction A and the secondary on conjunction B; A (Gaia DR3 5538792401904196480, G 8.81) has no DR4 orbit. So the eclipsing binary is HD 63602 B. The 95.8 ppt depth is in the blended A+B light, about 250 ppt of B's own light (B is 38% of the G-band flux).

**Evidence.** Pipeline light-curve fold (known recovery): QLP SAP_FLUX for TIC 770329061, s34, s35 (600 s), s88 (200 s), 16,432 cadences, 1 d detrend with eclipses masked. TESS cannot resolve the 2.2" pair; every TESS reduction holds both stars. Blind BLS (0.7-30 d) top peak 12.7542 d (6.3771 and 25.5084 are aliases). 6 eclipses timed: T0 3131.05367 +- 0.00076 BTJD, P 12.7542894 +- 0.0000136 d (scaled by sqrt(chi2r 27)), O-C rms 2.5 min. Odd/even depths 94.6 +- 2.5 vs 95.4 +- 1.7 ppt. Secondary at phase 0.4994 (10 min before half), 12.4 ppt box, free-search snr 11. No difference images (known recovery; a 2.2" pair cannot be split by TESS pixels in any case).

**Gaia DR4 orbit.** Gaia DR4 SB1 5538792401907465984 (HD 63602 B; only row for the source): P 12.756638 +- 0.006793 d (TESS-Gaia -0.35 sigma), e 0.105 +- 0.111, w 91 +- 88 deg; primary on conjunction A, dphi +0.013 +- 0.033 (gaiatie_corr full-covariance MC, 0.4 sigma); conjunction B predicted 0.486 +- 0.045 after the primary, secondary observed at 0.499. A moderate tie, and the only evidence that B rather than A is the eclipsing star.

**Prior evidence.** IJspeert+2021 eb-cat: TIC 130798758 (HD 63602, 2MASS-only TIC entry for the blended pair), eclPer 12.76 d, eclScore 0.686. IJspeert+2024 obaf-eb1: TIC 130798758, PerQLPy1 12.79154 d, PerQLPy3 12.75001 d (t0 2238.260), score 2. VSX: Gaia DR3 5538792401907465984 typed ACV|roAm|roAp|SXARI (a Gaia DR3 classifier import; no eclipse type). WDS 07482-3741 = JSP 190, 2.2", mags 8.85/9.35, B8/9V. SIMBAD HD 63602 B (type '*'; the pair HD 63602 is '**', 7 references incl. IJspeert+2021). No SPOC or TESS-SPOC light curves or TCEs for this TIC. Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Kostov+2025, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for 770329061 or 130798758's Gaia id). All cones answered.

**Catalogue corrections.** IJspeert+2021/2024 list the eclipses under TIC 130798758 (the blended HD 63602 AB entry); they belong to HD 63602 B = TIC 770329061 = Gaia DR3 5538792401907465984, per its DR4 SB1 orbit. IJspeert+2024's QLP year-1 period 12.7915 d is 0.29% long; the eclipse period is 12.7542894 d. VSX's Gaia-classifier type ACV|roAm|roAp|SXARI for this source should be EA.

**Plots:** [fold_QLP.png](fold_QLP.png)

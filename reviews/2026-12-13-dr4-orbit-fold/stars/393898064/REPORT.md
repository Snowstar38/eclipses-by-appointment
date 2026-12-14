# TIC 393898064 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 6.9600949 +- 4.2e-06 d, T0 = BTJD 2992.20007; primary 144.3 ppt, 12 events; no secondary measured; sectors 25|26|52|53|79.

**Interpretation.** Known detached, eccentric, double-lined eclipsing binary of near-twin F0-type stars (Gaia DR4 SB2: e 0.29, K1 83, K2 87 km/s) that eclipses once per orbit. The eclipse is at conjunction B, 27 deg of true anomaly before periastron, where the stars are 0.73a apart. At conjunction A, near apastron (1.23a apart), there is none. A coherent delta Scuti-type pulsation at 10.29 d^-1 (2.33 h) is present in every sector. The flagged phase inconsistency came from the QLP search period (6.959767 d, 0.0003 d short) carried back to the Gaia epoch. With the TESS-SPOC period the eclipse sits on conjunction B at 1.8 sigma.

**Evidence.** Pipeline light-curve fold (known recovery): TESS-SPOC PDCSAP, s25, s26 (30 min), s52, s53 (600 s), s79 (200 s), 14,982 cadences, 1 d detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 6.9602 d (13.9203 and 3.4800 are aliases). 12 eclipses timed: T0 2992.20007 +- 0.00035 BTJD, P 6.9600949 +- 0.0000042 d, O-C rms 1.9 min, chi2r 2.4. Every covered cycle shows the eclipse (127-134 ppt at centre, including runs of consecutive cycles in s25-s26 and s79), so the period is 6.96 d, not IJspeert's 13.9 d. Odd/even depths 144.0 +- 0.7 vs 145.7 +- 0.6 ppt. No secondary: at DR4's conjunction A (phase 0.413 after the eclipse) the box depth is -0.8 +- 0.4 ppt (0.18 d) and -0.7 +- 0.3 ppt (0.36 d); the free search's best other dip is 3.2 ppt at snr 5.5 (noise). Out-of-eclipse rms 6 ppt is a coherent 10.29 d^-1 pulsation, the top periodogram peak in all five sectors. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB2 4544091926202173312 (only row for the source): P 6.960048 +- 0.000045 d (TESS-Gaia +1.0 sigma), e 0.2899 +- 0.0034, w 297.34 +- 0.25 deg; eclipse on conjunction B, dphi +0.0013 +- 0.0007 (gaiatie_corr full-covariance MC on the TESS-SPOC ephemeris, 1.8 sigma, 13 min); conjunction A predicted at phase 0.411 after the eclipse, no eclipse there. A strong tie. The stars.json Monte Carlo's +0.0105 +- 0.0008 used the QLP search period, 0.00033 d short over about 150 cycles.

**Prior evidence.** IJspeert+2024 obaf-eb1: TIC 393898064, PerSPOCy2 13.90809 d (t0 2010.828), PerSPOCy4 13.90848 d, PerQLPy2 13.92495 d, PerQLPy4 13.91798 d, score 4 (all twice the eclipse period). Not in IJspeert+2021 eb-cat. TESS-SPOC s52, s53 and s79 DV reports (TCEs). VSX: nothing within 60". Kostov+2025 table 2 lists only TIC 393898069 at 22". SIMBAD TYC 1537-26-1, type '*', no references. Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered.

**Catalogue corrections.** IJspeert+2024's periods (13.908-13.925 d) are twice the eclipse period; it is 6.9600949 d, one eclipse per orbit.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

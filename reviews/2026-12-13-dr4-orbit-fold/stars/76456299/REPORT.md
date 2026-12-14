# TIC 76456299 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.238827 +- 3e-06 d, T0 = BTJD 2781.19606; primary 104.3 ppt, 15 events; secondary 44.4 ppt at phase 0.5121; sectors 43|44|45|71|72.

**Interpretation.** Known detached eclipsing binary (hot, reddened B-type primary) on the Gaia DR4 SB1 orbit: primary eclipse at conjunction A, a deep secondary (44 ppt) at phase 0.512 on the predicted conjunction B.

**Evidence.** Pipeline light-curve fold (known recovery): QLP SAP_FLUX, s43-s45 (600 s), s71-s72 (200 s), 26,371 cadences, 1 d detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 7.2388 d (3.6195 and 14.4775 are aliases). 15 eclipses timed: T0 2781.19606 +- 0.00015 BTJD, P 7.2388270 +- 0.0000030 d (scaled by sqrt(chi2r 18)), O-C rms 4.1 min, driven by one partly covered event (n=68, +16 min); the rest scatter by about 0.8 min. Odd/even depths 104.6 +- 0.2 vs 104.6 +- 1.4 ppt. Secondary at phase 0.5121 (126 min after half), 44.4 ppt box (45.3 ppt template), free-search snr 100. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 3429259776422694784 (only row for the source; RUWE 2.56): P 7.239487 +- 0.002092 d (TESS-Gaia -0.32 sigma), e 0.087 +- 0.081, w 61 +- 88 deg; primary on conjunction A, dphi -0.002 +- 0.032 (gaiatie_corr full-covariance MC, 0.05 sigma); conjunction B predicted 0.528 +- 0.031 after the primary, secondary observed at 0.512 (0.5 sigma). A moderate-to-good tie: both eclipses on the predicted conjunctions; the period match is at 0.03%.

**Prior evidence.** IJspeert+2024 obaf-eb1: TIC 76456299, PerQLPy4 7.237629 d, t0 2477.165, score 1 (Teff-HS 14,800 K). Not in IJspeert+2021 eb-cat. TESS-SPOC s71 and s72 DV reports (TCEs). VSX: nothing at the star; the nearest entry, Gaia DR3 3429259978283777792 (type E, 3.29597 d) at 32", is a different binary. Kostov+2025 table 2 lists only TIC 76456313 at 30". SIMBAD HD 247579, type '*', 3 references (HD, lunar and asteroid occultations). Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered.

**Catalogue corrections.** IJspeert+2024's 7.23763 d (one QLP year) is 0.0012 d short; the eclipse period is 7.2388270 d.

**Plots:** [fold_QLP.png](fold_QLP.png)

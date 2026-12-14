# TIC 252209039 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.25366 +- 5e-06 d, T0 = BTJD 3197.36299; primary 167.0 ppt, 12 events; secondary 150.2 ppt at phase 0.695; sectors 19|59|73|86.

**Interpretation.** Detached eccentric binary (Gaia e 0.33) with two deep eclipses: a 167 ppt round-bottomed eclipse at Gaia DR4 conjunction A and a 150 ppt flat-bottomed (total) eclipse at conjunction B, 0.695 in phase after it. The near-equal depths with an SB1 orbit suggest a companion of similar surface brightness but faint lines; not modelled.

**Evidence.** Own 15x15 TESScut aperture photometry (23-27 px apertures), sectors 19, 59, 73, 86, 28,700 cadences, re-detrended with both eclipses masked. Blind BLS (0.6-20 d) top peak 7.2537 d (14.507 = 2P). Deeper eclipse: 12 events fitted with the folded template, P 7.2536621 +- 0.0000014 d, T0 3197.36299 BTJD, O-C rms 1.6 min, 166-168 ppt per event in the 200-s sectors (150-154 ppt in 30-min s19). Flat eclipse: 14 events, P 7.2536572 +- 0.0000014 d, O-C rms 0.5 min, 150 ppt (box 150.2 +- 0.1; s19 138), at phase 0.6950 +- 0.0001 of the deeper one; its odd/even depths 150.9 +- 2.4 vs 152.6 +- 1.9 ppt and times -0.25 +- 0.20 vs +0.15 +- 0.19 min. The two eclipse periods differ by 4.9e-6 +- 2.0e-6 d (2.5 sigma; apsidal motion possible, untested); the quoted period error covers both. Different shapes and the 0.305/0.695 spacing fix P at 7.2537 d. Known recovery: no difference images or second look run.

**Gaia DR4 orbit.** Gaia DR4 SB1 274287714017486336: P 7.253128 +- 0.000335 d (TESS-Gaia +1.6 sigma), e 0.328 +- 0.027, w 7.4 +- 5.8 deg. Deeper eclipse on conjunction A, dphi +0.009 +- 0.019; flat eclipse on conjunction B, dphi +0.0002 +- 0.020 (kit MC). Predicted conjunction spacing B to A 0.2965, observed 0.3050.

**Prior evidence.** Gaia DR3 vari_eclipsing_binary: frequency 0.0929328 /d = P 10.7605 d, two-Gaussian model with eclipses at phases 0.42 (0.42 mag) and 0.84 (0.018 mag). VSX 'Gaia DR3 274287714017486336' type E, P 10.7605 d. SIMBAD HD 30088 typed EB* from Gaia DR3 (2022yCat.1358....0G). IJspeert+2024 obaf-eb1, score 1, P 7.229979 d (QLP year 2 only). Not in Prsa+2022, Kostov+2025 tables 2-4, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" and git grep).

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.0).

**Catalogue corrections.** Gaia DR3 vari_eclipsing_binary and VSX period 10.7605 d is wrong; true 7.253660 d, with two eclipses (167 and 150 ppt) 0.305 apart in phase. IJspeert+2024 period 7.229979 d (one QLP sector) is 0.024 d short.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [fold_twomask.png](fold_twomask.png)

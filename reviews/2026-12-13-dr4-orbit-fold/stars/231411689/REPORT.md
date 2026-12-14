# TIC 231411689 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.8627271 +- 2.5e-07 d, T0 = BTJD 2358.96794; primary 60.3 ppt, 23 events; secondary 45.2 ppt at phase 0.5; sectors 7|34|61.

**Interpretation.** Detached eclipsing binary on the Gaia DR4 SB1 orbit with two eclipses per orbit: a flat-bottomed (total) 60 ppt eclipse at conjunction B, where the RV primary is in front, and a rounded 45 ppt transit at phase 0.500 (conjunction A). The occultation of the small companion is deeper than its transit, so its surface brightness exceeds the A/late-B primary's; with f(M) 4.4e-4 Msun (M2 ~0.15 Msun) this looks like an EL CVn-type binary (A star + pre-He white dwarf). Not ellipsoidal: the eclipses are discrete with flat out-of-eclipse light (~4 ppt hump between them).

**Evidence.** Light-detail recovery check on TESS-SPOC PDCSAP, sectors 7 (30 min), 34 (10 min), 61 (200 s), 14,018 cadences. Blind BLS (0.6-30 d) top peak 1.4314 d (P/2; the two eclipses are comparable), 2.8627 d second. 23 deeper eclipses timed with the folded template on P: T0 2358.96794 +- 0.00005 BTJD, P 2.8627271 +- 0.0000003 d (error scaled by sqrt(chi2r 4.0)), O-C rms 0.4 min. Odd/even depths 64.9 vs 64.7 ppt (template). Box depths (0.2 d): 60.3 ppt at phase 0 (flat-bottomed, contacts ~+-0.05 phase) and 45.2 ppt at phase 0.500 (U-shaped), the same in raw and detrended flux, so P is the orbital period, not 2x the 1.43 d BLS peak. No difference images or second look (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 5717198132137587584 (second row for the source: Orbital, P 2333 d, e 0.72, an outer orbit): P 2.862642 +- 0.000281 (TESS-Gaia +0.3 sigma), e 0.126 +- 0.117, w 180 +- 44 deg; the deep flat-bottomed eclipse sits on conjunction B, dphi +0.052 +- 0.039 (gaiatie_corr, full DR4 covariance), and the 45 ppt eclipse at 0.500 is on conjunction A (predicted 0.528 +- 0.033). The fold's MC (search t0 on the P/2 fold, i.e. the phase-0.5 eclipse) gave conjunction A at -0.022 [-0.051,+0.014], consistent.

**Prior evidence.** Gaia DR3 vari_eclipsing_binary (I/358/veb; Mowlavi+2023, A&A 674, A16, SIMBAD-cited, object type EB*): freq 0.349186 +- 0.000088 /d, P 2.86380 d. IJspeert+2024 obaf-eb1, score 4 (SPOC y1 2.86277, SPOC y3 2.86237, QLP y1 2.85590, QLP y3 2.86263 d). TESS-SPOC TCE with DV report (s61). ASAS-SN variables (II/366) list it as ASASSN-V J074026.99-175723.0, type ROT: (amp 0.64 mag); VSX GDS_J0740269-175722, type VAR (untyped). Not in IJspeert+2021 eb-cat, Prsa+2022, Kostov+2025 tables 3-4 (table 2 has only the 27.4" neighbour TIC 231411691), Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). SIMBAD HD 61823, B7/8V. All cone queries answered.

**Catalogue corrections.** ASAS-SN II/366 type ROT: is wrong (detached eclipsing binary, EA); VSX type VAR can be EA. Gaia DR3 VEB 2.8638 d is 1.5 sigma long (P = 2.862727 d); IJspeert+2024 QLP y1 2.8559 d is 0.24% short.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_raw.png](fold_raw.png)

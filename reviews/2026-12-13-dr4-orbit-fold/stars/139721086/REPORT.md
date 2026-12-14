# TIC 139721086 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 8.9737147 +- 1e-07 d, T0 = BTJD 2773.12992; primary 436.6 ppt, 17 events; secondary 332.0 ppt at phase 0.50097; sectors 1|27|28|68|95|104|105.

**Interpretation.** Known F-type double-lined eccentric (e 0.28) eclipsing binary (Gaia DR4 SB2, q about 0.88) with eclipses at both conjunctions: primary 437 ppt, secondary 332 ppt at phase 0.50097. The flagged phase inconsistency is a 17 min offset of the primary from DR4's conjunction A at the formal 3.6 sigma. The eclipses belong to this orbit beyond doubt: period match at -0.15 sigma (sigma 4e-5 d), and the secondary on the predicted conjunction B within 3 min. The primary and secondary periods differ by -9.5 +- 0.5 x 10^-6 d: slow apsidal motion, about 0.013 deg/yr, of the order of the general-relativistic rate for about 2.4 Msun.

**Evidence.** Pipeline light-curve fold (known recovery): SPOC 2-min PDCSAP, s1, s27, s28, s68, s95, s104, s105, 110,876 cadences, 1 d detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 4.4869 d = P/2 (the two eclipses are nearly equal); the orbital 8.9737 d is the second peak and the SB2 orbit's period. At P: 17 primaries timed, T0 2773.12992 +- 0.00001 BTJD, P 8.9737147 +- 0.0000001 d, O-C rms 0.08 min; odd/even 437.7 +- 0.9 vs 438.6 +- 0.9 ppt. 17 secondaries timed separately: P 8.9737052 +- 0.0000005 d, at phase 0.50097 (12.6 min after half), 332 ppt template depth (307 ppt box). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB2 6465881953401435776: P 8.973721 +- 0.000043 d (TESS-Gaia -0.15 sigma), e 0.2800 +- 0.0018, w 89.23 +- 0.16 deg; primary on conjunction A, dphi +0.0013 +- 0.0003 (gaiatie_corr full-covariance MC; 17 +- 4 min, 3.6 sigma); conjunction B predicted 0.5012 after the primary, secondary observed at 0.50097 (-0.0002). A very strong tie. The residual implies w about 89.70 deg (e cos w 0.0015) where DR4 has 89.23 +- 0.16, so DR4's errors are underestimated at this level. A second DR4 row (astrometric OrbitalAlternative, P 8.98285 d, significance 3.6) is not used.

**Prior evidence.** VSX: CQ Ind, EA, P 26.921 d (three times the true period), F7V. Prsa+2022 TESS-EBs: P 8.9737351 d. SIMBAD V* CQ Ind = HD 204554 = HIP 106234, type EB*, 31 references incl. 2004IBVS.5495, 2007MNRAS.378..179B (eccentric EBs), 2021ApJ...912..123J, 2022ApJS..258...16P, 2022A&A...666A.128G (surface-brightness calibrators). SPOC 2-min DV reports in many sectors (TCEs). ASAS-SN variables (II/366): VAR at 3.3". IJspeert+2024 obaf-eb1 lists TIC 139721085 (8.2" away, Tmag 12.9 +- 0.75) at 8.972 d: this star's signal in a faint TIC neighbour. Not in IJspeert+2021 eb-cat, Gaia DR3 VEB, Kostov+2025, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered.

**Catalogue corrections.** VSX's period 26.921 d for CQ Ind is three times the true 8.9737147 d. IJspeert+2024's obaf-eb1 entry for TIC 139721085 (8.2" away) is CQ Ind's signal.

**Plots:** [fold_SPOC.png](fold_SPOC.png) · [fold_SPOC_halfP.png](fold_SPOC_halfP.png)

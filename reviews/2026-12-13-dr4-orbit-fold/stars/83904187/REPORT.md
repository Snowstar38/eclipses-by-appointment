# TIC 83904187 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.4850581 +- 7e-07 d, T0 = BTJD 2894.16937; primary 47.6 ppt, 18 events; secondary 7.0 ppt at phase 0.572; sectors 17|24|58|85.

**Interpretation.** Detached eccentric eclipsing binary on the Gaia DR4 SB1 orbit (e 0.165, K1 47.7 km/s, f(m) 0.059 Msun): a 47.6 ppt primary (6 h) at conjunction A and a 7.0 ppt secondary at phase 0.572, where Gaia puts conjunction B (0.566 +- 0.018). An A star (Teff 8016 K) with a ~0.75 Msun K-type companion fits the mass function and the depth ratio. Gaia DR4 RUWE 14.7.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (21-25 px), s17, s24, s58, s85 (of 9 available), 22,966 cadences. Blind BLS (1-20 d) top peak 5.4850 d (10.9701 and 2.7425 are aliases). 18 primaries timed: T0 2894.16937 +- 0.00008 BTJD, P 5.4850581 +- 0.0000007 d, O-C rms 0.5 min. Odd/even depths 47.84 +- 0.18 vs 47.74 +- 0.33 ppt, times -0.02 +- 0.18 vs +0.02 +- 0.18 min: no doubling. Secondary 6.98 +- 0.03 ppt at phase 0.572 in all four sectors (6.7-7.2 ppt). The house's ASAS-SN target pass recovers the eclipse at the TESS ephemeris (V 57 mmag at 18.5 sigma, g 55 mmag at 15.6 sigma). No Gaia DR3 source within 60" can make the 47.6 ppt dip (nearest to capable: G 15.04 at 27.5", needs 578%; the G 17.3 neighbour EB at 19.7" would need 4650%). No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); on silicon: full-depth eclipses timed in every sector used (cutouts deleted before onsilicon.py was added).

**Gaia DR4 orbit.** Gaia DR4 SB1 429123243549307776: P 5.484809 +- 0.000337 (TESS-Gaia +0.7 sigma), e 0.165 +- 0.041, w 56 +- 15 deg; primary on conjunction A, dphi -0.007 +- 0.012 (MC with corr(w,Tp) +0.983); conjunction B predicted at phase 0.566 +- 0.018, secondary observed at 0.572.

**Prior evidence.** IJspeert+2024 obaf-eb1 EB candidate, score 1: QLP y2 P 5.48503 d, t0 1769.733. VSX: 'Gaia DR3 429123243549307776', type ACV|roAm|roAp|SXARI, no period (Gaia DR3 classifier). Neighbours: Gaia DR3 429123277909042432 (19.7", G 17.3) is VSX type E, P 1.63073 d and SIMBAD EB*; ZTF J001541.17+600236.6 (38.6") is EW, P 0.3985 d. Kostov+2025 table 2 lists only the neighbours TIC 83904189 (23") and TIC 83904166 (27"). Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, WDS, ExoFOP TOI/CTOI, or the paper's accepted-systems (5"); the paper repo lists it only in a 2026-11-24 field-selection file (catalogue screen). SIMBAD TYC 4014-1093-1, type '*'.

**Limitation.** Known recovery: no difference images or new second look (not required for a recovery). TIC contamination 0.041.

**Catalogue corrections.** VSX type ACV|roAm|roAp|SXARI (Gaia DR3 classifier) is wrong for the target: it is an eccentric EA, P 5.4850581 d, secondary at phase 0.572.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

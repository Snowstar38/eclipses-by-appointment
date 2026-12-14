# TIC 387055945 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.537529 +- 1.1e-06 d, T0 = BTJD 3326.94187; primary 41.3 ppt, 8 events; secondary 5.1 ppt at phase 0.499; sectors 54|81.

**Interpretation.** Detached eclipsing binary with a late-B primary (TIC Teff 13,200 K) on the Gaia DR4 SB1 orbit (e 0.09, K1 35.4 km/s, f(m) 0.020 Msun): a 41.3 ppt flat-bottomed primary (6.5 h) at conjunction A and a 5.1 ppt flat-bottomed secondary at phase 0.499. Both eclipses are total/annular, which fits a ~0.7 Msun cool companion.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (24-25 px), s54 and s81 (all available), 12,501 cadences. Blind BLS (1-20 d) top peak 4.5376 d (2.2688 and 9.0752 are aliases). 8 primaries timed: T0 3326.94187 +- 0.00008 BTJD, P 4.5375290 +- 0.0000011 d, O-C rms 0.3 min, depths 41.1-41.6 ppt. Odd/even depths 41.19 +- 0.07 vs 41.33 +- 0.10 ppt, times +0.22 +- 0.12 vs -0.24 +- 0.12 min (formal errors; 8 events): no doubling, and the 5 ppt secondary at 0.5 rules out 2P. Secondary 5.07 +- 0.03 ppt at phase 0.499 in both sectors (5.23, 4.94 ppt). Flat out of eclipse. No Gaia DR3 source within 60" can make the dip (nearest needs 433%). No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); onsilicon.py: every cutout on the science array.

**Gaia DR4 orbit.** Gaia DR4 SB1 1820114785390915584: P 4.537735 +- 0.000213 (TESS-Gaia -1.0 sigma), e 0.089 +- 0.029, w 306 +- 24 deg; primary on conjunction A, dphi +0.015 +- 0.014 (MC with corr(w,Tp) +0.997); conjunction B predicted at phase 0.519 +- 0.010, secondary observed at 0.499 (1.9 sigma: the eclipses give e cos w ~ 0 against Gaia's 0.05 +- 0.03).

**Prior evidence.** IJspeert+2024 obaf-eb1 EB candidate, score 1: QLP y4 P 4.53614 d, t0 2773.3587. VSX: 'Gaia DR3 1820114785390915584', type ACV|roAm|roAp|SXARI, no period (Gaia DR3 classifier). Kostov+2025 table 2 lists only the neighbour TIC 387055919 (24.7", Tmag 14.8). Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, WDS, ExoFOP TOI/CTOI, or the paper's accepted-systems (5") or repo grep. SIMBAD HD 188877 (HIP 98149), type '*'.

**Limitation.** Known recovery: no difference images or second look (not required for a recovery). TIC contamination 0.0.

**Catalogue corrections.** VSX type ACV|roAm|roAp|SXARI (Gaia DR3 classifier) is wrong for the target: it is an EA, P 4.5375290 d. IJspeert+2024 QLP y4 period 4.53614 d is 0.0014 d short.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

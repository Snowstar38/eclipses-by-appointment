# TIC 100871285 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.445811 +- 1.5e-06 d, T0 = BTJD 3201.73297; primary 37.2 ppt, 14 events; secondary 24.8 ppt at phase 0.4998; sectors 54|80.

**Interpretation.** Near-circular A-type binary with two unequal discrete eclipses on a ~13 ppt ellipsoidal wave: 37 ppt primary at Gaia DR4 conjunction A, 25 ppt secondary at phase 0.4998. The light includes the 0.2" near-equal visual companion HU 259 B, so the eclipses are diluted about twofold, and which visual component hosts them is not established photometrically (the SB1 orbit ties them to the spectroscopic binary).

**Evidence.** Known recovery, light detail. Own 15x15 TESScut aperture photometry (24 px), s54 (10-min) and s80 (200-s), 10,382 cadences. Blind BLS (0.5-20 d) top peak 1.2229 d = P/2 (the two eclipses stack); alternate events are 45-47 vs 31-32 ppt, so P is the orbital 2.4458 d. Divided by a per-segment polynomial plus four orbital harmonics fitted out of eclipse (oot rms 0.83 ppt). 14 primaries timed: T0 3201.73297 +- 0.00009 BTJD, P 2.4458110 +- 0.0000006 d (chi2r 1.75), O-C rms 0.43 min; 14 secondaries give P 2.4458124 +- 0.0000010 (1.2 sigma; quoted error covers both). The two sectors are 290 cycles apart and per-sector periods fix the count. Primary odd/even depths 37.32 +- 0.12 vs 37.29 +- 0.06 ppt, times +0.00 +- 0.14 vs -0.00 +- 0.18 min. Secondary 24.8 ppt at phase 0.49980 +- 0.00007 (e cos w ~ 0). No difference images or second look (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 4310289785120770432: P 2.4459596 +- 0.0000702 d (TESS-Gaia -2.1 sigma; |1/P_G-1/P_T| is 0.0016 of 1/63 d, not the scan alias), e 0.097 +- 0.036, w 62.7 +- 20.4 deg, K1 45.6 km/s, RUWE 6.19 (the 0.2" pair). Primary on conjunction A, dphi +0.020 +- 0.011 (Monte Carlo through the DR4 covariance, corr(w,Tp) +0.996, carried on the TESS period; the kit's uncorrelated MC gives +-0.073, and stars.json's mcconj -0.026 was carried on the fold's period). Conjunction B predicted at 0.528 +- 0.023 from A; secondary observed at 0.4998 (1.2 sigma): Gaia's e is not seen in the eclipse spacing.

**Prior evidence.** IJspeert+2024 obaf-eb1 (and tessobaf), score 2: P 2.445597 (SPOC y4), 2.445463 d (QLP y4). IJspeert+2021 (J/A+A/652/A120): parent sample only, not its EB table. Kostov+2025 table 2 lists only the 23.8" neighbour TIC 100871286 (Tmag 14.35). VSX: only ZTF J185453.13+083024.7 (EW, r~18.7) at 32.8" and a Gaia DR3 'L' at 58", neither the target. Not in Prsa+2022. Not in Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). Cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu). SIMBAD HD 175429, type ** (HU 259 AB = ADS 11817 AB), 6 references, none on variability. WDS HU 259: 0.2" pair, 10.3 + 10.5 mag, A0.

**Limitation.** Known recovery, light detail only (no difference images or second look). The 0.2" visual companion HU 259 B (dm ~0.2) is unresolvable; the host component within the pair is not established.

**Plots:** [fold_full.png](fold_full.png) · [fold_tesscut.png](fold_tesscut.png)

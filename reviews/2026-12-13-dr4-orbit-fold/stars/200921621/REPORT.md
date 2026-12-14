# TIC 200921621 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.8532276 +- 4.3e-06 d, T0 = BTJD 3033.18059; primary 16.5 ppt, 13 events; secondary 1.8 ppt at phase 0.494; sectors 18|58|86.

**Interpretation.** Detached eclipsing binary on the Gaia DR4 SB1 orbit (circular, e 0.017 +- 0.028): a 16.5 ppt flat-bottomed primary of 8.9 h at conjunction A, a ~1.8 ppt secondary at phase 0.494 (conjunction B), and a ~2 ppt out-of-eclipse wave. The flat bottom, the depth and Gaia's mass function (K1 29.2 km/s, f(m) 0.012 Msun) fit a ~0.3 Msun M dwarf transiting a 3.2 Rsun F/G subgiant.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (20-23 px), s18, s58, s86 (all available), 19,429 cadences. Blind BLS (1-20 d) top peak 4.8530 d (2.4265 and 9.7065 are its aliases). 13 primaries timed with the folded template: T0 3033.18059 +- 0.00036 BTJD, P 4.8532276 +- 0.0000043 d, O-C rms 2.6 min. Odd/even depths 16.56 +- 0.23 vs 16.49 +- 0.24 ppt, times -0.08 +- 0.88 vs +0.06 +- 1.04 min: no doubling. Secondary 1.76 +- 0.03 ppt (0.3-d box) at phase 0.494 in all three sectors (1.6-2.9 ppt), on the minimum of the out-of-eclipse wave. No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); on silicon: full-depth eclipses timed in every sector used (cutouts deleted before onsilicon.py was added). The house's ASAS-SN target pass already recovers the eclipse at the TESS ephemeris (V 18.7 mmag at 9.0 sigma, g 23.5 mmag at 10.1 sigma).

**Gaia DR4 orbit.** Gaia DR4 SB1 221732771898531840: P 4.852960 +- 0.000143 (TESS-Gaia +1.9 sigma), e 0.017 +- 0.028, w 186 +- 61 deg; primary on conjunction A, dphi -0.0015 +- 0.0061 (MC with corr(w,Tp) +1.000; the fold's stars.json mcconj gives +0.0027 [-0.0050, +0.0111] on the QLP ephemeris); conjunction B predicted at phase 0.491 +- 0.006, secondary observed at 0.494.

**Prior evidence.** Prsa+2022 (J/ApJS/258/16): TIC 200921621, P 4.8641013 +- 0.0047 d, BJD0 1795.5732, morph 0.583. House: sky/CATALOGUE.md GD194 (DR4 conjunction diary, pixel identity not checked); not in the paper's accepted-systems (5") or repo grep. Not in VSX (60"), Gaia DR3 VEB, IJspeert+2024 (J/A+A/691/A242), Kostov+2025 tables 2-4, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, ExoFOP TOI/CTOI. SIMBAD HD 278844, type '*'.

**Limitation.** Known recovery: no difference images or new second look (not required for a recovery). TIC contamination 0.007.

**Catalogue corrections.** Prsa+2022 period 4.8641013 +- 0.0047 d is 0.0109 d (2.3 sigma) too long; true P 4.8532276 +- 0.0000043 d.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

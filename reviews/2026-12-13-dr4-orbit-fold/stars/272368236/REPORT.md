# TIC 272368236 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.2971722 +- 1.1e-05 d, T0 = BTJD 2810.18723; primary 8.0 ppt, 19 events; no secondary measured; sectors 14|41|55|82.

**Interpretation.** Eclipsing binary with a hot (IJspeert Teff ~26,600 K) emission-line B primary on the Gaia DR4 SB1 orbit (e 0.10, K1 69.7 km/s, f(m) 0.18 Msun): an 8 ppt V-shaped primary at conjunction A, no secondary detected, event depths varying 5-11 ppt on the star's own variability.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (21-28 px), s14, s41, s55, s82 (of 9 available), 19,538 cadences. Blind BLS (1-20 d) top peak 5.2972 d (2.6486 and 10.5943 are aliases). 19 primaries timed: T0 2810.18723 +- 0.00018 BTJD, P 5.2971722 +- 0.0000109 d (error scaled by chi2r 13.5), O-C rms 9.2 min; event depths scatter 4.9-10.7 ppt on the out-of-eclipse variability. Odd/even depths 8.33 +- 0.37 vs 7.28 +- 0.50 ppt (1.7 sigma), times -2.2 +- 2.3 vs +0.0 +- 3.4 min: no doubling, and the SB1 period is the orbital one. No secondary at Gaia's conjunction-B phase 0.492: 0.15 +- 0.05 ppt, sector values -0.35 to +0.40 ppt. The eye-read's 'weak sec 0.5' is not confirmed. No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); on silicon: full-depth eclipses timed in every sector used (cutouts deleted before onsilicon.py was added).

**Gaia DR4 orbit.** Gaia DR4 SB1 2079735628451463296: P 5.296928 +- 0.000272 (TESS-Gaia +0.9 sigma), e 0.103 +- 0.029, w 111 +- 18 deg; primary on conjunction A, dphi -0.016 +- 0.010 (MC with corr(w,Tp) +0.995); conjunction B predicted at phase 0.492 +- 0.012, no secondary seen there.

**Prior evidence.** Prsa+2022 (J/ApJS/258/16): P 5.3044546 +- 0.0016 d, BJD0 1687.1288, morph 0.693. IJspeert+2024 obaf-eb1 EB candidate, score 3: SPOC y2 5.29441, SPOC y4 5.29728, QLP y2 5.29772, QLP y4 10.59438 d. VSX has no entry for the target (only a ROT star at 57.9" and a G~19 EW at 59.6"). Not in Gaia DR3 VEB, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, Kepler EB catalogue, WDS, ExoFOP TOI/CTOI, or the paper's accepted-systems (5") or repo grep. SIMBAD HD 186994 (HIP 97225), type Em*.

**Limitation.** Known recovery: no difference images or second look (not required for a recovery). Depths and timings are noisier than usual because of the B star's variability. TIC contamination 0.0.

**Catalogue corrections.** Prsa+2022 period 5.3044546 +- 0.0016 d is 0.0073 d (4.4 sigma) too long; true P 5.2971722 d. IJspeert+2024 QLP y4 10.594 d is twice the period and SPOC y2 5.2944 d is 0.0028 d short.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

# TIC 14679411 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 6.0528422 +- 4.6e-06 d, T0 = BTJD 3276.25446; primary 46.8 ppt, 15 events; no secondary measured; sectors 10|36|63|90.

**Interpretation.** Detached eclipsing binary with a pulsating F primary (Teff 6860 K) on the near-circular Gaia DR4 SB1 orbit (e 0.02, K1 27.2 km/s, f(m) 0.013 Msun): a 47 ppt flat-bottomed primary (4.5 h) at conjunction A on percent-level gamma Dor / delta Sct-like out-of-eclipse variability. The mass function and depth fit an M-dwarf companion (~0.3 Msun), whose secondary eclipse would be lost under the pulsations.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (20-26 px), s10, s36, s63, s90 (s100-101 skipped), 25,108 cadences. Blind BLS (1-20 d) top peak 6.0529 d (3.0264, 12.1057, 18.1584 and 2.0176 are harmonics). 15 primaries timed: T0 3276.25446 +- 0.00038 BTJD, P 6.0528422 +- 0.0000046 d (error scaled by chi2r 573: pulsations distort single-event fits), O-C rms 3.5 min; event depths 41-62 ppt. Odd/even depths 45.6 +- 1.0 vs 51.9 +- 2.0 ppt, driven by s36/s63 events on pulsation peaks (s90: 43.8/46.5 odd vs 44.7/43.4 even); odd/even times +0.3 +- 1.3 vs -0.9 +- 1.2 min; the SB1 period is the orbital one, so no doubling. No secure secondary: box depth at phase 0.499 is 1.9 +- 0.2 ppt overall but 0.1-3.9 ppt between sectors under the pulsations. The house's ASAS-SN target pass recovers the eclipse at the TESS ephemeris (V 53 mmag at 5.4 sigma, g 46 mmag at 5.5 sigma). No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); on silicon: full-depth eclipses timed in every sector used (cutouts deleted before onsilicon.py was added).

**Gaia DR4 orbit.** Gaia DR4 SB1 3483671789382282368: P 6.053157 +- 0.000304 (TESS-Gaia -1.0 sigma), e 0.022 +- 0.027, w 233 +- 76 deg; primary on conjunction A, dphi -0.009 +- 0.008 (MC with corr(w,Tp) +1.000; the fold's stars.json mcconj gives -0.0140 [-0.0254, -0.0024] on the QLP ephemeris); conjunction B predicted at phase 0.501 +- 0.007.

**Prior evidence.** Prsa+2022 (J/ApJS/258/16): P 6.0499502 +- 0.0051 d, BJD0 1575.4073, morph 0.363. IJspeert+2024 obaf-eb1, score 3: SPOC y1 6.05282, SPOC y3 6.05364, QLP y1 6.05531, QLP y3 6.07299 d. SIMBAD HD 100952, type EB*. VSX: 'Gaia DR3 3483671789382282368', type DSCT|GDOR|SXPHE, P 2.01754 d (Gaia DR3 classifier). Not in Gaia DR3 VEB, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, ExoFOP TOI/CTOI, or the paper's accepted-systems (5") or repo grep.

**Limitation.** Known recovery: no difference images or new second look (not required for a recovery). Secondary not measurable under the pulsations. TIC contamination 0.008.

**Catalogue corrections.** VSX type DSCT|GDOR|SXPHE with P 2.01754 d (from Gaia DR3) misses the eclipses: it is an EA at P 6.0528422 d, and 2.01754 d is P/3 to within 7e-5 d, probably an eclipse harmonic. IJspeert+2024 QLP y3 6.07299 d is wrong. Prsa+2022's 6.0499502 +- 0.0051 d is 0.6 sigma from the true period.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

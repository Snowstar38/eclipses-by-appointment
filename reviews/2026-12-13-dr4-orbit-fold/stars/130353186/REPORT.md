# TIC 130353186 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.1553221 +- 1.1e-06 d, T0 = BTJD 3907.78819; primary 12.5 ppt, 37 events; no secondary measured; sectors 7|34|61|88|109.

**Interpretation.** Eclipsing ellipsoidal binary: a 4.1 Rsun late-B/A0 star (Teff 10100) distorted by a ~1 Msun companion (Gaia SB1 mass function) in a 3.155 d orbit. The light curve is a 6.7 ppt ellipsoidal wave (with a reflection/beaming k=1 term) plus a discrete, partial 12.5 ppt eclipse at conjunction A, which is the companion crossing the A star. No clear secondary.

**Evidence.** Own 15x15 TESScut aperture photometry (19-23 px), 5 sectors s7-s109 (all on silicon). Blind BLS (1-20 d) top peak 3.1553 d (1.5777 = P/2 and 6.3106 = 2P next). 37 eclipses timed: T0 3907.78819 BTJD, P 3.1553221 +- 0.0000011 d (scaled by chi2r), O-C rms 7.6 min. Odd/even depths (detrended) 16.52 +- 0.24 vs 16.42 +- 0.17 ppt, times +0.3 +- 1.9 vs -0.7 +- 1.6 min: no doubling. The raw flux (per-segment linear trend times a 4-harmonic orbital series, fitted outside +-0.04 phase windows) shows the ellipsoidal wave: k2 semi-amplitude 6.7 ppt, k1 -1.6 ppt, k3 -2.5 ppt. On top of it at phase 0 only sits a ~3.5 h eclipse, 12.5 ppt below the harmonic model (core box 8.36 +- 0.03 ppt), steady across sectors (11.1-12.5 ppt). A 4-harmonic series cannot make a feature that narrow, and at an estimated Roche-lobe fill of ~0.6 the tidal shape cannot either. Nothing at phase 0.5 (0.07 +- 0.03 ppt). At the predicted conjunction-B phase 0.576 there is at most a ~0.75 ppt box, at the 3-sigma level of the box spread and not eclipse-shaped. ASAS-SN folded on this ephemeris: V (2016-2018) 23 ppt at 6.3 sigma, g (2018-2026) 24 ppt at 13.8 sigma (eclipse plus the ellipsoidal minimum). Known recovery: no difference images. Epoch from a symmetric trapezoid fit to the folded primary (the kit template's centring offset was +0.0 min).

**Gaia DR4 orbit.** Gaia DR4 SB1 5600853618488519808: P 3.155415 +- 0.000087 (TESS-Gaia -1.1 sigma), e 0.12 +- 0.04, w 11 +- 18 deg; eclipse on conjunction A, dphi +0.013 +- 0.013 (omega-T_peri correlated MC, rho +0.99); conjunction B predicted at phase 0.576 +- 0.024.

**Prior evidence.** IJspeert+2024 obaf-eb1 eclipsing-binary candidate, score 4 (SPOC y3 period 6.3101 d is 2P). VSX lists the Gaia DR3 source as DSCT|GDOR|SXPHE with P 1.57763 d (Gaia classifier); SIMBAD HD 65922, type Pu*. Not in Prsa+2022, Gaia DR3 VEB, Kostov+2025 (only the 25" neighbour TIC 130353214 is in table 2), ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep).

**Catalogue corrections.** VSX type DSCT|GDOR|SXPHE with P 1.57763 d (from Gaia DR3) is wrong: an eclipsing ellipsoidal binary, P 3.1553221 d (1.5776 d is the ellipsoidal half-period). SIMBAD type Pu* likewise. IJspeert+2024 SPOC y3 period 6.3101 d is 2P.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

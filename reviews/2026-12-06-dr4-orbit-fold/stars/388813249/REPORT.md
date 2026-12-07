# TIC 388813249 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.2948535 +- 2e-07 d, T0 = BTJD 3262.75446; primary 8.6 ppt, 50 events; secondary 1.1 ppt at phase 0.5; sectors 45|46|72.

**Interpretation.** Short-period binary, F2 primary (HD 99997) with a low-mass companion (m2 ~0.23 Msun on the DR4 SB1 orbit): ellipsoidal modulation of 5.75 ppt semi-amplitude, plus a discrete, V-shaped grazing primary eclipse 8.6 ppt deep and 1.7 h long at conjunction A. A 1.1 ppt dip at phase 0.5 in the residuals may be the occultation.

**Evidence.** Own 2.5-px aperture photometry from 15x15 TESScut cutouts, sectors 45, 46, 72. Blind BLS on s45-46 (0.5-20 d) peaks at 0.6473 d, the ellipsoidal half-period, with 1.2953 d second; the discrete dip occurs only at alternate ellipsoidal minima, so the orbital period is 1.2953 d. After a 4-harmonic orbital-phase Fourier fit (eclipse masked) is divided out, 50 residual eclipses give P = 1.2948535 +- 0.0000002 d, O-C rms 0.65 min. Residual eclipse 8.6 ppt deep (8.3-8.4 ppt in each sector), FWHM 1.1 h, total ~1.7 h, V-shaped; odd/even 8.42/8.29 ppt and O-C -0.14/+0.07 min; a 1.1 +- 0.03 ppt residual dip at phase 0.500. No Gaia DR3 source within 60" can produce the eclipse (3 neighbours, all need >100%). Difference images (2-D Gaussian fit, bootstrap over 12-18 events) in s45, s46, s72 put the deficit 0.11-0.38" from the target (<=1.6 sigma statistical). Second look: SPOC 2-min PDCSAP (s45, 46, 72) gives the same residual eclipse (8.6 ppt, odd/even 8.42/8.42, 52 events, P 1.2948540 +- 0.0000003) with event times within ~1 min of my ephemeris; TESS-SPOC agrees. ASAS-SN (saturated at V 8.2) is inconclusive.

**Gaia DR4 orbit.** Primary on conjunction A of the DR4 SB1 orbit (P 1.2948524 +- 0.0000039, e 0.016, K1 37.1 km/s): dphi +0.0055, correlated MC +0.0052 [+0.0013, +0.0092]; P_ecl - P_Gaia +0.3 sigma. Ellipsoidal amplitude matches q(R1/a)^3 ~7.8 ppt predicted from the orbit.

**Prior evidence.** IJspeert+2024 OBAF EB candidate (J/A+A/691/A242 obaf-eb1; score 2, SPOC-y4 P 1.294846 d). Not in VSX (60"), Prsa+2022, Gaia DR3 VEB/vclassre, ASAS-SN variables, Kostov+2025 t3/t4, Schanche+2019, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD: HD 99997, F2.

**Plots:** [asassn_fold.png](asassn_fold.png) · [diff_s45.png](diff_s45.png) · [diff_s46.png](diff_s46.png) · [diff_s72.png](diff_s72.png) · [ellip.png](ellip.png) · [ellip_spoc.png](ellip_spoc.png) · [fold.png](fold.png)

# TIC 120580114 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 10.29536 +- 6e-05 d, T0 = BTJD 3961.689; primary 1.9 ppt, 13 events; no secondary measured; sectors 2|69|96|103|106|107.

**Interpretation.** Heartbeat star, not an eclipsing binary: the ~1.9 ppt dip and the ~0.7 ppt hump after it recur at every periastron of the e = 0.547 Gaia DR4 AstroSpectroSB1 orbit, and a Kumar et al. (1995) tidal-distortion model on Gaia's e and omega fits the whole profile with no eclipse left in the residuals. It is on this orbit: the trough minimum coincides with conjunction A, 3.7 h before periastron.

**Evidence.** Own 15x15 TESScut aperture photometry (18-24 px), s2, s69, s96, s103, s106, s107 (s29 is off the science pixels and was dropped), 49,444 cadences, 3-d detrending window. Blind BLS (0.6-30 d) top peak 10.2953 d with a 0.5 d box. The feature is a smooth trough ~16 h wide, 1.9 ppt deep in the fold (event depths 1.35-2.49 ppt), followed ~10 h after periastron by a +0.7 ppt hump; 13 features timed with the folded template scatter by 18 min rms (chi2r 26; P 10.29536 +- 0.00006 d). Heartbeat model (Gaia e and omega fixed; periastron time, inclination and amplitude free), after clipping 3,591 cadences of sector-edge ramps: inclination 58 +- 1 deg, periastron 3961.8411 +- 0.0023 BTJD, 1.5 sigma from Gaia's T_p; residual rms 572 ppm, flat through periastron. A box eclipse of 1-6 h within +-2 h of the conjunction, added to the model, fits 96-138 ppm against red-noise errors of 92-156 ppm (0.9-1.2 sigma): no eclipse. Second look: TESS-SPOC PDCSAP s2/s69 show the same 1.8 ppt feature at all 4 periastra (BLS 10.2955 d). No difference images: the light curve already excludes an eclipse.

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 2308678825796092800: P 10.295438 +- 0.000094 d (TESS-Gaia -0.7 sigma), e 0.547 +- 0.007, w 109.2 +- 0.9 deg; trough minimum on conjunction A, dphi -0.0013 +- 0.0008 (gaiatie_corr, full DR4 covariance at the Gaia epoch; the stars.json +0.0034 carried Gaia's period over 40 cycles); conjunction A lies 3.7 h before periastron here, so the conjunction match is the periastron coincidence. One DR4 solution for this source.

**Prior evidence.** SIMBAD cites HD 1234 in 'Orbital and Pulsation Analysis of 42 Heartbeat Stars Discovered in TESS Data' (2025ApJ...993...64L). TESS-SPOC threshold-crossing event with DV reports in s69. IJspeert+2024 has it only in its OBAF input sample (tessobaf, periods 10.58/10.00 d), not as an eclipsing-binary candidate. Not in VSX (60"), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's accepted systems (5" and git grep). SIMBAD HD 1234, F3V, type '*'.

**Limitation.** Not an eclipse: periastron heartbeat (orbit-locked tidal variability), excluded with the smooth/ellipsoidal class.

**Catalogue corrections.** The TESS-SPOC s69 TCE is the heartbeat, not an eclipse.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_tesscut.png](fold_tesscut.png) · [hb_fit.png](hb_fit.png)

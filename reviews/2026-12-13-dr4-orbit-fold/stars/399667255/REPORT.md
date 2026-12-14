# TIC 399667255 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 16.97546 +- 0.00013 d, T0 = BTJD 3223.5668; primary 2.4 ppt, 7 events; no secondary measured; sectors 5|32|70|71|98|110.

**Interpretation.** Heartbeat star, not an eclipsing binary: a +1.4 ppt brightening followed by a 2.4 ppt asymmetric dip (steep descent, slow ~10 h recovery) recurs at every periastron of the e ~ 0.75 Gaia DR4 AstroSpectroSB1 orbit and is fitted completely by a Kumar et al. (1995) tidal-distortion model; nothing eclipse-like remains. Periastron separation ~8 Rsun against R 3.6 Rsun makes a strong tidal signal expected.

**Evidence.** Own 15x15 TESScut aperture photometry (19-24 px), s5, s32, s70, s71, s98, s110 (all on silicon; s70 end ramp and two s98 scattered-light stretches cut), 48,655 cadences. Blind BLS (0.7-30 d, single-cadence outliers clipped) top peak 16.9754 d; next peaks 1.738 d (out-of-periastron pulsation-like wiggles) and 8.488 d; nothing at the 4.764 d OrbitalAlternative period. 7 features timed: P 16.97546 +- 0.00013 d, O-C rms 27 min (the template fit is pulled by the asymmetric profile). Odd/even 2.33 +- 0.17 vs 2.47 +- 0.12 ppt. The profile is not an eclipse: a hump ~4 h before periastron, then a smooth, asymmetric trough 5.7 h after it. A Kumar et al. heartbeat model with e and omega free fits the whole profile with e 0.738 +- 0.001, omega 42.9 +- 0.7 deg (Gaia 0.777 +- 0.046, 42.7 +- 4.2), inclination at the 90 deg bound (degenerate with amplitude); residual rms 484 ppm and flat through the conjunction. A 1-8 h box scanned +-6 h around conjunction A in the residuals fits at most 0.13 ppt, 0.4-0.9 sigma against the 2-h red-noise factor 4.4. With Gaia's e and omega fixed, the residuals keep a 0.47 ppt, 3.9-sigma (red) mismatch 2 h after the conjunction that the free-e fit removes. Second look: TESS-SPOC FFI PDCSAP s5/32/70/71, the same 2-3.5 ppt hump-and-trough at 5 periastron passages. No difference images: the light curve already excludes an eclipse.

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 3294693327140162432 (also an OrbitalAlternative row at 4.764 d with no TESS counterpart): P 16.97324 +- 0.00090 d (TESS - Gaia +2.4 sigma), e 0.777 +- 0.046, omega 42.7 +- 4.2 deg, astrometric inclination 69 +- 13 deg; trough minimum on conjunction A, dphi -0.0008 +- 0.0028 (full-covariance MC); conjunction A lies ~6 h after periastron in this orbit, so the match is the periastron coincidence.

**Prior evidence.** SPOC 2-min s5 data-validation products (a TCE) on MAST; IJspeert+2024 only in its OBAF input sample (tessobaf), not obaf-eb1/eb2. Not in VSX (60"; the only entry is an RS CVn star at 58"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, IJspeert+2021 eb-cat, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the eclipses-by-appointment catalogue (5" and git grep). SIMBAD HD 30687 (HIP 22475), F2, type PM*, no variability literature.

**Limitation.** Not an eclipse: periastron heartbeat (orbit-locked tidal variability), excluded with the smooth/ellipsoidal class.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [hb_fit.png](hb_fit.png) · [hb_fit2.png](hb_fit2.png) · [lc_unfolded.png](lc_unfolded.png) · [rawcut.png](rawcut.png) · [secondlook_TESS-SPOC.png](secondlook_TESS-SPOC.png)

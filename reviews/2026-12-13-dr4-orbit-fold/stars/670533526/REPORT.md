# TIC 670533526 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 7.87527 +- 2e-05 d, T0 = BTJD 2018.2313; primary 1.4 ppt, 20 events; no secondary measured; sectors 19|25|52|53|59|73|79.

**Interpretation.** Heartbeat star (eccentric A-type SB2), not an eclipsing binary: a smooth ~30 h wide, 1.4 ppt dip with shallow humps either side recurs at every periastron of the e = 0.36 Gaia DR4 SB2 orbit, where conjunction B also falls (omega 269 deg), and a Kumar et al. (1995) tidal-distortion model fits it completely.

**Evidence.** Own 15x15 TESScut aperture photometry (19-25 px; all cutouts on silicon), s19, s25, s52, s53, s59, s73, s79 (s86 dropped for scattered-light ramps; scattered-light stretches in s25, s73 and s79 cut), 2.5 d detrending window, 37,945 cadences. Blind BLS (0.7-30 d) top peak 7.8759 d. The feature is a smooth V ~30 h edge to edge, 1.4 ppt deep, with +0.3-0.6 ppt humps ~1 d either side; 20 features timed scatter by 95 min rms (chi2r 209). Odd/even 1.33 +- 0.17 vs 1.46 +- 0.09 ppt. A central eclipse of two ~2 Rsun A stars at periastron (~240 km/s) would last ~6 h. A Kumar et al. heartbeat model (e, omega, inclination, periastron time free) fits the profile: e 0.394 +- 0.005, omega 265.7 +- 0.7 deg (Gaia 0.358, 269.4), i 42 +- 2 deg, periastron 0.6 h before the dip minimum; residuals flat. A 1-8 h box scanned +-6 h around the conjunction fits <= 0.11 ppt, <= 1.0 sigma against the 2-h red-noise factor 4.2. Second look: QLP SAP of TIC 468394784, 9 sectors, the same 1.4 ppt feature at 22 periastron passages, 53 min timing scatter. No difference images: the light curve already excludes an eclipse.

**Gaia DR4 orbit.** Gaia DR4 SB2 497555816463497600: P 7.875573 +- 0.000104 d (TESS - Gaia -2.8 sigma), e 0.358 +- 0.007, omega 269.4 +- 0.9 deg, K1 48.2, K2 57.5 km/s; dip minimum on conjunction B, dphi +0.0028 +- 0.0008 (full-covariance MC); conjunction B lies 0.9 h after periastron in this orbit, so the match is the periastron coincidence; conjunction A (apastron) at phase 0.500, nothing there.

**Prior evidence.** TIC 670533526 is a TIC v8 DUPLICATE of TIC 468394784 (HD 31096 = HIP 23195; same Gaia DR3 source), and its contamination ratio 1.01 is the duplicate counting itself. Under either TIC: IJspeert+2024 only in its OBAF input sample (tessobaf, as 468394784); no SPOC/TESS-SPOC TCE (TESS-SPOC light curves s52-s86 without DV products). Not in VSX (60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, IJspeert+2021 eb-cat, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI, or the eclipses-by-appointment catalogue. SIMBAD HD 31096, A0, type SB*; WDS YSC 147 (speckle pair, 0.1", 8.2 + 9.8 mag); Gaia RUWE 5.8.

**Limitation.** Not an eclipse: periastron heartbeat (orbit-locked tidal variability), excluded with the smooth/ellipsoidal class.

**Catalogue corrections.** TIC 670533526 is a TIC duplicate of TIC 468394784 (HD 31096); work and cite it under 468394784.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [hb_fit2.png](hb_fit2.png) · [lc_unfolded.png](lc_unfolded.png) · [rawcut.png](rawcut.png) · [secondlook_pw_QLP.png](secondlook_pw_QLP.png)

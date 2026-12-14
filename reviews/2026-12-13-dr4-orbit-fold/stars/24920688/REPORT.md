# TIC 24920688 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 5.9955534 +- 6.2e-06 d, T0 = BTJD 2698.7429; primary 5.2 ppt, 18 events; no secondary measured; sectors 8|9|35|99|110|111.

**Interpretation.** Heartbeat star, not an eclipsing binary: the 5.2 ppt, ~20 h wide smooth V-shaped dip, preceded by a +1-2 ppt hump, recurs at every periastron of the e = 0.44 Gaia DR4 SB1 orbit and is fitted by a Kumar et al. (1995) tidal-distortion model on the Gaia e and omega; coherent orbital harmonics at 3, 4 and 13 f_orb are present. The amplitude matches tides on an F2IV star (R 2.4 Rsun) at r_peri ~10 Rsun.

**Evidence.** Own 15x15 TESScut aperture photometry (22-25 px), s8, s9, s35, s99, s110, s111 (s89 cutout off silicon, dropped; ramps after the s8 and s35 gaps cut), 2.5 d detrending window, 24,195 cadences. Blind BLS (0.7-30 d) top peak 5.9955 d. The feature is a smooth V about 20 h edge to edge (FWHM ~10 h), 5.2 ppt deep, with a hump ~10 h before it; 18 features timed with the folded template scatter by 34 min rms (P 5.9955534 +- 0.0000062 d), where eclipses of this depth on a T 6.8 star time to ~1 min. Odd/even depths 4.89 +- 0.21 vs 5.19 +- 0.32 ppt. At conjunction A, 20 deg of true anomaly past periastron, the relative transverse speed is ~240 km/s: a central eclipse of the F2IV star by the ~0.6 Msun companion the mass function allows would last ~5 h, not 20 h. A Kumar et al. heartbeat model with Gaia's e and omega fixed, plus harmonics 1, 2, 3, 4 and 13 f_orb, fits the profile: periastron 2698.6477 +- 0.0020 BTJD (2.4 sigma from Gaia's T_p carried 294 cycles), inclination at the 90 deg bound (poorly constrained), dip minimum 2.3 h after periastron. With it removed, a 1-6 h box at the conjunction (+-2 h scan) fits 0.29-0.46 ppt, 0.7-1.6 sigma against the 2-h red-noise factor 5.6 (a slight underfit of the dip bottom, not an eclipse). Second look: SPOC 2-min s35 PDCSAP shows the same 4.8-6.1 ppt feature at every periastron with 23 min timing scatter. No difference images: the light curve already excludes an eclipse.

**Gaia DR4 orbit.** Gaia DR4 SB1 5632065180175615616 (also an OrbitalAlternative row at 5.99534 d, e 0.34, same orbit): P 5.995488 +- 0.000019 d (TESS - Gaia +3.2 sigma), e 0.444, omega 69.9 deg; dip minimum near conjunction A but 42 min before it, dphi -0.0049 +- 0.0005 (full-covariance MC, 10.7 sigma), as expected for a heartbeat minimum rather than an eclipse; conjunction B at phase 0.611, nothing there.

**Prior evidence.** SPOC 2-min s35 data-validation products (a TCE) on MAST; Kostov+2025 table 2 (machine-learning target list); IJspeert+2024 only in its OBAF input sample (tessobaf), not obaf-eb1/eb2. Not in VSX (60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, IJspeert+2021 eb-cat, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the eclipses-by-appointment catalogue (5" and git grep). SIMBAD HD 82314 (HIP 46617), F2IV, type PM*, no variability literature.

**Limitation.** Not an eclipse: periastron heartbeat (orbit-locked tidal variability), excluded with the smooth/ellipsoidal class.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [hb_fit.png](hb_fit.png) · [lc_unfolded.png](lc_unfolded.png) · [secondlook_SPOC.png](secondlook_SPOC.png)

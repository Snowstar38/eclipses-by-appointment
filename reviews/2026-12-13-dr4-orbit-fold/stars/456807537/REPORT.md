# TIC 456807537 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 6.69148 +- 5e-05 d, T0 = BTJD 2828.503; primary 2.1 ppt, 9 events; no secondary measured; sectors 56|82|83.

**Interpretation.** Heartbeat star (with gamma Dor-like pulsation), not an eclipsing binary: the ~2 ppt, ~1 d wide smooth trough and the +1 ppt hump ~12 h before it recur at every periastron of the e = 0.31 Gaia DR4 SB1 orbit and are fitted by a Kumar et al. (1995) tidal model on Gaia's e and omega. The trough is periastron-locked, 4-5 h after periastron and ~2 h before conjunction A, which is why the conjunction Monte Carlo called it inconsistent.

**Evidence.** Own 15x15 TESScut aperture photometry (22-23 px), s56/s82/s83 (all TESS has, 200 s), 31,156 cadences; scatter 320 ppm per cadence from pulsation (BLS power at 0.95 d). The unfolded light curve shows a rise then a smooth V at each periastron, its shape changing from event to event; the kit's template times scatter by up to +-4.5 h (rms 158 min, chi2r 2e4) and its blind BLS (0.6-30 d) lands at 6.630 d rather than the orbit. A Kumar et al. heartbeat model (Gaia e 0.315, omega 60.9 deg fixed; periastron, inclination, amplitude free) plus orbital harmonics 1-7 fits the folded profile: periastron 2828.3089 +- 0.0077 BTJD, 0.8 sigma from Gaia's T_p; trough minimum 4.7 h after periastron; inclination at the 90 deg bound (unconstrained). With it removed, a 1-6 h box centred on Gaia's conjunction A (+-2 h scan) fits 41-61 ppm +- 131-224 ppm (2-h red-noise factor 5.1): no eclipse. Second look: TESS-SPOC PDCSAP s56/s82/s83 shows the same feature at every periastron; the same model gives periastron 1.7 sigma from Gaia's and boxes of 58-80 +- 109-193 ppm. No difference images: the shape decides.

**Gaia DR4 orbit.** Gaia DR4 SB1 1775505880638434432 (one DR4 solution): P 6.691480 +- 0.000048 d, e 0.315 +- 0.007, omega 60.9 +- 0.7 deg, K1 46.5 km/s; the trough sits 2.1 h before conjunction A (search dphi -0.013, mcconj [-0.015,-0.011]) and 4.7 h after periastron; heartbeat-model periastron 0.8 sigma from Gaia's T_p. The feature belongs to the orbit's periastron, not to a conjunction.

**Prior evidence.** None found. Not in VSX (60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary or vari_classifier_result, IJspeert+2024 obaf-eb1/eb2 (only its OBAF input sample, tessobaf), IJspeert+2021 eb-cat, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). No SPOC/TESS-SPOC TCE. SIMBAD HD 210617 (HIP 109532), A3, type '*', 18 references (photometric and RV surveys, PASTEL, Gaia proper-motion-anomaly binarity, TESS asteroseismic target list).

**Limitation.** Not an eclipse: periastron heartbeat (orbit-locked tidal variability), excluded with the smooth/ellipsoidal class.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_tesscut.png](fold_tesscut.png) · [hb_fit.png](hb_fit.png) · [hb_fit_tspoc.png](hb_fit_tspoc.png) · [lc_raw.png](lc_raw.png)

# TIC 4429239 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 3.710875 +- 6e-05 d, T0 = BTJD 2574.09; primary 1.3 ppt, 16 events; no secondary measured; sectors 20|47|60.

**Interpretation.** Heartbeat star, not an eclipsing binary: a smooth ~1.3 ppt dip about 20 h wide with a hump on each side, recurring at every periastron of the e = 0.34 Gaia DR4 SB1 orbit and fitted by a Kumar et al. (1995) equilibrium-tide model on Gaia's e and omega. The dip falls at conjunction B, 3 h before the fitted periastron.

**Evidence.** Own 15x15 TESScut aperture photometry (24-25 px apertures; all cutouts on silicon), s20 (30-min), s47 and s60 (200-s), 12,790 cadences. Blind BLS (0.7-30 d) top peak 3.7109 d. My photometry shows 1.3 ppt where the QLP search fold had 0.29 ppt (QLP's detrending removed most of a feature this wide). The feature is a smooth V about 20 h edge to edge, flanked by +0.5-1 ppt humps; 16 features timed with the folded template scatter by 33 min rms (chi2r 66; P 3.710875 +- 0.000057 d), where eclipses timed in the same kit scatter by 1-3 min. A central eclipse of the A star (R 2.7 Rsun) by any companion allowed by the mass function (0.0060 Msun, M2 >~0.3 Msun), at ~250 km/s relative speed near conjunction B, would last ~4.6 h, not 20 h. A Kumar et al. heartbeat model with Gaia's e and omega fixed plus orbital harmonics 1 and 2 (no tidally excited harmonics above 4x the median) fits the whole profile: periastron 2574.2165 +- 0.0043 BTJD, 1.2 sigma from Gaia's T_p; inclination at the 90 deg bound (unconstrained). With it removed, a box eclipse of 1-6 h centred on the conjunction (+-2 h scan) fits 16-53 ppm +- 34-56 ppm white (+-128-224 ppm with the 2-h red-noise factor 4.0): no eclipse. Second look: TESS-SPOC PDCSAP s20/s47/s60 shows the same 1.4 ppt feature at all 16 periastra with the same 33 min timing scatter (own P 3.711013 +- 0.000066 d). No difference images: the light curve already excludes an eclipse.

**Gaia DR4 orbit.** Gaia DR4 SB1 894633789313896448 (the only DR4 row): P 3.711038 +- 0.000144 d (TESS - Gaia -1.1 sigma), e 0.339 +- 0.055, omega 291.0 deg; feature minimum on conjunction B, dphi -0.0011 +- 0.0081 (full-covariance MC on the recentred TESScut ephemeris; the search fold's mcconj -0.0149 [-0.0225, -0.0075] used QLP's epoch); conjunction B lies 3 h before periastron in this orbit, so the conjunction match is the periastron coincidence; heartbeat-model periastron 1.2 sigma from Gaia's T_p.

**Prior evidence.** None found. Not in VSX (60"), Prsa+2022, IJspeert+2024 obaf-eb1/eb2 (only its OBAF input sample, tessobaf), IJspeert+2021 eb-cat, Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue (5" and git grep). No SPOC/TESS-SPOC TCE (s20/s47/s60 TESS-SPOC light curves only). SIMBAD BD+35 1680, type '*'.

**Limitation.** Not an eclipse: periastron heartbeat (orbit-locked tidal variability), excluded with the smooth/ellipsoidal class.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [hb_fit.png](hb_fit.png) · [secondlook_TESS-SPOC.png](secondlook_TESS-SPOC.png)

# TIC 4581909 (R1874)

**Published first as an eclipsing binary by Liu et al. 2026; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

**Tier:** confirmed. **Claim basis:** earlier public TESS pipeline detection.

**Ephemeris:** P = 7.0972296 +- 4.9e-06 d, T0 = BTJD 3209.56299; primary 49.0 ppt, 7 events; secondary 2.3 ppt at phase 0.514; sectors 42|70.

**Interpretation.** Grazing eclipses of a G3V star (HD 219201 = WDS J23141-0855C) by an M dwarf (Gaia DR4 SB1 f(m) 0.0088 -> m2 ~0.24 Msun) in a slightly eccentric 7.097 d orbit; the 2.3 ppt secondary at phase 0.514 matches the Gaia e, omega prediction (0.516).

**Evidence.** Own TESScut 15x15 aperture photometry (r=1.5 px; s92 cutout empty, unusable): blind BLS top peak 7.09713 d; six TESS eclipse times give P 7.097230(7) d, O-C rms 0.4 min, and with the K2 C19 eclipse P 7.0972296(49) d over 2018-2023, all O-C < 0.7 min. Odd/even Gaussian depths 50.9+/-0.5 / 49.8+/-0.3 ppt (my aperture, diluted), 2P-fold box 42.3/43.0 ppt; secondary 2.0-2.4 ppt at phase 0.514 in both sectors, in my photometry and in PDCSAP, none at 0.5, so P is not 2P. Difference images (pixel-integrated Gaussian, statistical plus model-systematic errors): s42 (2 events) deficit 0.3" (0.1 sigma) from the fitted target, s70 (4 events) 7.9" (2.3 sigma). The only Gaia DR3 source within 60" is G 20.15 at 52" (would need >100x the flux); the two bright WDS components just outside, G 8.01 at 62.5" and G 7.43 at 78.1" (capable, needing 6.2% and 5.4%), are 64-86" from the deficit (17-27 sigma). Second look: K2 C19 K2SFF shows the eclipse at BTJD 1371.3806, O-C +0.3 min against the TESS ephemeris, 54 ppt; SPOC 2-min s42 and TESS-SPOC s70 PDCSAP give 48-49 ppt box depths and event O-C < 1 min. Gaia DR3 epoch photometry not retrieved (archive 503).

**Gaia DR4 orbit.** Primary on conjunction A (round 1: T0 - conj A -0.0024 phase, MC window 0.019; with the round-2 epoch -0.003); P_TESS - P_Gaia -0.1 sigma; secondary phase 0.514 vs 0.516 predicted from Gaia e 0.094, omega 74.5 deg.

**Prior evidence.** SPOC 2-min s42 TCE (DV: 14.1947 d = 2P, 49.2 ppt, epoch 2450.1595) and TESS-SPOC s70 TCE (7.097194 d, 50.7 ppt); never promoted to TOI/CTOI; Kostov+2025 table 2 (unvetted ML list). VSX lists only a Gaia DR3 ROT classification without period; Gaia DR3 vclassre SOLAR_LIKE.

**Catalogue corrections.** VSX type ROT (Gaia DR3 classifier) should be EA; P 7.0972296 d. Round-1 centroid concern resolved by difference images.

**Plots:** [diff_s42.png](diff_s42.png) · [diff_s70.png](diff_s70.png) · [fold.png](fold.png) · [secondlook.png](secondlook.png)

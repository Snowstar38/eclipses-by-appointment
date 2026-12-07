# TIC 209558524 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.816567 +- 1e-06 d, T0 = BTJD 4062.55011; primary 23 ppt, 46 events; secondary none ppt at phase -; sectors 11|38|65|99|100|101|102.

**Interpretation.** Eccentric (Gaia e 0.21) B8 IV eclipsing binary with a tidally excited periastron (heartbeat) brightening; one eclipse per orbit, at conjunction A; no secondary at conjunction B.

**Evidence.** Own 15x15 TESScut aperture photometry in s11, 38, 65, 99, 100, 101, 102: 46 V-shaped primary eclipses, FWHM 3.3 h, 23 ppt below the local shoulders (31.8 ppt below the orbit-mean level, because the eclipse sits on a ~1% periastron dip; heartbeat hump peaks 0.15 in phase earlier). Blind BLS on s99-102 (0.5-20 d) peaks at 3.8168 d (2P, P/2 next); individual eclipse times give P 3.816567 +- 0.000001 d, O-C rms 1.9 min, chi2r 0.9. Doubled period excluded: odd/even depths within each sector group agree (s65 27.08 +- 0.05 vs 26.95 +- 0.08; s99-102 29.78 +- 0.20 vs 29.39 +- 0.47, template units) and odd-even timing differs by -0.2 +- 0.5 min; no secondary at Gaia's conjunction B (phase 0.617: <1 ppt, within the heartbeat residuals of 1.6 ppt rms) or at 0.5. The eclipse depth grows from 19-23 (s11, s38) to 21.6 (s65) to 24 ppt (s99-102) in matched core measures; s11 is 30-min cadence and s38 has the star on the detector edge, so only the s65-to-s99 step is clean. Difference images (2-D Gaussian fit to out-minus-in) in s11, s65, s99, s100, s101, s102: deficit 0.2, 0.1, 0.3, 0.3, 0.4, 0.5" (<=0.3 sigma) from the fitted out-of-eclipse stellar image and 1.0, 2.9, 2.2, 2.5, 3.5, 2.5" (0.6-2.2 sigma) from the Gaia position, with the same offset in the stellar image (WCS); s38 not used (star on the CCD edge). No Gaia DR3 source within 60" is capable: G 13.40 at 13.3" and G 13.78 at 7.9" would need 350% and 500% dips. Second look: TESS-SPOC FFI PDCSAP s65, all 7 events at 22.3-23.3 ppt (core mean), on the same ephemeris.

**Gaia DR4 orbit.** SB1 P 3.816561 +- 0.000114 d (TESS +0.06 sigma), e 0.208, w 27.6 deg: primary on conjunction A (primary eclipsed), dphi +0.0038 [-0.030, +0.036] (+0.4 h, 819 cycles); conjunction B at phase 0.617, no eclipse there.

**Prior evidence.** IJspeert+2024 OBAF EB candidate list (J/A+A/691/A242 obaf-eb1, score 1, no period given). VSX and Gaia DR3 vclassre list only ACV|CP|MCP|roAm|roAp|SXARI with no period; SIMBAD HD 122227 '*' B8IV. Not in Prsa+2022, Kostov+2025 tables 2-4, Gaia DR3 veb, ASAS-SN variables, Schanche+2019, TOI/CTOI, or the paper's accepted systems (none within 5", no git grep hit).

**Catalogue corrections.** VSX/Gaia DR3 class ACV|roAm|roAp|SXARI (no period) misses the binary: eclipsing binary with heartbeat, P 3.816567 d.

**Plots:** [diff_s100.png](diff_s100.png) · [diff_s101.png](diff_s101.png) · [diff_s102.png](diff_s102.png) · [diff_s11.png](diff_s11.png) · [diff_s65.png](diff_s65.png) · [diff_s99.png](diff_s99.png) · [fold.png](fold.png) · [secscan.png](secscan.png) · [spoc.png](spoc.png)

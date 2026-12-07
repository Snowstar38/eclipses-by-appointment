# TIC 19321805 (R1877)

**Tier:** probable. **Claim basis:** no earlier eclipse candidate in the sources checked.

**Ephemeris:** P = 4.56854 +- 0.00014 d, T0 = BTJD 3496.61199; primary 7.6 ppt, 5 events; secondary none ppt at phase -; sectors 80.

**Interpretation.** Grazing eclipse of an A2-F0 subgiant (G 8.1) by a low-mass companion (Gaia SB1 f(m) 0.0036 Msun, m2 ~0.2 Msun); 7.6 ppt, 2.9 h FWHM, much shorter than a central chord, so b ~0.95.

**Evidence.** Own 15x15 TESScut aperture photometry (12 px) of the only sector, s80: 5 eclipses, 7.3-8.0 ppt, FWHM 2.9 h. Blind BLS (0.5-13 d) peaks at 4.5692 d (2P and P/2 next); individual eclipse times give P 4.56854 +- 0.00014 d, O-C rms 0.5 min, consistent with Gaia's 4.568650 +- 0.000035 (-0.8 sigma combined). Doubled period: timing odd-even +0.2 +- 0.6 min; per-event depths scatter 7.3-8.0 ppt with both deep events on different parities (formal odd/even 7.40 vs 7.61, 3 sigma on formal errors that the event scatter exceeds), and the spectroscopic period equals P. Secondary: none claimed; the highest off-primary feature is 0.4 ppt at phase 0.515 (about 3 sigma in both reductions), where Gaia's e cos w puts conjunction B (0.516). Difference image s80 (5 events, 2-D Gaussian fit): deficit 2.2" (1.1 sigma) from the fitted out-of-eclipse stellar image and 5.3" (2.7 sigma) from the Gaia position, the same direction as the image-vs-WCS offset; no Gaia DR3 source within 60" is capable (brightest neighbours G 14.00 at 56" and G 14.43 at 40" need 174% and 258%; G 16.74 at 8.4" needs 2170%). Second look: TESS-SPOC FFI PDCSAP s80, 3 fully covered events at 6.8-6.9 ppt (51 sigma over random-phase controls).

**Gaia DR4 orbit.** SB1 P 4.568650 +- 0.000035 d, e 0.027, w 19 deg: primary on conjunction A, dphi -0.0015 [-0.046, +0.042] (560 cycles); conjunction B at phase 0.516.

**Prior evidence.** Kostov+2025 table 2 only (unvetted machine-learning list, J/ApJS/279/50/table2). Not in Kostov+2025 vetted tables 3-4, Prsa+2022, IJspeert+2024 EB list (in their parent OBAF sample only), Gaia DR3 veb/vclassre, ASAS-SN variables, Schanche+2019, VSX (only an RRc at 45", G 17.7, unrelated), TOI/CTOI, or the paper's accepted systems (none within 5", no git grep hit). SIMBAD HD 167306 '*' A2.

**Limitation.** Only one TESS sector exists (s80), so the difference image is from one sector, not two.

**Plots:** [diff_s80.png](diff_s80.png) · [fold.png](fold.png) · [secscan.png](secscan.png) · [spoc.png](spoc.png)

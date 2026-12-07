# TIC 39827406 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 11.142965 +- 6e-06 d, T0 = BTJD 2006.46482; primary 252 ppt, 8 events; secondary none ppt at phase -; sectors 24|25|51|52|78.

**Interpretation.** Detached, eccentric (Gaia e 0.57) double-lined eclipsing binary with a delta Sct/gamma Dor component; only the primary eclipse (at Gaia conjunction A, small separation) is seen, the other conjunction is at 2.8x the separation and ungrazed.

**Evidence.** Own 15x15 TESScut aperture photometry (11-14 px aperture) in s24, 25, 51, 52, 78: 8 primary eclipses (s78 covers none), V-shaped, 252 ppt deep, FWHM 2.7 h, total ~4.5 h. Blind BLS on s24+25 (0.5-25 d) peaks at 11.1446 d (next peaks 2P and P/2 aliases); individual eclipse times give P 11.142965 +- 0.000006 d, O-C rms 0.7 min. Odd/even depths 251.0 +- 0.9 vs 252.3 +- 0.4 ppt and timing difference -0.2 +- 0.4 min, so the doubled period is excluded; no secondary at Gaia's conjunction B (phase 0.276: -3 ppt) or 0.5 (+4 ppt, within the pulsation noise). Difference images (2-D Gaussian fit to out-minus-in) in s24, s25, s51, s52 put the deficit 1.0", 2.6", 2.0", 1.4" from the target's Gaia position (0.7, 1.6, 1.3, 0.9 sigma) and 0.2", 0.4", 0.3", 0.1" (<=0.3 sigma) from the fitted out-of-eclipse stellar image; no Gaia DR3 source within 60" is capable (brightest neighbour G 14.21 at 54" would need a 3700% dip). Second look: TESS-SPOC FFI PDCSAP light curves, all 8 events recovered at 229-244 ppt (fold 233 ppt, 104 sigma over random-phase controls).

**Gaia DR4 orbit.** AstroSpectroSB2 P 11.143613 +- 0.000285 d, e 0.569, w 123.9 deg: primary falls on conjunction A (primary eclipsed), dphi -0.0009 [-0.0040, +0.0022] (-0.2 h); conjunction B at +0.276 excluded. TESS P is -2.3 sigma from Gaia P.

**Prior evidence.** IJspeert+2024 OBAF EB candidate list (J/A+A/691/A242 obaf-eb1, score 4, no period given). VSX and Gaia DR3 vclassre list only a DSCT|GDOR|SXPHE pulsator (P 1.66943 d); SIMBAD HD 146737 'Pu*' F2. Not in Prsa+2022, Kostov+2025 t2-4, Gaia DR3 veb, ASAS-SN variables, Schanche+2019, TOI/CTOI, or the paper's accepted systems (none within 5", no git grep hit).

**Catalogue corrections.** VSX/Gaia DR3 class DSCT|GDOR|SXPHE with P 1.66943 d misses the binary: it is an eclipsing binary (EA), P 11.142965 d; the pulsation is real but secondary.

**Plots:** [diff_s24.png](diff_s24.png) · [diff_s25.png](diff_s25.png) · [diff_s51.png](diff_s51.png) · [diff_s52.png](diff_s52.png) · [fold.png](fold.png) · [secscan.png](secscan.png) · [spoc.png](spoc.png)

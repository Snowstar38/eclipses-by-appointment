# TIC 259675295 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.2322257 +- 2e-07 d, T0 = BTJD 3019.19022; primary 11.2 ppt, 114 events; secondary 0.5 ppt at phase 0.4992; sectors 3|5|30|32|66|93|97|98.

**Interpretation.** Detached eclipsing binary HD 31671 (HIP 22839, F7IV, G 8.44) on the Gaia DR4 SB1 orbit, with ellipsoidal modulation (cos 2phi semi-amplitude 3.2 ppt): flat-bottomed 11.2 ppt primary, 0.5 ppt secondary at phase 0.4992 (near-circular), so the eclipses are of a small, faint companion.

**Evidence.** Own TESScut 15x15 aperture photometry in 8 of 12 sectors (s3, 5 at 30 min; s30, 32 at 10 min; s66, 93, 97, 98 at 200 s; s13 cutout is blank). Blind BLS on s3-5 finds 2.23225 d; 114 primary times give P 2.2322257 +- 0.0000002 d (O-C rms 2.6 min, error scaled by chi2r), -0.3 sigma from Gaia DR4. Odd/even 15.89+-0.12 / 15.90+-0.05 ppt and timing -0.3 / -0.2 min, with a secondary present: no doubling. Against a 4-harmonic phase curve (ellipsoidal 3.2 ppt) the primary is 11.2 ppt and the secondary 0.52 +- 0.05 ppt at phase 0.4992 +- 0.0003 (115 events); against a flat baseline they read 15.9 / 4.3 ppt. Difference images (per-pixel template fits) in all 8 sectors: deficit 1.92" (1.2 sigma, s3), 0.16" (s5), 0.15" (s30), 0.17" (s32), 0.23" (s66), 0.53" (s93), 0.34" (s97), 0.20" (s98) from the out-of-eclipse stellar image, each < 1.3 sigma; 113 events pooled 0.12" (1.1 sigma); deficit/image ratio 15-16 ppt in every sector. Only 8 Gaia DR3 sources within 60"; none is capable (brightest neighbour G 17.11). Second look: SPOC 2-min PDCSAP, 11 sectors, a distinct reduction: 124 primaries with mean O-C +0.01 min (rms 0.7 min) on this ephemeris and an independent P 2.2322254 +- 0.0000001 d; ASAS-SN V3 g dims 17 +- 4 mmag at primary (control sd 5 mmag; weak at this depth).

**Gaia DR4 orbit.** primary on conjunction A, dphi -0.008 (round 1; mc_conj p 0.17, window 0.019); secondary on conjunction B; P agrees at -0.3 sigma; secondary phase gives e cos w ~ -0.001 vs Gaia -0.016 +- 0.013 (1.2 sigma)

**Prior evidence.** Prsa+2022 TESS EB catalogue (P 2.2322261 d, morph 0.648); IJspeert+2024 OBAF EB list (obaf-eb1). SIMBAD HD 31671 (F7IV) cites only Prsa+2022 for variability; not in VSX.

**Plots:** [diff_s03.png](diff_s03.png) · [diff_s05.png](diff_s05.png) · [diff_s30.png](diff_s30.png) · [diff_s32.png](diff_s32.png) · [diff_s66.png](diff_s66.png) · [diff_s93.png](diff_s93.png) · [diff_s97.png](diff_s97.png) · [diff_s98.png](diff_s98.png) · [fold.png](fold.png) · [phasecurve.png](phasecurve.png) · [second_asassn.png](second_asassn.png) · [spoc2.png](spoc2.png)

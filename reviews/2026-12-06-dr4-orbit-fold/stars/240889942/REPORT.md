# TIC 240889942 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 10.8858312 +- 9e-07 d, T0 = BTJD 2909.8475; primary 46.2 ppt, 8 events; secondary 10.3 ppt at phase 0.4891; sectors 17|18|58|85.

**Interpretation.** Detached eclipsing binary HD 6784 (A0, G 8.02) on the Gaia DR4 SB1 orbit: 46 ppt primary, 10 ppt secondary at phase 0.4891 (e cos w ~ -0.017, consistent with Gaia e 0.008 +- 0.013).

**Evidence.** Own TESScut 15x15 aperture photometry in s17, s18 (30 min), s58, s85 (200 s), 0.38 ppt rms per cadence. Blind BLS on s17-18 finds 10.8804 d (all-data refine 10.88576); 8 primary times give P 10.8858312 +- 0.0000009 d (O-C rms 0.19 min; Gaia DR4 10.886021 +- 0.00028, -0.7 sigma). Odd/even primaries 46.36+-0.06 / 46.33+-0.09 ppt (timing -0.17 / +0.16 min, with a distinct secondary): no doubling; secondary 10.3 ppt at phase 0.48905 +- 0.00002 from 10 events. Difference images (2-D Gaussian and an empirical-PRF shift fit) in four sectors: the deficit is shifted 0.41" (1.7 sigma, s17), 0.09" (0.6 sigma, s18), 0.08" (0.6 sigma, s58), 0.60" (2.3 sigma, s85) from the out-of-eclipse stellar image (6 events pooled: 0.20", 1.3 sigma), and the deficit/image ratio is 46-47 ppt in every sector (the whole stellar PSF dims by the eclipse depth); Gaussian positions lie 0.5-2.0" from the WCS target position. No Gaia DR3 source within 60" is capable (brightest neighbour G 16.23 would need >100x the depth). Second look: TESS-SPOC PDCSAP (s17, 18, 58, 85) folded on this ephemeris shows the 46.0 ppt primary and 10.1 ppt secondary, 7 primaries with mean O-C +0.15 min and an independent P 10.885828 +- 0.000009 d; ASAS-SN Sky Patrol V3 g (3789 points, BTJD 1282-4361) dims 47 +- 7 mmag at primary (control phases sd 14 mmag).

**Gaia DR4 orbit.** primary on conjunction A, dphi +0.008 (68% +0.004..+0.012; correlated w-T_p MC from round 1, half-duration/P 0.018); P agrees at 0.7 sigma

**Prior evidence.** IJspeert+2021 (J/A+A/652/A120 eb-cat): EB, P 10.85648 d, score 0.95, depths 0.034/0.008; IJspeert+2024 (J/A+A/691/A242 obaf-eb1): EB candidate, score 2 (SPOC-y2 P 10.866, QLP-y2 10.856 d). VSX lists it only as ACV|roAm|roAp|SXARI from the Gaia DR3 classifier.

**Catalogue corrections.** IJspeert+2021 eb-cat period 10.85648 d wrong (and IJspeert+2024 10.866/10.856); true 10.8858312 d. VSX type ACV|roAm|roAp|SXARI (Gaia DR3 classifier) should be EA, P 10.8858312 d, primary 46 ppt

**Plots:** [diff_s17.png](diff_s17.png) · [diff_s18.png](diff_s18.png) · [diff_s58.png](diff_s58.png) · [diff_s85.png](diff_s85.png) · [fold.png](fold.png) · [second_asassn.png](second_asassn.png) · [spoc2.png](spoc2.png)

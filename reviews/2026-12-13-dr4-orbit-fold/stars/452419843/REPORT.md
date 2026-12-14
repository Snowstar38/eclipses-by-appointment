# TIC 452419843 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.8606752 +- 5e-07 d, T0 = BTJD 3178.91843; primary 14.4 ppt, 48 events; secondary 1.74 ppt at phase 0.501; sectors 10|37|64|93.

**Interpretation.** Short-period F-type binary (TIC Teff 6400 K) on a circular orbit: V-shaped (probably grazing) 14.4 ppt primary at Gaia DR4 conjunction A, 1.7 ppt secondary at phase 0.501 on conjunction B, ~4 ppt ellipsoidal modulation.

**Evidence.** Own 15x15 TESScut aperture photometry (21-26 px apertures), sectors 10, 37, 64, 93, 26,804 cadences. Blind BLS (0.6-12 d) top peak 1.86067 d (0.9303 = P/2, 3.7214 = 2P). 48 primaries fitted with the folded template: P 1.8606752 +- 0.0000002 d, T0 3178.91843 +- 0.00006 BTJD, O-C rms 0.9 min; Kostov's P agrees and their T0 falls 0.8 min from this ephemeris. Depth 14.4 ppt (12-15 ppt by sector, aperture-dependent), 1.8 h. Odd/even depths 14.20 +- 0.26 vs 14.38 +- 0.25 ppt, times -0.03 +- 0.19 vs +0.06 +- 0.18 min: P not doubled. Secondary 1.74 +- 0.05 ppt at phase 0.5010, in all four sectors (1.4-2.0 ppt). Second TESS reduction: TESS-SPOC PDCSAP (sectors 10-12, 37-39, 64-66) folded on this ephemeris recovers 93 primaries (box depth 14.6 ppt, mean O-C +0.25 min, scatter 0.9 min; its own P 1.8606747) and the secondary (2.10 +- 0.06 ppt at 0.501). Fable 5's ASAS-SN target pass shows the eclipse at 4.4 sigma (V, 17.7 mmag). Known recovery: no difference images run.

**Gaia DR4 orbit.** Gaia DR4 SB1 5215376524088366336: P 1.8606661 +- 0.0000116 d (TESS-Gaia +0.8 sigma), e 0.015 +- 0.013. Primary on conjunction A, dphi +0.005 (kit, TESS ephemeris carried to the Gaia epoch); the fold's covariance MC gives +0.005 [-0.004, +0.011] (~0.7 sigma). The kit's uncorrelated MC (sigma 0.25) is meaningless at e ~ 0.015. Conjunction B predicted at phase 0.504; secondary at 0.501. DR4 holds two more solutions for this source: an astrometric Orbital at 78.514 +- 0.278 d (e 0.24, significance 5.7) and an OrbitalAlternative at 1.86025 d; the SB1 at the fold's period is the one used. Per-sector mean eclipse O-C (+1.3, +0.3, -0.3, +0.3 min in s10/37/64/93) exceeds the formal errors, which fits light-time in a 78.5-d tertiary orbit; not modelled.

**Prior evidence.** Kostov+2025 table 3: P 1.860675 d, T0 1586.1799 BTJD, primary depth 15, duration 1.8 h, sector 10. Not in VSX, Prsa+2022, IJspeert+2024 (J/A+A/691/A242), Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" none; git grep hits are copies of Kostov table 3). SIMBAD CPD-76 575, type PM*.

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.006).

**Plots:** [fold_tesscut.png](fold_tesscut.png)

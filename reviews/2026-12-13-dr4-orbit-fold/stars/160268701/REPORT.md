# TIC 160268701 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 11.2071802 +- 1.1e-05 d, T0 = BTJD 2657.88557; primary 3.09 ppt, 13 events; secondary 0.2 ppt at phase 0.405; sectors 14|20|40|47|60|74.

**Interpretation.** Eccentric (e 0.28) F + late-M eclipsing binary: total 3.1 ppt primary eclipse at Gaia DR4 conjunction A; a ~0.2 ppt secondary near conjunction B (phase 0.40) is marginal here but matches the published shallow secondary.

**Evidence.** Own 15x15 TESScut aperture photometry (19-25 px apertures), sectors 14, 20, 40, 47, 60, 74, 29,919 cadences. Blind BLS (0.6-25 d) top peak 11.2072 d (22.41 = 2P, 5.60 = P/2). 13 primaries fitted with the folded template: P 11.2071802 +- 0.0000110 d, T0 2657.88557 +- 0.00044 BTJD, O-C rms 3.4 min; agrees with Liptak's 11.207189(17) d at 0.4 sigma. Depth 3.09 ppt, ~4.5 h, flat-bottomed. Odd/even depths 3.08 +- 0.10 vs 3.17 +- 0.06 ppt, times -0.2 +- 1.7 vs +0.2 +- 0.7 min. Secondary: 0.20 +- 0.02 ppt (formal) box dip at phase 0.405, near the Gaia-predicted conjunction B (0.3925); per sector -0.03 to 0.27 ppt, so tentative on its own. The kit's best secondary box (phase 0.446) is a few points from one sector. Known recovery: no difference images or second look run.

**Gaia DR4 orbit.** Gaia DR4 SB1 1693285981661342592 (RUWE 6.3): P 11.208476 +- 0.001031 d (TESS-Gaia -1.3 sigma), e 0.276 +- 0.016, w 231.8 +- 4.2 deg (Liptak: e 0.285, w 238.0). Primary on conjunction A, dphi -0.003 +- 0.021 (kit MC); fold covariance MC -0.011 [-0.020, -0.002]. Conjunction B predicted at phase 0.3925 +- 0.014; tentative secondary at 0.405.

**Prior evidence.** Liptak+2024 (2024A&A...690A.168L, 'Five new eclipsing binaries with low-mass companions'), Table 5: TOI-1143 P 11.207189(17) d, t0 2400.1247(6) BJD-2457000, e 0.285(4), w 238.0(5) deg, total primary eclipse and a shallow offset secondary; SIMBAD BD+78 407 typed EB* from it. TOI-1143.01, TFOPWG FP 'Retired as SB1', P 11.2071839 d. Kostov+2025 table 2 only (a machine flag). Not in VSX, Prsa+2022, IJspeert+2024 (J/A+A/691/A242), Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, or the paper's catalogue (5" and git grep: only copies of the TOI list).

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.009); secondary only marginal in TESScut.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

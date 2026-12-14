# TIC 211765824 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.2037586 +- 4e-07 d, T0 = BTJD 2994.03447; primary 39.3 ppt, 25 events; secondary 11.5 ppt at phase 0.5039; sectors 12|39|91.

**Interpretation.** Close binary with an A-type primary (TIC Teff 9671 K) and ~10 ppt ellipsoidal modulation: V-shaped 39 ppt primary at Gaia DR4 conjunction A and an 11.5 ppt secondary at phase 0.504. Both eclipses are ~4 h wide, far narrower than the wave, so they are discrete eclipses. The secondary phase implies a near-circular orbit; Gaia's e 0.15 +- 0.11 is 1.3 sigma from that.

**Evidence.** Own 15x15 TESScut aperture photometry (21-27 px apertures), sectors 12, 39, 91, 12,158 cadences. Blind BLS (0.6-12 d) top peak 2.2037 d (1.1002 = P/2 and 4.4074 = 2P are aliases). 25 primaries fitted with the folded template: P 2.2037586 +- 0.0000002 d (secondary's own ephemeris 2.2037582 +- 0.0000008), T0 2994.03447 +- 0.00009 BTJD, O-C rms 0.8 min. Odd/even depths 39.46 +- 0.19 vs 39.50 +- 0.27 ppt, times +0.03 +- 0.25 vs -0.02 +- 0.20 min. Secondary 11.5 ppt per event (box 9.6 +- 0.1) at phase 0.5039 +- 0.0010, 25 events, in all three sectors (box 9.4-10.0 ppt). Depths are against a 1-d running-median baseline that partly follows the ellipsoidal wave. Known recovery: no difference images or second look run.

**Gaia DR4 orbit.** Gaia DR4 SB1 6025419686966154368: P 2.204082 +- 0.000236 d (TESS-Gaia -1.4 sigma), e 0.149 +- 0.112, w 348 +- 36 deg. Primary on conjunction A: dphi +0.036 +- 0.143 (kit: TESS ephemeris carried to the Gaia epoch, uncorrelated MC); the fold's covariance MC, which carries the phase with the Gaia period, gives -0.012 [-0.030, +0.004]. Conjunction B predicted at phase 0.557 (+-0.38); secondary observed at 0.504.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 4, P 2.203825 (SPOC y1), 2.203961 (SPOC y3), 2.205274 (QLP y1), 2.203454 d (QLP y3). VSX 'Gaia DR3 6025419686966154368' type ACV|roAm|roAp|SXARI (Gaia DR3 classifier label, a machine flag). Not in Prsa+2022, Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD HD 148807, type *.

**Limitation.** Known recovery (catalogue rule): host not tested with difference images (TIC contamination ratio 0.019).

**Catalogue corrections.** VSX / Gaia DR3 classifier type ACV|roAm|roAp|SXARI: the variability is an eclipsing binary (P 2.2037586 d) with ellipsoidal modulation.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [fold_twomask.png](fold_twomask.png)

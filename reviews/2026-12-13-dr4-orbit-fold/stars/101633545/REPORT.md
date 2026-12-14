# TIC 101633545 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 9.433457 +- 6e-06 d, T0 = BTJD 2871.70557; primary 3.8 ppt, 8 events; secondary 3.2 ppt at phase 0.5; sectors 44|45|71|72.

**Interpretation.** Known detached eclipsing binary on the Gaia DR4 SB1 orbit, with two nearly equal V-shaped eclipses (3.8 and 3.2 ppt, ~4 h) exactly half a period apart. That is why the search's half-period fold won. The eclipses belong to this orbit: same period, and the two eclipses sit either side of Gaia's two conjunctions. Gaia's e = 0.042 is not supported (secondary at phase 0.50001).

**Evidence.** Light check on TESS-SPOC PDCSAP s44/s45/s71/s72 (24,094 cadences) with run_star_lc: blind BLS (0.7-30 d) top peak 4.7167 d. At 4.7167 d the 18 alternate events differ in depth, 3.06 +- 0.04 vs 3.55 +- 0.04 ppt (8.6 sigma), so the period is 9.4335 d. At 9.4335 d: 8 primaries timed, T0 2871.70557 +- 0.00025 BTJD, P 9.433457 +- 0.000006 d, O-C rms 0.9 min, template depth 3.8 ppt (box 3.34 +- 0.05); 10 secondaries timed at phase 0.500011 (0.15 min from half a period), template depth 3.2 ppt (box 2.83 +- 0.04). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 883393546367134720 (the only DR4 row): P 9.432651 +- 0.000487 d (TESS - Gaia +1.7 sigma), e 0.042 +- 0.017, w 205 +- 32 deg, K1 68.6 km/s. Primary on conjunction B, dphi +0.0114 +- 0.0064 (full-covariance MC, 1.8 sigma, on the recentred TESS-SPOC ephemeris); conjunction A predicted at phase 0.513 from it, secondary observed at 0.500 (-0.013, 2.0 sigma). The pair is centred on Gaia's conjunctions; the search's MC flag came from the half-period QLP epoch.

**Prior evidence.** IJspeert+2024 obaf-eb1: P 9.4343948 (SPOC y4), 9.4344578 (QLP y4). TESS-SPOC DV products (TCEs) for s44, s45, s71 and s72. Not in VSX (60"), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue. SIMBAD BD+27 1333, type 'Pe*'.

**Catalogue corrections.** IJspeert+2024 periods 9.43439-9.43446 d are 0.0009-0.0010 d long; the TESS eclipse period is 9.433457 +- 0.000006 d. Gaia DR4 SB1 eccentricity 0.042 +- 0.017 is not supported by the eclipse spacing.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_TESS-SPOC_halfP.png](fold_TESS-SPOC_halfP.png)

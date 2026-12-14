# TIC 12912584 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.2045859 +- 3e-06 d, T0 = BTJD 3484.748; primary 26.2 ppt, 33 events; secondary 17.0 ppt at phase 0.5001; sectors 75|81|82.

**Interpretation.** Known detached double-lined eclipsing binary on the Gaia DR4 SB2 orbit: 26 ppt and 17 ppt eclipses, each ~3.3 h, exactly half a period apart, with ~2 ppt out-of-eclipse curvature; Gaia RUWE 16 and the 0.2" WDS companion of similar brightness mean the eclipsing pair is diluted by a visual companion. The eclipses belong to this orbit: same period, and the two eclipses sit either side of Gaia's two conjunctions. Gaia's e = 0.060 is spurious: the secondary at phase 0.50006 gives |e cos w| < 0.001.

**Evidence.** Light check on TESS-SPOC PDCSAP s75/s81/s82 (32,884 cadences) with run_star_lc: blind BLS (0.7-30 d) top peak 1.1023 d (both eclipses folded together, the fold showing two depths); from 1.8 d the top peak is 2.2046 d. 33 primary eclipses timed: T0 3484.74800 +- 0.00011 BTJD, P 2.2045859 +- 0.0000029 d, O-C rms 0.7 min; odd/even primary depths 26.20 +- 0.13 vs 26.28 +- 0.12 ppt. Secondary: 34 events timed at phase 0.500058 (0.18 min from half a period), template depth 17.0 ppt (box 14.5 +- 0.1 ppt). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB2ScanAngleK1 2060977783980777344 (the only DR4 row): P 2.2045676 +- 0.0000232 d (TESS - Gaia +0.78 sigma), e 0.060 +- 0.017, w 167.0 +- 12.3 deg, K1 74.3, K2 96.6 km/s. Deeper eclipse on conjunction B, dphi +0.0207 +- 0.0066 (full-covariance MC, 3.1 sigma); conjunction A predicted at phase 0.517 from it, the secondary observed at 0.5001 (-0.017). The pair is centred on Gaia's conjunctions; the offsets come from Gaia's spurious e cos w (-0.059 vs ~0 from the eclipses).

**Prior evidence.** IJspeert+2024 obaf-eb1: P 2.2045823 (QLP y4), 2.2049287 (QLP y2). TESS-SPOC TCEs in s75, s81 and s82, each at half the period (1.10230-1.10232 d, 20-21 ppt, 3.2 h: both eclipses as one). Not in VSX (its only entry within 60" is ZTF J201954.43+372422.7, a 17.6 mag EW 28" away), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI or the paper's catalogue. SIMBAD HD 193635, type '**': WDS 20199+3725 = COU 2287, a 0.2" pair of 9.1 and 9.3 mag (A3V).

**Catalogue corrections.** Gaia DR4 SB2 2060977783980777344: eccentricity 0.060 +- 0.017 is not supported; the eclipses are half a period apart to 0.2 min (e cos w ~0). TESS-SPOC TCEs at 1.1023 d are half the period.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

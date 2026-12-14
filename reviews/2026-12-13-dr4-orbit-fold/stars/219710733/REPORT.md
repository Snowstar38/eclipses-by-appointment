# TIC 219710733 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 19.441962 +- 2.1e-05 d, T0 = BTJD 2547.28012; primary 195.0 ppt, 4 events; secondary 119.0 ppt at phase 0.5976; sectors 9|10|36|37|63.

**Interpretation.** Known detached, eccentric eclipsing binary on the Gaia DR4 AstroSpectroSB1 orbit: a 195 ppt, ~17 h V-shaped primary and a flat-bottomed 119 ppt, ~8 h secondary at phase 0.5976. The unequal durations and the displaced secondary match Gaia's e = 0.47, w = 294 deg. The eclipses belong to this orbit: same period, and the two eclipses sit either side of Gaia's two conjunctions (+0.031 and -0.0065).

**Evidence.** Light check on TESS-SPOC PDCSAP s9/s10/s36/s37/s63 (19,601 cadences) with run_star_lc: blind BLS (0.7-30 d) top peak 19.4421 d. 4 primaries timed (one per available orbit): T0 2547.28012 +- 0.00057 BTJD, P 19.441962 +- 0.000021 d, O-C rms 1.4 min; template depth 195 ppt, ~17 h wide (below 5 ppt from -8.6 to +8.4 h); odd/even 197.4 +- 2.1 vs 193.4 +- 0.3 ppt (two each). Secondary: 6 events timed with their own template at phase 0.59760 +- 0.00005, depth 119 ppt, flat-bottomed, ~8 h wide. ASAS-SN target pass V and g show a ~220-230 mmag dip on the fold (stars.json). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 5358244384962940288 (the only DR4 row): P 19.443169 +- 0.002035 d (TESS - Gaia -0.6 sigma), e 0.475 +- 0.029, w 294.0 +- 2.5 deg, K1 48.3 km/s. Primary on conjunction A, dphi +0.0312 +- 0.0134 (full-covariance MC, 2.3 sigma); conjunction B predicted at phase 0.6041 +- 0.0036 from the primary, secondary observed at 0.5976 (-0.0065, 1.8 sigma). Not an EclipsingSpectro solution.

**Prior evidence.** Gaia DR3 vari_eclipsing_binary 5358244384962940288: frequency 0.05311373 d^-1 (P 18.8275 d), one-Gaussian model, depth 0.23 mag, rank 0.56. VSX 'Gaia DR3 5358244384962940288', type E, P 18.828 d, 9.90-10.14 G. SIMBAD HD 89288 (A0IV/V) typed EB* from Mowlavi+2023. IJspeert+2024 obaf-eb1 (no period: all four period columns -1). TESS-SPOC DV products (TCEs) in s36, s37, s63. Kostov+2025 lists only TIC 219718053 (27" away) in table 2. Not in Prsa+2022, IJspeert+2021 eb-cat, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue.

**Catalogue corrections.** Gaia DR3 vari_eclipsing_binary and VSX period 18.828 d is wrong; the eclipse period is 19.441962 +- 0.000021 d (Gaia DR4 orbit 19.4432 +- 0.0020 d).

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

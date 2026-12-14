# TIC 103657171 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 9.4787394 +- 1.6e-06 d, T0 = BTJD 2608.30232; primary 62.4 ppt, 13 events; secondary 11.5 ppt at phase 0.5; sectors 14|20|21|40|41|47|74.

**Interpretation.** Known detached eclipsing binary (G-type primary, Teff ~5700-6200 K, Gaia RUWE 4.8) on the Gaia DR4 SB1 orbit, circular (e 0.003 +- 0.005): a V-shaped 62 ppt, ~5 h primary at conjunction A and an 11.5 ppt secondary at phase 0.500, where conjunction B is predicted (0.499).

**Evidence.** Light check on QLP SAP_FLUX, sectors 14, 20, 21, 40, 41, 47, 74 (21,100 cadences). Blind BLS (0.7-30 d) top peak 9.4787 d (4.7394 and 18.9573 are its aliases). 13 primaries timed with the recentred template: T0 2608.30232 +- 0.00008 BTJD, P 9.4787394 +- 0.0000016 d, O-C rms 0.47 min. Odd/even depths 62.3 +- 0.2 vs 62.0 +- 0.2 ppt: no period doubling, and the SB1 orbit fixes P. Secondary 11.5 ppt at phase 0.500 (kit box search, snr 201; 9.0-10.9 ppt in 0.10-0.15 d boxes). No difference images (known recovery); contamination ratio 0.003.

**Gaia DR4 orbit.** Gaia DR4 SB1 1077609841483145856 (only DR4 solution for the source): P 9.478794 +- 0.000133 d (TESS-Gaia -0.41 sigma), e 0.003 +- 0.005, K1 42.3 km/s. Primary on conjunction A, dphi -0.0008, MC through the full DR4 covariance median -0.0003 [-0.0018, +0.0012] (0.6 sigma); the fold's mcconj -0.0000. Conjunction B predicted 0.4991 +- 0.0015 after the primary; secondary observed at 0.500.

**Prior evidence.** Kostov+2025 table 3 (vetted eclipsing binaries): P 9.478758 d, T0 1707.8196, primary 57 and secondary 11.00 depth units at phase 0.50, 8 sectors. Not in VSX (nothing within 60"), IJspeert+2024, IJspeert+2021 eb-cat, Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, Giacalone+2025, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; the git-grep hits are copies of Kostov table 3 in the review working folders, not accepted rows). SIMBAD TYC 4387-468-1, type PM*, 2 references (Gaia red-clump calibration; Kostov+2025). All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** Kostov+2025's P 9.478758 d is 1.9e-5 d long (12 sigma of the new error); P 9.4787394 +- 0.0000016 d.

**Plots:** [fold_QLP.png](fold_QLP.png)

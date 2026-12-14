# TIC 59090991 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 14.7910868 +- 1.46e-05 d, T0 = BTJD 2725.48388; primary 35.3 ppt, 9 events; secondary 2.0 ppt at phase 0.496; sectors 5|32|43|44|71.

**Interpretation.** Known detached B6V eclipsing binary (ADS 3579 B) on the Gaia DR4 SB1 orbit: a flat-bottomed 35 ppt, ~10 h primary at conjunction A and a ~2 ppt secondary at phase 0.496 (conjunction B predicted at 0.482 +- 0.026).

**Evidence.** Light check on QLP SAP_FLUX, sectors 5, 32, 43, 44, 71 (19,052 cadences). Blind BLS (0.7-30 d) top peak 14.7910 d (7.3955 and 29.5824 are its aliases). 9 primaries timed with the recentred template: T0 2725.48388 +- 0.00046 BTJD, P 14.7910868 +- 0.0000146 d, O-C rms 2.2 min. Odd/even depths 35.4 +- 0.3 vs 35.1 +- 0.5 ppt: no period doubling, and the SB1 orbit fixes P. Secondary 2.0 ppt at phase 0.496 (kit box search, snr 4.2 against the box-to-box spread; 2.2-2.9 ppt in 0.2-0.35 d boxes). Host side: the V 6.05 NSV 1788 (ADS 3579 A) is 39" away and four times brighter; the earlier pass's larger TESScut aperture, which takes it in, gave the same period (14.791141 d) but an 8.3 ppt eclipse, while QLP's target-centred aperture gives 35 ppt, so the eclipse sits on the target's side, as the orbit tie also says. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 3392572578094735744 (only DR4 solution for the source): P 14.791874 +- 0.006365 d (TESS-Gaia -0.12 sigma), e 0.141 +- 0.077, w 249 +- 34 deg, K1 15.1 km/s. Primary on conjunction A, dphi -0.015, MC through the full DR4 covariance median -0.013 [-0.051, +0.016] (0.4 sigma); the fold's mcconj -0.016 [-0.062, +0.022]. Conjunction B predicted 0.482 +- 0.026 after the primary; secondary observed at 0.496.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 3: per pipeline-year periods QLP y1 14.792011, QLP y3 14.791775, QLP y4 14.790843 d. Not in VSX (the only entry within 60" is NSV 1788 = ADS 3579 A, V 6.05, B7V, 39" away, no type), IJspeert+2021 eb-cat, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 tables 2-4, ASAS-SN variables (II/366), Schanche+2019, SB9, Giacalone+2025, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit). WDS 04590+1433 (SHJ 49) lists the star as component B. SIMBAD HD 31747, B6V, type '**', 41 references (Trapezium-system photometry and kinematics; none on eclipses). All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's QLP y1 period 14.792011 d is 0.0009 d long, y4 14.790843 d 0.0002 d short; P 14.7910868 +- 0.0000146 d.

**Plots:** [fold_QLP.png](fold_QLP.png) · [fold_tesscut.png](fold_tesscut.png)

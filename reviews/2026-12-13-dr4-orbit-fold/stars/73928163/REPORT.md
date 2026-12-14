# TIC 73928163 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.0054056 +- 7e-07 d, T0 = BTJD 3622.08932; primary 60.0 ppt, 18 events; secondary 7.2 ppt at phase 0.5; sectors 12|39|103|104.

**Interpretation.** Known detached A-type eclipsing binary on the Gaia DR4 SB1 orbit (e 0.005, K1 51.4 km/s): a ~60 ppt primary at conjunction A and a 7 ppt secondary at phase 0.500, as a circular orbit predicts.

**Evidence.** Known recovery, light check only. QLP SAP_FLUX s12 (30-min), s39 (10-min), s103, s104 (200-s), own detrending. Blind BLS (0.7-30 d) top peak 4.0054 d (2.0027 and 8.0108 are aliases). 18 primaries timed with the folded template: P 4.0054056 +- 0.0000007 d, T0 3622.08932 +- 0.00015 BTJD, O-C rms 1.1 min. Odd/even depths 61.0 +- 2.1 vs 61.2 +- 2.1 ppt (9 each). Depth differs by sector in SAP (70-72 ppt s12/s39, 56-60 ppt s103/s104): aperture dilution, TIC contamination ratio 2.82. Secondary 7.2 ppt at phase 0.500 (box S/N 133). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 5921554222277214080: P 4.0054230 +- 0.0000097 d (TESS - Gaia -1.8 sigma), e 0.005 +- 0.002, w 74 +- 23 deg, K1 51.4 km/s. Primary on conjunction A, dphi +0.0015, full-covariance MC +0.0015 [+0.0006, +0.0025]; secondary at 0.500 where conjunction B is predicted (0.4994). DR4 also holds an OrbitalAlternative row (P 4.00189 d, e 0.67); the SB1 row is the one at the eclipse period.

**Prior evidence.** IJspeert+2024 obaf-eb1 (score 3): SPOC y3 P 4.005716, QLP y1 4.005957, QLP y3 4.005513 d. Not in IJspeert+2021 eb-cat (local copy grepped), VSX (60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5", no git-grep hit). Kostov+2025 table 2 lists only the 23.8" neighbour TIC 73928165 (Tmag 9.84), probably this star's leaked signal. TESS-SPOC s39 carries a TCE (DV products). SIMBAD HD 158910, type *. All cones answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Known recovery, light check only: no difference images or second look; TIC contamination ratio 2.82, so the SAP depth is diluted by a sector-dependent amount.

**Catalogue corrections.** IJspeert+2024 per-year periods (4.005513-4.005957 d) are coarse; the eclipse period is 4.0054056 +- 0.0000007 d.

**Plots:** [fold_QLP.png](fold_QLP.png)

# TIC 21979028 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.4739281 +- 4.5e-06 d, T0 = BTJD 3022.13704; primary 3.5 ppt, 31 events; secondary 0.74 ppt at phase 0.499; sectors 14|40|41|54|74|81.

**Interpretation.** Known detached A-type eclipsing binary on the Gaia DR4 SB1 orbit (near-circular, e 0.05 +- 0.09): a 3.5 ppt, ~2 h primary on conjunction A and a 0.74 ppt secondary at phase 0.499, where conjunction B is predicted (0.480 +- 0.027).

**Evidence.** Light check on own 15x15 TESScut aperture photometry (22-26 px apertures, all six cutouts on silicon), sectors 14, 40, 41, 54, 74, 81 (30,685 cadences). Blind BLS (0.7-20 d) top peak 4.4739 d (2.2370 and 8.9479 are its aliases). 31 primaries timed with the folded template: T0 3022.13704 +- 0.00032 BTJD, P 4.4739281 +- 0.0000045 d (error scaled by sqrt(chi2r 25); O-C rms 10.6 min, the 30- and 10-min sectors sample the 2 h eclipse coarsely). Odd/even depths 3.49 +- 0.19 vs 3.35 +- 0.12 ppt, times +0.4 +- 4.1 vs -4.5 +- 1.3 min: no period doubling, and the SB1 orbit fixes P. Secondary 0.74 +- 0.06 ppt at phase 0.499 (0.5-0.9 ppt in every sector). No difference images (known recovery); contamination ratio 0.33, and the only catalogued variable nearby, the G 18.8 EB Gaia DR3 2044769642571877760 at 19.8", is far too faint to make a 3.5 ppt dip.

**Gaia DR4 orbit.** Gaia DR4 SB1 2044769646885370624 (only DR4 solution for the source): P 4.474201 +- 0.000481 d (TESS-Gaia -0.57 sigma), e 0.051 +- 0.090, w 287 +- 78 deg. Primary on conjunction A, dphi +0.030, MC through the full DR4 covariance (corr(w,Tp) +0.997) median +0.027 [-0.005, +0.054] (1.0 sigma); the fold's mcconj +0.013 [-0.025, +0.050]. Conjunction B predicted at phase 0.480 +- 0.027 from the primary, secondary observed at 0.499.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 3: per pipeline-year periods QLP y4 4.473873 d, SPOC y2 4.469096 d, SPOC y4 8.948107 d (2P), QLP y2 7.250119 d (wrong). VSX lists the star only as Gaia DR3 2044769646885370624, type ACV|roAm|roAp|SXARI (the Gaia DR3 classifier label), no period. Not in Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 tables 2-4 (only the 24" neighbour TIC 21979039 is in table 2), ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). SIMBAD TYC 2655-3178-1, type '*', 1 reference. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's SPOC y2 period 4.469096 d is 0.0048 d short, SPOC y4 8.948107 d is 2P and QLP y2 7.250119 d is spurious; true P 4.4739281 +- 0.0000045 d. VSX carries only the Gaia DR3 classifier type ACV|roAm|roAp|SXARI; it is an eclipsing binary (EA).

**Plots:** [fold_tesscut.png](fold_tesscut.png)

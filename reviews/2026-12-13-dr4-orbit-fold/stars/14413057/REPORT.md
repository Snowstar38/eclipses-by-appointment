# TIC 14413057 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.42774 +- 1e-05 d, T0 = BTJD 3009.2556; primary 4.9 ppt, 21 events; secondary 0.67 ppt at phase 0.551; sectors 14|15|41|55|81|82.

**Interpretation.** Detached eccentric (e=0.24) B8III binary on the Gaia DR4 SB1 orbit: a flat-bottomed (total/annular) 4.9 ppt, ~11 h primary at conjunction A and a 0.67 ppt secondary at phase 0.55, close to the predicted conjunction B.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (23-27 px), sectors 14, 15, 41, 55, 81, 82 (s75 off-silicon, not used), 30,923 cadences. Blind BLS (0.7-30 d) top peak 7.4277 d (14.86, 22.28, 3.71 d are its aliases). 21 primary eclipses timed with the folded template: T0 3009.25560 +- 0.00077 BTJD, P 7.4277401 +- 0.0000095 d (scaled by sqrt(chi2r 13.9); O-C rms 5.8 min, long flat-bottomed eclipses with a 1-d detrend window). Odd/even depths 5.18 +- 0.04 vs 5.17 +- 0.14 ppt, times -1.1 +- 1.0 vs +1.1 +- 2.6 min: no period doubling. Box depths with both eclipses masked: primary 4.88 ppt (per sector 4.67-5.05), secondary 0.67 ppt at phase 0.551 (per sector 0.51-0.75); 17 secondary events time to mean phase 0.5461 (std 0.0032). No difference images or second look (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 2061109965894285312 (one solution at this period; no other row for the source): P 7.427647 +- 0.000903 (TESS-Gaia +0.1 sigma), e 0.240 +- 0.047, w 284.6 +- 13.8 deg; primary on conjunction A, dphi +0.008 +- 0.069 (gaiatie, independent w/Tp draws; the fold's correlated MC gave -0.024 [-0.056,+0.009] on the coarser search ephemeris); conjunction B predicted at phase 0.532, secondary observed at 0.546-0.551. SB1, so ESA's EclipsingSpectro known-issue lists do not apply.

**Prior evidence.** IJspeert+2021 (A&A 652, A120; SIMBAD-cited) lists HD 194466 as an OBA eclipsing binary with eclPer 7.430 d, primary 6.5 ppt, secondary 0.7 ppt. IJspeert+2024 obaf-eb1, score 2, periods 22.2864 d (QLP y2) and 14.8570 d (QLP y4). Not in VSX, Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). Kostov+2025 table 2 holds only the 25.9" neighbour TIC 14413071. SIMBAD HD 194466, B8III, type '*', NGC 6913 field. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024 obaf-eb1 periods 22.2864 d (QLP y2) and 14.8570 d (QLP y4) are 3P and 2P; P = 7.42774 d (IJspeert+2021's 7.430 d is right).

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [fold_twomask.png](fold_twomask.png)

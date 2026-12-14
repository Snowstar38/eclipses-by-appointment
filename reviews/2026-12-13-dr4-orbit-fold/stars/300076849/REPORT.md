# TIC 300076849 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.3512753 +- 4.1e-06 d, T0 = BTJD 2606.48571; primary 1.55 ppt, 11 events; no secondary measured; sectors 13|67.

**Interpretation.** F-type subgiant (Teff ~6500 K, R ~3.8 Rsun) with a low-mass companion on the Gaia DR4 SB1 orbit (K1 10.7 km/s, f(M) 5e-4 Msun, so M2 sin i ~0.11 Msun): a flat-bottomed, transit-like 1.55 ppt, ~8 h eclipse at conjunction A (radius ratio ~0.04, R2 ~0.15 Rsun, an M dwarf), on top of a 4.2 ppt peak-to-peak orbit-locked modulation (ellipsoidal plus eccentric-orbit tidal shape, e 0.24) that repeats between s13 and s67. No secondary eclipse, as expected for an M-dwarf companion.

**Evidence.** Light-detail recovery on TESS-SPOC PDCSAP, s13 (30-min) and s67 (200-s), 9,499 cadences. Blind BLS (0.7-20 d) top peak 4.3513 d (2.1757 and 8.6767 d are its aliases). The kit's 1-d running-median detrend distorts the dip on the strong orbital modulation (O-C rms 7 min, chi2r 193), so the modulation was modelled as a 10-harmonic Fourier series in orbital phase times a per-sector quadratic, with the eclipse (+-6 h) masked. 11 eclipses timed on the residual with the folded template: T0 2606.48571 +- 0.00067 BTJD, P 4.3512753 +- 0.0000041 d (error scaled by sqrt(chi2r 4.8)), O-C rms 5.2 min. Box depth 1.55 +- 0.02 ppt (0.2 d box); sharp ingress and egress at about -4 and +4 h and a flat floor. Odd/even depths 2.14 +- 0.13 vs 1.92 +- 0.15 ppt (template-scaled, 1.1 sigma) and times +0.3 +- 3.1 vs -0.2 +- 1.0 min: no period doubling, and the SB1 orbit fixes P. No secondary: at the Gaia conjunction-B phase 0.594 the box depth is -0.03 +- 0.03 ppt (0.2 d) and +0.06 +- 0.02 ppt (0.35 d); best box anywhere 0.16 ppt at phase 0.862 (3.3 times the box-to-box spread, noise). Known recovery: no difference images (TIC contamination ratio 0.003). Search fold (QLP) 4.351316 d, 1.16 ppt.

**Gaia DR4 orbit.** Gaia DR4 SB1 6691261152534635136 (only DR4 orbit row for the source): P 4.35197 +- 0.00057 d (TESS-Gaia -1.2 sigma), e 0.242 +- 0.062, w 348 +- 20 deg, K1 10.7 km/s; eclipse on conjunction A, dphi +0.056 +- 0.033 (gaiatie_corr, full DR4 covariance, TESS ephemeris carried to the Gaia epoch; the fold's correlated Monte Carlo at the QLP epoch gives +0.017 [-0.007, +0.040]); conjunction B at +0.41 +- 0.02, excluded.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 1: P 4.353684 d (SPOC y1, score 1) and 4.329781 d (QLP y1, score 0). TESS-SPOC s67 TCE (DV report). Not in IJspeert+2021 eb-cat (local copy), VSX (60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit on TIC or Gaia id). SIMBAD HD 186915, type '*'. All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's single-sector periods are approximate: SPOC y1 4.35368 d and QLP y1 4.32978 d against 4.3512753 +- 0.0000041 d from 11 eclipses over s13-s67.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_harm.png](fold_harm.png)

# TIC 36337472 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.5361524 +- 8e-07 d, T0 = BTJD 2344.00736; primary 23.7 ppt, 20 events; secondary 1.16 ppt at phase 0.5; sectors 7|34|61.

**Interpretation.** Detached A0V + low-mass-star binary on the Gaia DR4 SB1 orbit (K1 39.8 km/s, f(M) 0.023 Msun, so M2 ~0.5 Msun): a 23.7 ppt, ~3 h primary at conjunction A and a 1.2 ppt occultation of the companion at phase 0.500. Gaia DR4 also gives an outer 1788 d orbit (Orbital solution), so likely a triple.

**Evidence.** Light-detail recovery check on TESS-SPOC PDCSAP, sectors 7 (30 min), 34 (10 min), 61 (200 s), 13,834 cadences. Blind BLS (0.6-30 d) top peak 3.5361 d (1.768 and 7.072 d are its aliases). 20 eclipses timed with the folded template: T0 2344.00736 +- 0.00013 BTJD, P 3.5361524 +- 0.0000008 d, O-C rms 0.8 min. Odd/even depths 23.84 +- 0.72 vs 23.74 +- 0.10 ppt: no period doubling, and the SB1 orbit fixes P. Out-of-eclipse light flat to ~1 ppt. Secondary 1.16 +- 0.18 ppt at phase 0.500 (box 0.12 d; 6.4 sigma against random boxes); nothing at Gaia's conjunction-B phase 0.471 (-0.04 ppt). No difference images or second look (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 3043922629251352960 (second row for the source: Orbital, P 1788 d, e 0.76, an outer orbit): P 3.535842 +- 0.000219 (TESS-Gaia +1.4 sigma), e 0.099 +- 0.089, w 249 +- 45 deg; eclipse on conjunction A, dphi +0.006 +- 0.030 (gaiatie_corr, full DR4 covariance); conjunction B predicted at 0.471 +- 0.021, the secondary observed at 0.500 (1.4 sigma). The fold's correlated MC gave +0.022 [-0.009,+0.053].

**Prior evidence.** IJspeert+2024 obaf-eb1, score 4 (SPOC y1 7.0720 d, SPOC y3 3.53606 d, QLP y1 3.53499 d, QLP y3 3.53574 d). TESS-SPOC TCE with DV report (s61). Not in IJspeert+2021 eb-cat, VSX (nothing within 60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Kostov+2025 tables 2-4, Schanche+2019, SB9, WDS, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). SIMBAD HD 64635, A0V, type '*', 4 references (spectral-type and diameter catalogues). All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024 SPOC y1 period 7.0720 d is 2P; P = 3.536152 d.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_raw.png](fold_raw.png)

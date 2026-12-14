# TIC 290169017 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.9748221 +- 2e-07 d, T0 = BTJD 3433.36954; primary 17.0 ppt, 29 events; secondary 12.7 ppt at phase 0.49963; sectors 30|97.

**Interpretation.** Close F8 binary (Gaia DR4 SB1, P 1.975 d; SB2 in Schanche's spectra) with a 32 ppt peak-to-peak ellipsoidal wave and discrete eclipses at both conjunctions: 17 ppt primary on conjunction A and 13 ppt secondary at phase 0.4996, measured below the wave.

**Evidence.** QLP SAP s30 (600 s) and s97 (200 s) with a Fourier series in orbital phase (harmonics 1-8) plus a quadratic divided out per spacecraft orbit, both eclipse windows masked. Blind BLS on the wave-divided flux (0.6-30 d) top peak 0.9874 d (both eclipses), then 1.9748 d; unequal depths and the SB1 orbit give P. 29 primaries fitted individually: P 1.9748221 +- 0.0000002 d, T0 3433.36954 +- 0.00009 BTJD, O-C rms 0.8 min; 31 secondaries at phase 0.49963. Odd/even primaries 15.09 +- 0.40 vs 15.04 +- 0.36 ppt. Depths 17.3 / 13.0 ppt in s30 and 14.4 / 9.4 ppt in s97 (the s97 SAP flux is diluted). Independent photometry and second look: TESS-SPOC s30 PDCSAP, same treatment, 11 primaries, 17.0 ppt, secondary 12.7 ppt at 0.49989, own P 1.9748002 +- 0.0000211 d. Known recovery: no difference images.

**Gaia DR4 orbit.** Gaia DR4 SB1 5149578690262743936: P 1.9748091 +- 0.0000161 d (TESS - Gaia +0.81 sigma), e 0.032 +- 0.010; primary on conjunction A, dphi +0.0029 +- 0.0037 (w-T_p correlated MC, corr +0.999; the kit's uncorrelated MC gives sigma 0.063); Gaia puts conjunction B at 0.515 +- 0.004 against the observed secondary at 0.4996, so Gaia's small eccentricity is probably spurious (TESS e cos w about 0).

**Prior evidence.** Schanche+2019 (J/MNRAS/488/4905) table 2: 1SWASP J020708.31-124800.2, flag EB, '2xIDS show this is an SB2', P 0.663012 d, epoch HJD 2455076.3085 (cited by SIMBAD, which types BD-13 382 SB*). Not in VSX (60"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, IJspeert+2024 (outside its OBAF sample), Kostov+2025 tables 2-4, ASAS-SN variables, TOI/CTOI or the eclipses-by-appointment catalogue (5" and git grep).

**Limitation.** Known recovery: light-detail check only (no difference images).

**Catalogue corrections.** Schanche+2019 period 0.663012 d lies 0.0008 d^-1 from the sidereal-day alias of the orbital frequency (0.66264 d): P = 1.974822 d, with eclipses at both conjunctions on an ellipsoidal wave.

**Plots:** [fold_QLP_wavediv.png](fold_QLP_wavediv.png) · [fold_TESS-SPOC_wavediv.png](fold_TESS-SPOC_wavediv.png)

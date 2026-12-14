# TIC 428119323 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.8756419 +- 2.4e-06 d, T0 = BTJD 3111.58273; primary 101.5 ppt, 15 events; secondary 14.8 ppt at phase 0.583; sectors 18|58|85.

**Interpretation.** Known detached, eccentric A-type eclipsing binary on the Gaia DR4 SB1 orbit. The primary is at conjunction A; the secondary falls at phase 0.583 and is wider than the primary (e cos w about +0.06, e sin w > 0). Its eclipse times vary. Both eclipses shift together by -2.7, +2.8 and -0.1 min in s18, s58 and s85, and their separation drifts by about 3.5 min (apsidal motion). With RUWE 3.9, a third body is likely.

**Evidence.** Pipeline light-curve fold (known recovery): TESS-SPOC PDCSAP, s18 (30 min), s58 and s85 (200 s), 20,289 cadences, 1 d detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 3.8756 d (7.7514 and 1.9378 are aliases). 15 eclipses timed: T0 3111.58273 +- 0.00028 BTJD, P 3.8756419 +- 0.0000024 d (scaled by sqrt(chi2r 360)); within each sector the events agree to 0.1-0.2 min, but the sectors sit at -5.4, +1.0 and -0.9 min from the linear ephemeris. Secondaries timed on the same period: primary/secondary per-sector offsets -3.6/-1.8, +2.7/+2.8, +0.8/-1.0 min. Odd/even depths 101.6 +- 0.2 vs 101.8 +- 0.4 ppt. Secondary at phase 0.5830, 14.8 ppt box (16.4 ppt template), free-search snr 155; nothing at the DR4 central conjunction-B phase 0.472 (-0.1 +- 0.03 ppt). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 437802479094988672 (only row for the source; RUWE 3.91): P 3.875543 +- 0.000570 d (TESS-Gaia +0.17 sigma), e 0.296 +- 0.165, w 98 +- 22 deg; primary on conjunction A, dphi -0.022 +- 0.060 (gaiatie_corr full-covariance MC, 0.4 sigma); conjunction B predicted 0.494 +- 0.047 after the primary, secondary observed at 0.583 (1.9 sigma). A moderate tie: the period and primary phase agree, and the secondary's offset is within DR4's loose e cos w (about -0.04 +- 0.11).

**Prior evidence.** IJspeert+2021 eb-cat: TIC 428119323, eclPer 3.87501 d, eclScore 0.938. IJspeert+2024 obaf-eb1: PerSPOCy2 3.874614 d, PerQLPy2 3.875012 d, t0 1793.865, score 2. TESS-SPOC s58 and s85 DV reports (TCEs). VSX: nothing within 60". SIMBAD AG+48 327, type '*', A0, 3 references incl. IJspeert+2021. Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Kostov+2025, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered.

**Catalogue corrections.** IJspeert+2021's 3.87501 d is 0.016% long and IJspeert+2024's SPOC 3.87461 d is 0.027% short; the eclipse period is 3.8756419 d.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

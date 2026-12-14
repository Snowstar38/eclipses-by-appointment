# TIC 400948326 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.8236437 +- 6.6e-06 d, T0 = BTJD 3037.0217; primary 12.6 ppt, 10 events; secondary 10.8 ppt at phase 0.5001; sectors 18|58|85.

**Interpretation.** Known circular double-lined eclipsing binary (Gaia DR4 SB2, M sin^3 i 1.46 and 1.38 Msun) with two near-equal eclipses, 12.6 ppt at conjunction A and 10.8 ppt at conjunction B, and a pulsating (delta Sct / gamma Dor) component.

**Evidence.** TESS-SPOC PDCSAP s18, s58, s85 (20,330 cadences), own detrending. Blind BLS (0.6-30 d) top peak 2.9118 d (half the orbit; 5.8237 d next). The 23 eclipses timed at P/2 split by parity into a 12.55 +- 0.53 ppt set (10 events) and a 10.77 +- 0.19 ppt set (13 events) at phase 0.50012: P 5.8236437 +- 0.0000066 d, T0 3037.02170 BTJD, O-C rms 2.7 and 2.2 min. Pulsation wiggles out of eclipse scatter single-event depths (9.7-15.8 ppt). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB2 337459501753827840: P 5.8236731 +- 0.0000330 d (TESS-Gaia -0.9 sigma), e 0.005 +- 0.003, w 64 deg, K1/K2 81.4/86.2 km/s. Deeper eclipse on conjunction A, dphi -0.0002 +- 0.0009 (gaiatie_corr, full covariance at the Gaia epoch); shallower one at phase 0.5001 against conjunction B predicted at 0.5016 +- 0.0010. The stars.json MC-inconsistency (B at -0.0023) came from carrying Gaia's period over 147 cycles. One DR4 solution.

**Prior evidence.** IJspeert+2024 obaf-eb1, score 2 (SPOC year-2 period 5.8258 d, QLP year-2 2.9121 d). TESS-SPOC threshold-crossing events with DV reports in s58 and s85. VSX has it only as 'Gaia DR3 337459501753827840', type DSCT|GDOR|SXPHE (a Gaia DR3 classifier entry, a machine flag). Not in Prsa+2022, Kostov+2025 tables 2-4, WDS, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, IJspeert+2021 eb-cat, TOI/CTOI or the paper's accepted systems (none within 5", no git grep hit). SIMBAD BD+43 588, F3, type '*' (also Cl* NGC 1039 W 2483; parallax 3.40 mas puts it in front of M34).

**Limitation.** Known recovery, light check only: no difference images or second look.

**Catalogue corrections.** VSX type DSCT|GDOR|SXPHE (Gaia DR3 classifier) misses the eclipses: a double-lined eclipsing binary at P 5.8236437 d with a pulsating component. IJspeert+2024's QLP period (2.9121 d) is half the orbital period.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

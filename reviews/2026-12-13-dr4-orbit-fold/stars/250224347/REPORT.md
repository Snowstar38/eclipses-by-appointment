# TIC 250224347 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 8.157916 +- 5e-06 d, T0 = BTJD 3457.46638; primary 36.3 ppt, 4 events; secondary 2.2 ppt at phase 0.6413; sectors 55|82.

**Interpretation.** Known eccentric (e 0.26) F-type eclipsing binary on the Gaia DR4 SB1 orbit: a 36 ppt, 6.5 h primary at conjunction A and a 2.2 ppt, 8.0 h secondary at phase 0.6413, exactly where Gaia's e and omega put conjunction B.

**Evidence.** Light check on QLP SAP_FLUX s55/s82 (no QLP s92), kit fold (run_star_lc, BLS top peak 8.1578 d) plus per-event trapezoid fits: 4 primaries (1 in s55, 3 in s82), P 8.157916 +- 0.000005 d, T0 3457.46638 +- 0.00015 BTJD, O-C rms 0.09 min, depth 36.2-36.5 ppt, duration 0.271 d; 3 secondaries at phase 0.6413 +- 0.0002, 2.15-2.29 ppt, duration 0.333 d. The s82 triplet fixes the cycle count across the 89 cycles to s55. Pipeline-light-curve fold only (known star).

**Gaia DR4 orbit.** Gaia DR4 SB1 2684599102553783680 (one DR4 solution): P 8.158071 +- 0.000067 d (TESS-Gaia -2.3 sigma), e 0.264 +- 0.006, w 32.0 +- 1.0 deg, K1 31.4 km/s; primary on conjunction A, dphi +0.0005 +- 0.0009 (gaiatie_corr, 0.5 sigma); conjunction B predicted at 0.6422 +- 0.0027, secondary observed at 0.6413 (-0.3 sigma). The search's MC-inconsistency (dphi -0.0045) came from the QLP-fold epoch.

**Prior evidence.** IJspeert+2024 obaf-eb1 (score 2): QLP y4 P 8.147406 d, SPOC y4 no period. SPOC s55 and TESS-SPOC s55/s82 TCEs (DV products). Not in VSX, Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue. SIMBAD HD 203458 (HIP 105534), type '*'.

**Catalogue corrections.** IJspeert+2024's QLP period 8.147406 d is off; P is 8.157916 d.

**Plots:** [fold_QLP.png](fold_QLP.png) · [fold_QLP_events.png](fold_QLP_events.png)

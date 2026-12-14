# TIC 103417307 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 12.7038578 +- 1e-06 d, T0 = BTJD 2418.82866; primary 37.4 ppt, 8 events; secondary 22.9 ppt at phase 0.5349; sectors 9|10|36|90|99.

**Interpretation.** Known detached A-type eclipsing binary on the Gaia DR4 SB2 orbit (K1 80.4, K2 94.8 km/s): 37 ppt primary and 23 ppt secondary, ~6.6 h long, the secondary at phase 0.5349 (e cos w ~0.055) with a shorter duration (0.255 vs 0.278 d).

**Evidence.** Light check on QLP SAP_FLUX s9/s10/s36/s90/s99 (QLP has no s63/s110/s111 light curve for it); kit fold (run_star_lc, BLS top peak 12.7038 d) plus per-event trapezoid fits: 8 primaries, P 12.7038578 +- 0.0000010 d, T0 2418.82866 +- 0.00008 BTJD, O-C rms 0.23 min; 8 secondaries, own P 12.7038564 +- 0.0000010 d (same within 1 sigma, so no apsidal motion over 2,500 d), phase 0.534935 +- 0.000007. Depths vary by sector with QLP's dilution (primary 35.5 ppt in s9/s10, 39-40 in s36/s90, 31.9 in s99). Pipeline-light-curve fold only (known star).

**Gaia DR4 orbit.** Gaia DR4 SB2 5365713504872954752 (one DR4 solution): P 12.703954 +- 0.000282 d (TESS-Gaia -0.3 sigma), e 0.0565 +- 0.0057, w 65.8 +- 0.4 deg. Primary dphi -0.0063 +- 0.0016 from conjunction A; secondary +0.0129 from conjunction B (Gaia predicts B at 0.5211 after the primary). The eclipses straddle Gaia's conjunctions (mean offset +0.003): the eclipse spacing needs e cos w ~0.055, Gaia's elements give 0.023, so Gaia's omega (quoted to 0.4 deg) or e is off. Same system; the MC-inconsistency is Gaia's argument of periastron.

**Prior evidence.** IJspeert+2021 eb-cat: eclPer 12.70808 d, eclScore 0.94. IJspeert+2024 obaf-eb1 (score 4): SPOC y1 P 12.70907, SPOC y3 12.70487, QLP y1 12.70646, QLP y3 12.73438 d. TESS-SPOC s36 TCE (DV products). Not in VSX (only an unrelated G 17 RS at 48.6"), Prsa+2022, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue. SIMBAD HD 90849 (HIP 51276), type '*'.

**Catalogue corrections.** Period 12.7038578 d: IJspeert+2021's 12.70808 d and IJspeert+2024's 12.70487-12.73438 d are imprecise. Gaia DR4's omega/e for this source do not reproduce the eclipse spacing (secondary at phase 0.5349).

**Plots:** [fold_QLP.png](fold_QLP.png) · [fold_QLP_events.png](fold_QLP_events.png)

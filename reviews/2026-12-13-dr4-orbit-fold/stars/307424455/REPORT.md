# TIC 307424455 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.6381141 +- 8e-07 d, T0 = BTJD 3028.50961; primary 21.6 ppt, 24 events; no secondary measured; sectors 11|38|65.

**Interpretation.** Eccentric (e 0.22) A1V SB1 with a 21.6 ppt primary at Gaia DR4 conjunction A. IJspeert+2021 flag a heartbeat, and the eye-read saw a hump at phase 0.15.

**Evidence.** Light detail (known recovery; no difference images). TESS-SPOC PDCSAP s11, s38, s65 (14,846 cadences), independent of QLP. BLS top peak 2.6381 d; 5.276 and 1.319 d are aliases. 24 primaries fitted individually: T0 3028.50961 +- 0.00003 BTJD, P 2.6381141 +- 0.0000004 d (error scaled by sqrt(chi2r); quoted as 8e-7), O-C rms 0.6 min. Depth 21.6 ppt (per event 19.4-23.9, with the s11 30-min events the most scattered). Odd/even 21.71 +- 0.24 vs 21.76 +- 0.24 ppt, times +0.14 +- 0.15 vs -0.02 +- 0.19 min: not doubled, so the 5.276 d periods are 2P. The kit's secondary search finds its best box at phase 0.372 (1.5 ppt, snr 6.6), near the predicted conjunction B at 0.381. It was not refined because the session ran short, so no secondary is claimed. The search's QLP fold (P 2.638098, 15.3 ppt, t0 1601.2984) agrees in phase.

**Gaia DR4 orbit.** Gaia DR4 SB1 5907861557295068672: P 2.6381019 +- 0.0000355 (TESS-Gaia +0.34 sigma), e 0.218 +- 0.018, w 148 +- 5 deg, K1 23.4 km/s. The primary is on conjunction A, dphi +0.0009. The kit's uncorrelated MC gives +-0.019; the search's correlated MC gives +0.0056, 68% [-0.0001, +0.0111]. Conjunction B is predicted at phase 0.381.

**Prior evidence.** IJspeert+2021 eb-cat (SIMBAD-cited): eclPer 2.63957 d, primary 17.9 ppt, secondary 4.1 ppt, heartbeat flag set. IJspeert+2024 obaf-eb1, score 4: 2.638117 d (SPOC y3), 5.2758/5.2791/5.2762 d (SPOC y1, QLP y1, QLP y3; 2P). Not in VSX (only an unrelated RS at 37"), Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 (only a 29" neighbour in table 2), ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" cone and git grep). SIMBAD HD 131637 (HIP 73102), '*', A1V.

**Limitation.** Secondary and heartbeat not characterised (session cut short by the usage limit).

**Catalogue corrections.** IJspeert+2021 eclPer 2.63957 d is imprecise; IJspeert+2024 SPOC y1, QLP y1 and QLP y3 periods (5.276-5.279 d) are 2P. P = 2.6381141 +- 0.0000008 d.

**Plots:** [fold_TESS-SPOC.png](fold_TESS-SPOC.png)

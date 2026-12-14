# TIC 386254991 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 10.3012428 +- 3e-07 d, T0 = BTJD 3285.45096; primary 209.0 ppt, 7 events; no secondary measured; sectors 8|34|61|88|99.

**Interpretation.** Known highly eccentric (e 0.62) A0 eclipsing binary on the Gaia DR4 SB1 orbit, eclipsing only at conjunction A, 1.9 h from periastron (true anomaly 4 deg); conjunction B falls near apastron, 4.3 times farther apart, where no eclipse occurs.

**Evidence.** Light check on QLP SAP_FLUX s8/s34/s61/s88/s99 (kit run_star_lc): BLS top peak 10.3013 d; 7 primaries timed, P 10.3012428 +- 0.0000003 d, T0 3285.45096 +- 0.00002 BTJD, O-C rms 0.04 min; V-shaped, ~4.2 h, 209 ppt (171 in s99 with QLP's dilution); odd/even 206 +- 2 vs 187 +- 9 ppt (the s99 dilution). No secondary: at Gaia's conjunction-B phase 0.528, boxes of 0.25/0.5/1.0 d on locally fitted baselines give -55 +- 99, -89 +- 182, -9 +- 283 ppm, and nothing above 0.3 ppt at phases 0.46-0.60. Pipeline-light-curve fold only (known star); the 5.3" WDS companion (13.3 mag) is 4.5 mag fainter and could not make a 21% dip.

**Gaia DR4 orbit.** Gaia DR4 SB1 5721998733039056896 (one DR4 solution): P 10.301581 +- 0.000464 d (TESS-Gaia -0.7 sigma), e 0.624 +- 0.013, w 85.9 +- 2.0 deg, K1 69.9 km/s; primary on conjunction A, dphi +0.0075 +- 0.0025 (gaiatie_corr, 3.1 sigma; 1.9 h late, at a conjunction 4 deg past periastron where its timing is most sensitive to omega); conjunction B predicted 0.528 +- 0.016 after it, no eclipse there.

**Prior evidence.** IJspeert+2024 obaf-eb1 (score 3): SPOC y3 P 10.30222 d, QLP y3 10.29527 d. IJspeert+2021 eb-cat: eclScore 0.93, eclPer -1 (no period). TESS-SPOC s61 TCE (DV products). WDS 08291-1546 = A 3060 (ADS 6835 A): a 13.3 mag companion at 5.3". Not in VSX, Prsa+2022, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI or the paper's catalogue. SIMBAD HD 71851, type '*'.

**Catalogue corrections.** IJspeert+2021 gives no period; IJspeert+2024's QLP 10.29527 d is off; P is 10.3012428 d.

**Plots:** [fold_QLP.png](fold_QLP.png)

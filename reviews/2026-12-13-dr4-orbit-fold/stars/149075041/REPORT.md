# TIC 149075041 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.4600084 +- 2e-06 d, T0 = BTJD 3242.44073; primary 60.3 ppt, 26 events; no secondary measured; sectors 7|34|61|88.

**Interpretation.** Eccentric (e 0.25) B-type SB1 with a discrete, V-shaped 60 ppt primary at Gaia DR4 conjunction B, 0.21 d before periastron. It sits on a ~15 ppt orbit-locked modulation: a brightening peaking at phase 0.13 after periastron (heartbeat- or reflection-like) and a broad low near phase 0.35. No clear secondary at conjunction A (phase 0.417).

**Evidence.** Light detail (known recovery; no difference images). QLP SAP_FLUX (not the search's detrended flux) in s7, s34, s61, s88 (24,360 cadences). BLS top peak 3.4600 d; 6.92 and 1.73 d are aliases. 26 primaries fitted individually: T0 3242.44073 +- 0.00019 BTJD, P 3.4600084 +- 0.0000013 d (error scaled by sqrt(chi2r) = 4.2, quoted as 2e-6), O-C rms 2.7 min, inflated by the out-of-eclipse modulation. Depth 60.3 ppt (per event 56.6-69.2). Odd/even 59.8 +- 1.2 vs 60.6 +- 0.8 ppt, times -0.08 +- 0.95 vs +0.07 +- 0.53 min: not doubled. Full phase curve (4 d running median, eclipses masked; phasecurve.png): ~15 ppt orbital modulation with its maximum at phase 0.13. Box depth at the predicted conjunction-A phase 0.417 is 0.9 +- 0.1 ppt (QLP) and 0.5 +- 0.1 ppt (TESS-SPOC), on a sloping stretch of the modulation, so no secondary is claimed. Second look: TESS-SPOC PDCSAP s61 folded on this ephemeris gives 6 eclipses at 53.5-61.6 ppt, mean O-C -0.5 min. The search's QLP fold (P 3.460007, 40.8 ppt in detrended flux, t0 1495.1389) agrees in phase.

**Gaia DR4 orbit.** Gaia DR4 SB1ScanAngleK1 5598894735444791808: P 3.4599839 +- 0.0000602 (TESS-Gaia +0.41 sigma), e 0.254 +- 0.016, w 303 +- 4 deg, K1 60.8 km/s. The primary is on conjunction B, dphi -0.008 +- 0.013 (kit MC; the search's correlated MC gives -0.0060, 68% [-0.0107, -0.0012]). Conjunction A is predicted at phase 0.417, with no clear eclipse there. Periastron is predicted at phase 0.06.

**Prior evidence.** IJspeert+2021 (J/A+A/652/A120) eb-cat, cited by SIMBAD: eclPer 3.46082 d, primary 56.8 ppt, secondary 4.9 ppt, score 0.83, variability flag set. IJspeert+2024 obaf-eb1, score 2: P 3.461419 d (QLP y3), 6.921632 d (QLP y1, 2P). VSX NSV 17563 (Hp 6.88-6.92, no type, no period). SIMBAD HD 62315 (HIP 37524), SB*, B3/5V; WDS RSS 135, a 59" pair. Not in Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 (only an unrelated 28.6" neighbour in table 2), ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI, or the paper's catalogue (5" cone and git grep).

**Catalogue corrections.** IJspeert+2021's eclPer 3.46082 d and IJspeert+2024's QLP y3 3.461419 d are imprecise; their QLP y1 6.921632 d is 2P. P = 3.4600084 +- 0.000002 d. VSX NSV 17563 has no type: it is an eclipsing binary (EA), P 3.4600084 d.

**Plots:** [fold_QLP.png](fold_QLP.png)

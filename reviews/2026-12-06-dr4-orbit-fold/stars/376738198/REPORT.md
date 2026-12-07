# TIC 376738198 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 6.039655 +- 1.1e-06 d, T0 = BTJD 2916.16725; primary 28.0 ppt, 31 events; secondary 2.8 ppt at phase 0.479; sectors 10|11|36|37|63|64|90.

**Interpretation.** Detached, slightly eccentric eclipsing binary with a late-B primary (Teff ~13000 K): flat-bottomed 28-ppt primary (~7.7 h total) on Gaia's conjunction A and a flat-bottomed 2.8-ppt secondary at phase 0.479, 7.0 h long; from the eclipses e cos w ~ -0.033 and e sin w ~ +0.035 (e ~0.05, w ~135 deg), consistent with the DR4 SB1 orbit (e 0.11 +- 0.05, w 146 +- 19 deg).

**Evidence.** Own TESScut aperture photometry (7-9 px) in 7 sectors; blind BLS rank-1 peak 6.03976 d (3.0199 and 12.080 are its aliases; the odd/even test and the off-centre secondary exclude both). 31 individual eclipse times (template + local linear baseline) give P 6.039655 +- 0.000001 d (O-C rms 3.7 min); odd/even depths 27.83/28.02 ppt, timing -0.1/+0.1 min. Primary 28.0 ppt in the aperture (FWHM 6.5 h); secondary 2.8 ppt at phase 0.479, present in all 7 sectors (1.5-3.5 ppt each). Difference images (PSF fit, WCS zero-point from the direct image, bootstrap + 0.05 px floor) in S10, S36, S63, S90 put the deficit 2.3, 1.9, 1.9, 3.2" from the target (1.8-3.0 sigma; a systematic of the Gaussian PSF model, in the direction away from the brighter neighbour) and 16.5-18.3" (>15 sigma) from the capable G 10.44 star at 15.1" (needs 19%) and 46-48" (>42 sigma) from the capable G 11.64 star at 46.9" (needs 52%). Second look, Gaia DR4 per-transit G photometry: the target is fainter by 38.4, 28.1 and 34.2 mmag at three in-eclipse transits (predicted 22.4, 35.7, 35.6 from the TESS template), while the G 10.44 and G 11.64 neighbours stay flat to +-1.6 mmag at the same epochs. Also TESS-SPOC PDCSAP S63/S64 (independent reduction): 38.6 +- 0.1 ppt deblended (CROWDSAP 0.70).

**Gaia DR4 orbit.** Primary on conjunction A: dphi +0.0110 (MC with full DR4 correlations: median +0.0123, 95% [-0.037, +0.061]); P_TESS - P_Gaia = +1.6 sigma (Gaia 6.038870 +- 0.000477); predicted B-A separation 0.442 (95% range ~0.38-0.50), observed 0.479.

**Prior evidence.** TESS-SPOC multi-sector DV (s56-s69, MAST HLSP hlsp_tess-spoc_..._s0056-s0069_tess_v1_dvt): TCE_1 P 6.039630 d, epoch BTJD 3018.8412, 38.6 ppt, 8.0 h; TCE_2 P 6.039536, epoch 3015.6952, 4.2 ppt (the secondary). IJspeert+2024 obaf-eb1 EB candidate (score 2) with aliased periods: QLP year 1 t0 1575.3676, P 12.0575; QLP year 3 P 3.0154. No VSX entry (only an unrelated G 17 'S' star at 35"), not in TESS-EBs, Gaia DR3 veb, ASAS-SN variables, Kostov+2025, Schanche+2019, TOI/CTOI, or the paper's catalogue/repository. SIMBAD: HD 88920.

**Catalogue corrections.** IJspeert+2024 obaf-eb1 periods 12.0575 d (QLP year 1) and 3.0154 d (QLP year 3) are 2P and P/2; true 6.039655 d.

**Plots:** [diff_s10.png](diff_s10.png) · [diff_s36.png](diff_s36.png) · [diff_s63.png](diff_s63.png) · [diff_s90.png](diff_s90.png) · [fold.png](fold.png) · [gaia_trio.png](gaia_trio.png) · [sec_look.png](sec_look.png) · [secscan.png](secscan.png) · [tess2nd_tspoc.png](tess2nd_tspoc.png)

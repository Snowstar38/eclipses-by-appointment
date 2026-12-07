# TIC 418433863 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 11.6995916 +- 3.02e-05 d, T0 = BTJD 3349.61366; primary 16.3 ppt, 11 events; secondary 0.8 ppt at phase 0.5; sectors 55|56|75|76|82.

**Interpretation.** Flat-bottomed ~12 h primary eclipse (ingress ~1.5 h) with a 0.8 ppt occultation at phase 0.500: a K/M dwarf (R2 ~0.55 Rsun) transiting the A0 star HD 200597 on the Gaia DR4 SB1 orbit (f(m) 0.0144 Msun, m2 ~0.55 Msun).

**Evidence.** Own 2.5-px aperture photometry from 15x15 TESScut cutouts of sectors 55, 56, 75, 76, 82 (sector 15 cutout unusable: 30-min frames with ~30% scatter and a fraction of the expected flux). Blind BLS on s75-76 (0.75-25 d) peaks at 11.697 d; refined on all sectors 11.69976 d; 11 individually fitted eclipse times give P = 11.6995916 +- 0.0000302 d, O-C rms 2.3 min. Depth 14.0 ppt in my aperture, 16.3 ppt in crowding-corrected TESS-SPOC PDCSAP (CROWDSAP 0.85-0.88); per-event 16.2-17.0 ppt; odd/even 16.20/16.38 ppt and O-C +0.6/-1.1 min, so the period is not doubled; secondary 0.83 +- 0.02 ppt at phase 0.500 (SNR 45 in my photometry). Difference images (out-of-eclipse flanks minus in-eclipse, 2-D Gaussian fit with width from the out-of-eclipse image, bootstrap over events) in s55, s75, s76, s82 put the deficit 0.9-3.4" from the target (<=1.4 sigma with a 0.1 px systematic floor), and 14.1-15.4" (6.6-7.7 sigma with floor; 13-41 sigma statistical) from the only close capable source, Gaia DR3 1871399684187761024 (G 12.65, 13.2", needs 67%), and 35.9-37.9" (16-18 sigma) from Gaia DR3 1871399890346198272 (G 11.07, 35.8", needs 17%); s56 (2 events) is uninformative (7.0" from target, 7.4" from the 13" source). Second look: TESS-SPOC FFI light curves (second TESS reduction), all five sectors, show the eclipse at 15.1-16.7 ppt with event times within -2.5..+13.6 min of my ephemeris. ASAS-SN V/g (saturated at V 8.4, 30-256 ppt rms) cannot see a 16 ppt eclipse.

**Gaia DR4 orbit.** Primary on conjunction A of the DR4 SB1 orbit (P 11.699995 +- 0.000554, e 0.023): dphi -0.006, campaign correlated MC [-0.0135, +0.0036]; P_ecl - P_Gaia = -0.0004 d (-0.7 sigma).

**Prior evidence.** IJspeert+2024 OBAF EB candidate list (J/A+A/691/A242 obaf-eb1, no period); not in VSX (only the 13" neighbour Gaia DR3 1871399684187761024, ROT), Prsa+2022, Gaia DR3 VEB/vclassre, ASAS-SN variables, Kostov+2025 t3/t4, Schanche+2019, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD: HD 200597, A0.

**Plots:** [asassn_fold.png](asassn_fold.png) · [diff_s55.png](diff_s55.png) · [diff_s56.png](diff_s56.png) · [diff_s75.png](diff_s75.png) · [diff_s76.png](diff_s76.png) · [diff_s82.png](diff_s82.png) · [fold.png](fold.png) · [spoc_fold.png](spoc_fold.png)

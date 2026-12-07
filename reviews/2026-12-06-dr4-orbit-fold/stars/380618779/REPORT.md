# TIC 380618779 (known recovery, not counted)

**Tier:** probable. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.8120683 +- 3e-07 d, T0 = BTJD 2574.03012; primary 31.7 ppt, 48 events; secondary 2.4 ppt at phase 0.5; sectors 22|45|46|49|72.

**Interpretation.** Detached eclipsing binary, A5 primary (HD 101872A) with a fainter companion on the Gaia DR4 SB1 orbit; ~1.4 h primary, 2.4 ppt secondary at phase 0.500, near-circular orbit. Host not separable from the bound wide companion HD 101872B by pixels.

**Evidence.** Own 2.5-px aperture photometry from 15x15 TESScut cutouts, sectors 22, 45, 46, 49, 72. Blind BLS on s45-46 (0.5-20 d) peaks at 1.81214 d (next peaks are its aliases 0.906, 3.624); refined 1.812066 d on all sectors; 48 fitted eclipse times give P = 1.8120683 +- 0.0000003 d, O-C rms 0.24 min. Depth 27.1 ppt in my aperture (diluted), 31.7 ppt crowding-corrected in SPOC/TESS-SPOC PDCSAP (CROWDSAP 0.89), per-event depths steady; odd/even 27.10/27.06 ppt (0.2 sigma) and O-C +0.02/-0.02 min, so not a doubled period; secondary 1.97 +- 0.04 ppt at phase 0.498-0.500 (SNR 47; 2.4 ppt corrected). Difference images (2-D Gaussian fit, bootstrap over 10-14 events per sector) in s45, s46, s49, s72 put the deficit 0.41-0.46" from the target (<=1.8 sigma) and 3.55-4.44" from the only capable Gaia DR3 source, 3913060354523731584 (G 11.16, 4.0", needs 31%): 5.4-15.6 sigma statistically, but only 1.6-2.1 sigma per sector once a 0.1 px PSF-model floor is included. Second look: SPOC 2-min light curves (s22, 45, 46, 72) and TESS-SPOC FFI light curves (s45, 46, 49, 72) show the eclipse at 30.4-30.6 ppt with every event time within 0.6 min of my ephemeris. ASAS-SN (saturated, rms ~60 ppt) shows only a marginal g-band dip (36 +- 7 ppt).

**Gaia DR4 orbit.** DR4 SB1 P 1.812068 +- 0.000006 (P_ecl - P_Gaia 0.05 sigma), e 0.011, K1 45.8 km/s: primary on conjunction A dphi +0.002, secondary on conjunction B -0.005 (MC 68% ~+-0.12, omega poorly constrained).

**Prior evidence.** Prsa+2022 TESS EB catalogue (J/ApJS/258/16, P 1.8120745, morph 0.48); IJspeert+2024 OBAF EB candidate (obaf-eb1, also lists the 4" companion TIC 380618780). VSX and Gaia DR3 vclassre classify it DSCT|GDOR|SXPHE. Not in Gaia DR3 VEB, ASAS-SN variables, Kostov+2025 t3/t4, Schanche+2019, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD: HD 101872, A5; HD 101872B at 3.7".

**Limitation.** Bound companion HD 101872B (Gaia DR3 3913060354523731584, G 11.16, 4.0", same parallax 6.95 vs 7.03 mas and proper motion) could host the eclipse at 31% depth and is too close to exclude with TESS pixels (diff images favour the target at only ~2 sigma per sector with a systematic floor). The host is argued from the eclipse falling on conjunction of the target's own DR4 RV orbit.

**Catalogue corrections.** VSX and Gaia DR3 vclassre type DSCT|GDOR|SXPHE should be an eclipsing binary (EA), P 1.8120683 d; Prsa+2022 P 1.8120745 is 6e-6 d long.

**Plots:** [asassn_fold.png](asassn_fold.png) · [diff_s45.png](diff_s45.png) · [diff_s46.png](diff_s46.png) · [diff_s49.png](diff_s49.png) · [diff_s72.png](diff_s72.png) · [fold.png](fold.png) · [spoc_fold.png](spoc_fold.png)

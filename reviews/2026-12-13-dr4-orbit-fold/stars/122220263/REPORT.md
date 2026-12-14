# TIC 122220263 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 18.691939 +- 8e-06 d, T0 = BTJD 2903.50511; primary 11.0 ppt, 9 events; secondary 0.27 ppt at phase 0.501; sectors 14|40|41|54|74|75|81.

**Interpretation.** Detached F8 star eclipsed by an M dwarf on the Gaia DR4 AstroSpectroSB1 orbit: 11.0 ppt flat-bottomed 7.5 h primary at conjunction A, 0.27 ppt secondary at phase 0.501. K1 8.8 km/s gives M2 about 0.14 Msun for M1 about 1.25 Msun, whose radius (about 0.17 Rsun) matches the depth.

**Evidence.** Known recovery, light check. Own 15x15 TESScut aperture photometry (21-28 px), 7 sectors s14-s81, 44,462 cadences; s80 dropped because the target falls off the CCD science area in that cutout (empty image). Blind BLS (1-30 d) top peak 18.6919 d, the rest its harmonics. 9 primaries timed with the folded template: T0 2903.50511 +- 0.00020 BTJD, P 18.6919391 +- 0.0000075 d, O-C rms 0.9 min. Odd/even times -0.13 +- 0.46 vs +0.13 +- 0.35 min; event depths 10.7-11.2 ppt. Secondary 0.270 +- 0.020 ppt at phase 0.501, present in every sector (0.20-0.44 ppt). No difference images (known recovery); TIC contamination ratio 0.02 and no VSX or Gaia variable within 60".

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 2050895124913289856 (flags bit 59, eclipsing-spectro combination timeout): P 18.69263 +- 0.00270 (TESS-Gaia -0.26 sigma), e 0.013 +- 0.024, w 310 deg, K1 8.8 km/s; primary on conjunction A, dphi +0.0003 +- 0.0087 (MC through the DR4 P-e-w-Tp correlations; w and Tp correlate at +1.00); conjunction B at phase 0.505, where the 0.27 ppt secondary sits (0.501).

**Prior evidence.** IJspeert+2024 obaf-eb1: P 18.69179 (SPOC y4), 18.69337 (QLP y4); its QLP y2 0.7018 d is spurious. TOI-1134.01 (alerted 2019-09-03 as a single event, qlp-s74-ffi): P 18.6922101 +- 0.0001259 d, 11.1 ppt, 7.8 h; TESS disposition EB, TFOPWG FP, ExoFOP comment 'identified as SB1 by TFOP; retired as TFOP FP'. Not in VSX (nothing within 60"), Prsa+2022, Gaia DR3 VEB or vari_classifier, IJspeert+2021, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, CTOI, or the paper's catalogue (its repository has the TIC only in TOI-list copies). SIMBAD BD+36 3506, F8, type '*', no eclipse literature.

**Catalogue corrections.** TOI-1134.01 ephemeris P 18.6922101 +- 0.0001259 d runs 2 sigma long and its epoch falls 26 min after the eclipse; P 18.691939 +- 0.000008 d, T0 BTJD 2903.50511. IJspeert+2024 QLP y2 period 0.7018 d is spurious.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

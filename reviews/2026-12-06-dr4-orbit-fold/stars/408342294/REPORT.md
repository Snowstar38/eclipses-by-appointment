# TIC 408342294 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.6267428 +- 9e-07 d, T0 = BTJD 3041.21301; primary 171.2 ppt, 19 events; secondary 13.9 ppt at phase 0.536; sectors 19|43|44|59|70|71|86.

**Interpretation.** Detached, slightly eccentric (e=0.06) eclipsing binary with a 17% primary and a flat-bottomed 1.4% total occultation at phase 0.536; the companion is faint enough that Gaia DR4 fits an SB1.

**Evidence.** Own 15x15 TESScut aperture photometry (20-23 px), all 7 sectors s19-s86, 44,953 cadences. Blind BLS (1-30 d) top peak 7.6268 d (15.25 and 3.81 are aliases). 19 primary eclipses timed: T0 3041.21301 +- 0.00005 BTJD, P 7.6267428 +- 0.0000009 d (error scaled by sqrt(chi2r)), O-C rms 0.25 min; the 19 secondary eclipses alone give 7.6267442 +- 0.0000012. Odd/even primary depths 171.48 +- 0.06 vs 171.44 +- 0.06 ppt, times -0.03 +- 0.11 vs +0.02 +- 0.06 min; secondary odd/even 13.87 +- 0.05 vs 13.86 +- 0.06 ppt: no period doubling. Secondary 13.9 ppt, flat-bottomed, phase 0.5360. Difference images in s19, s43, s59, s71, s86 (2-4 events each): deficit 0.13", 0.11", 0.03", 0.09", 0.13" from the target (all <=0.2 sigma). No Gaia DR3 source within 60" is capable (G 16.93 at 5.3" would need 470x the dip). Second look: TESS-SPOC PDCSAP (7 sectors) folded on this ephemeris: 18 eclipses, depth 170.8 ppt, mean O-C +0.07 min, its own P 7.6267430; secondary present at 0.536.

**Gaia DR4 orbit.** Gaia DR4 SB1 171833639990891392 (flags 0): P 7.626766 +- 0.000063 (TESS-Gaia -0.4 sigma), e 0.063, w 325.6 deg; primary on conjunction A, dphi -0.0006 +- 0.018; predicted conjunction B at phase 0.533, secondary observed at 0.536.

**Prior evidence.** IJspeert+2024 (J/A+A/691/A242) obaf-eb1 EB candidate, score 4, P 7.6265 (SPOC y4) / 7.6270 (QLP y4), 15.2602 (SPOC y2). Not in VSX, Prsa+2022, Gaia DR3 VEB, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue; SIMBAD HD 29037 type '*'.

**Catalogue corrections.** IJspeert+2024 SPOC year-2 period 15.2602 d is twice the true period; true 7.6267428 d.

**Plots:** [diff_s19.png](diff_s19.png) · [diff_s43.png](diff_s43.png) · [diff_s59.png](diff_s59.png) · [diff_s71.png](diff_s71.png) · [diff_s86.png](diff_s86.png) · [fold_tesscut.png](fold_tesscut.png) · [secondlook_TESS-SPOC.png](secondlook_TESS-SPOC.png)

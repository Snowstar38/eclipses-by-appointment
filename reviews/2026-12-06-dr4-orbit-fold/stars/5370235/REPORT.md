# TIC 5370235 (R1868)

**Tier:** confirmed. **Claim basis:** no earlier eclipse candidate in the sources checked.

**Ephemeris:** P = 5.868576 +- 2.3e-06 d, T0 = BTJD 3066.31201; primary 68.7 ppt, 11 events; secondary none ppt at phase -; sectors 7|33|87.

**Interpretation.** Eccentric detached EB (Gaia DR4 SB1, e 0.47, omega 99 deg) around a late-B star: a sharp 6-7 h V-shaped eclipse at the conjunction next to periastron, sitting inside a heartbeat-type tidal brightening (+0.7% humps at phase +-0.12, the same in all three sectors). No secondary at the far conjunction, so the companion is faint.

**Evidence.** Own aperture photometry from 15x15 TESScut cutouts (16-17 px apertures, faint-pixel background) in sectors 7, 33 and 87. Blind BLS (0.5-40 d) top peak 5.86859 d; the period from 11 individually fitted eclipse times is 5.868576 +- 0.0000023 d (O-C rms 0.7 min). Depth 68.7 ppt from the out-of-eclipse level (sectors 67.9, 68.4, 69.4), T14 7.4 h, V-shaped; odd/even 67.0 +- 0.3 / 66.4 +- 0.4 ppt and odd-minus-even timing +0.6 min, so P is not doubled; no secondary at phase 0.5 (-0.07 +- 0.02 ppt) or at the predicted far conjunction 0.448 (< 0.2 ppt on the sloping tidal baseline). Difference images (2-D Gaussian fit to the mean out-minus-in image, bootstrap over events, position referred to the out-of-eclipse fit): S7 0.0 +- 0.4 arcsec, S33 0.2 +- 0.5 arcsec, S87 1.0 +- 0.5 arcsec from the target. No Gaia DR3 source within 60 arcsec can make the eclipse (least impossible: G 12.56 at 58 arcsec would need 172%, G 13.82 at 13.7 arcsec 535%); the deficit is 26-36 sigma from the 13.7 arcsec neighbour and over 100 sigma from the 58 arcsec one. No Gaia source within 10 arcsec brighter than G 20.2. Second look: ASAS-SN Sky Patrol V3 (598 quality-0 V+g points, 2018-2025) folded on the TESS ephemeris shows a 66.6 +- 4.8 ppt deficit (13.7 sigma) in the eclipse core; a free phase scan peaks at +0.0018 phase (+0.26 h), next-best peak 3.8 sigma.

**Gaia DR4 orbit.** Primary on DR4 conjunction A (BTJD 936.091): delta-phi -0.012 with this ephemeris (round-1 MC 68% [-0.054, +0.028]); conjunction B predicted at +0.448, no eclipse there. TESS P 5.868576 vs Gaia 5.868581 +- 0.00047 (0.0 sigma).

**Prior evidence.** Kostov et al. 2025 (J/ApJS/279/50) table 2, unvetted machine-learning EB candidate list, no period; the two neighbours at 13.6 and 21.9 arcsec are also listed there. VSX and Gaia DR3 vclassre list the star only as SPB. Not in VSX as EB, Gaia DR3 veb, Prsa+2022, IJspeert+2024, Kostov+2025 tables 3/4, ASAS-SN variables, Schanche+2019, TOI/CTOI, or the paper's catalogue (none within 5 arcsec, no git grep hit). SIMBAD: HD 55062, type *.

**Catalogue corrections.** VSX/Gaia DR3 type SPB: the dominant variability is an eccentric eclipsing binary with a heartbeat, P 5.868576 d.

**Plots:** [asassn.png](asassn.png) · [diff_s07.png](diff_s07.png) · [diff_s33.png](diff_s33.png) · [diff_s87.png](diff_s87.png) · [lc.png](lc.png) · [rawfold.png](rawfold.png)

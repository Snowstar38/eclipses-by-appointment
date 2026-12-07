# TIC 117378334 (R1870)

**Tier:** confirmed. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 17.701427 +- 1.3e-05 d, T0 = BTJD 2370.88534; primary 12.7 ppt, 4 events; secondary 0.45 ppt at phase 0.682; sectors 21|44|45|46|72.

**Interpretation.** Detached eccentric EB: F9 subgiant (R 1.86 Rsun) eclipsed by a low-mass, probably M-dwarf companion (Gaia DR4 SB1, K1 11.3 km/s, e 0.44); the shallow occultation sits at phase 0.682 where the Gaia e and omega put the second conjunction. Not a planet; the CTOI period is half the true one.

**Evidence.** Own aperture photometry from 15x15 TESScut cutouts in sectors 21, 44, 45, 46 and 72 (sector 1751 covers neither eclipse and was left out). Blind BLS (0.5-40 d) top peak 17.7014 d, next 2P. Four primary events (two each in S21 and S45) give P 17.701427 +- 0.000013 d from fitted mid-times (O-C rms 0.4 min). Depth 12.7 ppt (S21 12.9, S45 12.7), T14 5.2 h, flat-bottomed (T23/T14 0.7). Odd/even 12.39 +- 0.09 / 12.49 +- 0.08 ppt, timing difference 0.2 min. Phase 0.5 is covered in S44, S46 and S72 and is flat (-0.04 +- 0.02 ppt), which rules out the 8.85 d CTOI period. A free secondary scan peaks at phase 0.682, 0.45 +- 0.02 ppt (6 secondary events in 5 sectors). Difference images (2-D Gaussian fit to the mean out-minus-in image, position referred to the out-of-eclipse fit): S21 0.8 +- 0.3 arcsec and S45 0.9 +- 0.6 arcsec from the target, 32 and 18 sigma from the only neighbour within 15 arcsec (G 18.8 at 11 arcsec). No Gaia DR3 source within 60 arcsec can make the eclipse (that neighbour would need a 14,500% dip). Second look: SPOC 2-min PDCSAP (a separate TESS reduction) folded on this ephemeris gives a 12.3 ppt primary 0.8 min from the predicted time and the secondary at 0.682 at 0.41 +- 0.02 ppt. ASAS-SN V3 is saturated at V 8.8 and cannot reach a 12 ppt eclipse with a 1.2% duty cycle (quality-0 fold: -6 +- 10 ppt).

**Gaia DR4 orbit.** Primary on DR4 conjunction A: delta-phi +0.013 (+5.8 h; round-1 MC 16-84% [-0.05, +0.53] d). Secondary observed at phase 0.682, predicted 0.6813 from Gaia e 0.440, omega 52.0 deg. TESS P 17.701427 vs Gaia 17.69626 +- 0.00259 (+2.0 sigma).

**Prior evidence.** SPOC 2-min multi-sector DV reports (s1-s46 and s2-s72): TCE_1 P 17.70145 d, depth 12.9 ppt, and TCE_2 at the same period, 0.43 ppt, phase 0.682 (the secondary). ExoFOP CTOI 117378334.01 (Montalto 2022, planet candidate at the half period 8.8556 d). Kostov et al. 2025 table 2 (unvetted ML list). Not in VSX, Gaia DR3 veb/vclassre, Prsa+2022, IJspeert+2024, Kostov+2025 tables 3/4, ASAS-SN variables, Schanche+2019, TOI list, or the paper's catalogue (none within 5 arcsec, no git grep hit). Not in EPIC. SIMBAD: HD 74925, type Em*.

**Catalogue corrections.** CTOI 117378334.01 period 8.8556 d is half the true period; true P 17.701427 d, and the signal is a stellar eclipsing binary (with a 0.45 ppt secondary at phase 0.682), not a planet.

**Plots:** [asassn.png](asassn.png) · [diff_s21.png](diff_s21.png) · [diff_s45.png](diff_s45.png) · [lc.png](lc.png) · [second_tess.png](second_tess.png)

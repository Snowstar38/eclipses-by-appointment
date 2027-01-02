# TIC 56245597 (R1918)

**Published first as an eclipsing binary by Liu et al. 2026; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

**Tier:** confirmed. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 7.2774062 +- 8e-07 d, T0 = BTJD 3190.62252; primary 68.3 ppt, 6 events; secondary 3.65 ppt at phase 0.5; sectors 57|84.

**Interpretation.** Detached circular eclipsing binary: a G0 dwarf (Teff 6040, R 1.04 Rsun) with an M-dwarf companion (about 0.25 Msun from the Gaia SB1 mass function; R2/R1 about 0.26 from the transit depth). 68.3 ppt primary (transit of the M dwarf), 3.65 ppt flat-bottomed total occultation at phase 0.500.

**Evidence.** Own 15x15 TESScut aperture photometry (20-22 px), sectors 57 and 84 (the only two; both on silicon), 20,459 cadences. Blind BLS (1-20 d) top peak 7.2775 d (14.555 and 3.639 are its aliases). 6 primaries fitted individually: T0 3190.62252 +- 0.00004 BTJD, P 7.2774062 +- 0.0000008 d, O-C rms 0.12 min; the 101-cycle gap is unambiguous given the in-sector period. Odd/even depths 68.30 +- 0.01 vs 68.33 +- 0.03 ppt, times +0.07 +- 0.05 vs -0.09 +- 0.06 min: no doubling. Secondary 3.65 +- 0.03 ppt at phase 0.4997-0.5000, flat-bottomed, in both sectors (3.56, 3.75 ppt). Difference images (PRF-shaped Gaussian fit to out-minus-in, registered on the direct image): s57 (3 events) deficit 0.14" (0.3 sigma) and s84 (2 events) 0.67" (1.3 sigma) from the target. No Gaia DR3 source within 60" is capable (the brightest, G 14.48 at 49.7", would need a 594% dip); TIC contamination ratio 0.003. Second look: ASAS-SN Sky Patrol V3 folded on this ephemeris shows the primary in V (2013.0-2018.9) at 80 +- 5 ppt (16 sigma, 7 in-eclipse points) and in g (2017.8-2026.9) at 63 +- 2 ppt (27 sigma, 45 points); random-phase null p99 2.8 sigma. That fixes the period across 13 years. Epoch from a symmetric trapezoid fit to the folded primary (the kit template's centring offset was -1.6 min).

**Gaia DR4 orbit.** Gaia DR4 SB1 2866927851613522816: P 7.27722 +- 0.00024 (TESS-Gaia +0.8 sigma), e 0.029 +- 0.014, w 315 +- 26 deg; primary on conjunction A, dphi +0.0073 +- 0.0037 (TESS-period propagation, omega-T_peri correlated MC with rho +1.000; the queue's full-covariance MC with Gaia-period propagation gave +0.013 [+0.002, +0.025], 1.2 sigma). Conjunction B predicted at phase 0.506 +- 0.005, secondary observed at 0.500. DR4 also holds an OrbitalAlternative solution at P 7.27689 d.

**Prior evidence.** SPOC (s57) and TESS-SPOC (s57, s84) threshold-crossing events: primary TCE P 7.27751-7.27753 d, 68.3 ppt (TESS-SPOC s84 gives 10.92 d), plus a secondary TCE at phase 0.5, ~4 ppt. Kostov+2025 table 2 (machine list) entry. VSX lists the Gaia DR3 source as VAR with P 0.0189 d (Gaia classifier). Not in Prsa+2022, IJspeert+2024, Gaia DR3 VEB, Kostov+2025 tables 3/4, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD BD+28 4631, G0, type V* (from Gaia DR3 variability only; 4 references, none on binarity).

**Catalogue corrections.** VSX type VAR with P 0.0189 d (from Gaia DR3) is wrong: an eclipsing binary (EA), P 7.2774062 d.

**Plots:** [asassn_fold.png](asassn_fold.png) · [diff_s57.png](diff_s57.png) · [diff_s84.png](diff_s84.png) · [fold_tesscut.png](fold_tesscut.png) · [secondary_tesscut.png](secondary_tesscut.png)

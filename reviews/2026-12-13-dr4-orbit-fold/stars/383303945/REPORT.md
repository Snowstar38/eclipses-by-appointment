# TIC 383303945 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 10.1077953 +- 1e-05 d, T0 = BTJD 3525.933; primary 18.9 ppt, 3 events; secondary 0.69 ppt at phase 0.425; sectors 55|81.

**Interpretation.** EBLM: a ~0.2 Msun M dwarf on an eccentric (e 0.41) 10.108-d orbit around an F star. 18.9 ppt transit-shaped primary (4.5 h) at Gaia conjunction A and a 0.69 ppt occultation at phase 0.425, where Gaia's orbit puts conjunction B (0.432 +- 0.023). Gaia's K1 16.0 km/s gives f(m) 0.0032 Msun.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (22 px), s55 and s81 (all available), 12,289 cadences. Blind BLS (2-30 d) top peak 20.2156 d with 10.1079 d second: the alternate primaries at 2808.28 and 3515.82 fall in the s55 and s81 mid-sector gaps. The secondary settles it: box depths at all six 10.108-d secondary epochs are 0.57-0.74 ppt at 7-12 sigma, including the two (2812.565 at 11.0 sigma, 3520.111 at 11.2 sigma) that only P = 10.108 d predicts. 3 primaries timed: P 10.1077953 +- 0.0000071 d (cycle count fixed by the 20.216-d s55 pair and the secondaries), O-C rms 0.35 min, depths 18.87/19.13/19.24 ppt. No odd-numbered primary is covered, so odd/even depth can't be compared; the secondary in every cycle stands in for it. Secondary 0.69 +- 0.03 ppt at phase 0.425 (s55 0.61, s81 0.73 ppt). Flat out of eclipse. No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); on silicon: full-depth eclipses timed in every sector used (cutouts deleted before onsilicon.py was added).

**Gaia DR4 orbit.** Gaia DR4 SB1 1735977265094166912: P 10.107850 +- 0.000486 (TESS-Gaia -0.1 sigma), e 0.411 +- 0.035, w 105.9 +- 4.5 deg; primary on conjunction A, dphi -0.010 +- 0.005 (MC with corr(w,Tp) +0.685); conjunction B predicted at phase 0.432 +- 0.023, secondary observed at 0.425.

**Prior evidence.** Schanche+2019 (J/MNRAS/488/4905): 1SWASP J204643.88+061809.7 at 0.06", flag EBLM, follow-up SB1, P 8.206136278 d. Swayne+2021 (J/MNRAS/506/306) list CHEOPS 'EBLM J2046+06' transit (2020-08-28) and eclipse (2020-07-03) light curves. SIMBAD TYC 524-2528-1, main type SB*, otypes include EB*; 11 references incl. EBLM IV (Triaud+2017, spectroscopic orbits), BEBOP I (Martin+2019, CORALIE), EBLM VIII (Swayne+2021), EBLM IX (Sebastian+2023), EBLM XI (Swayne+2024). The paper's 2026-11-24 shortlist already excluded it as a catalogued EBLM. Not in VSX (60"), Prsa+2022, Gaia DR3 VEB, IJspeert+2024, Kostov+2025, ASAS-SN variables, SB9, ExoFOP TOI/CTOI, or accepted-systems (5").

**Limitation.** Known recovery: no difference images or second look (not required for a recovery). Only 3 primaries, none at odd cycle numbers; the period rests on the secondaries and Gaia's orbit.

**Catalogue corrections.** Schanche+2019 period 8.206136 d is wrong; true P 10.1077953 d. The paper's 2026-11-24 shortlist trial period (reviews/2026-11-24-fable-shortlist, 20.2157 d) is twice the true period: the alternate primaries fall in sector gaps.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [fold_tesscut_bls20d.png](fold_tesscut_bls20d.png)

# TIC 7130400 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 2.9024076 +- 3.1e-06 d, T0 = BTJD 2805.26057; primary 103.7 ppt, 19 events; secondary 16.4 ppt at phase 0.4917; sectors 7|34|88.

**Interpretation.** Known detached B9 eclipsing binary on the Gaia DR4 SB1 orbit, primary at conjunction A, secondary of 16 ppt at phase 0.492. Its eclipse times vary. Both eclipses shift together by -6, +8 and -3 min in s7, s34 and s88 (after a linear ephemeris). That has the size of the light-travel-time effect in the 1984 d astrometric orbit DR4 also gives for this source (photocentre semi-major axis 0.85 AU, +-5.5 min), so the system is probably a hierarchical triple. The primary-secondary separation also drifts by about 9 min over 6 yr (apsidal motion).

**Evidence.** Pipeline light-curve fold (known recovery): QLP SAP_FLUX, s7 (30 min), s34 (600 s), s88 (200 s), 13,349 cadences, 1 d detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 2.9024 d (1.4512 and 5.8048 are aliases). 19 eclipses timed: T0 2805.26057 +- 0.00096 BTJD, P 2.9024076 +- 0.0000031 d (scaled by sqrt(chi2r 2480)), O-C rms 6.4 min, but within each sector the events agree to 0.3 min: per-sector offsets -9.2, +6.8, -1.7 min, so the mean period carries the timing variation. Secondaries timed the same way (common period): primary/secondary per-sector offsets -7.9/-3.5, +8.2/+8.5, -0.3/-5.0 min, so the common part (-5.7, +8.3, -2.7) moves both eclipses together and the difference drifts linearly. Odd/even depths 105.8 +- 0.9 vs 106.3 +- 1.2 ppt. QLP SAP depth 111, 107 and 104 ppt in s7, s34, s88 (aperture-dependent; not tested further). Secondary at phase 0.4917 (35 min before half), 16.4 ppt box, free-search snr 13. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 3054526353750562432: P 2.902516 +- 0.000209 d (TESS-Gaia -0.52 sigma), e 0.118 +- 0.151, w 85 +- 50 deg; primary on conjunction A, dphi -0.021 +- 0.043 (gaiatie_corr full-covariance MC, 0.5 sigma); conjunction B predicted 0.528 +- 0.047 after the primary, secondary observed at 0.492 (0.8 sigma). A moderate tie. A second DR4 row for the source is an astrometric Orbital solution, P 1984 +- 169 d, e 0.53, i 51 deg, a0 0.99 mas: the outer orbit of a probable third body, not the eclipse period.

**Prior evidence.** Gaia DR3 VEB (I/358/veb): frequency 1.902038 d^-1 (P 0.52575 d), two-Gaussian model, eclipse depths 0.126 and 0.008 mag; VSX imports it as Gaia DR3 3054526353750562432, type E, P 0.52575 d. IJspeert+2021 eb-cat: eclPer 2.90395 d, eclScore 0.945. IJspeert+2024 obaf-eb1: SPOC years 1/3 2.90385/2.90322 d, QLP years 1/3 2.90395/2.90027 d, score 4. SIMBAD HD 60507, type EB*, B9III, 6 references incl. IJspeert+2021 and Mowlavi+2023. TESS-SPOC s7/s34 light curves have no DV products (no TCE). Not in Prsa+2022, Kostov+2025, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered.

**Catalogue corrections.** Gaia DR3 VEB (and its VSX import) period 0.52575 d is wrong; the eclipse period is 2.9024076 d (Gaia's frequency is not a simple harmonic of the true one).

**Plots:** [fold_QLP.png](fold_QLP.png)

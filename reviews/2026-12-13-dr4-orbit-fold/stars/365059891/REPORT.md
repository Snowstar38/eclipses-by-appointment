# TIC 365059891 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 14.899667 +- 4e-05 d, T0 = BTJD 1953.87576; primary 46.2 ppt, 4 events; no secondary measured; sectors 23|50.

**Interpretation.** Detached, highly eccentric (Gaia DR4 e 0.500) eclipsing SB1 with a G0 primary (Teff 5900 K): one 46 ppt eclipse per orbit at Gaia conjunction B, none at conjunction A (phase 0.392).

**Evidence.** SPOC 2-min PDCSAP, sectors 23 and 50: two eclipses in s23 (1938.97506, 1953.87576; 45.9 and 46.4 ppt, about 2.4 h). Both s50 eclipses fall in stray-light gaps present in every pipeline product (SPOC, TESS-SPOC and QLP). The same epochs are in the TESScut cube, flagged 2048/18432, and own aperture photometry on those frames recovers both (2669.0588 +- 4.7 min, 2683.9594 +- 2.8 min; 51 and 48 ppt). That ties the sectors at 48 cycles (47 or 49 would need 15.22 or 14.60 d), so the pair means give P 14.899667 +- 0.000040 d. Each in-sector pair is spaced 14.9006-14.9007 d, about 1.5 min longer than the mean, suggesting 1-2 min of eclipse-timing jitter (the star is SIMBAD Em*). No eclipse at conjunction A: 0.20 +- 0.09 ppt (0.08 d box), with 684 SPOC points within 0.2 d of that phase in s23 and s50. The QLP search's 14.8933 d was set by the s23 pair alone and is wrong. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 3718035475979284224: P 14.899603 +- 0.000173 d (TESS - Gaia +0.4 sigma), e 0.500 +- 0.004, w 287.5 +- 0.8 deg. Eclipse on conjunction B, dphi -0.0001 +- 0.0013; conjunction A predicted at phase 0.392, flat. DR4 also carries astrometric Orbital (14.897681 d) and OrbitalAlternative (14.897536 d) rows for this source.

**Prior evidence.** Prsa+2022 TESS-EBs lists TIC 365059891 with P 14.8991013 +- 0.0003024 d, BJD0 1938.975637, morph 0.065, from sector 23 alone. Not in VSX (60"), IJspeert+2024 (J/A+A/691/A242), Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, ExoFOP TOI/CTOI, or the paper's catalogue (none within 5", no git grep hit). SIMBAD BD+06 2742, type Em*.

**Limitation.** Known recovery from two sectors; the s50 eclipses come only from stray-light-flagged frames.

**Catalogue corrections.** Prsa+2022 P 14.8991013 d (sector 23 only) is 0.00057 d (1.9 sigma) short; the s23-s50 eclipses give 14.899667 +- 0.000040 d. Refinement only.

**Plots:** [fold_SPOC.png](fold_SPOC.png) · [fold_SPOC_known.png](fold_SPOC_known.png)

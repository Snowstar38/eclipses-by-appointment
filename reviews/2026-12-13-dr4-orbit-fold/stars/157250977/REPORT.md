# TIC 157250977 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 16.73704 +- 5e-06 d, T0 = BTJD 3095.53897; primary 146.0 ppt, 8 events; secondary 40.0 ppt at phase 0.4998; sectors 6|7|33|34|61|87|88.

**Interpretation.** Known totally eclipsing giant binary on the Gaia DR4 AstroSpectroSB1 orbit (i 86.9 deg): a 146 ppt flat-bottomed total occultation of the smaller, hotter companion at conjunction B and a 40 ppt rounded transit across the G/K giant (R ~7.5 Rsun) at conjunction A; both 1.09 d long. Circular: the second eclipse sits at phase 0.4998.

**Evidence.** Light check on QLP SAP_FLUX, 7 sectors (6, 7, 33, 34, 61, 87, 88), each 1.09-d event fitted on raw flux with a trapezoid times a local cubic (the kit's 1-d detrending removes these eclipses; its blind BLS then lands at 29.17 d): 8 deep eclipses (s6's gap-cut event dropped), 140-148 ppt, flat bottom, ingress 0.27 d, P 16.737040 +- 0.000005 d, T0 3095.53897 +- 0.00021 BTJD, O-C rms 2.2 min; 10 shallow eclipses, 35-42 ppt, at phase 0.49977 +- 0.00010, own P 16.736988 +- 0.000024 d. The search's 16.7385 d was a coarse-grid value. Pipeline-light-curve fold only (known star): no difference images.

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 5578390802079590656 (one DR4 solution): P 16.73635 +- 0.00060 d (TESS-Gaia +1.2 sigma), e 0.017 +- 0.007, w 333 +- 17 deg, i 86.9 deg. Deep eclipse on conjunction B, dphi -0.0070 +- 0.0023; shallow eclipse +0.0022 from conjunction A (gaiatie_corr). The two straddle Gaia's conjunctions: Gaia's e cos w (0.015) predicts them 0.491 apart, they are 0.4998 apart; the mean offset is -0.0024 +- 0.0024. The MC-inconsistency is Gaia's small eccentricity, not a different system.

**Prior evidence.** Gaia DR3 vari_eclipsing_binary: frequency 0.1049707 /d (P 9.5265 d), two-Gaussian model, eclipse depths 0.234 and 0.042 mag, rank 0.53. VSX 'Gaia DR3 5578390802079590656', type E, P 9.5265 d (taken from Gaia DR3). SIMBAD TYC 7101-1519-1, type EB*. TESS-SPOC s61 TCE (DV products). Not in Prsa+2022, IJspeert+2024, IJspeert+2021 eb-cat, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI or the paper's catalogue.

**Catalogue corrections.** Gaia DR3 vari_eclipsing_binary and VSX give P 9.5265 d; the period is 16.737040 d (not an alias of it). The orbit is circular to e cos w ~ 0.0004, against Gaia DR4's e 0.017.

**Plots:** [fold_QLP.png](fold_QLP.png) · [fold_QLP_events.png](fold_QLP_events.png)

# TIC 267718218 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.2556465 +- 4.1e-06 d, T0 = BTJD 3560.91085; primary 38.1 ppt, 12 events; secondary 9.1 ppt at phase 0.5037; sectors 12|65|102|103.

**Interpretation.** Known detached eclipsing binary (late-B/A0 primary) on the Gaia DR4 SB1 orbit: primary eclipse at conjunction A, secondary of 9 ppt at phase 0.504, on the predicted conjunction B.

**Evidence.** Pipeline light-curve fold (known recovery): QLP SAP_FLUX, s12 (30 min, 607 good cadences), s65, s102, s103 (200 s), 26,741 cadences, 1 d running-median detrend with eclipses masked. Blind BLS (0.7-30 d) top peak 5.2556 d (2.6278 and 10.5112 are aliases). 12 eclipses timed: T0 3560.91085 +- 0.00044 BTJD, P 5.2556465 +- 0.0000041 d (scaled by sqrt(chi2r 26)), O-C rms 4.0 min; the single s12 event sits at -12.8 +- 1.2 min and the s103 events drift to -5 min, so there may be small timing variations (not pursued). Odd/even depths 37.3 +- 2.1 vs 37.7 +- 2.0 ppt. Depth 38 ppt in the fold; QLP SAP depth differs by sector (about 43, 45, 33 and 38 ppt in s12, s65, s102, s103), so the absolute depth is aperture-dependent. Secondary at phase 0.5037 (28 min after half), 9.1 ppt box, free-search snr 40. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 5985959795191543936 (only row for the source): P 5.255822 +- 0.000505 d (TESS-Gaia -0.35 sigma), e 0.085 +- 0.047, w 88.5 +- 35.0 deg; primary on conjunction A, dphi -0.0033 +- 0.022 (gaiatie_corr full-covariance MC, 0.15 sigma); conjunction B predicted 0.505 +- 0.012 after the primary, secondary observed at 0.504. A good tie: both eclipses land on the predicted conjunctions.

**Prior evidence.** IJspeert+2021 eb-cat: TIC 267718218, eclPer 5.27074 d, eclScore 0.737. IJspeert+2024 obaf-eb1: PerQLPy1 10.541488 d (twice the period, from s12 alone), t0 1637.308; obaf-eb1 also lists the neighbour TIC 267733025 (27.1", Tmag 10.6) at 10.5571 d, probably this star's signal. TESS-SPOC s65 DV reports (a TCE). VSX: nothing at the star (the nearest entries, 27-52" away, are a DSCT/GDOR, an SR and a ROT star). Kostov+2025 table 2 lists only TIC 267723195 at 23". SIMBAD HD 140464, type '*', A0III/IV, 6 references incl. IJspeert+2021. Not in Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit). All cones answered.

**Catalogue corrections.** IJspeert+2021's 5.27074 d is 0.29% long and IJspeert+2024's 10.5415 d is about twice the period (and long); the eclipse period is 5.2556465 d. IJspeert+2024's obaf-eb1 entry for TIC 267733025 (27" away, 10.557 d) is probably this star's signal.

**Plots:** [fold_QLP.png](fold_QLP.png)

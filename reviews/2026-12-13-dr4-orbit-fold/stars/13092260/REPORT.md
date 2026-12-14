# TIC 13092260 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 13.2453019 +- 1.6e-06 d, T0 = BTJD 3014.01531; primary 50.4 ppt, 6 events; secondary 2.8 ppt at phase 0.5; sectors 2|29|69|96.

**Interpretation.** Known detached A-type eclipsing binary on the Gaia DR4 AstroSpectroSB1 orbit (e 0.004, K1 26.7 km/s, astrometric inclination 81.5 +- 6.7 deg): a ~50 ppt primary at conjunction A and a 2.8 ppt secondary at phase 0.500.

**Evidence.** Known recovery, light check only. QLP SAP_FLUX s2 (30-min), s29 (10-min), s69, s96 (200-s), own detrending; s29's eclipses fall in gaps. Blind BLS (0.7-30 d) top peak 13.2454 d (6.6226 and 26.4907 are aliases). 6 primaries (s2, s69, s96) timed with the folded template: P 13.2453019 +- 0.0000016 d, T0 3014.01531 +- 0.00011 BTJD, O-C rms 0.3 min. Depth 50.4 ppt in the fold (54 ppt in s2/s69, 47 ppt in s96: SAP dilution), odd/even 50.5 vs 50.9 ppt (3 each). Secondary 2.8 ppt at phase 0.500 (box S/N 32). No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 AstroSpectroSB1 2378841235449341184 (flags 0; original solutions SB1 + Orbital): P 13.2455136 +- 0.0005136 d (TESS - Gaia -0.4 sigma), e 0.004 +- 0.008, w 89 +- 96 deg, K1 26.7 km/s, i 81.5 +- 6.7 deg. Primary on conjunction A, dphi +0.0011, full-covariance MC +0.0014 [-0.0008, +0.0043]; secondary at 0.500 where conjunction B falls (0.499).

**Prior evidence.** Prsa+2022 TESS EB: P 13.2458144 +- 0.0004703 d, BJD0 1358.352518, morph 0.111. IJspeert+2024 obaf-eb1 (score 4): SPOC y3 13.244635, QLP y3 13.241163 d (y1 6.6171/6.6192 d are P/2 aliases). Not in IJspeert+2021 eb-cat (local copy grepped), VSX (60"), Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5", no git-grep hit). SPOC (s2, s1-s69, s69) and TESS-SPOC (s69) TCEs. SIMBAD HD 219391 (HIP 114841), type *. All cones answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Known recovery, light check only: no difference images or second look.

**Catalogue corrections.** IJspeert+2024 year-1 periods (6.617/6.619 d) are P/2 aliases. Prsa+2022's P 13.2458144 +- 0.0004703 d agrees (1.1 sigma) but is 300x less precise than 13.2453019 +- 0.0000016 d.

**Plots:** [fold_QLP.png](fold_QLP.png)

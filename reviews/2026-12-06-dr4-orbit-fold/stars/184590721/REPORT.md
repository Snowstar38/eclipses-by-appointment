# TIC 184590721 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.4091231 +- 2e-07 d, T0 = BTJD 3179.40818; primary 354.0 ppt, 18 events; secondary 351.0 ppt at phase 0.5; sectors 18|58|85.

**Interpretation.** Detached, circular near-twin F-type SB2 (K1 91.8 / K2 92.4 km/s, q ~ 1): two equal ~35% eclipses, T14 4.9 h, at phases 0 and 0.5000, both on Gaia conjunctions.

**Evidence.** Own 2.5-px aperture photometry on 15x15 TESScut cutouts, s18, 58, 85 (all available). Blind BLS (0.5-13 d) on s58 peaks at 1.70492 d = P/2: the two eclipses are equal, so the light curve alone cannot separate P from P/2. Per sector the two alternating eclipses are 354.6/351.4 (s18), 352.2/353.1 (s58) and 351.6/355.9 ppt (s85); the differences change sign, so there is no consistent depth difference. The full period is set by the Gaia DR4 SB2 radial-velocity orbit (3.409111 d, both components), with one eclipse at each conjunction. 18 eclipse times at that period give P = 3.4091231 +- 0.0000002 d, rms O-C 0.14 min; the second eclipse sits at phase 0.50002 (e cos w ~ 0) with the same T14. Difference images (2-D Gaussian fit to out-minus-in, sigma = event/frame bootstrap plus 0.2 px floor): s18 (5 ev): deficit 0.1" from the target (0.0 sigma); nearest Gaia source G 19.27 at 21" is 22" (5.3 sigma) away; s58 (7 ev): deficit 0.1" from the target (0.0 sigma); nearest Gaia source G 19.27 at 21" is 21" (5.2 sigma) away; s85 (6 ev): deficit 0.1" from the target (0.0 sigma); nearest Gaia source G 19.27 at 21" is 21" (5.2 sigma) away. No Gaia DR3 source within 60" is brighter than G 18.5, the easiest would need a 231,000% eclipse; nothing is capable. Second look: TESS-SPOC FFI PDCSAP s18, 58, 85 folded on this ephemeris: depth 361 ppt, 21 eclipses at O-C within +-0.9 min (s58/s85 within +-0.2 min). Gaia DR3 epoch photometry (ESA archive 503) and ASAS-SN Sky Patrol v2 (retired) could not be fetched in this session.

**Gaia DR4 orbit.** Both eclipses on DR4 SB2 conjunctions: conj A eclipse -0.3 to +0.3 h, conj B +0.1 to +0.3 h across s18-s85; P_ecl - P_Gaia = +0.000012 d (0.7 sigma); Gaia e 0.004 +- 0.004 matches the secondary phase 0.50002.

**Prior evidence.** Gaia DR3 vari_eclipsing_binary and vclassre ECL (I/358; frequency 1.0387 /d, i.e. 0.9628 d); VSX 'Gaia DR3 345394161776147328', type E, P 0.96277 d (from Gaia); IJspeert+2024 TESS OBAF EB candidates (J/A+A/691/A242, score 2; missed in round 1); SIMBAD BD+40 433, EB*. Project working list: GD62. Not in Prsa+2022, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, ExoFOP TOI/CTOI, the paper's accepted-systems (5") or repo grep; no K2/Kepler coverage.

**Catalogue corrections.** VSX period 0.96277 d and Gaia DR3 VEB frequency 1.0387 /d (0.9628 d) are wrong; true P 3.4091231 d (two equal eclipses per orbit).

**Plots:** [diff_s18.png](diff_s18.png) · [diff_s58.png](diff_s58.png) · [diff_s85.png](diff_s85.png) · [fold.png](fold.png) · [second_look.png](second_look.png)

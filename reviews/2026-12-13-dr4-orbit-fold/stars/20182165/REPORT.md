# TIC 20182165 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 9.7815696 +- 3.3e-06 d, T0 = BTJD 2181.44625; primary 18.1 ppt, 9 events; no secondary measured; sectors 23|24|50|51|77.

**Interpretation.** Known: a nearby (50 pc) F-type star with a low-mass companion on the highly eccentric (e = 0.66) Gaia DR4 SB1 orbit; the flat-bottomed 18 ppt, ~3 h eclipse is the M-dwarf-sized companion transiting at conjunction A. The DR4 mass function, 0.0010 Msun, gives M2 ~0.13 Msun for M1 ~1.2 Msun, and the depth gives R2 ~0.16 Rsun. The star also pulsates or spots at the few-ppt level out of eclipse. It was untiered only because the search's conjunction Monte Carlo read the DR4 astrometric Orbital row (16.67 d) first; on the SB1 row the eclipse is exactly on conjunction A.

**Evidence.** Light check on SPOC 2-min PDCSAP s23/s24/s50/s51/s77 (55,911 cadences) with run_star_lc: blind BLS (0.7-30 d) top peak 9.7816 d. 9 eclipses timed: T0 2181.44625 +- 0.00011 BTJD, P 9.7815696 +- 0.0000033 d, O-C rms 0.8 min; flat-bottomed, 2.9 h between the 2-ppt points, template depth 18.1 ppt (one partial event 14.4 ppt); odd/even 17.9 +- 0.7 vs 18.3 +- 0.3 ppt. Out of eclipse the star varies by a few ppt on sub-day timescales. No secondary detected: at Gaia's conjunction-B phase 0.1136, box depths 0.35 +- 0.05 ppt (formal, 0.08-d box) on the 1-d-detrended curve, but with a masked 1.5-d detrend the same box at 44 control phases scatters by 0.7 ppt, so nothing is significant. No difference images (known recovery).

**Gaia DR4 orbit.** Gaia DR4 SB1 1295674883108568704: P 9.781616 +- 0.000099 d (TESS - Gaia -0.47 sigma), e 0.662 +- 0.007, w 172.5 +- 0.9 deg, K1 13.3 km/s; eclipse on conjunction A, dphi -0.0002 +- 0.0014 (full-covariance MC, 0.2 sigma); conjunction B at phase 0.1136 after the eclipse. The source has two more DR4 rows, astrometric: OrbitalAlternative at 9.7837 +- 0.0024 d (the same orbit) and Orbital at 16.67 +- 0.01 d (not the eclipsing orbit).

**Prior evidence.** IJspeert+2024 obaf-eb1: P 9.7819595 (SPOC y2), 9.7846330 (QLP y2); its y4 values 9.7983 (SPOC) and 29.3438 d (QLP, 3P) are off. TOI-1830.01 (qlp-s50-ffi; SPOC detection): P 9.7815625 +- 0.0000201 d, 21.98 ppt, 3.7 h; TESS disposition EB, TFOPWG FP, comment 'TFOP FP; retired as SB1'. SPOC TCEs in every 2-min sector; the s14-s78 multi-sector TCE has P 9.781566 d, 18.4 ppt, 3.26 h. Not in VSX (60"), Prsa+2022, IJspeert+2021 eb-cat, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS or the paper's catalogue (the eba-clone git-grep hits are its copies of the TOI list). SIMBAD HD 133725 = HIP 73765, type '*' (ROSAT source 1RXS J150443.2+383633).

**Catalogue corrections.** TOI-1830.01 is a stellar (M-dwarf) companion on the Gaia DR4 SB1 orbit, as TFOP's 'retired as SB1' says. IJspeert+2024 year-4 periods (9.7983, 29.3438 d) are wrong; the eclipse period is 9.7815696 d. The DR4 astrometric Orbital solution at 16.67 d is not supported by the eclipses.

**Plots:** [fold_SPOC.png](fold_SPOC.png)

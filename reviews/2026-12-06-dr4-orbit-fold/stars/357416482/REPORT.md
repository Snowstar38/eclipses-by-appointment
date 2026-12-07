# TIC 357416482 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 5.498264 +- 2.4e-06 d, T0 = BTJD 2808.13901; primary 12.0 ppt, 8 events; secondary none ppt at phase -; sectors 24|51|78.

**Interpretation.** F-star (HD 135723, Teff ~6360 K) eclipsed by a low-mass M dwarf in an eccentric (e 0.41) 5.498-d orbit: flat-bottomed 2.1-h primary on Gaia's conjunction A, no secondary at the predicted eccentric phase (as expected for an M dwarf in the TESS band); K1 13.3 km/s gives m2 sin i ~0.12 Msun. Gaia DR3 RUWE 7.1 and a 30-mmag scatter in the DR4 G epochs hint at a further close companion; the G 13.55 star 26" away shares the parallax and proper motion (wide bound companion).

**Evidence.** Own TESScut aperture photometry (8 px) in all 3 sectors with data (S24, S51, S78); blind BLS rank-1 peak 5.49838 d (10.996 and 2.749 are aliases). 8 individual eclipse times (template + local linear baseline) give P 5.498264 +- 0.000002 d (O-C rms 2.1 min); odd/even depths 12.04/12.04 ppt, odd/even timing -0.5/+0.7 min. Primary 12.0 ppt, FWHM 1.44 h, ~2.1 h total. No secondary at the predicted conjunction B (phase 0.256): -0.07 ppt, 3-sigma limit 0.21 ppt (the scan's best 'dip' at 0.885 is the S78 start-of-orbit ramp, 0.1 ppt without it). Difference images (PSF fit, WCS zero-point from the direct image) in S24, S51, S78 put the deficit 1.4, 1.0, 0.9" from the target; the two nearest Gaia sources (G 13.55 at 26.4", needs 116%; G 14.41 at 29.3", needs 255%) are incapable and lie 25-30" (>24 sigma) from the deficit. Second look: SPOC 2-min PDCSAP in S24, S51, S78 folded on this ephemeris: 11.59 +- 0.03 ppt (11.59/11.61/11.58 per sector), folded minimum 1.8 min from T0. Gaia DR4 G epochs are too noisy here (scatter 29 mmag) to use.

**Gaia DR4 orbit.** Primary on conjunction A: dphi -0.0075 (MC with full DR4 correlations: median -0.0074, 95% [-0.031, +0.016]); P_TESS - P_Gaia = +1.0 sigma (Gaia SB1ScanAngleK1 5.498120 +- 0.000142); e 0.41, omega 166 deg; conjunction B predicted at +0.253, no eclipse there.

**Prior evidence.** TOI-2017.01 (alerted 2020-06-19; source qlp-s78-ffi; P 5.49826 d, epoch BJD 2460434.940249, 12.9 ppt, 2.04 h); TESS disposition EB, TFOPWG FP 'as an EB with a low mass M dwarf companion' (NOT/FIES spectroscopy on ExoFOP, 2020). Not in VSX (only a ROT star 26" away), TESS-EBs, IJspeert+2024, Gaia DR3 veb, ASAS-SN variables, Kostov+2025 tables 3-4, Schanche+2019, CTOI, or the paper's accepted systems (its repository has the TIC only in copies of the TOI list). SIMBAD: HD 135723.

**Plots:** [diff_s24.png](diff_s24.png) · [diff_s51.png](diff_s51.png) · [diff_s78.png](diff_s78.png) · [fold.png](fold.png) · [gaia_tgt.png](gaia_tgt.png) · [raw_look.png](raw_look.png) · [secscan.png](secscan.png) · [tess2nd_spoc.png](tess2nd_spoc.png)

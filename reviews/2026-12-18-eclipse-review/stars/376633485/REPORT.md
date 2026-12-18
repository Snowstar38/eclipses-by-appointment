# TIC 376633485 (R1979)

**Tier:** confirmed. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 3.308203485 +- 4.67e-06 d, T0 = BTJD 2297.2355401; primary 5.49 ppt, 11 events; secondary 0.74 ppt at phase 0.5014; sectors 22|49.

**Interpretation.** A narrow eclipse sits on a much larger, changing double wave. A cubic Savitzky–Golay filter spanning about 0.48 d suppresses the wave before the blind search, attenuating the dip to 4.36 ppt. The reported 5.49 ppt depth comes from a trapezoid fit after a separate cubic baseline fit to each event, excluding the central ±2.18 h. The shallow secondary is tentative.

**Evidence.** TESScut aperture, 3,692 cadences. Blind 1–20 d BLS peak 3.308198 d. 11 primary times, O−C rms 2.46 min. A trapezoid on locally normalized flux gives a 2.57 h primary centered -0.46 min from the fitted epoch. Odd/even depths 4.28 ± 0.16 and 4.39 ± 0.08 ppt, mean residuals +1.28 ± 1.13 and -0.35 ± 0.72 min. The secondary was found by a masked box search and measured with the local trapezoid. Gaussian fits to difference images give target offsets of s22 0.01″ (0.0σ), s49 0.84″ (2.2σ). No capable Gaia DR3 neighbour within 60″. The unfiltered images include both wave and eclipse. Closer comparison windows and sky subtraction put the deficit within 0.55″ in both sectors. The full 7.30 ppt TESS-SPOC template depth includes the wave. TESS-SPOC PDCSAP s22,49 recovers 11 primary events at 7.30 ppt. Independent fit 3.30820695 d.

**Orbit comparison.** Gaia DR4 SB1 1513825274323480320, P 3.3079744 ± 0.0003634 d, e 0.021, K1 19.67 km/s. TESS − Gaia +0.63σ. Conjunction A, Δφ +0.0068 ± 0.0278 from 20,000 covariance draws before eccentricity cuts.

**Prior evidence.** TESS-SPOC s49 DV products. Also flagged at 3.309146 d among the Nov 24 paired review’s input TCEs, without a light-curve fit or admission. Listed in Kostov et al. (2025) table 2 only. SIMBAD BD+32 2283 (CfA coordinate query). No prior EB found in VSX, SIMBAD object type, Gaia DR3 VEB, Prša, IJspeert 2021/2024, Kostov tables 3/4, ASAS-SN variables, Schanche, SB9, the Dec 13 TOI/CTOI lists or this catalogue.

**Plots:** [audit.png](audit.png) · [diff_s22.png](diff_s22.png) · [diff_s49.png](diff_s49.png) · [initial.png](initial.png) · [secondlook_TESS-SPOC.png](secondlook_TESS-SPOC.png)

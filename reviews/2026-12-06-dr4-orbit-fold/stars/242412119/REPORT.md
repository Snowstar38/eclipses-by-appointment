# TIC 242412119 (R1873)

**Tier:** confirmed. **Claim basis:** no earlier eclipse candidate in the sources checked.

**Ephemeris:** P = 17.48467 +- 7e-05 d, T0 = BTJD 4141.2709; primary 55.3 ppt, 9 events; secondary 20.9 ppt at phase 0.4936; sectors 11|38|65|101|102.

**Interpretation.** Eclipsing RS CVn binary (V0998 Cen = HD 124326, K1III/IV, G 8.63) on the Gaia DR4 SB1 orbit: total, flat-bottomed ~27 h primary eclipses of ~52-55 ppt and a 21 ppt secondary at phase 0.4936, on spot modulation of ~1-2%; spots move the eclipse depths (46-58 ppt) and times (O-C rms 17 min).

**Evidence.** Own TESScut 15x15 aperture photometry in all five TESS sectors (s11 30 min, s38 10 min, s65/101/102 200 s; 2.6 ppt rms per cadence from spots). Blind BLS on s101-102 finds 8.740 d = P/2; alternate events differ by 18 sigma in depth (secondary 21 ppt vs primary 52 ppt), so P = 17.48467 +- 0.00007 d from 9 primary times (each fitted with a linear baseline; O-C rms 17 min, chi2r 62, error scaled), 1.1 sigma from Gaia DR4 17.48403 +- 0.0006. Odd/even primaries 51.4+-2.0 / 52.6+-0.9 ppt; secondary at phase 0.4936 +- 0.0007, 20.9 ppt, 6 events (e cos w ~ -0.010). Difference images (per-pixel fits of the eclipse template on a quadratic baseline, 2-D Gaussian) in five sectors: deficit 0.97" (s11), 0.68" (s38), 2.97" (s65), 3.99" (s101), 0.38" (s102) from the out-of-eclipse stellar image; the 8 events pooled give 1.85" (2.3 sigma) with per-event scatter 0.6" E, 2.3" N, i.e. within 0.2 px of the star. No Gaia DR3 source within 60" is capable: the brightest neighbour (G 12.18, 37") would need 150% depth, the next (G 13.41, 56") 455%. Second look: ASAS-SN Sky Patrol V3 (14094 g and 2154 V points, BTJD -224 to 4315) folded on this ephemeris dims 100+-3 mmag (g) and 98+-6 mmag (V) at primary, 24+-3 / 36+-5 mmag at secondary, control phases sd 7 / 11 mmag; an ASAS-SN-only period scan peaks at 17.4835 d (half-max 17.4831-17.4857), consistent.

**Gaia DR4 orbit.** primary on conjunction B (dphi -0.005) and secondary on conjunction A (dphi -0.011), round-1 MC 68% about +-0.15, so the phase tie is weak; secondary phase 0.4936 gives e cos w -0.010, matching DR4 e 0.013, w 217 (e cos w -0.010); P agrees at 1.1 sigma

**Prior evidence.** Kostov+2025 table 2 (unvetted machine-learning list, identifiers only); the paper's own 2026-11-23 pipeline-and-survey review (reviewed-stars.csv) lists it as probable, P 17.470907 d, not added at visual adjudication. VSX V0998 Cen is an RS CVn variable (P 17.3 d, V 8.85-9.15) with no eclipses; SIMBAD V* V998 Cen, K1III/IV, otype LP?.

**Catalogue corrections.** VSX V0998 Cen: type RS with P 17.3 d; it also eclipses (EA), orbital P 17.48467 d. The paper's 2026-11-23 review period 17.470907 d is wrong; true 17.48467 d (TESS 2019-2026 and ASAS-SN agree).

**Plots:** [diff_s101.png](diff_s101.png) · [diff_s102.png](diff_s102.png) · [diff_s11.png](diff_s11.png) · [diff_s38.png](diff_s38.png) · [diff_s65.png](diff_s65.png) · [fold.png](fold.png) · [second_asassn.png](second_asassn.png) · [spoc2.png](spoc2.png)

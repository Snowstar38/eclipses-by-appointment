# TIC 54772170 (R1876)

**Tier:** probable. **Claim basis:** earlier public machine or TESS pipeline detection.

**Ephemeris:** P = 4.951143 +- 1.4e-05 d, T0 = BTJD 3792.05817; primary 110.4 ppt, 4 events; secondary 100.2 ppt at phase 0.4817; sectors 91.

**Interpretation.** Detached double-lined eclipsing binary (HD 142145, F5V, G 8.36, 145 pc): two near-equal V-shaped eclipses of 110 and 100 ppt, the secondary displaced to phase 0.4817 by e cos w ~ -0.029, on the Gaia DR4 SB2 orbit (K1 76.9, K2 95.9 km/s), so masses and radii are within reach.

**Evidence.** Own TESScut 15x15 aperture photometry of sector 91 (200 s FFIs; 26 px aperture; 0.47 ppt rms). Blind BLS found 2.4689 d (P/2, the two eclipses being near-equal); alternate events differ by 5.1 sigma in depth and the secondary sits at 0.4817 not 0.5, so P doubles to 4.951143 +- 0.000014 d from 4 primary times (O-C rms < 0.1 min; Gaia DR4 SB2 4.951154 +- 0.000026, 0.4 sigma). Odd/even primaries 110.8+-0.4 / 110.6+-0.2 ppt; secondary 100.2 ppt from 4 events. Difference image (s91 only, 4 primaries, 2-D Gaussian, event bootstrap): deficit 0.11" (0.4 sigma, sigma 0.24") from the out-of-eclipse stellar image centre, and an empirical-PRF shift fit puts it 0.03" (0.2 sigma) from that light, with deficit/image ratio 111 ppt = the eclipse depth; both images sit 3.7" from the WCS target position, a common WCS offset. No Gaia DR3 source within 60" can make the dip: the brightest neighbour (G 16.01, 37.6") would need 12700% depth. Second look: ASAS-SN Sky Patrol V3 g (4433 points, BTJD 1127-4308) folded on this ephemeris dims 72+-8 mmag at primary and 84+-10 mmag at secondary (control phases sd 11 mmag), so the ephemeris holds over ~650 cycles.

**Gaia DR4 orbit.** primary on conjunction A, dphi +0.005 (68% +0.002..+0.008, round 1, Gaia P propagated over 577 cycles); secondary at phase 0.4817 vs 0.4818 predicted from DR4 e 0.036, w 142.8; P agrees at 0.4 sigma

**Prior evidence.** Gaia DR4 vari_classifier_result labels it ECL (prob 0.968), with no period or EB solution; no entry in VSX, Prsa+2022, IJspeert+2024, Kostov+2025 t3/t4, Gaia DR3 veb/vclassre, ASAS-SN variables, Schanche+2019, TOI/CTOI or the paper's catalogue; SIMBAD HD 142145 (F5V, otype *) has no variability or binary reference.

**Limitation.** difference image in one sector only: TESS has observed it only in sector 91 (no capable Gaia DR3 source within 60", so no alternative host exists)

**Catalogue corrections.** Gaia DR4 ECL classification confirmed; first period and eclipse solution: P 4.951143 d, primary 110 ppt, secondary 100 ppt at phase 0.4817

**Plots:** [diff_s91.png](diff_s91.png) · [fold.png](fold.png) · [second_asassn.png](second_asassn.png)

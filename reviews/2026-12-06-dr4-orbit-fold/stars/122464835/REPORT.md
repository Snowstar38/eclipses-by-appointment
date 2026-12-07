# TIC 122464835 (R1878)

**Tier:** probable. **Claim basis:** no earlier eclipse candidate in the sources checked.

**Ephemeris:** P = 2.71183 +- 6.2e-05 d, T0 = BTJD 3815.43045; primary 23.0 ppt, 9 events; secondary 14.0 ppt at phase 0.4997; sectors 92.

**Interpretation.** Detached, near-circular solar-type double-lined EB (Gaia DR4 SB2, q 0.92, K1+K2 196 km/s): two similar ~1.1 Rsun stars, primary eclipse 23 ppt and secondary 14 ppt, both 2.0 h long, with a ~1% near-synchronous starspot wave.

**Evidence.** Own aperture photometry from a 15x15 TESScut cutout of sector 92, the only TESS sector. Blind BLS top peak is 1.3558 d (half period, because the secondary is 60% of the primary depth), second 2.71167 d; the unequal primary (23 ppt) and secondary (14 ppt) fix P at 2.7118 d. The period from 9 fitted primary times is 2.711830 +- 0.000062 d (O-C rms 0.75 min, errors scaled for spot-induced scatter); Gaia 2.711718 +- 0.000023 (1.7 sigma). V-shaped, T14 2.0 h. Odd/even 22.1 +- 0.1 / 22.3 +- 0.1 ppt, timing difference 0.3 min. Secondary at phase 0.4997, 14.0 ppt, 2.0 h, seen in all 9 covered events (11.8-15.2 ppt). Difference image S92 (9 events; 2-D Gaussian fit referred to the out-of-eclipse fit): deficit 0.4 +- 0.5 arcsec from the target and 28.0 arcsec (60 sigma) from the one capable Gaia DR3 source, G 13.18 at 28.4 arcsec (needs a 98% dip; its parallax 8.71 mas matches the target's 8.75, so it is a wide common-distance companion, resolved). No other source within 60 arcsec is capable, and none within 27 arcsec is brighter than G 17. Second look: the TARS FFI light curve (an independent TESS reduction of S92) folded on this ephemeris gives a 22.9 ppt primary 0.8 min from the predicted time and a 9.1 ppt box depth at phase 0.5. ASAS-SN V3 is saturated at V 9.1 (65 ppt scatter) and does not reach the eclipse.

**Gaia DR4 orbit.** Primary on DR4 conjunction A: delta-phi +0.007 (round-1 MC [-0.0002, +0.0145], chance window +-0.029). Secondary observed at 0.4997; Gaia e 0.020 +- 0.007, omega 357 deg predicts the conjunction separation 0.4873 (2.8 sigma from observed, so Gaia's e cos omega is likely a little high). TESS P 2.711830 vs Gaia 2.711718 +- 0.000023.

**Prior evidence.** None found. Not in VSX (60 arcsec), Gaia DR3 veb/vclassre, Prsa+2022, IJspeert+2024, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, TOI/CTOI (ExoFOP), or the paper's catalogue (none within 5 arcsec, no git grep hit). No SPOC or TESS-SPOC products, so no SPOC TCE. No K2 data at the position. SIMBAD: HD 183388, type *.

**Limitation.** Difference image in one sector only: TESS has observed the star in sector 92 alone, so the two-sector pixel test cannot be done. The second look is also from that sector (TARS reduction), not an independent epoch.

**Plots:** [asassn.png](asassn.png) · [diff_s92.png](diff_s92.png) · [lc.png](lc.png) · [second_tess.png](second_tess.png)

# TIC 309600985 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 11.7618734 +- 1.15e-05 d, T0 = BTJD 3295.1949; primary 124.0 ppt, 9 events; secondary 58.9 ppt at phase 0.4512; sectors 19|59|73|86.

**Interpretation.** Detached, slightly eccentric eclipsing binary: HD 34945 (kA1hA5mA5, Teff ~9100 K, R ~4.5 Rsun) with a companion giving 124 ppt primary and 59 ppt secondary eclipses, plus ~10 ppt ellipsoidal/reflection variation; the Gaia DR4 SB1 orbit (K1 52.6 km/s, e 0.128) is the same system.

**Evidence.** Own TESScut 15x15 aperture photometry (r=2.5 px), sectors 19, 59, 73, 86: blind BLS top peak 11.76207 d; 8 full eclipse times (a ninth, partial at a data edge, excluded) give P 11.7618734(115) d, O-C rms 1.8 min; odd/even Gaussian depths 122.4+/-1.0 / 123.8+/-0.1 ppt; secondary 58.9 ppt (Gaussian centre) at phase 0.4512 in all 9 covered events, none at 0.5, so P is not 2P. Difference images (pixel-integrated Gaussian fits, 2 events each) in s19, s59, s73, s86: deficit 0.03", 0.62", 0.23", 0.39" from the fitted target (<=1.8 sigma). No Gaia DR3 source within 60" is capable: the brightest other, G 14.21 at 56.9", would need 1808%; none capable to 150". Second look: SPOC 2-min PDCSAP in all four sectors, folded on this ephemeris: 9 primaries with O-C within -2.2 to +4.2 min (one partial), primary 123 ppt and secondary 46-48 ppt box at 0.4534, matching. Gaia DR3 epoch photometry not retrieved (archive 503).

**Gaia DR4 orbit.** Primary on conjunction A, dphi +0.0095 (68% [-0.010, +0.029]); P_TESS vs Gaia 11.761173(704) +1.0 sigma; Gaia e, omega predict secondary phase 0.4534, observed 0.4512 (round 1).

**Prior evidence.** Prsa+2022 TESS EB catalogue (J/ApJS/258/16: P 11.7618228 d, BJD0 2458824.959, morph 0.23); IJspeert+2024 OBAF EB candidate (J/A+A/691/A242). VSX and Gaia DR3 vclassre give only ACV|CP|MCP|ROAM|ROAP|SXARI. House the project working list GD119. Not a TOI/CTOI; not in the EBA catalogue.

**Catalogue corrections.** VSX/Gaia DR3 type ACV|roAm|roAp|SXARI: the variability is eclipses (EA) plus ellipsoidal; P 11.7618734 d. Prsa+2022 P 11.7618228 is 4.4 sigma short (7.8 min drift over s19-s86); use 11.7618734(115).

**Plots:** [diff_s19.png](diff_s19.png) · [diff_s59.png](diff_s59.png) · [diff_s73.png](diff_s73.png) · [diff_s86.png](diff_s86.png) · [fold.png](fold.png) · [secondlook.png](secondlook.png)

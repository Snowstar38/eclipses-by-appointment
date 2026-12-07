# TIC 32951822 (known recovery, not counted)

**Tier:** confirmed. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.9017937 +- 1e-05 d, T0 = BTJD 3994.52912; primary 13.9 ppt, 108 events; secondary 7.9 ppt at phase 0.4687; sectors 6|32|33|87|98|108|109.

**Interpretation.** Detached double-lined eclipsing binary: HD 39461 (A5V) with a near-equal-mass companion (Gaia DR4 SB2, K1 111, K2 114 km/s) in a 1.902 d, slightly eccentric orbit; 13.9 and 7.9 ppt eclipses on ~1% ellipsoidal variation; eclipse-timing variations suggest a third body (RUWE 2.06).

**Evidence.** Own TESScut 15x15 aperture photometry (r=2.5 px) in 7 sectors, with orbital harmonics (k<=4) and slow trends removed out of eclipse: blind BLS top peak 0.95089 d = P/2 (near-alike eclipses), next 1.90175 d; 108 primary and 102 secondary Gaussian-fit eclipse times; P 1.9017937 d from the s32-s109 primaries (error inflated to 1e-5 d for the timing variations). Primary 13.9 ppt, secondary 7.9 ppt at phase 0.4687(2), unequal, so P is not P/2; odd/even primaries 13.81+/-0.16 / 13.83+/-0.14 ppt. Eclipse times in s6 are +19.6 min (primary) and +14.9 min (secondary) late against the s32-s109 ephemeris, also +14 min in TESS-SPOC s6; later sectors scatter by +/-5 min. Difference images (pixel-integrated Gaussian fits) in s6 (10 events), s33 (12), s87 (14), s98 (29): deficit 0.3", 0.6", 0.4", 1.2" from the fitted target (<=1.3 sigma). Capable Gaia DR3 sources within 60": G 13.10 at 39.0" (needs 50%; the VSX ASAS-SN ROT star) and G 12.83 at 55.1" (needs 39%), 40-58" from the deficit (47-99 sigma) in all four sectors; no source within 15". Second look: TESS-SPOC PDCSAP s6, s32, s33 folded on the ephemeris: primary 12.3-12.4 ppt box, secondary 3.5-4.7 ppt box at 0.4687 (box diluted by its width), 36 primaries timed.

**Gaia DR4 orbit.** Primary on conjunction A, dphi -0.009 (MC [-0.013, -0.005]); P 0.5 sigma from Gaia 1.901784(15). The secondary at 0.4687 implies e cos omega ~ -0.049 against Gaia's -0.025+/-0.007 (e 0.035, omega 134.5): an open ~3 sigma tension, possibly apsidal motion or the timing variations.

**Prior evidence.** IJspeert+2024 OBAF eclipsing-binary candidate (J/A+A/691/A242, score 4; SPOC and QLP periods 1.90146-1.90172 d). VSX and Gaia DR3 vclassre give only ACV|CP|MCP|ROAM|ROAP|SXARI; not in Prsa+2022, Gaia DR3 VEB, ASAS-SN, Kostov+2025 t3/t4, TOI/CTOI or the EBA catalogue.

**Catalogue corrections.** VSX/Gaia DR3 type ACV|roAm|roAp|SXARI: the variability is eclipses (EA) plus ellipsoidal; P 1.9017937 d (IJspeert's SPOC/QLP fits give the same P).

**Plots:** [diff_s06.png](diff_s06.png) · [diff_s33.png](diff_s33.png) · [diff_s87.png](diff_s87.png) · [diff_s98.png](diff_s98.png) · [fold.png](fold.png) · [secondlook.png](secondlook.png)

# TIC 412342944 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 15.22359 +- 7e-05 d, T0 = BTJD 3694.558; primary None ppt, 0 events; no secondary measured; sectors 7|34|87|88|108|110|111.

**Interpretation.** Not an eclipse: an uncatalogued heartbeat star. The light curve is flat for most of the 15.22 d orbit, then shows a smooth trough about 5 ppt deep with its minimum on Gaia conjunction B, and a +4.5 ppt brightening about a day after periastron. The equilibrium-tide model on the orbit reproduces both. The search's 0.94 ppt box dip is the bottom of that trough after QLP's detrending.

**Evidence.** Own aperture photometry from 15x15 TESScut cutouts, sectors 7, 33, 34, 87, 88, 108, 110, 111 (51,107 cadences; the s33 cutout is off the CCD science array, centre column 36, and unusable). The blind BLS on detrended flux finds only systematics (20.5 d, 0.04 d box): there is no discrete box-shaped dip. Raw flux around the 12 predicted events shows a broad, smooth V-shaped minimum over the whole +-1.2 d window, with no ingress or egress structure, followed by a sharp bump; elsewhere the orbit is flat. A Kumar et al. (1995) equilibrium-tide model with reflection term and per-segment linear baselines, fitted to the raw flux (7 sectors, 0.01 d bins), gives e 0.3003 +- 0.0014, w 303.0 +- 0.4 deg, Tp 939.82 +- 0.02 BTJD, P 15.22359 +- 0.00007 d, i 51.2 deg, S 2.34 ppt (formal errors), rms 1.26 ppt. The residuals at conjunction B are -0.37/-0.27/-0.22/-0.19 ppt for 0.1/0.2/0.3/0.5 d boxes (box-depth spread 0.13-0.17 ppt), so no eclipse is left once the tide is modelled. At i ~ 51 deg an eclipse at conjunction B would need R1 + R2 > ~19 Rsun, against R1 7.7 Rsun. No difference images: there is no eclipse to locate, and the heartbeat's timing and shape reproduce this source's own Gaia orbit.

**Gaia DR4 orbit.** Gaia DR4 SB1 2931527114693577984: P 15.223743 +- 0.001455 d, e 0.300 +- 0.021, w 311.3 +- 4.1 deg. The search's dip sits on conjunction B (dphi +0.0096, MC [+0.0041, +0.0153]) because the heartbeat trough falls there. The photometric heartbeat orbit agrees: e 0.3003 vs 0.3002, P -0.1 sigma, Tp -1.7 sigma, w -2.0 sigma (Gaia errors).

**Prior evidence.** None. Not in VSX (only three unrelated Gaia DR3 variables at 37-59", G 12.9-14.9), Prsa+2022, IJspeert+2024 (J/A+A/691/A242), Kostov+2025 tables 2-4, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, ExoFOP TOI/CTOI, or the paper's catalogue (none within 5", no git grep hit). No SPOC or TESS-SPOC products, so no SPOC TCE. SIMBAD HD 57688, type *.

**Limitation.** Not an eclipse: a heartbeat (tidal) trough at conjunction B.

**Plots:** [events_search.png](events_search.png) · [fold_tesscut_blindBLS_systematics.png](fold_tesscut_blindBLS_systematics.png) · [heartbeat_fit.png](heartbeat_fit.png) · [orbit_raw.png](orbit_raw.png)

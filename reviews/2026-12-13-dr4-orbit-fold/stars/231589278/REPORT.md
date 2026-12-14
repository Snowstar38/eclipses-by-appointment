# TIC 231589278 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 10.74019 +- 8e-05 d, T0 = BTJD 4300.5406; primary 4.6 ppt, 15 events; no secondary measured; sectors 8|34|35|61|88|109|110|111.

**Interpretation.** Heartbeat star, not an eclipsing binary: tidal distortion at periastron of the e~0.5 Gaia DR4 SB1 orbit. The search's 'eclipse' is the heartbeat trough at conjunction B; QLP's detrending removed the +4.7 ppt periastron hump that follows it ~18 h later.

**Evidence.** Own 15x15 TESScut aperture photometry, 8 sectors (s8-s111). The kit's 1-d running-median detrend gives a 7 ppt dip with a shoulder (O-C rms 40 min, chi2r 232), but a raw fold (quadratic per segment outside a -1.6..+2.2 d window) shows the full shape in every sector: a smooth 4.6 ppt trough at T0 and a +4.7 ppt hump at +18 h, with no flat out-of-dip baseline in between. An equilibrium-tide (Kumar et al. 1995) model with Gaia e/omega priors fits trough, hump and wings (chi2r 1.48 on 20-min bins): periastron 13.9 h after the trough (the Gaia orbit predicts 14.0 h from conjunction B), e 0.48, omega 337 deg (Gaia 0.53+-0.02, 334+-2.5), i ~65 deg. Residuals are flat across the trough. A Gaussian eclipse held within +-3.6 h of the trough (sigma 1-4 h) fits a negative amplitude; 3-sigma upper limit 0.55-0.76 ppt. At i~65 deg and the 4.8 Rsun TIC radius, no eclipse is expected (projected separation ~7.3 Rsun at conjunction). Period from the trough times 10.74019+-0.00008 d. No difference images: there is no eclipse to locate.

**Gaia DR4 orbit.** Gaia DR4 SB1 5646513244010292480: P 10.73951+-0.00060 (TESS-Gaia +1.1 sigma), e 0.532, w 334.4 deg; heartbeat trough on conjunction B, dphi -0.0001+-0.0064 (omega-T_peri correlated MC, rho +0.66); conjunction A at dphi -0.200 shows nothing; fitted periastron 13.9 h after the trough, as the orbit predicts.

**Prior evidence.** None as an eclipsing binary or heartbeat star. Not in VSX (60"), Prsa+2022, Gaia DR3 VEB, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). IJspeert+2024 has it only in the full OBAF sample table (tessobaf, score 0; QLP y3 period 10.760), not in obaf-eb1/eb2. SIMBAD CD-27 5576, type '*'.

**Limitation.** Not an eclipse: heartbeat (tidal) variable.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [hbfit.png](hbfit.png) · [rawfold.png](rawfold.png)

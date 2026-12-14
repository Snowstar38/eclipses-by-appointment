# TIC 412881444 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 11.27137 +- 0.00019 d, T0 = BTJD 3059.49; primary 3.0 ppt, 14 events; no secondary measured; sectors 16|24|57|77|78|83|85.

**Interpretation.** Heartbeat star, not an eclipsing binary: tidal distortion at periastron of the e~0.5 Gaia DR4 SB1 orbit around a 5.9 Rsun late-B/early-A star. The search's broad 'eclipse' is the heartbeat trough at conjunction A; the 'upward spikes at 0.05-0.1' in the QLP fold are the periastron hump.

**Evidence.** Own 15x15 TESScut aperture photometry, 7 sectors (s16-s85; the s17 cutout is unusable, flux 0-4.9, and the s78 opening ramp is cut). The raw light curve shows the same shape at every one of 14 events: a slow decline into a ~3 ppt trough, a sharp rise to a +3.3 ppt hump 17 h later, then relaxation. There is no flat-bottomed dip. Blind BLS (1-30 d) peaks at 11.2715 d with the duration at the 0.5-d grid maximum; trough times give P 11.27137+-0.00019 d (template O-C rms 39 min, because the template is not an eclipse). Raw fold (quadratic per segment outside -1.5..+2.0 d): an equilibrium-tide (Kumar et al. 1995) model with Gaia e/omega priors fits the trough and hump, periastron 6.8 h after the trough (orbit: 9 h from conjunction A), e 0.46, omega 129 deg (Gaia 0.51+-0.07, 131+-7), i ~50 deg. The residual is a +-0.3 ppt wave of ~25 h period over the whole window, not localized at the trough. A Gaussian eclipse held within +-3.6 h of the trough (sigma 1-4 h) fits a negative amplitude; 3-sigma upper limit 0.26-0.31 ppt (formal; softened by the tide fit's chi2r 2.2). No difference images: there is no eclipse to locate.

**Gaia DR4 orbit.** Gaia DR4 SB1 2218320066879008000: P 11.27059+-0.00281 (TESS-Gaia +0.3 sigma), e 0.508, w 131.0 deg; heartbeat trough on conjunction A, dphi -0.017+-0.019 (omega-T_peri correlated MC, rho +0.50); conjunction B at dphi -0.292 shows nothing; fitted periastron 6.8 h after the trough.

**Prior evidence.** None. Not in VSX (60"), Prsa+2022, IJspeert+2024 (any table), Gaia DR3 VEB, Kostov+2025 tables 2-4, ASAS-SN variables, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (5" and git grep). SIMBAD BD+63 1793, type '*'.

**Limitation.** Not an eclipse: heartbeat (tidal) variable.

**Plots:** [fold_tesscut.png](fold_tesscut.png) · [hbfit.png](hbfit.png) · [rawfold.png](rawfold.png) · [rawlc.png](rawlc.png)

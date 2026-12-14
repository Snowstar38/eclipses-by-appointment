# TIC 175707670 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.0453426 +- 1.3e-07 d, T0 = BTJD 2888.58616; primary 45.4 ppt, 137 events; secondary 5.0 ppt at phase 0.5; sectors 7|8|34|35|61|62|88.

**Interpretation.** Known close A0 eclipsing binary on the Gaia DR4 SB1 orbit (K1 70 km/s, e 0.08 +- 0.08): a sharp 2-3 h primary at conjunction A sitting in the trough of a strong ellipsoidal wave (fold maxima at quadrature, ~50 ppt above the eclipse floor and ~25 ppt above the conjunction troughs), and a 5 ppt secondary at phase 0.50. DR4 also carries an OrbitalPoorlyConstrained astrometric solution at 960 d for the source, a hint of a third body.

**Evidence.** Light check on QLP SAP_FLUX (the pipeline light curve; own TESScut photometry from the earlier pass gave the same period, 1.0453422 d), sectors 7, 8, 34, 35, 61, 62, 88 (37,491 cadences), 1-d running-median detrend. Blind BLS (0.7-30 d) top peak 1.0453 d (2.0907 and 3.1360 are its aliases). 137 primaries timed with the recentred template: T0 2888.58616 +- 0.00009 BTJD, P 1.0453426 +- 0.0000001 d (timing errors floored at half their median, error scaled by sqrt(chi2r 12.9)), O-C rms 1.4 min. Odd/even depths 45.5 +- 0.2 vs 45.4 +- 0.2 ppt: no period doubling, and the SB1 orbit fixes P. Depth 45.4 ppt below the detrended mean (about 29 ppt below the eclipse shoulders at +-0.05 phase). Secondary 5.0 +- 0.02 ppt at phase 0.50 against a local quadratic baseline; nothing distinct at Gaia's conjunction-B phase 0.545, which lies on the secondary's wing. No difference images (known recovery); contamination ratio 0.05 and the only catalogued variable within 60", a G 16.6 ROT star 21" away, cannot make a 45 ppt dip.

**Gaia DR4 orbit.** Gaia DR4 SB1 5535962228916425344 (also an OrbitalPoorlyConstrained 960 d solution): P 1.0453511 +- 0.0000223 d (TESS-Gaia -0.38 sigma), e 0.077 +- 0.075, w 17 +- 68 deg, K1 70.0 km/s. Primary on conjunction A, dphi +0.002, MC through the full DR4 covariance (corr(w,Tp) +0.998) median -0.006 [-0.027, +0.014] (0.1 sigma); the fold's mcconj -0.010 [-0.067, +0.016]. Conjunction B predicted 0.545 +- 0.026 after the primary; secondary observed at 0.50 (1.7 sigma).

**Prior evidence.** IJspeert+2024 obaf-eb1, score 4: per pipeline-year periods SPOC y1 1.045417, SPOC y3 1.045245, QLP y1 1.045326, QLP y3 1.045376 d. VSX lists it only as Gaia DR3 5535962228916425344, type ACV|roAm|roAp|SXARI (the Gaia DR3 classifier label), no period. Not in IJspeert+2021 eb-cat, Prsa+2022, Gaia DR3 vari_eclipsing_binary, Kostov+2025 tables 2-4 (nothing within 30"), ASAS-SN variables (II/366), Schanche+2019, SB9, WDS, Giacalone+2025, TOI/CTOI (2026-12-13 lists), or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). SIMBAD HD 63489, A0V, type '*', 6 references (none on variability). All cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Catalogue corrections.** IJspeert+2024's per-year periods (1.045245-1.045417 d) scatter by up to 7.5e-5 d about the true P 1.0453426 +- 0.0000001 d. VSX carries only the Gaia DR3 classifier type ACV|roAm|roAp|SXARI; it is an eclipsing binary with strong ellipsoidal variation.

**Plots:** [fold_QLP.png](fold_QLP.png) · [fold_tesscut.png](fold_tesscut.png)

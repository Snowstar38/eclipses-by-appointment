# TIC 241124203 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 4.5860073 +- 1e-06 d, T0 = BTJD 3249.97684; primary 5.75 ppt, 18 events; no secondary measured; sectors 18|58|85.

**Interpretation.** Eccentric eclipsing binary with a tidal heartbeat: an A primary (Teff ~8700-9300 K, R 3.6 Rsun) and a low-mass companion on the Gaia DR4 SB1 orbit (e 0.24, K1 20.2 km/s, f(m) 0.0036 Msun). A 5.75 ppt V-shaped primary (3.5 h) at conjunction A, and a +2 ppt periastron brightening peaking at phase 0.173 with a 1.3 ppt dip before it, where Gaia puts periastron (0.206). The eye-read's 'hump at 0.17' is the heartbeat, not a second eclipse.

**Evidence.** Light-detail recovery check. Own 15x15 TESScut aperture photometry (23-25 px), s18, s58, s85 (all available), 21,845 cadences. Blind BLS (1-20 d) top peak 4.5860 d (2.2930 and 9.1719 are aliases). 18 primaries timed: T0 3249.97684 +- 0.00008 BTJD, P 4.5860073 +- 0.0000010 d, O-C rms 2.6 min, event depths 5.2-6.7 ppt. Odd/even depths 5.67 +- 0.07 vs 5.66 +- 0.13 ppt, times -0.60 +- 0.96 vs +0.17 +- 0.77 min: no doubling. The kit's best 'secondary' at phase 0.09 is the heartbeat's leading slope. At Gaia's conjunction-B phase 0.352 a 0.17 +- 0.03 ppt dip at 0.347 shows in all three sectors (0.15-0.20 ppt) but is marginal by eye: not claimed. Two Gaia DR3 sources within 60" could make a 5.75 ppt dip (G 12.30 at 57.0", needs 9%; G 13.67 at 58.2", needs 31%); the eclipse's lock to the target's own conjunction, and the heartbeat at its periastron, point to the target. No difference images (known recovery). The source has a single Gaia DR4 orbit row (dr4row.py); onsilicon.py: every cutout on the science array. ASAS-SN target pass: nothing at this depth.

**Gaia DR4 orbit.** Gaia DR4 SB1 360036044588835456: P 4.585775 +- 0.000274 (TESS-Gaia +0.8 sigma), e 0.240 +- 0.037, w 192 +- 10 deg; primary on conjunction A, dphi -0.000 +- 0.014 (MC with corr(w,Tp) +0.963); conjunction B predicted at 0.352 +- 0.012 (marginal 0.17 ppt dip at 0.347); periastron predicted at 0.206, heartbeat peak observed at 0.173.

**Prior evidence.** IJspeert+2024 obaf-eb1 EB candidate, score 2: SPOC y2 P 4.58573 d (t0 1791.6247), QLP y2 4.59265 d. Kostov+2025 table 2 lists only the neighbour TIC 241124211 (27", Tmag 14.7). Not in VSX (60"), Prsa+2022, Gaia DR3 VEB, ASAS-SN variables, Schanche+2019, SB9, WDS, ExoFOP TOI/CTOI, or the paper's accepted-systems (5") or repo grep. SIMBAD HD 12047, type '*'.

**Limitation.** Known recovery: no difference images or second look (not required for a recovery). Two capable Gaia sources at 57-58" are excluded only by the orbit tie, not by pixels. TIC contamination 0.034.

**Catalogue corrections.** IJspeert+2024 QLP y2 period 4.59265 d is 0.0066 d too long; SPOC y2 4.58573 d is 0.0003 d short. True P 4.5860073 d.

**Plots:** [fold_tesscut.png](fold_tesscut.png)

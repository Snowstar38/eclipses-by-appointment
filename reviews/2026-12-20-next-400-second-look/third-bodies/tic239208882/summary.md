# TIC 239208882: an eccentric 17.1 d pair whose eccentricity vector moves within months

Gaia DR4 3970778908186027904, RA 169.709562, Dec +16.615446, Tmag 12.15. TESS sectors 46, 49, 72 only (2021.9 to 2023.9).

**Result.** A solar-type star (about 1.0 Msun, 1.0 to 1.1 Rsun) with an M dwarf (0.28 Msun, 0.29 Rsun) on a 17.105 d orbit,
e = 0.245, i = 88.5 deg, primary eclipse 72 ppt (the M dwarf in transit), secondary 6.3 ppt. Between December 2021 and
March 2022 (85 d) e cos w went from -0.2487 to -0.2380, and by November 2023 it was back at -0.2430: primaries ran 66 to
81 min early and secondaries 86 min late in sector 49, then both returned. General relativity and tides give 0.002 deg/yr of
apsidal motion and no change of e, so a third body is required. Its orbit is short and not unique: six coplanar three-body
solutions fit all ten eclipse times to within their errors, with P2 from 146 to 412 d and m3 from 0.08 to 0.46 Msun. One
of them (P2 = 359 d, m3 = 0.37 Msun, circular) also puts a 6.5 ppt Gaia visit of May 2019 in the wing of
a primary. One timed primary in early 2027, or a season of radial velocities, picks the solution.

## Measurements by sector (TESS-SPOC times; ranges are the three products: TESS-SPOC SAP, QLP SAP, own cube aperture)

| | s46 (2021.95) | s49 (2022.19) | s72 (2023.90) |
|---|---|---|---|
| primaries, BTJD (err, min) | 2555.79485 (0.6), 2572.90542 (0.5) | 2641.26968 (0.6), 2658.36302 (0.5) | 3274.16689 (0.8), flagged cadences |
| secondaries, BTJD (err, min) | 2561.66776 (5.4) | 2647.24720 (4.4), 2664.3550 (7.6, ingress only) | 3262.99364 (5.4), 3280.09345 (4.9) |
| primary spacing, d | 17.11057 | 17.09334 | (s49 to s72 mean 17.10566) |
| O-C of primaries on the line through first and last (P = 17.10410), min | 0, +9 | -66, -81 | 0 |
| secondary phase | 0.34323 | 0.34970 | 0.34659 |
| e cos w (+-0.0006) | -0.2487 | -0.2380 | -0.2430 |
| e sin w (three products) | +0.010 / -0.007 / -0.061 | -0.011 / -0.017 / -0.082 | -0.028 / -0.041 / -0.108 |
| w, deg (cube; +-3.5) | 177.8 | 182.6 | 186.6 |
| cos i (cube +-0.0007; TESS-SPOC) | 0.0265; 0.0231 | 0.0266; 0.0230 | 0.0266; 0.0227 |
| primary depth, ppt; T14, h (free trapezoid) | 72.2 +- 0.7; 4.34 +- 0.04 | 71.4 +- 0.8; 4.41 +- 0.04 | 69.7 +- 1.1; 4.39 +- 0.06 |
| secondary depth, ppt; T14, h (free trapezoid) | 6.3 +- 0.6; 4.5 +- 0.4 | 6.9 +- 0.6; 4.3 +- 0.3 | 6.3 +- 0.6; 3.7 +- 0.3 |

Shared: r1 = R1/a = 0.032 to 0.035, r2 = 0.0088 to 0.0095, R2/R1 = 0.273, surface-brightness ratio 0.085, impact 0.72.
Products agree on every primary time to 1.5 min and on secondaries within errors. Difference images put the dip on the
target in all three sectors (0.1 to 0.3 arcsec); depth equal in 1x1, 3x3, 5x5 pixel apertures to 3 ppt.

## Claims and status

- **Cycle length changes by 24 min between s46 and s49**: solid. 24.8 (TESS-SPOC), 24.2 (QLP), 24.2 (cube) min with the
  physical model; 24.5, 23.9, 24.1 min with free trapezoids.
- **A primary is covered in s72**, at BTJD 3274.1669, wholly in cadences flagged for scattered light (absent from
  quality-0 QLP data); it is 10.9 h later than the s46-s49 line predicts: solid (three products within 1.5 min).
- **e = 0.245 to 0.265, not Gaia's 0.439 +- 0.065**: solid for e cos w (three sectors, three products); e sin w is small and
  known to +-0.04 in level. Gaia's SB1 eccentricity is 3 sigma high; its period (17.1063 +- 0.0053 d) and K1 are fine.
  A centre-of-mass motion of 3 to 10 km/s from the third body (below) inside Gaia's single-orbit fit is the likely cause;
  Gaia's fit-quality columns are not staged, so this is not checked.
- **e cos w changes by +0.0107 in 85 d and -0.0050 in the next 620 d**: solid. It is the secondary-minus-primary interval
  (5.873 d, 5.978 d, 5.927 d). Near w = 185 deg this is mostly a change of e (0.249, 0.239, 0.245 in the cube solution).
- **Periastron advances**: tentative. w rises by 8 to 10 deg from s46 to s72 in all three products (about 4.7 +- 2 deg/yr;
  e sin w falls by 0.040 +- 0.02, and the secondary shortens from 4.5 to 3.7 h at 2 sigma). GR plus tides give 0.0022 deg/yr.
- **Inclination constant**: solid. cos i changes by less than 0.001 (0.06 deg) in 1.94 yr; the primary depth is 72.2, 71.4,
  69.7 +- 1.1 ppt (the last in scattered light). A 10 deg tilt of the third orbit about the line of sight would move i by
  about 0.5 deg/yr with these outer periods (limit 0.03 deg/yr): coplanar to about a degree, unless the nodes are aligned.
- **Masses**: tentative (no temperature staged). (1+q) rho1 = 1.1 to 1.4 solar; K1 = 20.4 km/s with e = 0.245 gives f(m) =
  0.0138 Msun, so M2 = 0.28 Msun for M1 = 1.0, and R2 = 0.273 R1 = 0.27 to 0.30 Rsun. m3 below scales with M1 + M2.

## Third body (coplanar three-body fits, rebound; 10 times + 3 e sin w, 9 parameters)

Analytic bounds: changes of 24 min in cycle length and 0.01 in e inside 85 d need P2 below about 500 d; a circular coplanar
body changes e by only (15/8) e (m3/M)(P1/P2)^2 per outer orbit, so the fits take eccentric outer orbits or a massive body.

| P2, d | m3, Msun | e2 | w2, deg | chi2 (TESS) | chi2 Gaia G (no eclipse seen = 65.1) | K of the pair's centre of mass, km/s | O-C of 2027 primaries, h |
|---|---|---|---|---|---|---|---|
| 359.1 | 0.372 | 0.01 | - | 2.0 | 52.9 (matches the 6.5 ppt visit at BTJD 1615.077) | 8.0 | -5 to -7 |
| 226.3 | 0.190 | 0.38 | 249 | 2.5 | 65.1 | 5.5 | -10 to -12 |
| 313.3 | 0.270 | 0.44 | 267 | 2.8 | 62.7 | 7.0 | 0 to +2 |
| 363.6 | 0.306 | 0.29 | 289 | 2.9 | 63.5 | 7.0 | -5 to -7 |
| 411.6 | 0.456 | 0.43 | 101 | 3.1 | 64.4 | 10.0 | -1 to 0 |
| 145.6 | 0.076 | 0.27 | 93 | 11.3 | 69.9 | 2.6 | -9 to -12 |

O-C is against T = 2555.79485 + 17.1057 n (BJD_TDB - 2457000). Rejected: P2 = 528.7 d, e2 = 0.58 (chi2 6.8; Gaia visits
deep in eclipse, chi2_G 115); P2 = 708 d, e2 = 0.72 (chi2 6.3; inner period 16.90 d in 2014-2020 against Gaia's 17.1063 +-
0.0053 d). Nothing fits below 140 d (best chi2 68 at 135 d). All solutions make e sin w fall by 0.03 to 0.055 from s46 to s72.

Status: third body required, solid; coplanar, tentative (tilted fits coded, not run); P2 (140-420 d) and m3 (0.08-0.46), open.

## Gaia DR4 G epoch photometry (85 visits, 2014.9 to 2020.0, scatter 1.5 ppt)

- No visit is deep in a primary. A constant period from the first TESS primary must lie in narrow bands; the best is
  17.10548 to 17.10632 d (chi2 54.7 against 65.1 for no eclipse), where the visit at BTJD 1615.0774 (6.5 ppt) falls 2.1 h
  after mid-eclipse, at the end of egress. The first round's 17.0936 d puts four visits in mid-eclipse (chi2 189): excluded.
- Every three-body minimum has a neighbour inside its TESS errors that avoids all visits, so the visits reject no family;
  they favour the 359 d solution (delta chi2 -12 from one visit; chance for an outlier to land so: a few per cent).
- BTJD 1233.0375 (2018-04-24): 16.4 ppt deficit in one visit, flat 1.8 h before and 4.2 h after; 0.34 cycles from the
  primary, it fits neither eclipse. Open: a bad transit, or an eclipse by the third body (needs an edge-on outer orbit).

## Degeneracies

- Three sectors cannot separate P2: s46-s49 fix a rate of change, s72 one more phase point. Solutions pair off (359 and
  364 d; 313 and 412 d; 226 and 146 d) with the same 2027 primary times to 1 to 2 h. m3 rises with P2; a 0.37 to 0.46 Msun
  M dwarf adds only 1 to 3% of third light, not measurable here.
- The search polished 16 starts out of 3300 random outer orbits: other minima between 140 and 500 d may exist.
- The level of e sin w depends on the photometric product (0.07 spread); only its changes are used tightly.
- The Gaia check uses a 4.0 h, 75 ppt trapezoid for the primary (contacts are 4.4 to 4.6 h apart): edge visits shift by 0.2 h.

## Predictions (predictions.csv has every eclipse of every solution, 2026-12 to 2028-12)

Primaries (72 ppt, 4.4 h; UTC of mid-eclipse, earliest to latest solution); cycles 109, 111, 113, 115 fall on 2027-01-14,
02-17/18, 03-23/24, 04-26/27 with the same pattern. Bracket from 3 h before the earliest to 3 h after the latest time.

| cycle | earliest | latest | by solution group, h from 2555.79485 + 17.1057 n |
|---|---|---|---|
| 110 | 2027-01-31 11:01 | 2027-02-01 00:17 | +2, -1; -6, -5; -11, -10 |
| 112 | 2027-03-06 15:06 | 2027-03-07 04:51 | +2, -1; -6.5, -6; -12, -9 |
| 114 | 2027-04-09 19:51 | 2027-04-10 09:04 | +1, 0; -6, -6.5; -12.5, -10.5 |
| 137 | 2028-05-07 06:54 | 2028-05-07 19:17 | +0.5, -0.5; -6.5, -8; -11.5, -11 |

- One primary timed to 10 min in January to April 2027 separates the three groups (5 h apart); two primaries a few
  cycles apart then split each pair through the local period. The spread grows to 20 h by late 2028.
- Secondary minus primary: 5.87 to 5.98 d in 2021-2023; predicted 5.98 (313 d), 6.07 to 6.20 (359, 364 d), 6.14 to 6.27 d
  (226, 412, 146 d) in 2027, and up to 6.44 d by late 2028. The 6.3 ppt secondary needs TESS or a 1 m class telescope.
- Radial velocities decide directly: the pair's centre of mass moves with K = 2.6 km/s (146 d) to 10 km/s (412 d) on the
  outer period, on top of K1 = 20.4 km/s at 17.1 d. Ten spectra spread over a year with 1 km/s precision are enough.
- TESS: observed only in s46, s49, s72; 34 px off the detector in s22 and 29 rows off in s45; not in any cube of sectors
  84 to 111. Next TESS visit: unknown (the three visits came 3 months and 20 months apart).

## Files (scripts run from the repository root; outputs beside them)

- extract.py -> windows.csv (all cadences with flags within 0.75 d of each eclipse, three products per sector).
- events.py -> events.csv, epochs.csv, model-best.json, events-output.txt (physical model per product; free trapezoid as second method).
- pixel_check.py, analytic.py (masses, GR and tides, scalings), gaia_comb.py (periods allowed by Gaia G) -> *-output.txt.
- nbody.py -> nbody-solutions.json, nbody-output.txt; refine_gaia.py -> nbody-solutions-gaia.json, refine-gaia-output.txt;
  predict.py -> predictions.csv, predictions-output.txt.

# TIC 428067995 (Gaia DR4 438762043508636544): a massive third body, period 5 yr or longer

**Result.** The 5.4061-d eclipsing pair (A-type primary, TIC Teff 8112 K; e = 0.094, omega = 91 deg) keeps its eclipse shape
but its eclipses arrive +20.7, -18.8, +16.1 min off a straight line in sectors 18, 58, 85 (primaries, 0.2-0.5 min each;
secondaries move with them). A light-travel-time orbit explains the TESS times and the Gaia 2014.7-2020.0 G photometry
together; a straight line (chi2 33317) and a constant period change (excluded by Gaia G, delta chi2 about 150) do not.
The outer period is 5.3 yr or longer and is not bounded above by the data; every acceptable orbit needs a companion of at
least 2.3 Msun (for M1 + M2 = 4.05 Msun), i.e. as massive as the pair's primary. One eclipse timed to 5 min in early 2027
picks the period range. Gaia's SB1 period (5.40716 d) is wrong: Gaia's own photometry rules it out.

## Coverage and products
Only sectors 18, 58, 85 hold the star (camera 2, CCD 4; every cube of sectors 14-26, 40-60, 70-111 tried). QLP in all
three, TESS-SPOC in s58 only, no 2-min data. Peak pixel about 4000 e/s: not saturated. QLP TIME = cube frame time + 2.6 s
except s85 orbit 2 (BTJD > 3623.4): 102 s early (93-111 s). All times below are from own cube photometry (5 x 5 aperture).
Sector 85 frames at BTJD 3626.25-3630.0 are corrupted by scattered light (one primary loses its egress, one secondary is lost).

## Measurements by epoch (cube 5 x 5 photometry, one physical shape; events.csv, epochs.csv)
| | s18 (2019.87) | s58 (2022.86) | s85 (2024.85) |
|---|---|---|---|
| primaries / secondaries timed | 4 / 4 (+1 partial) | 4 / 6 | 3 (+1 partial) / 3 |
| primary O-C vs line 2885.46917 + 5.406108 n (min) | +20.7 +- 0.2 | -18.8 +- 0.2 | +16.1 +- 0.5 |
| secondary O-C vs its own line (min) | +27.9 +- 0.7 | -16.6 +- 0.6 | +15.0 +- 0.7 |
| local period from primaries (d) | 5.40617 +- 0.00008 | 5.40613 +- 0.00006 | 5.40646 +- 0.00022 |
| secondary minus primary (d) | 2.69995 | 2.69606 | 2.69352 |
| e cos w | -0.00090 +- 0.00011 | -0.00203 +- 0.00008 | -0.00276 +- 0.00008 |
| e sin w | +0.0945 +- 0.0011 | +0.0936 +- 0.0006 | +0.0948 +- 0.0007 |
| cos i (i, deg) | 0.0379 +- 0.0010 (87.83) | 0.0341 +- 0.0007 (88.05) | 0.0325 +- 0.0005 (88.14) |
| primary depth (ppt), fixed aperture | 106.9 +- 0.2 | 108.2 +- 0.1 | 108.7 +- 0.3 |
| secondary depth (ppt), fixed aperture | 36.5 +- 0.4 | 36.7 +- 0.1 | 36.1 +- 0.1 |
| T14 primary / secondary (h) | 10.03 / 12.06 | 10.06 / 12.07 | 10.05 / 12.10 |
| half-depth width primary / secondary (h) | 6.99 / 8.97 | 7.00 / 8.96 | 7.00 / 8.98 |

Mean period 5.405973 d between s18 and s58, 5.406286 d between s58 and s85.
Shared shape: r1 = 0.2026, r2 = 0.0631 (k = 0.311), surface-brightness ratio 0.39, u = 0.45, no third light assumed. The
primary is a transit of the small cool star over the large hot one; the secondary is total.
Gaia era (gaia.py): eclipses are seen in G (8 visits in eclipse); mean period 2014.7-2020.0 = 5.40622 +- 0.00006 d (alias
5.40610; bootstrap +- 0.00036), primary at BTJD 874.404, O-C +12 min against the TESS line (+- 12 formal, +- 49 bootstrap).
Gaia SB1 period 5.40716 gives delta chi2 about +400 in Gaia's own photometry. SB1 conjunction (BTJD 933.947 +- 53 min) is
+120 min from the TESS line, +107 min from the Gaia G fit (2 sigma). No older ephemeris in the staged catalogues (no VSX,
ASAS-SN, ZTF or ATLAS entry; only Kostov25 table 2 and the TESS TCEs).

## Checks
- Second timing method: bisector (30-70 % chords) minus model time: primaries -0.26 to +0.28 min, secondaries -1.1 to +0.7 min.
- Other products with the same shape, minus cube 5 x 5 (min): cube 3 x 3 within 0.2 (primaries); TESS-SPOC s58 +0.06 (P), -0.10 (S);
  QLP raw +0.2, 0.0, -0.5 (P; s85 includes the clock fault) . The swings are the same in every product.
- Out-of-eclipse wave of about +-7 ppt at the orbital period (ellipsoidal and reflection; its shape differs in s85). Each eclipse
  has its own quadratic baseline. Secondaries scatter 1.2-1.4 min within a sector against 0.5-0.8 min formal: 1.0 min added.

## Status of the first round's claims
| claim | status |
|---|---|
| eclipses do not follow a line; swing of tens of minutes | solid (three products, two methods; O-C +20.7, -18.8, +16.1) |
| secondary drifts against the primary | solid: -9.3 +- 1.0 min in 4.98 yr (first round: -7.7); d(e cos w) = -0.00186 +- 0.00014 |
| secondary 11 % shallower in s85, primary 3 % down | not confirmed: fixed-aperture depths constant to 1.5 % (QLP's s85 scale is 2-4 % low) |
| mean period 4.9 sigma below Gaia | the Gaia SB1 period is at fault (rejected by Gaia G photometry), not a real period change of that size |
| unequal widths carry e sin w | solid: e sin w = +0.094, matching Gaia's e sin w = +0.096 +- 0.016; Gaia e is not inflated |
| T14 9.6 h | 10.05 h primary, 12.07 h secondary (physical model) |
| change of cos i, 0.0379 to 0.0325 | open (4.8 sigma formal, but s18 is 30-min data and the depth change is 1.7 %) |

## Physical picture (assumed masses)
TIC: Teff 8112 K, R 5.0 Rsun, 964 pc, flagged giant. K1 = 58.4 km/s with f(m) = 0.112 Msun and r1 give M1 about 2.8,
M2 about 1.25 Msun, a = 20.6 Rsun, R1 = 4.2, R2 = 1.3 Rsun: an evolved A star and an F dwarf. M12 = 4.05 Msun is used below
(m3 scales about as M12^(2/3)). Apsidal motion 0.23 deg/yr (U about 1600 yr) is what tides plus relativity give for r1 = 0.20;
it needs no third body.

## Outer orbit: acceptable families (dynamics.py; chi2 for 26 times + 101 Gaia visits; line: 33317 + 106)
| family | P2 (yr) | e2 | A (min) | a12 sin i2 (AU) | m3 min (Msun) | K of pair (km/s) | chi2 TESS + Gaia |
|---|---|---|---|---|---|---|---|
| A | 5.7 | 0.3 | 22 | 2.7 | 3.1 | 15 | 24.5 + 98.6 |
| B | 6.6 | 0.0 | 22 | 2.7 | 2.8 | 12 | 28.1 + 96.7 |
| C | 8.2 | 0.85 | 23 | 2.7 | 2.3 | 19 | 30.7 + 94.2 |
| D | 10.1 | 0.6 | 30 | 3.6 | 2.7 | 13 | 28.0 + 94.3 |
| E | 13.5 | 0.6 | 40 | 4.8 | 3.1 | 13 | 26.2 + 94.3 |
| F | 19.2 | 0.6 | 59 | 7.1 | 3.9 | 14 | 25.4 + 94.3 |

- chi2 is flat (119.3-125) from P2 = 5.3 yr upward; P2 < 5.3 yr needs chi2 > 130 and m3 > 7.7 Msun. With m3 min < 6 Msun, P2 runs
  to 45 yr. Three TESS epochs fix one curvature; Gaia G only mildly prefers P2 > 8 yr (delta chi2 about 4 against family A).
- Minimum companion mass 2.3-3.9 Msun in every family: a single star of that mass would give tens of percent of third light
  (none was needed in the eclipse fit, but L3 was not fitted), so the companion is a bright star, a close pair, or dark. Open.
- Dynamical (P1^2/P2) delays are 1-2 min for families A, B, D-F and about 6 min for C: small against 22-59 min, so no
  three-body integration was run; the grid is light-travel time only. Tentative as a complete description.
- A cyclic period change from magnetic activity is unlikely for an A-type primary but is not excluded by timing alone.

## Predictions (predictions.csv, eclipses-2027.csv)
O-C of primaries against T = 2885.47008 + 5.406107 n (BTJD), in minutes, and the pair's systemic velocity offset:
| family | 2027-01-15 | 2027-07-01 | 2028-01-15 | 2028-07-01 | 2028-11-01 | gamma 2027-01 (km/s) | gamma 2028-07 |
|---|---|---|---|---|---|---|---|
| A (5.7 yr) | +6 | -2 | -8 | -10 | -9 | -12 | -1 |
| B (6.6 yr) | +12 | +2 | -9 | -16 | -19 | -11 | -7 |
| C (8.2 yr) | +29 | +29 | +29 | +28 | +26 | 0 | -3 |
| D (10.1 yr) | +47 | +51 | +56 | +58 | +60 | +4 | +1 |
| E (13.5 yr) | +59 | +67 | +76 | +84 | +89 | +6 | +4 |
| F (19.2 yr) | +69 | +80 | +93 | +105 | +113 | +7 | +7 |

- One primary timed to 5 min in January-March 2027 separates A/B (+2 to +12) from C (+29) from D-F (+47 to +74).
  Mid-eclipse on the line (add the O-C): 2027-01-09 21:32, 01-20 17:01, 02-05 22:16, 02-16 17:45, 03-04 23:00, 03-15 18:29 UTC
  suit Europe in the evening (egress or mid-eclipse after dusk); 2027-01-26 02:46, 02-22 03:30, 03-21 04:14 UTC suit North
  America (ingress and mid-eclipse). Depth 108 ppt, 10.05 h first to last contact, flat-bottomed for about 4.5 h.
- Radial velocities: K1 = 58 km/s on 5.4 d plus a systemic drift; families A/B predict 10 km/s or more below the mean in
  2027 and a change of several km/s per year, D-F a slow rise. A companion of 2.3 Msun or more should show as third light or lines.
- TESS has visited every 2-3 years (sectors 18, 58, 85; none through sector 111); the next visit gives two more local periods.

## Files
lightcurves.py (cube photometry and products into ~/.cache/eba-tess/tic428067995), events.py (model, times, checks),
gaia.py (Gaia G phase and SB1 conjunction), dynamics.py (light-travel-time grid, families, predictions);
events.csv, events-checks.csv, epochs.csv, model.json, gaia-visits.csv, gaia-oc.csv (the second-half row is unconstrained:
no visit on a primary's slope), ltte-grid.csv, ltte-families.csv, predictions.csv, eclipses-2027.csv, and the *-output.txt logs.

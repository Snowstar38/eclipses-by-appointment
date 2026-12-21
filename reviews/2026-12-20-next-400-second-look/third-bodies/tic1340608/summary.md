# TIC 1340608 (Gaia DR4 5681210493781285504): a 7.83-d F + M pair being tilted into eclipse

**Result.** The pair (P = 7.8304 d, Gaia DR4 SB1) showed no eclipse in 2019 and 2021, grazed at 1-4 ppt in 2023,
reached 16-18 ppt in 2025 and 29-32 ppt in January 2026, deepening from one eclipse to the next inside every sector.
A secondary eclipse at phase 0.4935 has switched on too (1.6 ppt in 2025, 2.5 ppt in 2026). One two-sphere model with
shared radii fits all 11 primaries: an M dwarf (R2 = 0.36 Rsun, 0.37 Msun from Gaia's K1) crossing the limb of an F star
(R1 = 1.32 Rsun), impact parameter falling from > 1.23 to 0.99 R1, i.e. the inclination rising from below 85.2 to 86.15 deg at
0.25 deg/yr (2023-25) and 0.39 deg/yr (2025-26). An inclined third body on a 200-300 d orbit (0.14-0.9 Msun, 20-45 deg
from the pair's plane) reproduces times, impact parameters and the earlier absence of eclipses; heavier bodies on
500-1050 d orbits fit as well but would outshine the F star. The data do not yet pick one orbit.

## Coverage
TESS sectors 1-111: the star is on silicon only in sectors 8, 35, 62, 89 (camera 2) and 99 (camera 1). QLP: 8, 35, 62,
89; TESS-SPOC: 8, 35; sector 99 exists only in the full-frame cube. All photometry here is a fixed 3 x 3 pixel
aperture on the cubes (5 x 5 and QLP SAP as checks); the 5 x 5 flux is constant to 2 % over the five sectors
(3491-3654 e/s), so the depth change is not dilution.

## Measurements by epoch (status: solid unless marked)

| sector | date | primaries | depth ppt | T14 h | b (R1) | cos i | i deg | tilt rate inside the sector, deg/yr | secondary ppt |
|---|---|---|---|---|---|---|---|---|---|
| 8 | 2019.12 | 3 covered | < 1.5 | - | > 1.23 | > 0.0831 | < 85.23 | - | - |
| 35 | 2021.15 | 2 covered | < 1.5 (mean -0.6 +- 0.4) | - | > 1.23 | > 0.0831 | < 85.23 | - | - |
| 62 | 2023.16 | 4 | 1.4, 1.3, 2.6, 4.4 (+- 0.6) | 1.3-1.8 | 1.213 +- 0.004 | 0.0819 | 85.30 | +2.7 +- 0.7 (tentative) | 0.5 +- 0.3 |
| 89 | 2025.15 | 4 | 15.8, 15.8, 17.0, 17.7 (+- 0.4) | 2.65-2.74 | 1.085 +- 0.001 | 0.0733 | 85.80 | +0.89 +- 0.22 | 1.61 +- 0.21 |
| 99 | 2026.06 | 3 | 29.4, 30.6, 32.0 (+- 0.4) | 3.17-3.25 | 0.994 +- 0.001 | 0.0672 | 86.15 | +1.42 +- 0.30 | 2.52 +- 0.26 |

- Between sectors: di/dt = +0.249 +- 0.009 deg/yr (2023.16 -> 2025.15) and +0.387 +- 0.008 deg/yr (2025.15 -> 2026.06).
  Inside each sector the tilt runs 3-4 times faster than between sectors (4 sigma in s89 and in s99): the tilt is not
  steady but comes in steps on the outer orbit's timescale. Status: solid for s89 and s99, tentative for s62.
- Shape (free, shared): r1 = 0.0676 +- 0.0006 (from durations at circular speed), k = r2/r1 = 0.273 +- 0.021;
  r1 + r2 = 0.0860. First contact at b = 1.273; star 2 wholly on the disc below b = 0.727 (86 ppt central depth,
  T14 5.1 h). b errors in the table are relative; a k error of 0.021 moves every b together by 0.024 (differences
  change by under 15 %). cos i = b r1 assumes e sin w = 0; e sin w = -0.027 scales all cos i by 0.948.
- What the grazing geometry does and does not fix: depth and duration at three different b fix r1 (1 %) and k (8 %);
  the absolute b carries the k error; third light is not separable from k (a third star giving 30 % of the light would
  raise k by about 15 %). The fitted k and L2 match an M dwarf with no adjustment, so large third light is not needed.
- Stars: TIC Teff 6336 K, log g 4.35, R 1.24 Rsun -> M1 = 1.25 Msun (assumed); Gaia K1 28.6 km/s, f(m) = 0.0189 Msun
  -> m2 = 0.37 Msun; a = 19.5 Rsun; R1 = 1.32, R2 = 0.36 +- 0.03 Rsun; L2/L1 = 5.5 +- 0.5 ppt in the TESS band.
- Eccentricity: secondary at phase 0.4935 +- 0.0004 -> e cos w = -0.0102 +- 0.0006 (solid); secondary depth and width
  give e sin w = -0.027 +- 0.020 (tentative). Gaia's SB1: e cos w -0.034, e sin w -0.052 (+- 0.05), consistent.
- Times: primaries to 0.7-1.3 min in s89 and s99, 5-12 min in s62; secondaries 6-23 min. Linear ephemeris of the s89
  and s99 primaries: BTJD 4055.26901 + 7.830429 E. Sector 62 arrives 15.4 +- 3.7 min late against it (mean period
  7.830313 d for 2023-25, 7.830430 d for 2025-26; tentative, the s62 eclipses are 1-4 ppt deep). Periods inside s89
  and s99 (7.8300, 7.8301 +- 0.0003 d) are shorter than the mean between them. Gaia's 2014.6-2020.0 SB1 period,
  7.83113 +- 0.00108 d, agrees with all of these (+0.8 sigma) and carries no weight.
- Checks: cube 5 x 5 and QLP SAP give the same depths (s89: 15.2-17.2 and 15.9-18.0 ppt) and times within 2 min in
  s89 and s99; they scatter by 10-30 min in s62. On the star: the missing light has the star's own image in every
  two-sided eclipse of s89 and s99 and sits 2.3-3.0 arcsec from it (+- 0.6-1.7); the comparison star 7 px away does
  not dip. The only Gaia source within 17 arcsec, G = 17.5 at 2.0 arcsec, holds 0.64 % of the light and cannot make
  an eclipse deeper than 6.4 ppt.

## What is tilting it
Analytic: a mean tilt of 0.29 deg/yr needs nodal precession with P_node <= 1230 yr x sin(i_mutual), which for a
circular outer orbit caps P2 at 160-380 d for m3 = 0.2 Msun and 300-710 d for m3 = 1.0 Msun (i_mutual 5-45 deg;
geometry-output.txt). Light travel is under 4 min for these; the dynamical delay is 4-40 min, the size of the timing
curvature seen.

Three-body fits (rebound; 11 primary times, 6 secondary times, 11 impact parameters, no-eclipse limits of 2019 and
2021, e sin w prior; 12 free parameters; pair 1.25 + 0.37 Msun). The pair alone: chi2 4509. Refined solutions:

| P2 d | e2 | m3 Msun | mutual incl. deg | chi2 (34 data) | note |
|---|---|---|---|---|---|
| 210 | 0.17 | 0.26 | 20 | 23.8 | plausible |
| 250 | 0.44 | 0.21 | 45 | 21.4 | plausible |
| 261 | 0.47 | 0.14 | 45 | 21.1 | plausible |
| 294 | 0.27 | 0.92 | 38 | 28.2 | plausible (third star near 30 % of the light) |
| 278 | 0.48 | 1.76 | 58 | 20.8 | third star would outshine the F star unless compact |
| 515 | 0.22 | 2.67 | 29 | 21.3 | same |
| 749 | 0.14 | 5.0 (bound) | 55 | 30.6 | same |
| 1048 | 0.33 | 5.0 (bound) | 52 | 31.6 | same |

- Status: third body required, solid (delta chi2 about 4500). Its orbit: open. Among bodies fainter than the F star
  the fits give P2 = 210-300 d, m3 = 0.14-0.9 Msun, mutual inclination 20-45 deg, e2 = 0.17-0.47; every solution has
  the outer node on the same side (node -7 to -50 deg in the fit's frame). Starts at P2 = 50-100 d reach only chi2
  66-71 (brown-dwarf masses, 9-17 deg): disfavoured, not excluded (25 evaluations each).
- Degeneracies: three visited epochs give three values and three slopes of b and one timing curvature, against twelve
  parameters; m3 trades against P2^2 and the tilt; masses scale as m3/(m1 + m2 + m3) at fixed periods. The fits hold
  r1 and k fixed (the common k shift of b is not propagated) and M1 = 1.25 Msun.
- Gaia: RUWE 1.68 (DR3) is the one staged hint of the third body; a 0.2-0.9 Msun body at 210-300 d moves the pair by
  0.2-0.9 mas at about 450 pc (distance from the TIC radius and magnitude, not a parallax). No Gaia epoch velocities,
  systemic-velocity error or astrometric excess noise are staged, so the constancy of the centre-of-mass velocity is
  untested here. Gaia's G photometry (67 visits, 2014-2020) predates the eclipses.

## Predictions (predict-output.txt, predictions.csv)
- Plain extrapolation at the 2025-26 rate (b falling 0.100 per yr): 47 ppt and 3.6 h on 2027-01-01, 64 ppt and 4.0 h
  on 2028-01-01, star 2 wholly on the disc (flat-bottomed, 74-86 ppt, T14 > 4.2 h) from about 2028-09; secondary 3.8 ppt
  in 2027, total (5.4 ppt) from the same date. No solution has the eclipses ending before 2029.
- Three-body solutions on 2027-01-01 / 2027-04-01 / 2028-01-01: depth 35-45 / 31-51 / 29-62 ppt; O - C against the
  linear ephemeris from -34 to +26 min in early 2027. The 210-d solution keeps deepening steadily (62 ppt on
  2028-01-01, wholly on the disc from 2028-09); the 250-260 d solutions stall near 40 ppt until spring 2027 then step
  to 50 ppt; the heavy 278-d solution turns back to 30 ppt by 2027-04. One season of depths separates them.
- Next primaries (UTC, linear ephemeris, +- 35 min for the unknown timing term), each about 3.5 h long and 35-50 ppt
  deep at V about 12.2: 2026-12-25 07:22; 2027-01-02 03:18; 01-09 23:13; 01-17 19:09; 01-25 15:05; 02-02 11:01;
  02-10 06:57; 02-18 02:52; 02-25 22:48; 03-05 18:44; 03-13 14:40; 03-21 10:36; 03-29 06:32; 04-06 02:27; 04-13 22:23;
  04-21 18:19; 04-29 14:15; 05-07 10:11; 05-15 06:06; 05-23 02:02. Secondaries 92.74 h after each primary.
- TESS has returned every second year in sectors 8, 35, 62, 89 (February) and once more in sector 99 (January 2026);
  no later pointing is verified here: "next TESS visit".
- What decides: (1) ground photometry of four or more primaries through one season, depth to 2 ppt and mid-time to
  2 min: the step pattern of the depth gives P2 and e2; (2) six to ten radial velocities over a year: the pair's
  centre-of-mass velocity has a semi-amplitude of 3-15 km/s x sin i2 over 210-300 d for 0.14-0.9 Msun (period and
  mass directly), and a
  second set of lines appears if m3 > 1 Msun; (3) Gaia DR4 epoch velocities and astrometry (2014-2020) for the same.

## Against the first round
- Timing "rms 1 min" holds inside sector 89 only; across sectors the times bend by 15 min and the period is 7.83031 d
  (2023-25) and 7.83043 d (2025-26), not 7.83019 d.
- Sector 99 is usable from the cube (the QLP file is not on the bucket): 29.4, 30.6, 32.0 ppt, the deepest epoch.
- The 2.0-arcsec G = 17.5 neighbour cannot be the eclipsing star (0.64 % of the light). The pixel depths 1.3 and 14.6
  ppt are confirmed in scale (2.4 and 16.6 ppt mid-eclipse here). Sector 8 (2019) is flat like sector 35.
- New: the secondary eclipse (5.5 and 5.8 sigma in s89 and s99), which fixes e cos w; the faster tilt inside sectors.

## Files (run from the repository root, in this order)
- cube_lc.py -> cube-lc-output.txt, windows.csv.gz (frames within 0.45 d of every eclipse); eclipse_model.py (model)
- events.py -> events.csv (primaries, no-eclipse limits; second-method columns), events-shape.json, events-output.txt
- secondary.py -> secondary-output.txt, secondary-scan.csv, secondary-fit.json; adds the kind S rows to events.csv
- onstar.py -> onstar-output.txt; geometry.py -> geometry-output.txt, epochs.csv
- nbody.py (then --refine, --short) -> nbody-output.txt, nbody-fits.json, nbody-refined.json, nbody-fits-short.json
- predict.py -> predict-output.txt, predictions.csv

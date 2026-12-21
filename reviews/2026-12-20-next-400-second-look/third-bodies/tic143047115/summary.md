# TIC 143047115: a fading eclipse behind a subgiant's limb (third body, round two)
Gaia DR4 3759251047303959808; RA 167.665202, Dec -9.278182; Tmag 12.21; Gaia SB1 P 13.873956 d, e 0.103, omega 247 deg, K1 42.9 km/s.
**Result.** The one eclipse per orbit is the companion (a dwarf of at least 0.7-0.8 Msun giving about 2% of the light)
passing behind the limb of a 5 Rsun primary at the periastron-side conjunction. It fades because the projected
separation at conjunction grows: 41%, 29% and 16% of the companion's disc was hidden in 2021, 2023 and 2026. Read as an
inclination change this is i = 79.3 -> 79.0 -> 78.6 deg, -0.14 +- 0.03 deg/yr. The alternative, a fixed plane with the
periastron turning, needs omega to turn 10 deg/yr and then bends the eclipse times by +1.7 h (turning forwards) or
-1.7 h (backwards) across the three sectors; the measured bend is -0.26 +- 0.30 h, so apsidal motion alone is excluded
at 6.5 and 4.7 sigma. A tilting plane needs a third body: outer period 0.5 to 4 yr for 0.2 to 1 Msun, not coplanar. No
timing variation is detected (six eclipses, 8.7 min rms, chi2 2.6 for 4). The eclipse lasts to about 2031, not 2028.

## Measurements (measure.py: own photometry from the FFI cubes; coverage.txt: sectors 36, 63, 100 only)
| sector | UTC date | cycle | mid BTJD (dip fit) | err min | depth ppt | err | width h | err | box depth ppt | missing light e-/s |
|---|---|---|---|---|---|---|---|---|---|---|
| 36 | 2021-03-12 | -53 | 2285.9867 | 6 | 8.65 | 0.5 | 10.5 | 0.6 | 9.9 +- 1.0 | 13.8 +- 1.7 |
| 36 | 2021-03-26 | -52 | 2299.8564 | 25 | 8.82 | 0.7 | 10.0 | 1.6 | 10.0 +- 0.9 | 14.1 +- 2.0 |
| 63 | 2023-03-17 | 0 | 3021.4913 | 17 | 6.44 | 0.7 | 9.0 | 1.5 | 6.4 +- 0.9 | 9.9 +- 0.7 |
| 63 | 2023-03-31 | 1 | 3035.3541 | 17 | 6.18 | 0.7 | 9.75 | 1.5 | 6.7 +- 0.9 | 9.4 +- 0.7 |
| 100 | 2026-02-04 | 76 | 4076.1688 | 30 | 4.01 | 1.05 | 5.75 | 3.2 | 3.8 +- 2.5 | 7.1 +- 0.8 |
| 100 | 2026-02-18 | 77 | 4090.0482 | 30 | 3.10 | 1.05 | 8.75 | 3.2 | 3.8 +- 0.9 | 5.0 +- 0.7 |

- Depth = peak of a raised-cosine dip, width = its full width, 3 x 3 pixels, median of 18 baseline variants; errors =
  larger of (fit + spread over variants) and the scatter of 12 injections per sector (events.csv has both).
- Box = the star plus its equal-brightness neighbour 74 arcsec away (pointing-insensitive), in units of the star's Tmag
  flux. Missing light = difference image on the star; on the neighbour 0 +- 1 e-/s; centroid within 0.2 px of the star
  (0.5 px, cycle 0) (checks.json). Neighbour light in the aperture 0.1-2% (wings may add up to 8%, alike in all sectors).
- Second method: Astra's QLP curve fitted the same way: times within 0-18 min (18 for cycle 0, ingress frames missing),
  depths 1.00, 1.02, 0.99, 0.94, 0.83 of the cube values. QLP lacks cycle -52 (flags at a momentum dump).
- Line through the six model mid-times (timing.csv): T0 = BTJD 3021.4874 +- 0.0039, P = 13.877373 +- 0.000082 d; O-C
  +4.5, +0.7, +0.6, -15.0, +3.3, +14.5 min.
- Other conjunction (A, phase 0.526): no dip. Sectors 63, 100: -1.4 to +0.9 ppt for 6-14 h boxes (error 0.5); sector
  36: in the orbit gap. Gaia G visits within 2 h of A (2016.50, 2019.58): -0.35, +1.28, -0.12 ppt. All phases
  (scan.csv): nothing else above 2.4 ppt (an orbit start, a pre-gap ramp; BTJD 4078.33 is a brightening of the neighbour).
- Gaia G epoch photometry (gaia_visits.py; 94 visits, 2014.6-2020.0): ellipsoidal wave 3.69 +- 0.19 ppt at twice the
  orbit, scatter about it 0.81 ppt. Its minimum is 0.0185 +- 0.0040 cycles after the eclipse line; Gaia's e and omega
  predict 0.0120 +- 0.0066, so the TESS line holds back to 2017 within +2.2 +- 2.6 h. No visit is inside +-4.8 h of an
  eclipse; those at +5.3 h (2015.38) and -5.4, +4.8 h (2019.83) show no deficit (+0.9, +0.7, +1.0 ppt).

## Geometry (geometry.py)
Assumed M1 = 1.3 Msun: f(m) = 0.1115 Msun gives m2 >= 0.785 Msun, a = 31.05 Rsun (M1 1.0-2.0: m2 0.68-1.00, a 28.9-35.1).
r1 = R1/a = 0.1646 +- 0.003 from the wave (A2 = 1.37 q r1^3), R1 = 5.1 Rsun (4.6-6.1 over the mass range).
The eclipse is at Gaia's conjunction B (true anomaly +23 deg, primary in front): the companion is the eclipsed star.
Model: uniform companion disc behind the primary's disc; delta = projected separation at conjunction / a; shared r1, r2,
L2; one delta per sector; a mid-time and quadratic baseline per eclipse. The curves do not fix the companion's size
(chi2 1664.2-1661.3 for r2 0.015-0.065, 1660 dof); adopted r2 = 0.025 (0.78 Rsun, a 0.8 Msun dwarf), L2 = 1.98 +- 0.2%.

| sector | year | delta | err | cos i | i deg | share of companion hidden | model depth ppt | model T14 h |
|---|---|---|---|---|---|---|---|---|
| 36 | 2021.21 | 0.1676 | 0.0016 | 0.1854 | 79.32 | 0.41 | 8.1 | 8.5 |
| 63 | 2023.23 | 0.1726 | 0.0014 | 0.1909 | 78.99 | 0.29 | 5.7 | 7.6 |
| 100 | 2026.11 | 0.1782 | 0.0011 | 0.1971 | 78.63 | 0.16 | 3.2 | 6.2 |

delta rises 0.00214 +- 0.00044 per yr (held at the sector-36 value: chi2 61 for 2). Other r2 shift all deltas together
(r2 0.015: 0.158-0.169; 0.05: 0.195-0.204); the rise (0.009-0.011) and the durations stay. Contact is at delta =
r1 + r2 = 0.1896. At conjunction A delta is 1.21 times larger (0.203-0.215): no eclipse there, as observed.

- Inclination reading: cos i 0.1854 -> 0.1971 at fixed e, omega; no timing signature of its own.
- Apsidal reading: fixed cos i, omega 293 -> 322 -> 343 deg (10 deg/yr, U = 35 yr; 7.7 deg/yr if e = 0.157), or backwards
  247 -> 218 -> 197 deg (3.3 sigma from Gaia's omega in 2017). Mid-sector times bend by +1.7 or -1.7 h (measured -0.26
  +- 0.30 h); eclipse period 0.0020-0.0025 d off the sidereal one; eclipse 6% longer at equal delta (not measurable).
  Depth against duration cannot separate the readings; the times do. Tidal and relativistic apsidal periods here are a
  thousand years or more; a coplanar third body giving 10 deg/yr (P2 about 0.5 yr) would swing the times by 35-60 min.

## Third body (nbody.py: rebound, 24,000 random outer orbits on a P2 x m3 x e2 grid; nbody-grid.csv, nbody-kept.csv)
Analytic: |di/dt| <= (3 pi/2)(m3/Mtot)(P1/P2^2)(1-e2^2)^-1.5 sin(2 i_m)/2 with 0.0024 rad/yr gives P2 <= 1.8, 2.7,
3.5 yr for m3 = 0.2, 0.5, 1.0 Msun (e2 = 0; 14% longer at e2 = 0.4). Fit terms (12): delta at sectors 63 and 100, six
times after a line, the Gaia wave tie, five Gaia visits. No third body: chi2 66.7. Best runs 4.2-6; 538 runs below 10:

| m3 Msun | P2 of runs with chi2 < 10 | centre-of-mass K of the pair (sin i2 = 1) | light-time semi-amplitude |
|---|---|---|---|
| 0.2 | 0.5-2 yr (most 1-2) | 2.7-4.3 km/s | 0.6-1.5 min |
| 0.5 | 0.75-3 yr (4 yr marginal) | 5.5-8.7 km/s | 1.8-5.6 min |
| 1.0 | 0.75-4 yr | 8.9-15.5 km/s | 3.2-9.9 min |

P2 = 0.3 yr fails on the times (chi2 > 400; one retrograde run at 16.5); P2 >= 6 yr fails for m3 <= 1 Msun (chi2 >= 19).
Mutual inclination 27-156 deg (5-95%; 5% within 20 deg of coplanar). Orientation and phase are not determined: a family,
not a solution. No run reproduces Gaia's period (TESS minus Gaia +0.00342 d, 3.6 sigma; largest 0.0012 d): with the wave
tie this points to an underestimated Gaia period error.

## Status
| claim | status |
|---|---|
| eclipse on the star, at conjunction B only | solid |
| fading: 8.7 -> 6.3 -> 3.6 ppt (first round 8.2 -> 5.8 -> 2.6) | solid |
| shortening: 10.3 -> 9.4 -> 7.3 h full width (first round 9.0 -> 7 -> 5.5) | tentative (2 sigma alone; fits the model) |
| companion hidden by the limb of a 5 Rsun primary; 3.7 ppt ellipsoidal wave | solid (which star is in front rests on Gaia's omega) |
| timing variations (first round: 10 min rms) | not detected; the scatter is noise |
| the cause is an inclination change, not apsidal motion | solid against apsidal motion alone (4.7-6.5 sigma); a mix is open |
| third body with P2 0.5-4 yr | tentative (indirect) |
| Gaia period 3.6 sigma short | open |
| end of eclipses | 2031.4 (2030.1-2033.3) for a straight line in delta; half the runs still eclipse (> 0.3 ppt) in 2031 |

## Predictions (predictions.csv; barycentric times, error of the line; a third body adds -16 to +24 min)
| cycle | BTJD | UTC barycentric / at Earth | depth ppt, line | depth ppt, runs 5-50-95% | T14 h |
|---|---|---|---|---|---|
| 99 | 4395.3473 +- 0.009 | 2026-12-20 20:18 / 20:18 | 2.4 (1.8-3.1) | | 5.7 |
| 100 | 4409.2247 +- 0.009 | 2027-01-03 17:22 / 17:19 | 2.4 (1.8-3.1) | 1.4 - 2.7 - 3.9 | 5.7 (4.7-6.7) |
| 101 | 4423.1020 +- 0.009 | 2027-01-17 14:25 / 14:21 | 2.4 (1.8-3.1) | 1.3 - 2.7 - 3.9 | 5.6 |
| 127 | 4783.914 +- 0.011 | 2028-01-13 09:54 | 1.6 (1.0-2.4) | 0.6 - 1.9 - 3.3 | 5.0 |
| 153 | 5144.725 +- 0.013 | 2029-01-08 05:23 | 1.0 (0.3-1.8) | 0.1 - 1.3 - 2.8 | 4.2 |
| 180 | 5519.415 +- 0.015 | 2030-01-17 21:55 | 0.4 (0-1.2) | 0.0 - 0.7 - 2.2 | 3.1 |
| 206 | 5880.226 +- 0.017 | 2031-01-13 17:24 | 0.05 (0-0.7) | 0.0 - 0.3 - 2.1 | 1.6 |

- Ground photometry: a 2.4 ppt, 5.7 h dip on a G = 12.8 star needs about 1 ppt per half hour held flat for 8-9 h: hard
  from one site (the dip is as long as a night; airmass trends look the same). The neighbour 74 arcsec away is the
  comparison star. A detection shows the fade continuing but cannot separate the third-body families.
- Radial velocities are the better test: the pair's centre of mass should move by 3-15 km/s over 0.5-4 yr under a
  43 km/s orbit: Gaia DR4 epoch velocities (residuals of the SB1 fit), a few new spectra per season, Gaia's astrometric excess.
- Conjunction A stays dark while the plane tilts this way (delta there 0.215, growing). TESS visits so far 2021-03, 2023-03, 2026-02; next not known.

## Degeneracies and limits
- r2 and L2 trade off completely: cos i is known to +-0.02 in absolute terms, its change to 20%. r1 rests on the
  ellipsoidal amplitude and q; M1 is assumed (no Teff, parallax or TIC radius was reachable). Three geometry epochs and
  six times cannot fix the outer orbit; e2 > 0.4 and m3 > 1 Msun were not searched. If Gaia's omega were 180 deg off,
  the eclipse would be the companion crossing the primary's limb; delta(t) barely changes.

## Files (scripts run in this order from the repository root)
measure.py (events, events-variants, injection, scan .csv; lightcurves.csv.gz), checks.py (checks.json), gaia_visits.py
(gaia-wave.json, gaia-visits-near-eclipse.csv), geometry.py (geometry.json, geometry-by-epoch.csv, timing.csv), nbody.py
(nbody-grid.csv, nbody-kept.csv), predictions.py (predictions.csv), coverage.txt.

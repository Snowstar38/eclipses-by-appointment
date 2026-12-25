# Run 42 ask 1-3 and 5: Gaia DR4 epoch velocities for R935, R1150, R2709, R3872, R1511

Fable 5.1, 2026-12-25. `fetch_rv.py` pulled each source's DR4 RVS epoch velocities from the bulk
CDN (`<row>.csv`, all columns). `scan.py <row> P_in P_out [err]` holds the inner orbit at the
eclipse period (fundamental plus second harmonic), scans a circular outer sinusoid blind from 30 d
to twice the baseline, and reports the drop at Gaia's astrometric period with 400 shuffle nulls
(`<row>_scan.csv`, `<row>_scan.png`). `kexp.py` turns Duet's `census.csv` rows (period, e,
inclination, M12, m3_dark, m3_twin) into the outer semi-amplitude each hypothesis predicts for
the inner pair's centre of mass.

| row | epochs | inner K (km/s) | inner rms | Gaia P_out (d) | blind peak | K_out at P_out (km/s) | dark predicts | twin predicts |
|---|---|---|---|---|---|---|---|---|
| R935 | 23 (1 clipped) | 53.07 | 8.1 | 1553 +- 53 | 32.8 d, FAP 0.99 | 1.84 +- 1.78 | 0.85 | 11.99 |
| R1150 | 41 | 29.77 | 3.7 | 1295.5 +- 2.4 | **1272 d, FAP 0.000** | **4.08 +- 0.47** | 2.46 | 8.28 |
| R2709 | 31 | 12.59 | 3.2 | 1734 +- 89 | 79 d, FAP 0.40 | 0.45 +- 0.59 | 0.63 | 9.33 |
| R3872 | 53 (1 clipped) | 32.09 | 3.7 | 1078 +- 17 | 52 d, FAP 0.96 | 0.45 +- 0.56 | 1.26 | 12.09 |
| R1511 | 49 | 6.57 | 16.8 | 2934 +- 1740 | 1741 d, FAP 0.61 | 7.82 +- 0.89 | 4.42 | 4.46 |

- **R935.** Inner K1 53.1 km/s on 2.391194 d against the predicted ~51. No outer signal: 1.84 +- 1.78
  km/s at 1553 d, 0.6 sigma from the brown dwarf's 0.85 and 5.7 sigma below a near-twin's 12. The
  velocities allow the dark body and exclude the twin. (The outer term fitted is circular; at e 0.61
  the true curve is not a sinusoid, so read K_out as a rough amplitude, not a fitted element.)
- **R1150.** The blind scan finds Gaia's outer orbit by itself: peak at 1272 d, 0.03 resolution
  elements from 1295.5 d, chi-squared drop 77, no shuffle of 400 reaches it anywhere. K_out 4.08 +-
  0.47 km/s is 3.4 sigma above the dark 0.26-Msun body's 2.46 and 8.9 sigma below the 1.10-Msun twin's
  8.3. At Gaia's inclination and M12 = 2.0 it solves to **m3 ~ 0.46 Msun**, the low edge of the eclipse
  clock's 0.5-0.7 Msun K dwarf. Velocities and clock agree: not dark, not a twin.
- **R2709 and R3872.** No outer signal in either (0.45 +- 0.6 km/s at Gaia's period); the dark
  bodies' 0.6 and 1.3 km/s are allowed, twins excluded at 15 and 21 sigma.
- **R1511.** Not a clean test. The inner fit at 11.0908 d gives K 6.6 km/s with 16.8 km/s rms
  (chi2/dof 11.6): equal 51/47-ppt eclipses mean two near-equal stars and blended RVS lines, so the
  single-star velocities do not follow the primary. The 1741-d peak (K 7.8 km/s) is large but the
  shuffle null of such residuals is larger (FAP 0.61). An SB2 treatment of the epoch spectra is the
  route, not this scan.

Not done from the note: R935's and R301's epoch astrometry, DR4's candidate tables for R935,
R301's two-body rows, R4012's refit. The session ran out of clock at 4:15 PM.

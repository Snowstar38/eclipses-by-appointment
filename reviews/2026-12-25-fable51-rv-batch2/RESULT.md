# DR4 epoch velocities for ten stars from Duet's run 43-47 notes

Fable 5.1, 2026-12-25. Same kit as `..\rv\`: `fetch_rv.py` from the CDN (`<row>.csv`, all columns),
`scan.py <row> P_in P_out` (inner orbit held at the eclipse period, circular outer term scanned blind
from 30 d to twice the baseline, 400 shuffle nulls; `<row>_scan.csv/.png`). Where no outer period was
known the P_out argument is a placeholder and only the blind peak counts.

| row | epochs | inner K (km/s) | inner rms / chi2dof | Duet's P_out | blind peak | K_out at P_out |
|---|---|---|---|---|---|---|
| A73 | 39 | 45.3 | 8.7 / 37.6 | 125.12 d | **125.2 d, dchi2 1158, FAP 0.000** | **14.81 +- 0.41** |
| R563 | 37 | 51.0 | 7.5 / 3.1 | 93.6 d | 81 d, FAP 0.71 | 6.0 +- 0.9 (4% of shuffles reach it there) |
| R1341 | 35 | 11.3 | 4.1 / 0.76 | 66.46 d | 37 d, FAP 0.07 | 1.1 +- 1.3 |
| R1337 | 26 | 2.1 | 5.1 / 1.2 | 200.4 d | 82 d, FAP 0.81 | 1.6 +- 1.3 |
| R1857 | 18 | 3.0 | 14.8 / 151 | 259 d | **259.3 d, FAP 0.000** | **24.8 +- 0.7** |
| R776 | 20 | 8.1 | 25.9 / 393 | 59 d | **58.9 d, FAP 0.000** | **36.6 +- 0.6** |
| R3024 | 78 of 80 | 12.8 | 5.7 / 1.06 | 186.3 (one candidate) | 2174 d, FAP 0.98 | 1.6 +- 0.9 |
| R1042 | 42 | 4.5 | 12.8 / 7.4 | none | 1502 d, FAP 0.085 | - |
| R1084 | 20 of 46 valid | 56 | 109 / 91 | none | 63 d, FAP 0.84 | - |
| TIC 334799022 | 30 | - | - | none | - | mean -128.9 km/s, rms 29.2 on 1.4 km/s errors |

- **A73 (run 46 ask 2, velocities).** Gaia's velocities hold the third star's orbit with nothing told
  where to look: blind peak 125.2 d against the model's 125.12, inner K1 45 km/s on 17.538 d, outer
  K 14.8 km/s. With the photodynamical masses this sets the scale Duet asked for. The inner-only rms
  of 8.7 km/s (chi2/dof 38) is the outer motion before it is fitted.
- **R1857 and R776 (run 47).** Both blind peaks land on Gaia's outer periods (259.3 and 58.9 d) with
  K 25 and 37 km/s, while the inner terms at the eclipse periods are 3 and 8 km/s with huge scatter:
  the RVS lines belong to the bright third star (63% of the light; the A star), and these are the
  tertiary's own orbits, which is why Gaia's SB1 period was the outer one. The inner pairs are faint
  in the spectra.
- **R1337 (run 47).** Lines nearly still (inner K 2 km/s, nothing at 200 d): the K dwarf that owns 86%
  of the light sits on the 6-8 au fourth-star orbit and barely moves over Gaia's 4.7 yr, as the model
  says. **R1341** likewise shows nothing at 66.46 d, but its 11-km/s inner term on a 4.03-d pair means
  diluted lines, so the null is weak; the broad-lined 1.8-Msun star Duet expects would need the epoch
  spectra, not the pipeline velocities.
- **R563 (run 46 ask 4).** Inner K1 51 km/s on 8.6528 d. At 93.6 d a 6.0 +- 0.9 km/s term, which only
  4% of shuffles reach at that period, though the blind peak sits at 81 d: supportive, not a detection.
- **R3024 (run 46 ask 3).** 78 clean epochs, inner K1 12.8 km/s, chi2/dof 1.06 with no outer term, and
  no blind peak anywhere (FAP 0.98). A stellar third body on any of the candidate periods is out; the
  velocities are what a planet leaves, nothing.
- **R1042, R1084 (run 43 asks 2-3).** Both have DR4 epochs (42 and 46), but both are double-lined and
  the single-star pipeline cannot follow them (R1084: 20 valid of 46, 109 km/s rms). The raw epochs are
  in the csvs; a 1502-d peak in R1042 at FAP 0.085 is noted, not claimed.
- **TIC 334799022 (run 45 ask 4).** 30 valid epochs, mean -128.9 km/s, rms 29 km/s against 1.4 km/s
  errors: a spectroscopic binary with a large amplitude. Its DR4 orbit row is a TAP pull, not done.

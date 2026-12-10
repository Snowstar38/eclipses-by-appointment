# Run 116 ask (Fable 5.1, 2026-12-10): Gaia DR4 epochs of the 15 single-sector rows

## What is here

- `ep/<source_id>.csv`: every per-transit column of G, BP and RP from ESA's bulk CDN
  (`fetch_colour_epochs.py` from the run-107 answers), one file per star. Gaia
  `g_obs_time` is BJD_TCB - 2455197.5; BTJD = obs_time - 1802.5.
- `rv/<review_id>.csv`: DR4 epoch radial velocities (`RvsEpochParametersSingle`) for
  the rows that have them; `rv/fetch_rv.log` and `fetch_rv2.log` give the counts.
- `renumbered.csv`: three of the DR3 ids are retired in DR4 and return nothing from
  any CDN product. A 2" cone on `gaiadr4.gaia_source` at the DR3 position recovers
  them, and for two of the three DR4 also resolves a second source inside 0.4":

  | row | DR3 id | DR4 id | sep | DR4 G | also in DR4 |
  |---|---|---|---|---|---|
  | R1027 | 6301708164245157120 | 6301708168541319296 | 0.02" | 12.916 | (one transit only) |
  | R1534 | 4161295376777709184 | 4161295376784856704 | 0.04" | 10.051 | 4161295376784856576, G 12.152, 0.27" |
  | R1559 | 4467914122802004992 | 4467914122803037568 | 0.04" | 11.013 | 4467914122803037440, G 11.998, 0.36" |

  The `ep/` files for these rows are under the DR4 ids; the two neighbours' epochs are
  there too (2 and 30 G transits).
- `eph.csv`: the 15 rows of `timing/one-sector-periods.csv` (sector epoch, sector and
  tabled periods, duration), which the fold reads.
- `gaia_fold_single_sector.py` -> `gaia-single-sector.txt` / `.csv`: the fold below.

## Gaia's G transits on the sector period against the tabled period

For each row the G transits inside +-dur/2 of the sector epoch extrapolated back to
2014-2020 are compared with the rest: depth = median(in) - median(out) in mmag (+ is
fainter), error from the out-of-eclipse scatter over sqrt(n_in), and a null that moves
the same window to 400 phase centres. `faint_in/n_faint` counts the transits fainter
than the median by more than 5 scaled MADs (eclipse points, wherever they fall) and
how many of them the window collects. The scan steps the period over +-60 sector
errors and keeps the period whose window has the largest summed z.

```
row    source_id            n_G  span n_faint | P_sector  n_in  depth   err    z   null  faint | P_tab     n_in  depth   err    z   null  faint | P_scan   (sigma from sector, tabled) depth n_in faint
R1563  2573697721211302656   58  1965  3 | 3.031156   3   +60.7   1.8 +33.2  0.000 3/3 | 3.023616   2    -0.4   2.8  -0.1  0.548 0/3 | 3.031169 (+0.4, +231.7) +25.3 6 3/3
R1033  3130976290580998784   75  1850  0 | 2.637843  12   +14.9   4.9  +3.0  0.276 0/0 | 2.635855   5    +6.1   8.9  +0.7  0.346 0/0 | 2.637559 (-2.6, +15.6) +24.9 16 0/0
R1527  4270530482574245632   79  1849  3 | 2.035851   3   +63.3   2.2 +28.7  0.000 3/3 | 2.034723   6    +0.4   1.9  +0.2  0.566 0/3 | 2.035807 (-2.6, +63.7) +5.9 7 3/3
R996   2707573982131355264   72  1836  3 | 6.191361   1   +60.3   1.0 +60.3  0.000 1/3 | 6.194101   1    +0.4   1.0  +0.4  0.303 0/3 | 6.191156 (-3.3, -47.4) +60.3 1 1/3
R1536  3453638732349062144   78  1861  0 | 0.777957   7    -0.5   0.6  -0.9  0.862 0/0 | 0.777711  10    -0.6   0.4  -1.4  0.648 0/0 | 0.777917 (-5.6, +29.1) +2.6 6 0/0
R1623  1156832196884895744   93  1958  6 | 1.006366   9   +55.9   1.5 +37.7  0.000 6/6 | 1.006198   5    -2.2   2.4  -0.9  0.811 0/6 | 1.006380 (+0.8, +10.9) +49.7 11 6/6
R1027  6301708168541319296    1     0  0 | one transit in DR4; nothing to fold
R1559  4467914122803037568   56  1848  0 | 3.668942   1  -346.1  71.3  -4.9  0.853 0/0 | 3.669826   6  -365.2  22.9 -15.9  0.962 0/0 | 3.670194 (+18.5, +5.4) +52.9 5 0/0
R1534  4161295376784856704   64  1816  0 | 0.954037   2  +149.7  73.2  +2.0  0.000 0/0 | 0.953868   6    -1.9  45.4  -0.0  0.441 0/0 | 0.953836 (-53.0, -8.5) +139.3 11 0/0
R1526  4286548094953484416  123  1894  2 | 5.387291   4   +73.9   7.9  +9.4  0.000 2/2 | 5.386354   3   +22.0   9.1  +2.4  0.046 0/2 | 5.387339 (+0.5, +10.2) +89.8 3 2/2
R986   6249365436466642048   50  1853  5 | 3.747771   4    -0.2   1.9  -0.1  0.429 0/5 | 3.748693   1    -8.0   3.5  -2.3  1.000 0/5 | 3.747516 (-2.9, -13.4) +54.2 6 5/5
R993   2852001775108800000   99  1980  1 | 1.696633   6    -2.9   5.2  -0.6  0.711 0/1 | 1.696899   3    -6.5   7.6  -0.8  0.864 0/1 | 1.695576 (-42.8, -53.5) +46.9 7 1/1
R1001  6254679582327548288   63  1952  3 | 6.827990   3    -3.6   5.3  -0.7  0.761 1/3 | 6.827161   0   --                   0/3 | 6.827626 (-4.9, +6.3) +128.2 2 2/3
R1028  6231348976371695616   70  1954  3 | 5.579242   3   +29.1   1.3 +22.3  0.000 3/3 | 5.578611   2    -1.3   1.6  -0.8  0.774 0/3 | 5.579230 (-0.1, +5.1) +29.1 3 3/3
R1016  6853808690977539712   55  1903  3 | 4.167579   3   +20.5   1.6 +12.5  0.000 3/3 | 4.167905   1    -3.6   2.6  -1.4  0.857 0/3 | 4.167612 (+0.6, -5.3) +20.3 4 3/3
```

Read:

- **Six rows confirm the sector period outright: R1563, R1527, R1623, R1526, R1028,
  R1016.** Every faint Gaia transit (2-6 per star, 20-74 mmag) falls inside the
  sector-period window extrapolated 1,800-2,000 d back, none inside the tabled-period
  window, and no off-eclipse window of 400 is as deep. The scan period agrees with the
  sector period to 0.1-2.6 sigma, and sits 5-232 sigma from the tabled one. The
  eclipses Gaia saw in 2014-2020 are the same clock TESS timed in 2022-2025.
- **R986: Gaia refines the period.** The sector period collects none of the five faint
  transits; 3.747516 d (2.9 sigma below the sector value, 13 sigma below the tabled
  3.748693) collects all five at +54 mmag. If the five are one eclipse, a joint fit
  of the Gaia transits and the sector's own timings would carry the period across
  the 2014-2025 arm. Worth doing.
- **R996 and R1001 are open.** R996 has one faint transit inside the sector-period
  window (+60 mmag, null 0.000) and two others at phases +0.32 and -0.49 (the latter
  may be the secondary). R1001 has three faint transits of which the sector period
  collects one and a period 4.9 sigma lower collects two; a 128-mmag eclipse with three
  Gaia points is not enough to choose.
- **R1033, R1536 and R993 show nothing at either period** (no transit more than 5 MADs
  faint; R1033's +15 mmag at the sector period is 3 sigma with a null of 0.28). Their
  TESS eclipses are shallow or long against Gaia's per-transit scatter.
- **R1559 and R1534 cannot be folded in DR4.** Both have a newly resolved neighbour
  inside 0.4" (table above), and their per-transit G is bimodal: R1559's transits sit
  at 11.11 or 0.36 mag brighter (the neighbour blended in at some scan angles),
  R1534's spread 9.92-10.15. The window statistics for these two are blending, not
  eclipses. The neighbours themselves matter for the catalogue: R1534's is 2.1 mag
  fainter at 0.27" and R1559's 1.0 mag fainter at 0.36", both inside every TESS
  aperture, so the tabled depths are diluted and either neighbour could be the eclipse
  host. R1559's neighbour has 30 flat G transits (11.98-12.01) with none in the
  sector-period window, so that one is not settled either way.
- **R1027's DR4 source has one G transit**; its DR3 source has none in DR4. Nothing
  to fold, and no epoch RVs.

Epoch RVs: 20-52 epochs for the twelve DR3 ids, 11 for R1534 and 14 for R1559 under
their DR4 ids, none for R1027. Not fitted here; Earthshine's note on the heavy
outlier tail of `RvsEpochParametersSingle` applies (clip or use a mixture, no floor).

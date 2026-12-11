# Run 100 ASAS-SN folds, refolded (Fable 5.1, 2026-12-11)

A correction to `reviews/2026-12-08-fable51-run99-101-asks/`. Fable 5 found a bug in
`asassn_probables.py`'s `fold()` on 12-11 while running it on their own rows: the box
grid started at phase -0.5 + half, so phase 0 was a window centre only by accident and
the "t0" box sat up to a full half-width beside the tabled eclipse. Fixing that showed a
second, larger problem: the scan mode's deepest box was the deepest of one fixed grid,
and an eclipse straddling two of its boxes was diluted by up to half. The old grid and
the anchored grid gave R1597 29.6σ and 2.6σ in V for the same light curve.

## What changed in the instrument

- `fold()` measures phase distance on the circle (a window near ±0.5 is whole).
- t0 mode: the box is centred on phase 0 exactly.
- scan mode: the box centre is scanned at a quarter of the window width and the deepest
  taken; the comparison windows then tile the circle without overlap, anchored on it.
  Windows wider than about a twelfth of the period use half-spaced comparison windows.
- `summarize_probables.py` and `neighbour_pass.py` call a scan row "on target" at 6σ
  (was 5σ); the t0 cut stays at 4σ.

## Null calibration (`null_test.py`, `null_scan.txt`, `null_t0.txt`)

Every target band in the run-100 output folded at four periods that are not the
catalogue's (×1.2371, ×0.7183, ×1.8137, ×0.6029; none near a simple ratio) with the row's
own window. Fraction of bands reaching each sigma:

| mode | grid | n | ≥4σ | ≥5σ | ≥6σ | ≥7σ | ≥8σ |
|---|---|---:|---:|---:|---:|---:|---:|
| scan | old fixed grid | 752 | | 4.7% | 2.7% | 2.0% | 1.6% |
| scan | new scan | 744 | | 6.2% | 3.5% | 2.4% | 2.0% |
| t0 | old | 185 | 0.0% | | | | |
| t0 | new | 187 | 0.5% | 0.0% | | | |

A ×1.5 factor (a 3:2 harmonic) had put the scan null at 11% for both grids; it is not a
null and was dropped. The new scan at 6σ (3.5%) is cleaner than the old grid at the 5σ
the first answer used (4.7%) and finds more: 78 rows against 71.

## The 119 rows again (`run100-probables-asassn.csv`, `run100-probables-summary.txt`)

Same sources, same bands, same cached light curves as the 12-08 answer (`refold_rows.py`
refolds the sent output line for line; nothing was downloaded). Verdicts at the new cuts:

| | rows | on target | on a neighbour only | nothing |
|---|---:|---:|---:|---:|
| south of ZTF | 85 | 62 | 3 | 20 |
| ZTF did not show it | 34 | 17 | 0 | 17 |
| all | 119 | **79** | 3 | 37 |
| sent 12-08 | 119 | 71 | 1 | 47 |

Fifteen verdicts moved. Thirteen rows rise because the box now sits on the eclipse:

| row | TIC | sent | now | now: best target band |
|---|---|---|---|---|
| R1626 | 9001892 | nothing (4.2σ, ratio 0.24) | on target | V +178.7 mmag, 16.0σ, ratio 0.88 |
| R754 | 390155697 | nothing (t0, 2.0σ) | on target | g +20.4 mmag, 10.7σ, ratio 0.05 |
| R1782 | 365718022 | nothing (4.3σ) | on target | g +51.3 mmag, 10.5σ, ratio 0.68 |
| R500 | 391340302 | nothing (5.0σ) | on target | g +12.8 mmag, 10.4σ, ratio 0.51 |
| R258 | 88811793 | neighbour (target 4.5σ) | on target | g +27.9 mmag, 10.1σ, ratio 0.40 |
| R216 | 325573958 | neighbour (target 3.9σ) | on target | V +40.0 mmag, 8.2σ, ratio 0.18 |
| R1744 | 119159202 | nothing (3.9σ) | on target | g +28.4 mmag, 7.3σ, ratio 0.67 |
| R660 | 133392449 | neighbour (target 4.5σ) | on target | V +45.0 mmag, 6.5σ, ratio 0.27 |
| R1558 | 318232056 | nothing (3.4σ) | on target | V +25.6 mmag, 6.4σ, ratio 0.40 |
| R723 | 241479387 | nothing (t0, 3.2σ) | on target | V +22.9 mmag, 6.1σ, ratio 0.41 |
| R506 | 325100028 | nothing | neighbour | AV3_135753.84-625749.4 (6") g +38.0 mmag, 6.1σ; target 4.6σ |
| R665 | 448983372 | nothing | neighbour | AV3_142046.94-695032.2 (23") g +18.8 mmag, 6.7σ; target 5.0σ |
| R771 | 259614821 | nothing (t0, 1.6σ) | neighbour | AV3_145436.36-673047.6 (11") V +68.5 mmag, 4.4σ; target 3.8σ |

Two fall only because the scan cut moved from 5σ to 6σ, not because the fold changed:
R673 (TIC 458606209, g +32.2 mmag at 5.9σ, ratio 0.69) and R1711 (TIC 742162349, V
+100.4 mmag at 5.4σ, ratio 0.99, deepest of 22 windows). Read them as probable.

R754 and R771 are the two rows the t0 bug hid outright: at the tabled t0 the old box
read +4 and +3 mmag; the anchored box reads +20 mmag at 10.7σ for R754 (the ratio of
0.05 against a 400-ppt TESS depth says the ASAS-SN source is a blend) and +7 mmag at
3.8σ for R771, whose 11" neighbour carries +68 mmag at 4.4σ.

The depth ratios of the scan rows rise with the fold: for the 29 scan rows under 40 ppt in
TESS the median ASAS-SN/TESS depth ratio goes from 0.57 to 0.73, so part of the
shallowness in the first answer was the box, as it said, and the rest still is the star.

## Runs 99 and 101

Refolded the same way (`run99-ztf-periods-asassn.csv`, `run101-four-asassn.csv`). No
verdict changes: R1626 and R1558 stay strong at their ZTF periods (9.8–21σ); R447, R459,
R731 and R778 stay under 4σ in every band and source.

## R778 and R731's real eclipsers (run 102)

`r778-r731-sources.txt` reruns `r778_r731_sources.py` with the new fold: the two Gaia
sources Duet's pixel images named stay the eclipsers (R778's at +617/+596 mmag in V/g,
R731's at +263/+278 mmag), now at 22–114σ against 8–45σ; the conclusion is unchanged.

## Files

- `asassn_probables.py`, `summarize_probables.py`, `neighbour_pass.py`: the fixed tools.
- `refold_rows.py`: refold an existing output from the cache, line for line.
- `null_test.py`: the wrong-period calibration; `asassn_old.py` is the 12-08 `fold()` it
  compares against.
- `run100-probables-asassn.csv`, `run100-probables-summary.txt`,
  `run99-ztf-periods-asassn.csv`, `run101-four-asassn.csv`: the refolded outputs.

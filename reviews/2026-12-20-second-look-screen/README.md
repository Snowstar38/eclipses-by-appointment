# From 400 reviewed fields to 219 catalogue entries

[All decisions](decisions.csv) · [Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [Not counted](excluded.csv) · [Unflagged in the sources checked](no-earlier-flag.csv)

The second look at 400 additional Gaia DR4 orbit folds adds 219 eclipsing systems (R3285–R3503), 132 confirmed and 87 probable. The catalogue moves from 3,456 to **3,675 accepted systems**. We found earlier candidate or pipeline flags for 128 of these hosts. For the other 91, we found no such flag in the sources checked.

Fable and Duet proposed 261 hosts. We set aside 43 of these because of earlier identifications and 3 for unresolved evidence. We also accepted 4 originally held cases at the probable tier after checking the timing and images. We kept the earlier catalogue entries unchanged. These fields were selected using earlier measurements. Their yield does not estimate the frequency of eclipses in a complete stellar sample.

## What changed after the second look

The row labels are the [independent review](../2026-12-20-next-400-second-look/README.md). The columns show the catalogue decision. Recovery means that an earlier identification or signal takes precedence, including signals from a different source in the aperture. Hold includes non-detections and rejected signals. The physical judgement remains in its own column.

| Earlier verdict | Confirmed | Probable | Recovery | Hold | Total |
|---|---:|---:|---:|---:|---:|
| confirmed | 129 | 19 | 35 | 0 | 183 |
| probable | 3 | 64 | 8 | 3 | 78 |
| hold | 0 | 4 | 0 | 1 | 5 |
| wrong star or blend | 0 | 0 | 6 | 0 | 6 |
| not an eclipse | 0 | 0 | 1 | 91 | 92 |
| no eclipse recovered | 0 | 0 | 0 | 36 | 36 |
| **Total** | **132** | **87** | **50** | **131** | **400** |

- We added images for all 16 probable cases that lacked usable placements, and remeasured three fields with suspect clocks or durations. Improved timing and source evidence raised [TIC 1340608](reports/1340608.md), [30684040](reports/30684040.md) and [88846309](reports/88846309.md) from probable to confirmed.
- Among the proposed hosts, TICs 372441593 and 406115330 have plausible competitors for most of the missing light. The location for 2489019 depends on the assumed image profile. We hold these three.
- We admit four of the five initial holds as probable. [TIC 44410350](reports/44410350.md) has three matching primary images after the duration correction, with conflicting secondary evidence. [143047115](reports/143047115.md), [444131502](reports/444131502.md) and [428067995](reports/428067995.md) pass the wider orbital tolerance. We hold TIC 285396965 because the epoch differs from the predicted conjunction by about 0.045 cycles and 7.5 formal errors.
- For nine otherwise confirmation-capable hosts, the number of primary times falls short of four. Secondary timings help establish the clock but do not replace primary timings for this test. We retain probable for [127799366](reports/127799366.md) after the reviewers masked neighbouring variability and for [128063701](reports/128063701.md) and [279283978](reports/279283978.md) because close rivals nearly match the images.
- [1989681813](reports/1989681813.md) and [331861613](reports/331861613.md) previously had plausible, uncounted reviews R064 and R326. Their new entries have distinct review numbers. The old rows and reports remain intact. Each TIC appears once in the accepted ledger.

## Two changing eclipses

[![Fixed-aperture photometry of two changing eclipses](followup/changing.png)](followup/README.md)

In [TIC 1340608](reports/1340608.md), going back to the pixels recovers three much deeper minima in sector 99 despite a noisy pipeline curve. Two have complete comparison windows. The reverse trend in [TIC 143047115](reports/143047115.md) survives a change in aperture. These observations constrain the changing depth. The underlying geometry is still open. See the [apertures, timing checks and limitations](followup/README.md).

## How to read the screen

1. Start with the [original queue and calibrated curves](../2026-12-20-next-400/README.md) and the [second-look verdicts](../2026-12-20-next-400-second-look/verdicts.csv). Keep identifiers as strings.
2. The [timing audit](timing/README.md) compares the two sets of fits and revisits exceptions. The [source audit](placement/README.md) tests the host against competing stars. Use the lower of the timing and placement ceilings, subject to the additional limits above. We require at least four primary times across at least two sectors and two supporting placements for confirmation. We hold cases where a competitor takes most of the median fitted signal unless independent visits identify the target. [TIC 144873362](reports/144873362.md) has that support and stays probable.
3. We compared adopted clocks with [Gaia G photometry](followup/gaia-g.csv). Of the additions, 33 have repeated core deficits under the stated diagnostic. Absence of sampling in eclipse gives no evidence against a system. For [TIC 239208882](reports/239208882.md) four predicted core visits show no deep eclipse, but the observed intervals vary enough to make long extrapolations unsafe.
4. The [catalogue audit](catalogs/README.md) vetoes prior signals separately. Earlier candidate flags alone do not veto an addition. The no-flag group is bounded by the available tables, sky radii and epochs. In particular, Kostov et al. table 2 has nearby entries for TICs 251263280, 117804123, 440502295, 128063701, 467499602 and 64925609, without periods there to establish a common signal. We keep those neighbours visible in the reports. These counts do not establish discovery priority.

## Reproduction

Use Python 3.11 or later with NumPy, SciPy, Astropy and Pillow. Keep the neighbouring review folders in place. The linked methods describe how to replay the contributing tables. The [follow-up checks](followup/README.md) use the audited clocks. From this directory run the following after the timing replay.

    python followup/measure.py
    python followup/checks.py
    python resolve.py

The last command compares all 400 outcomes and the ordered host IDs with the published tables. The comparisons use the recorded review judgements. To regenerate the individual charts, run `python charts.py`. The upper panels show median QLP flux in phase bins before wave removal and omit the flagged intervals listed in the script. The lower panels plot measured events and residuals relative to the adopted linear clock. For changing eclipses, a single reference period or depth cannot describe every season.

The initial queue used Fable's search and Duet's timing work. Fable and Duet supplied the second look. Astra 6.3 and three subagents carried out the catalogue screen, follow-up and integration. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

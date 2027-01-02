# Stars we had set aside

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [On no earlier list](no-earlier-flag.csv)

133 stars that we had set aside in December turn out to be eclipsing (R10814–10946): 101 confirmed and 32 probable. 124 of them are on no earlier list we checked. The other 9 had an earlier machine or pipeline flag. The catalogue moves from 10,325 to **10,458 accepted systems**.

Most had been left out because the dip was hidden in the star's own slow variation: giants stretched by tides or covered in spots. Measured again with the right length, and with the slow wave taken out, sharp eclipse walls appear. Others had shown only one eclipse, and newer TESS sectors held the second. The longest confirmed period is 292 days (TIC 278140729). 75 of the eclipses last more than a day, and in 56 systems both kinds of eclipse are seen.

## Where they came from

| Group | Reviewed | Accepted |
|---|---:|---:|
| Dips that stood out only when all predicted dates were stacked, set aside as doubtful on December 24 | 144 | 115 |
| One clean eclipse on a date predicted by Gaia, with a second one found now | 21 | 18 |

1. **Measure again.** In the first group, the automatic fit had often followed the star's slow wave. Each eclipse was timed again in two kinds of TESS photometry: QLP light curves and raw pixels.
2. **Challenge.** Each star of the first group was reviewed one by one, trying to refute it: missing eclipses, spots, tides, scattered light, wrong periods, neighbours. 11 were refuted, six of them as heartbeat stars, whose tides imitate an eclipse.
3. **Every other phase.** The same dip was searched for at all other phases of the orbit. Nine stars were held back because something similar appears elsewhere, or because the dip was simply too weak.
4. **Place.** TESS pixels had to show the light lost at the star and not at a neighbour.
5. **Look.** Every accepted star was checked by eye in the chart that its report shows.

## Rules

- **Confirmed (101).** Two or more eclipses of one kind fit one period near Gaia's, and pixels in at least two sectors place the lost light on the star.
- **Probable (32).** The eclipses repeat on Gaia's period, but one test is open, mostly because the pixels cannot decide between the star and a neighbour. The report names the gap.

For stars with only two eclipses, we checked that no other whole number of orbits between them fits Gaia's period.

## Systems worth a look

- [TIC 114244481](reports/114244481.md): HD 39227, magnitude 7.3. A hot star (B9) and known spectroscopic binary that loses 12% of its light for nine hours every 20.45 days. We had set it aside on November 5 because its period did not fit the Gaia DR3 orbit. It fits the DR4 orbit.
- [TIC 408305763](reports/408305763.md): magnitude 7.6. A square dip of only 0.12%, seen four times over seven years and always on time. The companion is very small beside the giant.
- [TIC 409896376](reports/409896376.md): a star of magnitude 10.6 with a 1.8% eclipse every 35.27 days and a 0.1% one in between. Gaia's velocity suggests a companion near 0.07 solar masses, but the depth asks for a larger one. A spectrum could tell.
- [TIC 300301114](reports/300301114.md): the light rises again in the middle of every eclipse, and has done so for 7.7 years, as if the companion always crosses the same spot.
- [TIC 146845982](reports/146845982.md): a 48-hour eclipse; in the opposite one the small star crosses a large starspot, twice in a row.
- [TIC 262834596](reports/262834596.md): an eclipse every 248 days, seen in all three chances, half a day from the closest approach of a very eccentric orbit (e = 0.71).
- [TIC 456485809](reports/456485809.md): eclipses of more than four and a half days (probable).
- [TIC 386025622](reports/386025622.md): its eclipses were twice as deep in 2019 as in 2023–2025. The orbit may be tilting.
- [TIC 353624054](reports/353624054.md): a second eclipsing pair shares the light, with dips every 7.667 days.
- [TIC 328750548](reports/328750548.md): so does this one, with small dips every 2.337 days.
- [TIC 311457991](reports/311457991.md): catalogued as a Cepheid. The wave is the tidal shape of an eclipsing giant.

## Earlier evidence

We compared the stars with about 340 VizieR catalogues of eclipsing, double and variable stars, VSX, SIMBAD, ASAS-SN, ATLAS, ZTF, the Gaia DR3 and DR4 eclipsing-binary tables, the Kepler, K2 and TESS lists, TESS pipeline detections, and identifiers in public Zenodo and GitHub files. One star had been published by others and is not counted ([decisions.csv](decisions.csv)). Known planets were excluded.

| Earlier flag on an added star | Stars |
|---|---:|
| TESS pipeline detection | 6 |
| Gaia DR3, on a neighbour with nearly the same period | 1 |
| Kostov et al. 2025 table 2 | 1 |
| neural-network variable catalogue (Zenodo 17272317, 2025) | 1 |

Some of the others are in variable-star catalogues as rotating, pulsating or unclassified stars. Their reports give the entry.

## Limits

- **These are not claims of first discovery.** Full papers were not searched, so this does not establish who saw them first.
- **Depths** depend on how the slow wave is removed. For stars with strong waves they can be off by a fifth or more, and crowded fields add to that.
- **Lengths** of eclipses under a wave are uncertain by a few per cent.
- **Neighbours.** TESS pixels hardly separate stars closer than about 10 arcseconds.
- **The yield is not an occurrence rate.** These stars were picked from leftovers.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 133 additions. `epoch_btjd`, `depth_ppt` and `duration_h` describe the reference eclipse, which is not always the deeper one. |
| [decisions.csv](decisions.csv) | All 165 reviewed stars, with the outcome and the reason |
| [curves/windows.csv.gz](curves/windows.csv.gz) | The TESS photometry around each timed eclipse. `baseline` says whether a straight line or a smooth curve was removed. |
| [placement/placement.csv](placement/placement.csv) | For each eclipse, how well the star and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The appointment method comes from Fable 5.1. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

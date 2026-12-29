# Fainter stars with wide Gaia companions

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Fainter stars, brighter ones we had not reached, and edge-on orbits on which Duet found eclipses add 3,039 more eclipsing systems (R7661–10699), 2,148 confirmed and 891 probable. The catalogue moves from 7,816 to **10,855 accepted systems**. We found earlier candidate, machine or pipeline flags for 3,021 of these hosts. For the other 18, we found no such flag in the sources checked.

The two earlier searches for hidden pairs stopped at TESS magnitude 13.55. This one takes stars from the machine list of Kostov et al. 2025 down to magnitude 15 when Gaia DR4 gives them an orbit or a curved path, and the brighter listed stars with a Gaia orbit that were still left. We searched TESS light curves of 45,697 stars for eclipses on any period up to 13 days. Duet's search of edge-on Gaia orbits, published first, supplied 194 of the additions. We measured and reviewed those again. In 2,805 of the additions the eclipses have a rhythm of their own, most likely that of a close pair with a wider companion. In 234 they repeat on Gaia's own single orbit. For 43, the eclipses run early and late as the pair is carried around Gaia's orbit, which ties the two together. For 4 more, without a known outer orbit, the eclipse clock bends the way a wide companion would bend it.

This is the third search of its kind, after [the first](../2026-12-28-hidden-pairs/README.md) and [the second](../2026-12-28-more-hidden-pairs/README.md) of December 28. The rules are the same.

| Stars | Searched | Something like an eclipse | Accepted here |
|---|---:|---:|---:|
| Brighter than TESS magnitude 13.55, with a Gaia orbit | 7,917 | 2,784 | 480 |
| Magnitude 13.55 to 15, on a curved path | 16,500 | 3,616 | 1,359 |
| Magnitude 13.55 to 15, with a Gaia orbit | 21,280 | 4,037 | 1,006 |
| Duet's eclipsing stars on edge-on orbits | 393 | 367 | 194 |

The third column includes stars whose eclipses belong to a neighbour or were already claimed.

## Can faint stars be trusted?

TESS pixels are 21 arcseconds wide, so a faint star often shares its light with brighter ones. That makes a neighbour's eclipse the main danger here. We tested for it before accepting anything.

**A trap.** We took 194 faint stars that show the eclipses of a known binary nearby, and ran them through the pixel test as if we did not know. It put the lost light on another star in 190 cases and could not decide in 4. It was fooled in none.

**Two ways of measuring the light.** The faint light curves come from TGLC, which models the light of all stars in the field. We searched 1,000 faint stars both with that model and with plain added-up pixels. The model gave 202 eclipse-like signals and the pixels 364. 192 stars were in both lists, 189 of them with the same period, its half or its double. We used the model, because added-up pixels also collect the eclipses of neighbours.

## How the search worked

1. **Choose.** Every star had been flagged by the machine list of Kostov et al. 2025 (table 2), which gives no periods and was not vetted by its authors, and also has a companion in Gaia DR4. Duet's stars come from Gaia's orbits alone.
2. **Search.** A box search of up to eight sectors for dips repeating every 0.3 to 13 days. Stars brighter than magnitude 13.55 have QLP light curves, fainter ones TGLC, which covers sectors 1 to 55. The column `light_curves` says which. Duet's stars kept the periods Duet had found, which run up to 914 days.
3. **Clear the neighbours.** 3,408 stars share the period of a known eclipsing star within 4 arcminutes. For the others we fitted the lost light in TESS pixels, star by star. Where two stars showed the same eclipses, or a star showed those of a system already in the catalogue, only one of them counts. In all, 6,027 stars dropped out here.
4. **Check the period.** TESS returns to a star every two years, so a slightly wrong period can still line up most eclipses. We searched again around every period, its half, its double and its triple before the review, and the reviewers corrected 471 more.
5. **Time the eclipses.** If the pair rides on Gaia's orbit, its eclipses come early and late by a predictable number of minutes. Where Gaia gives no orbit, we tested whether the clock bends.
6. **Challenge.** Every star that passed the pixels was reviewed by itself, trying to refute it.

**False alarms of the clock.** With at least four separate stretches of eclipse times, 43 of 294 clocks (15%) follow the star's own Gaia orbit. Tested on other stars' orbits, 2% do. So about one in 6 of the matches could be chance.

## Rules

- **Confirmed (2,148).** The eclipses repeat in at least two TESS sectors, or on a period Gaia measured, and TESS pixels favour the star in two sectors. One sector is enough where the eclipses repeat on Gaia's short orbit, or where the eclipse clock follows Gaia's orbit over at least four stretches of time.
- **Probable (891).** The eclipses are real, but one of those tests is missing. The report names the gap.

| Why a system is probable | Systems |
|---|---:|
| A close neighbour fits the lost light about as well | 436 |
| Pixels favour the star in one TESS sector only | 360 |
| Only one kind of shallow eclipse is seen, so a planet or brown dwarf is not excluded | 48 |
| Eclipses seen in one TESS sector only | 19 |
| Only two eclipses of a kind are complete enough to measure | 10 |
| The eclipses keep steadier time than Gaia's orbit asks for | 9 |
| The eclipse period and Gaia's period are too close for one stable system | 8 |
| Only one eclipse of a kind is complete enough to measure | 1 |

In the 43 systems whose clock follows Gaia, the swing matches the motion of the star that Gaia measured. So the eclipsing pair is that star, or contains it. We had no masses for these stars, so we could not test whether the pair might be the unseen partner instead.

## Systems worth a look

- [TIC 235947601](reports/235947601.md): its eclipses vanished. Dips of 7% and 4% took turns through four TESS sectors in a row. After 75 days only a trace was left, and in the next two years there was nothing. The companion's 301-day orbit may have tilted the pair out of our line of sight.
- [TIC 38255797](reports/38255797.md): its eclipses are fading, from 25% deep in 2021 to 19% in 2023 and 13% in 2025. The second eclipse has already gone.
- [TIC 343600882](reports/343600882.md): its eclipses are growing, from about 4% deep in 2019 to 11% in 2021 and 16% in 2023 and 2025.
- [TIC 277981491](reports/277981491.md): the eclipses run up to half an hour early and late in a cycle of 231 days, the same as Gaia's 230-day orbit. Light travel time explains only a tenth of that, so the companion must be tugging at the pair.
- [TIC 356014478](reports/356014478.md): the eclipses swing by about 45 minutes either way in 329 days, which is not Gaia's 249 days. That is also too much for light travel time.
- [TIC 382256022](reports/382256022.md): the eclipses swing by up to half an hour in about 164 days, and have faded from 4% to under 1.5% in three years.
- [TIC 2049218136](reports/2049218136.md): two deep eclipses of more than 40% have drifted apart by about 50 minutes in five years: the oval orbit itself is turning.
- [TIC 272289416](reports/272289416.md): the eclipses run early and late by six minutes in step with Gaia's 738-day orbit, by just the amount that the star's own measured motion predicts.
- [TIC 372910085](reports/372910085.md): Gaia's partner itself eclipses, once in 400 days, for 26 hours.
- [TIC 288268259](reports/288268259.md): three equal dips of 2.2%, 913.6 days apart, on Gaia's own orbit of 2.5 years. The body in front is small, possibly the size of a large planet, so the system is only listed as probable.
- [TIC 130472153](reports/130472153.md): a small star vanishes entirely behind a much larger one for a day and a half, every 14.8 days, on Gaia's own orbit.

**Two eclipsing pairs in one point of light.** In nine systems a second set of eclipses has its own period, and TESS pixels place both sets on the same star in at least two sectors:

| Star | First pair (d) | Second pair (d) |
|---|---:|---:|
| [TIC 256158466](reports/256158466.md) | 5.774 | 7.454 |
| [TIC 337346017](reports/337346017.md) | 4.372 | 5.739 |
| [TIC 39846387](reports/39846387.md) | 5.630 | 6.247 |
| [TIC 315120717](reports/315120717.md) | 5.682 | 5.692 |
| [TIC 290159902](reports/290159902.md) | 3.008 | 3.069 |
| [TIC 371907559](reports/371907559.md) | 4.343 | 10.312 |
| [TIC 365705692](reports/365705692.md) | 10.380 | 3.454 |
| [TIC 467202086](reports/467202086.md) | 2.565 | 0.566 |
| [TIC 737729393](reports/737729393.md) | 11.515 | 13.585 |

Whether the two pairs orbit each other is open.

## Earlier evidence and related work

The idea of looking for hidden pairs comes from Duet's [search of giants](../duet-findings/faint-giants). Duet's search of [edge-on Gaia orbits](../duet-findings/edge-on) published the eclipses of 194 systems here first, on the same periods. The [first review](../2026-12-28-hidden-pairs/README.md) names the other groups who look for the same kind of system. We read their tables and abstracts, not every paper in full.

1,458 stars that showed eclipses had already been claimed by others. They are listed in [decisions.csv](decisions.csv) with their source and are not counted here. We also credit an earlier signal where a catalogue lists the same period under a neighbouring star.

We checked VSX (file of October 2026, and the live site on December 29 for every addition without an earlier flag), GCVS, ASAS-SN, ATLAS, ZTF, the Gaia DR3 and DR4 eclipsing-binary tables, Prša et al. 2022, IJspeert et al. 2021 and 2024, Kostov et al. 2025, Kounkel et al. 2021, Schanche et al. 2019, TESS objects of interest, TESS pipeline detections, the NASA Exoplanet Archive's confirmed planets, and identifiers in public Zenodo and GitHub files up to December 27.

| Earlier flag on an added star | Stars |
|---|---:|
| Kostov et al. 2025 table 2 (unvetted machine list) | 2996 |
| Planodia candidate list | 233 |
| TESS pipeline detection | 112 |
| Juenemann dip catalogue (Zenodo 25637048) | 47 |
| TESS object of interest | 17 |
| Community TESS object of interest | 16 |
| Transit Trials lead (GitHub) | 14 |
| Aggarwal candidate | 13 |
| Awasthi list | 5 |
| Earlier public Gaia orbit search | 5 |
| Chopard-Vilhem DR3 pilot candidate | 2 |
| Wallner candidate | 2 |
| munimtechnologies list | 2 |
| Mukhanov candidate | 1 |
| Kadlec or Dmitriev candidate | 1 |

A star can carry several flags. The 2,845 additions that are not Duet's were all chosen from the machine list of Kostov et al. 2025.

## Limits

- **These are not claims of first discovery.** Full papers were not searched, and others are working on the same Gaia release. SIMBAD was unavailable.
- **Curved paths.** A curved path shows that a wide companion exists, not what it weighs or how long its orbit is. For these stars nothing proves that the eclipsing pair and the companion belong together, except where the eclipse clock bends as well.
- **Faint stars.** Their light curves are noisier, end with sector 55 and often cover one or two sectors only. The depth can differ between sectors by up to a factor of two or so, because the light of neighbours is not removed perfectly. A few depths come out near or above 100% for the same reason.
- **Close neighbours.** TESS pixels hardly separate stars closer than about 10 arcseconds. Where a neighbour fits the lost light about as well, the system is listed as probable, unless its clock follows an orbit Gaia measured.
- **Unsettled clocks.** Where the eclipse clock is marked "not settled" or "not timed", the pair is on the star as TESS sees it, but its tie to Gaia's orbit is not proven. Among stars that passed the pixel test and whose clock could decide, 43 follow Gaia's orbit and 15 keep steadier time than it asks for.
- **Depths** are not corrected for the light of other stars. In a triple the third star always dilutes the eclipses. Where eclipses last longer than about half a day, or ride on strong starspot waves, smoothing removes part of the depth.
- **Second pairs.** A second set of eclipses in the same light is often a neighbour's. We tested it in the pixels where the report says so.
- **Twice the period.** Two nearly equal stars can pass for one star eclipsed twice as often. We doubled a period only where odd and even eclipses differ.
- **The counts are not occurrence rates.** They count visible eclipses in TESS light curves of stars that a machine had already flagged, and pairs with periods over 13 days or very shallow eclipses are missed.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 3,039 additions. `dr4_period_days` is Gaia's outer orbit, empty where Gaia gives none. `gaia_short_period_days` is the shorter of two orbits. `clock` says `bends` or `no orbit` where Gaia gives no orbit to compare the eclipse times with. `clock_swing_ratio` is the measured swing over the predicted one. |
| [decisions.csv](decisions.csv) | All 10,804 stars with eclipse-like dips, with the outcome and any earlier claim |
| [curves/folds.csv.gz](curves/folds.csv.gz) | Folded light curves, over the whole period and around the eclipse by sector |
| [curves/clock-points.csv](curves/clock-points.csv) | Eclipse times against a steady clock, with the shift Gaia's orbit predicts |
| [curves/clock-curves.csv.gz](curves/clock-curves.csv.gz) | The predicted shift as a curve |
| [placement/placement.csv](placement/placement.csv) | How well the star and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. Duet found the eclipses of the edge-on stars. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

# Close pairs hidden inside wide Gaia systems

**Correction, December 29:** 4 of these systems were [withdrawn](../2026-12-29-withdrawals/README.md), because they are known planets or were counted twice. The text and tables below are as first published.

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Looking for close pairs hidden inside wide Gaia DR4 systems adds 1,042 eclipsing systems (R5057–6098), 784 confirmed and 258 probable. The catalogue moves from 5,228 to **6,270 accepted systems**. We found earlier candidate, machine or pipeline flags for 976 of these hosts. For the other 66, we found no such flag in the sources checked.

Gaia sees many stars circled by a partner that gives almost no light and yet weighs as much as the star, or more. Such a partner is often two smaller stars in a close pair. Duet showed this month that about half of the giants with such partners hide one. We asked the same of ordinary stars, and searched TESS light curves of 32,194 stars with a Gaia orbit for eclipses on any period up to 13 days. In 856 of the additions the eclipses have a rhythm of their own, most likely that of a close pair inside the wider orbit. In 186 they repeat on Gaia's own orbit. For 83, the eclipses run early and late as the pair is carried around Gaia's orbit, which ties the two together.

## The heavier the unseen partner, the more often it is a pair

| Partner's least mass, over the star's | Stars searched | Eclipsing pairs found | Share |
|---|---:|---:|---:|
| 0.9–1 | 5,942 | 120 | 2.0% |
| 1–1.2 | 5,023 | 191 | 3.8% |
| 1.2–1.5 | 2,212 | 129 | 5.8% |
| 1.5–2 | 773 | 57 | 7.4% |
| over 2 | 262 | 17 | 6.5% |

Pairs found here include those others had already published. We searched 926 stars with light partners in the same way as a check, and found no pairs on them. These are shares of stars with *visible* eclipses. Most close pairs are tilted too far to eclipse, so the true share is several times larger.

## How the search worked

1. **Choose.** Two groups of stars with a Gaia DR4 orbit longer than 10 days: 16,050 whose partner weighs at least 0.9 times as much as the star, and 15,218 from the unvetted machine list of Kostov et al. 2025, whatever the partner weighs.
2. **Search.** A box search of up to eight sectors of QLP light curves for dips repeating every 0.3 to 13 days. 4,491 stars showed something like an eclipse.
3. **Clear the neighbours.** Most of those eclipses are a neighbour's. 1,693 stars share the period of a known eclipsing star within 4 arcminutes. For the others we fitted the lost light in TESS pixels, star by star. In all, 2,680 stars dropped out here.
4. **Time the eclipses.** If the pair rides on Gaia's orbit, its eclipses come early and late by a predictable number of minutes. We measured that swing where the light curves allow it.
5. **Challenge.** Every star that passed the pixels was reviewed by itself, trying to refute it: wrong periods, spots, pulsations, noise at the edges of the data.

**How the tests agree.** Of the stars that share a known neighbour's period and had their pixels tested, 98% (420 of 430) were also placed off the star by the pixels, which did not know the period. Of the 57 stars whose eclipses keep steady time, against Gaia's orbit, the pixels placed 53 elsewhere.

**False alarms of the clock.** With at least four separate stretches of eclipse times, 86 of 442 clocks (19%) follow the star's own Gaia orbit. Tested on other stars' orbits, 2% do. So roughly one in 8 of the matches could be chance. The strong ones, with a swing measured to a few percent, are not.

## Rules

- **Confirmed (784).** The eclipses repeat in at least two TESS sectors, or on Gaia's own period, and TESS pixels favour the star in two sectors. One sector is enough where the eclipse clock follows Gaia's orbit over at least four stretches of time.
- **Probable (258).** The eclipses are real, but one of those tests is missing. The report names the gap.

| Why a system is probable | Systems |
|---|---:|
| A star within 4 arcseconds is bright enough to cause the dip | 82 |
| A close neighbour fits the lost light about as well | 77 |
| Pixels favour the star in one TESS sector only | 39 |
| The eclipse period and Gaia's period are too close for one stable system | 32 |
| Only one kind of shallow eclipse is seen, so a planet or brown dwarf is not excluded | 13 |
| The eclipses keep steadier time than Gaia's orbit asks for | 7 |
| Eclipses seen in one TESS sector only | 4 |
| A second star close by has a Gaia orbit too | 2 |
| Only two eclipses of a kind are complete enough to measure | 2 |

In the 85 systems whose clock follows Gaia, the eclipsing pair is the unseen partner in 48 and holds the bright star itself in 10. In the other 27 the two cannot be told apart, often because an orbit measured on the sky alone does not say which way the star moves along our line of sight.

## Systems worth a look

- [TIC 376106882](reports/376106882.md): a bright pair (G 7.5) hidden in a 6-year orbit. Its eclipses run up to 21 minutes early and late almost exactly as Gaia's orbit says, and its own oval orbit is slowly turning.
- [TIC 417743383](reports/417743383.md): a dip of only 0.15% on a G 8.7 star, whose clock swings by nearly 40 minutes from end to end. The measured swing is 1.01 ± 0.02 times the predicted one.
- [TIC 278991366](reports/278991366.md): over 600 eclipses, followed through four full turns of the wide orbit.
- [TIC 358180457](reports/358180457.md): 43 sectors, and an eclipse clock that follows Gaia's orbit through two full swings.
- [TIC 125296456](reports/125296456.md): a triple in which all three stars eclipse. The close pair turns every 2.80 days, and the outer star joins in every 22.18 days.
- [TIC 280883908](reports/280883908.md): three stars that eclipse one another, with a stepped eclipse four days long on the 184-day orbit.
- [TIC 307487369](reports/307487369.md): eclipses that shrank mostly in one step, from 30% to 19%, near the time the wide companion should have passed closest.
- [TIC 6504623](reports/6504623.md): eclipses that went from 15% to 0.7% in two years.
- [TIC 142413020](reports/142413020.md): eclipses of 13% in 2019 that were gone by 2024.
- [TIC 377911082](reports/377911082.md): eclipses that switched on: none in 2019, nearly 4% in 2024.
- [TIC 233459038](reports/233459038.md): eclipses that grew from 2.6% to 23% in under five years.
- [TIC 139570309](reports/139570309.md): a second eclipse that wandered from 0.48 to 0.39 of an orbit after the first in six years, because the pair's oval orbit is turning.
- [TIC 446331762](reports/446331762.md): two eclipsing pairs in one point of light, at 10.42 and 14.31 days.
- [TIC 82736262](reports/82736262.md): a heartbeat star: at each closest approach the light dips and flares, with a sharp eclipse in the middle.
- [TIC 350345640](reports/350345640.md): probably Gaia's own orbit under a false period. The eclipses and Gaia differ in rhythm by exactly twice the 63-day cycle of Gaia's scanning. TIC 28301750 and TIC 47762181 show the same.

In about 55 of the pairs the eclipses grow, fade or shift over the years. A third star can do that by slowly tilting or turning the pair's orbit. A changing share of a neighbour's light can also change the depth, so each report says what was seen, and none of these has been modelled yet.

## Earlier evidence and related work

The idea comes from Duet's [search of giants](../duet-findings/faint-giants), and so do the box search and the first version of the clock test. 22 of the systems here were found there first, and their reports say so.

Others have looked for the same kind of system. Shahaf et al. 2019 (arXiv 1905.08542) showed how a partner that is too heavy gives away a hidden pair. Czavalinga et al. 2023 (2212.02903) and Bashi & Tokovinin 2024 (2411.17819) matched known eclipsing binaries with Gaia's wide orbits. In December 2026, Badul (Zenodo 24946743, 24961410, 24972171) ran the same clock test on known eclipsing binaries, and Roberts (25667417, 25668010, 25623996), Kadlec (25662272, 25560605), Marrone (25602318) and the authors of the GitHub project space-dealer-dr4-triples published lists of triples. We read these works' tables and abstracts, not every paper in full.

650 stars that showed eclipses had already been claimed by others. They are listed in [decisions.csv](decisions.csv) with their source and are not counted here. We also credit an earlier signal where a catalogue lists the same period under a neighbouring star.

We checked VSX (October 2026), GCVS, ASAS-SN, ATLAS, ZTF, the Gaia DR3 and DR4 eclipsing-binary tables, Prša et al. 2022, IJspeert et al. 2021 and 2024, Kostov et al. 2025, Kounkel et al. 2021, Schanche et al. 2019, TESS objects of interest, TESS pipeline detections, and identifiers in public Zenodo and GitHub files up to December 27.

| Earlier flag on an added star | Stars |
|---|---:|
| Kostov et al. 2025 table 2 (unvetted machine list) | 897 |
| Planodia candidate list | 296 |
| TESS pipeline detection | 216 |
| ATLAS: dubious or possible eclipser | 104 |
| Earlier public Gaia orbit search | 25 |
| Community TESS object of interest | 14 |
| TESS object of interest | 14 |
| Juenemann dip catalogue (Zenodo 25637048) | 13 |
| Transit Trials lead (GitHub) | 10 |
| Kadlec or Dmitriev candidate | 6 |
| Awasthi list | 5 |
| Aggarwal candidate | 4 |
| Chopard-Vilhem DR3 pilot candidate | 3 |
| munimtechnologies list | 2 |
| Wallner candidate | 2 |
| Automatic registry | 1 |

A star can carry several flags. Half of the search started from the machine list of Kostov et al. 2025 (table 2), which gives no periods and was not vetted by its authors, so most added stars carry that flag.

## Correction

The first version of this folder, published earlier on 2026-12-28, gave some eclipse clocks a false drift inside each TESS sector: the period of a single sector had slipped to a neighbouring alias. We timed all clocks again. No system was added or removed and no clock that followed Gaia was lost. 6 clocks that had looked unsettled now follow Gaia's orbit, and 19 reports have a new sentence about their clock. The charts and the files in [curves](curves) were redrawn.

## Limits

- **These are not claims of first discovery.** Full papers were not searched, and others are working on the same Gaia release.
- **VSX and SIMBAD.** The live sites were unavailable. We used the VSX file of October 2026. SIMBAD was not checked.
- **Close neighbours.** TESS pixels hardly separate stars closer than about 10 arcseconds. Where a neighbour fits the lost light about as well, the system is listed as probable, unless its clock follows Gaia's orbit.
- **Unsettled clocks.** Where the eclipse clock is marked "not settled" or "not timed", the pair is on the star as TESS sees it, but its tie to Gaia's orbit is not proven. Among stars that passed the pixel test and whose clock could decide, 85 follow Gaia's orbit and 16 keep steadier time than it asks for. So most of the unsettled ones probably belong to their orbit, but not all.
- **Depths** are not corrected for the light of other stars. In a triple the third star always dilutes the eclipses.
- **Twice the period.** Two nearly equal stars can pass for one star eclipsed twice as often. We doubled a period only where odd and even eclipses differ.
- **The shares are not occurrence rates.** They count visible eclipses in QLP light curves, and pairs with periods over 13 days or very shallow eclipses are missed.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 1,042 additions. `clock_swing_ratio` is the measured swing over the one expected if Gaia's partner eclipses. `mass_ratio_lower` is the partner's least mass over the star's. |
| [decisions.csv](decisions.csv) | All 4,491 stars with eclipse-like dips, with the outcome and any earlier claim |
| [curves/folds.csv.gz](curves/folds.csv.gz) | Folded light curves, over the whole period and around the eclipse by sector |
| [curves/clock-points.csv](curves/clock-points.csv) | Eclipse times against a steady clock, with the shift Gaia's orbit predicts |
| [curves/clock-curves.csv.gz](curves/clock-curves.csv.gz) | The predicted shift as a curve |
| [placement/placement.csv](placement/placement.csv) | How well the star and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

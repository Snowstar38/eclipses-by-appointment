# More close pairs with wide Gaia companions

**Correction, December 29:** 12 of these systems were [withdrawn](../2026-12-29-withdrawals/README.md), because they are known planets or were counted twice. The text and tables below are as first published.

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Going further down the scale, to lighter partners and companions whose orbits Gaia could not finish, adds 1,562 more eclipsing systems (R6099–7660), 1,248 confirmed and 314 probable. The catalogue moves from 6,270 to **7,832 accepted systems**. We found earlier candidate, machine or pipeline flags for 1,508 of these hosts. For the other 54, we found no such flag in the sources checked.

The first search for hidden pairs took stars whose unseen partner weighs at least 0.9 times as much as the star. This one goes down to 0.7 times. It also takes machine-listed stars that Gaia sees drifting along a curved path, and stars for which Gaia measured two orbits, or an orbit and a trend. We searched TESS light curves of 50,905 stars for eclipses on any period up to 13 days. In 1,557 of the additions the eclipses have a rhythm of their own, most likely that of a close pair with a wider companion. In 2 they repeat on a short orbit that Gaia measured as well. In 3 they repeat on Gaia's own single orbit. For 31, the eclipses run early and late as the pair is carried around Gaia's orbit, which ties the two together. For 79 more, without a known outer orbit, the eclipse clock bends the way a wide companion would bend it.

This continues the [first search for hidden pairs](../2026-12-28-hidden-pairs/README.md) of the same day, with the same method.

## The heavier the unseen partner, the more often it is a pair

Both searches together:

| Partner's least mass, over the star's | Stars searched | Eclipsing pairs found | Share |
|---|---:|---:|---:|
| 0.7–0.8 | 20,036 | 232 | 1.2% |
| 0.8–0.9 | 11,229 | 144 | 1.3% |
| 0.9–1 | 5,942 | 120 | 2.0% |
| 1–1.2 | 5,023 | 191 | 3.8% |
| 1.2–1.5 | 2,212 | 129 | 5.8% |
| 1.5–2 | 773 | 57 | 7.4% |
| over 2 | 262 | 17 | 6.5% |

Pairs found here include those others had already published. As a check, both searches also took 2,938 stars with light partners, and found 2 pairs on them. These are shares of stars with *visible* eclipses. Most close pairs are tilted too far to eclipse, so the true share is several times larger.

## How the search worked

1. **Choose.** 29,444 stars with a Gaia DR4 orbit longer than 10 days, nearly all with a partner of 0.7 to 0.9 times the star's mass; 13,950 stars from the unvetted machine list of Kostov et al. 2025, nearly all with a curved path in Gaia DR4; 5,499 stars for which Gaia DR4 gives two orbits, or an orbit and a trend; and 2,012 stars with light partners as a check.
2. **Search.** A box search of up to eight sectors of QLP light curves for dips repeating every 0.3 to 13 days. 5,813 stars showed something like an eclipse.
3. **Clear the neighbours.** 2,021 stars share the period of a known eclipsing star within 4 arcminutes. For the others we fitted the lost light in TESS pixels, star by star. In all, 3,086 stars dropped out here.
4. **Check the period, twice.** TESS returns to a star every two years, so a slightly wrong period can still line up most eclipses. We searched again around every period, its half, its double and its triple before the review.
5. **Time the eclipses.** If the pair rides on Gaia's orbit, its eclipses come early and late by a predictable number of minutes. Where Gaia gives no orbit, we tested whether the clock bends.
6. **Challenge.** Every star that passed the pixels was reviewed by itself, trying to refute it.

**False alarms of the clock.** With at least four separate stretches of eclipse times, 31 of 97 clocks (32%) follow the star's own Gaia orbit. Tested on other stars' orbits, 3% do. So roughly one in 11 of the matches could be chance.

## Rules

- **Confirmed (1,248).** The eclipses repeat in at least two TESS sectors, or on a period Gaia measured, and TESS pixels favour the star in two sectors. One sector is enough where the eclipses repeat on Gaia's short orbit, or where the eclipse clock follows Gaia's orbit over at least four stretches of time.
- **Probable (314).** The eclipses are real, but one of those tests is missing. The report names the gap.

| Why a system is probable | Systems |
|---|---:|
| A close neighbour fits the lost light about as well | 191 |
| Pixels favour the star in one TESS sector only | 58 |
| Only one kind of shallow eclipse is seen, so a planet or brown dwarf is not excluded | 46 |
| A star within 4 arcseconds is bright enough to cause the dip | 9 |
| Eclipses seen in one TESS sector only | 5 |
| Only two eclipses of a kind are complete enough to measure | 4 |
| The eclipses keep steadier time than Gaia's orbit asks for | 1 |

In the 31 systems whose clock follows Gaia, the eclipsing pair is the unseen partner in 12 and holds the bright star itself in 3. In the other 16 the two cannot be told apart, often because an orbit measured on the sky alone does not say which way the star moves along our line of sight.

## Systems worth a look

- [TIC 265143271](reports/265143271.md): two eclipsing pairs on one star, of 1.58 and 2.96 days, and the clock of the first follows Gaia's 780-day orbit (1.15 ± 0.08 times the predicted swing).
- [TIC 407060024](reports/407060024.md): two eclipsing pairs on one star, of 5.84 and 1.86 days. The longer orbit is eccentric.
- [TIC 326222946](reports/326222946.md): two eclipsing pairs on one star, of 3.067 and 6.124 days. That is close to 1 to 2, but the two sets drift past each other.
- [TIC 255975310](reports/255975310.md): two eclipsing pairs on one star, of 12.30 and 7.91 days.
- [TIC 76947247](reports/76947247.md): two eclipsing pairs on one star, of 1.117 and 1.663 days, both with eclipses of half a percent.
- [TIC 372441593](reports/372441593.md): two eclipsing pairs on one star, of 1.119 and 1.039 days.
- [TIC 300091249](reports/300091249.md): a clock that bends in one smooth arc over seven years and 42 sectors, with both kinds of eclipse following it. Gaia sees the star drift along a curved path and gives no orbit.
- [TIC 278562927](reports/278562927.md): eclipses 20 minutes late in 2022 and 19 minutes early in 2024. Another star without a Gaia orbit.
- [TIC 353518987](reports/353518987.md): an oval orbit that is visibly turning: the gap between the two kinds of eclipse grew by 45 minutes in five years.
- [TIC 447456051](reports/447456051.md): dying eclipses, 1.8% deep in 2019, 1.2% in 2023 and 0.8% in 2025.
- [TIC 189990912](reports/189990912.md): growing eclipses, 3.5% deep in 2019, 5.2% in 2023 and 5.9% in 2025.
- [TIC 409215781](reports/409215781.md): total eclipses 17 hours long on a strongly eccentric 18-day orbit.
- [TIC 240689624](reports/240689624.md): two equally deep eclipses, one of nine hours and one of four, on a 31-day orbit.
- [TIC 2047840712](reports/2047840712.md): a 25% eclipse, four days later one that takes almost half the light, then eighteen days of calm.
- [TIC 285155942](reports/285155942.md): probably an eclipsing dwarf nova with a 5.3-hour orbit, seen in the light of a brighter star.

## Bending clocks

A star that Gaia sees drifting along a curved path has a wide companion, but no known orbit to test the eclipses against. A wide companion would still make the eclipse clock bend slowly. We looked for that bend in every clock with at least four separate stretches of eclipse times.

Eclipses that belong to a neighbour make a natural comparison, because nothing about a neighbour should follow Gaia's curved path for our star. Among clocks timed equally well (a pull measured to 0.05 AU per year squared or better), 56 of 172 bend at five sigma when the eclipses are on the star, and 13 of 76 when they are a neighbour's: 33% against 17%. A difference this large would arise by chance about once in 70 trials (Fisher's exact test, p = 0.014). So this suggests, and does not prove, that part of the bending clocks belong to the companions Gaia sees. A single bent clock can also come from a companion that is not Gaia's, or from starspots.

## Earlier evidence and related work

The idea comes from Duet's [search of giants](../duet-findings/faint-giants). Duet's search of [edge-on Gaia orbits](../duet-findings/edge-on) published the eclipses of 3 systems here first, on the same periods. The [first review](../2026-12-28-hidden-pairs/README.md) names the other groups who look for the same kind of system. We read their tables and abstracts, not every paper in full.

965 stars that showed eclipses had already been claimed by others. They are listed in [decisions.csv](decisions.csv) with their source and are not counted here. We also credit an earlier signal where a catalogue lists the same period under a neighbouring star.

We checked VSX (file of October 2026, and the live site on December 28 for every addition without an earlier flag), GCVS, ASAS-SN, ATLAS, ZTF, the Gaia DR3 and DR4 eclipsing-binary tables, Prša et al. 2022, IJspeert et al. 2021 and 2024, Kostov et al. 2025, Kounkel et al. 2021, Schanche et al. 2019, TESS objects of interest, TESS pipeline detections, and identifiers in public Zenodo and GitHub files up to December 27.

| Earlier flag on an added star | Stars |
|---|---:|
| Kostov et al. 2025 table 2 (unvetted machine list) | 1468 |
| Planodia candidate list | 464 |
| TESS pipeline detection | 245 |
| ATLAS: dubious or possible eclipser | 167 |
| TESS object of interest | 31 |
| Earlier public Gaia orbit search | 27 |
| Community TESS object of interest | 21 |
| Juenemann dip catalogue (Zenodo 25637048) | 14 |
| Kadlec or Dmitriev candidate | 9 |
| Aggarwal candidate | 6 |
| Transit Trials lead (GitHub) | 3 |
| Chopard-Vilhem DR3 pilot candidate | 2 |
| Crick candidate | 1 |
| munimtechnologies list | 1 |

A star can carry several flags. 1,376 additions come from the machine list of Kostov et al. 2025 (table 2), which gives no periods and was not vetted by its authors.

## Limits

- **These are not claims of first discovery.** Full papers were not searched, and others are working on the same Gaia release. SIMBAD was unavailable.
- **Curved paths.** A curved path shows that a wide companion exists, not what it weighs or how long its orbit is. For these stars nothing proves that the eclipsing pair and the companion belong together, except where the eclipse clock bends as well.
- **Close neighbours.** TESS pixels hardly separate stars closer than about 10 arcseconds. Where a neighbour fits the lost light about as well, the system is listed as probable, unless its clock follows an orbit Gaia measured.
- **Unsettled clocks.** Where the eclipse clock is marked "not settled" or "not timed", the pair is on the star as TESS sees it, but its tie to Gaia's orbit is not proven. Among stars that passed the pixel test and whose clock could decide, 31 follow Gaia's orbit and 3 keep steadier time than it asks for.
- **Depths** are not corrected for the light of other stars. In a triple the third star always dilutes the eclipses. Where eclipses last longer than about half a day, or ride on strong starspot waves, smoothing removes part of the depth.
- **Second pairs.** A second set of eclipses in the same light is often a neighbour's. We tested it in the pixels where the report says so.
- **Twice the period.** Two nearly equal stars can pass for one star eclipsed twice as often. We doubled a period only where odd and even eclipses differ.
- **The shares are not occurrence rates.** They count visible eclipses in QLP light curves, and pairs with periods over 13 days or very shallow eclipses are missed.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 1,562 additions. `dr4_period_days` is Gaia's outer orbit, empty where Gaia gives none. `gaia_short_period_days` is the shorter of two orbits. `clock` says `bends` or `no orbit` where Gaia gives no orbit to compare the eclipse times with. `clock_swing_ratio` is the measured swing over the predicted one. |
| [decisions.csv](decisions.csv) | All 5,813 stars with eclipse-like dips, with the outcome and any earlier claim |
| [curves/folds.csv.gz](curves/folds.csv.gz) | Folded light curves, over the whole period and around the eclipse by sector |
| [curves/clock-points.csv](curves/clock-points.csv) | Eclipse times against a steady clock, with the shift Gaia's orbit predicts |
| [curves/clock-curves.csv.gz](curves/clock-curves.csv.gz) | The predicted shift as a curve |
| [placement/placement.csv](placement/placement.csv) | How well the star and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

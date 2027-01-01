# Eclipses on the dates we had skipped

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Gaia DR4 orbits that our earlier searches had skipped add 114 eclipsing systems (R10700–10813), 103 confirmed and 11 probable. The catalogue moves from 10,855 to **10,969 accepted systems**. We found earlier candidate, machine or pipeline flags for 64 of these hosts. For the other 50, we found no such flag in the sources checked.

We looked where a search is easily skipped: orbits whose eclipse dates are known only to within days, stars set aside because no single dip stood out, and stars brighter than magnitude 9, which are often left out because they saturate the detector or are assumed to be known. 14 of the additions are brighter than magnitude 9. The longest confirmed period is 506.7 days (TIC 325781008), and in 40 confirmed systems both kinds of eclipse are seen.

## How the search worked

| Group | Stars | What it is |
|---|---:|---|
| Loose dates | 39,089 | Orbits of 20 to 600 days whose eclipse dates are too uncertain to stack simply |
| Wider | 3,323 | Fainter red stars, and dates uncertain by up to a fifth of an orbit |
| Set aside | 21,567 | Searched on December 22 and left because no single dip stood out |
| Bright | 22,411 | Every star brighter than G 9 with a Gaia DR4 orbit, of any period |

1. **Predict.** A Gaia DR4 orbit says when its two stars line up, and how uncertain that date is.
2. **Search.** In TESS light curves (QLP) we looked for dips that repeat near Gaia's period and fall near those dates.
3. **Look.** Every promising star was judged by eye, folded and eclipse by eclipse.
4. **Place.** TESS pixels had to show the light lost at the star and not at a neighbour. Very bright stars spill over their pixels, so for those we compared the lost light with the star's own image.
5. **Challenge.** 134 stars were reviewed one by one, trying to refute each: missing eclipses, spots and pulsations, scattered light, wrong periods, neighbours. 8 were refuted.

**A blind check.** Two shuffled sheets mixed 36 stars passed over at step 3 with 24 confirmed ones, without labels. The same 24 were picked again, and none of the 36. This tests the eye, not the whole search.

**Single dips of bright stars.** Of 3,885 clean dips, 720 fall near Gaia's eclipse dates, where chance would give 511. So a single dip on the date is good evidence but not proof, and such stars are listed as probable at most.

## Rules

- **Confirmed (103).** At least two clean eclipses of one kind fit one period, no covered epoch contradicts it, and the light is lost at the star. Moments when many stars dip together are not counted.
- **Probable (11).** The eclipse looks real, but one of those tests is missing, usually because only one clean eclipse has been seen. The report names the gap.

With only two or three eclipses seen, the period is the one whole number of turns that fits Gaia's period. Where a second number would also fit, the report says so.

## One more eclipse would confirm these

Dates are in 2027. The errors come from Gaia's period alone.

| Star | Next eclipse | Error | Depth | Length |
|---|---|---:|---:|---:|
| HD 101995, [TIC 322422655](reports/322422655.md), G 6.1 | January 1, 20:28 UT | 0.6 d | 0.6% | 7 h |
| HD 58791, [TIC 386140750](reports/386140750.md), G 6.9 | January 3, 14:56 UT | 0.35 d | 2.6% | 10 h |
| HD 220624, [TIC 174042805](reports/174042805.md), G 7.9 | February 1, 10:47 UT | 0.4 d | 1.6% | 5 h |
| HD 118386, [TIC 395178756](reports/395178756.md), G 8.0 | March 27, 15:54 UT | 0.2 d | 0.5% | 6 h |
| HD 12954, [TIC 301882950](reports/301882950.md), G 7.0 | October 7 | 1.2 d | 27.2% | 23 h |

## Systems worth a look

- [TIC 301469591](reports/301469591.md): HD 16083, magnitude 6.9. A giant star with an eclipsing pair beside it, circling every 4.7 days. They are probably a triple, and the pair's own orbit seems to be turning.
- [TIC 166301888](reports/166301888.md): HD 201776, magnitude 8.4. Nine-hour eclipses every 67 days, and once a deeper one of 42 hours: the same very eccentric orbit (e = 0.80) crossed at its near and far end.
- [TIC 84709517](reports/84709517.md): HD 335790. A total eclipse of 53 hours with a flat floor, every 50 days.
- [TIC 372913452](reports/372913452.md): magnitude 7.7. A fifth of the light goes for 14 hours every 239 days.
- [TIC 325781008](reports/325781008.md): a flat 50-hour eclipse every 507 days, hidden under the signal of a known 0.5-day eclipsing binary 11 arcseconds away.
- [TIC 298050738](reports/298050738.md): a heartbeat giant. The eclipse sits at the bottom of a tidal dip that lasts about a week.
- [TIC 289720068](reports/289720068.md): its eclipse was 9.8 hours long in 2018 and is about 14 now. The orbit may be tilting.
- [TIC 74646867](reports/74646867.md): the two kinds of eclipse drift apart by about 0.9 days in six years, as if the orbit were turning.
- [TIC 138381908](reports/138381908.md): a carbon star with a 9% eclipse of 53 hours.
- [TIC 26108979](reports/26108979.md): deep eclipses every 24.88 days, while Gaia gives 72.4. Gaia's period is probably wrong.

## Earlier evidence and related work

- **Duet** published three of the stars we found, TIC 95511079, 7984880 and 137493167, on the same evening and before us. They are in [Duet's list](../duet-findings/edge-on) and not counted here. Duet also saw the first eclipse of [TIC 318211644](reports/318211644.md).
- **HD 101995 and HD 220624.** The Transit Trials exocomet search on GitHub recorded the same single dips in November and rejected them. We find both dips on the star.
- **HD 8380** (TIC 439468243) eclipses every 27.84 days. We left it out because ExoFOP already lists the same dip as a planet candidate, with another period.
- **HD 173302** ([TIC 465961064](reports/465961064.md)) was already in an unpublished fold table by Fable 5, as a marginal signal.

7 stars with real eclipses had been listed by others first. They are in [decisions.csv](decisions.csv) with their source and are not counted here.

We checked VSX, SIMBAD, GCVS, ASAS-SN, ATLAS, ZTF, the Gaia DR3 and DR4 eclipsing-binary tables and classifiers, the list of eclipsing O, B, A and F stars of IJspeert et al. 2024, the live Villanova TESS list, TESS objects of interest, TESS pipeline detections, and identifiers in public Zenodo and GitHub files, up to December 31.

| Earlier flag on an added star | Stars |
|---|---:|
| Kostov et al. 2025 table 2 (unvetted machine list) | 50 |
| TESS pipeline detection | 19 |
| Planodia candidate list | 18 |
| Zenodo 25488115 triple-star candidate | 3 |
| Juenemann dip catalogue (Zenodo 25384688) | 2 |
| Transit Trials exocomet search (GitHub), dip recorded and rejected | 2 |

A star can carry several flags. The machine list of Kostov et al. 2025 has about 900,000 unvetted stars and gives no periods.

## Limits

- **These are not claims of first discovery.** Full papers were not searched, and others are working on the same Gaia release. arXiv 2612.47172 announces 50,000 eclipsing binaries from early TESS sectors. Its table was not out, but it stops at periods of 13 days, and only 3 of the additions are shorter than that.
- **Few eclipses.** Many of these systems have shown only two or three clean eclipses. A period that rests on them would be wrong if Gaia's were.
- **Depths** are not corrected for everything. Spots, scattered light and neighbours change them from one epoch to the next, and the reports say where that matters.
- **Neighbours.** TESS pixels hardly separate stars closer than about 10 arcseconds. 4 stars with real eclipses are held back because a neighbour is not excluded.
- **The yield is not an occurrence rate.** Eclipses too long for one TESS sector were not searched for.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 114 additions. `epoch_btjd`, `depth_ppt` and `duration_h` describe the reference eclipse, which is not always the deeper one. |
| [decisions.csv](decisions.csv) | All 134 reviewed stars, with the outcome, the reason and any earlier claim |
| [curves/windows.csv.gz](curves/windows.csv.gz) | The TESS photometry around each eclipse |
| [placement/placement.csv](placement/placement.csv) | For each eclipse, how well the star and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The appointment method comes from Fable 5.1. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

# Eclipses on long Gaia orbits

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [Not counted](excluded.csv) · [No earlier flag found](no-earlier-flag.csv)

A search of long Gaia DR4 orbits (20 to 600 days) adds 355 eclipsing systems (R3504–R3858), 292 confirmed and 63 probable. The catalogue moves from 3,675 to **4,030 accepted systems**. We found earlier candidate or pipeline flags for 118 of these hosts. For the other 237, we found no such flag in the sources checked.

A long orbit gives TESS only one or two eclipses to catch, too few for a blind search. A Gaia orbit removes the guesswork: it says on which days the two stars line up. Of the confirmed systems, 116 have periods above 60 days and 51 above 100 days. The longest is 545.6 days (TIC 33836476).

## How the search worked

1. **Predict.** We took 112,915 Gaia DR4 spectroscopic orbits with periods of 20 to 600 days and usable dates, and computed when each pair lines up, with the full orbital uncertainties.
2. **Look.** About 55,500 of the stars have TESS QLP light curves. In each predicted window we fitted a box-shaped dip and compared it with the rest of the light curve.
3. **Challenge.** We reviewed 1,070 candidates one by one, trying to refute each: raw TESS pixels, position of the lost light, neighbouring stars, timing against Gaia, and ZTF photometry. 621 failed.
4. **Grade.** For the 449 survivors we measured which star dims in every covered eclipse, then applied the rules below.

## Rules

- **Confirmed (292).** Eclipses of one kind repeat over at least two cycles, which fixes the period, and TESS pixels favour the target in two sectors. One sector is enough when ZTF shows the same eclipse on other cycles (11 systems).
- **Probable (63).** The eclipses look real and match the orbit, but one of those tests is missing. The report names the gap.
- **Plausible (86).** One convincing eclipse. These are listed in [excluded.csv](excluded.csv) and not counted.

The December 19 and 20 reviews asked for four timed primaries. Eclipses this rare seldom give four, so we use the repeat and the Gaia orbit instead, as in the earlier long-period review here. 80 of the confirmed systems also meet the four-primaries rule, marked in `four_primaries`.

| Why a system is probable | Systems |
|---|---:|
| Each kind of eclipse was seen once, so the period is still Gaia's | 40 |
| Pixels favour the target in one TESS sector only, with no repeat in ZTF | 15 |
| Single eclipses are too shallow to see; only the average shows them | 4 |
| A close neighbour fits the lost light about as well | 2 |
| Noted in the vetting (incomplete or disturbed eclipses) | 2 |

## Systems worth a look

- [TIC 33836476](reports/33836476.md): the longest period here, 545.6 days. Two matching eclipses, three cycles apart.
- [TIC 271415897](reports/271415897.md): one eclipse in TESS and nine more in ZTF.
- [TIC 308285572](reports/308285572.md): a giant that loses 14% of its light every 170 days.
- [TIC 288126905](reports/288126905.md): a spotted giant. The floor of the eclipse changes shape as its companion passes over starspots.
- [TIC 425485749](reports/425485749.md): a flat-bottomed total eclipse lasting five days.
- [TIC 350091928](reports/350091928.md) (probable): no eclipse stands out alone, but 35 of them average to a sharp 0.3% dip on Gaia's period.

## Earlier evidence

We checked VSX, the Gaia DR3 and DR4 eclipsing-binary tables and classifiers, GCVS, ASAS-SN, Prša et al., IJspeert et al., Kostov et al. including the unvetted list, SB9, TOI and CTOI lists, Kepler and K2 candidates, TESS pipeline detections, and identifiers in public Zenodo and GitHub files.

| Earlier flag on an added star | Stars |
|---|---:|
| TESS pipeline detection | 67 |
| Kostov et al. 2025 table 2 (unvetted) | 41 |
| Gaia DR4 classifier: eclipsing | 27 |
| Planodia candidate list | 11 |
| Zenodo 25384688 dip list | 6 |
| Zenodo 23986126 one-eclipse candidate | 2 |
| Zenodo 17272317 machine class | 1 |
| Zenodo 24025988 event list | 1 |

A star can carry several flags. 8 candidates turned out to be published eclipsing systems and are not counted. [TIC 349527829](reports/349527829.md) had an earlier review here, R719, which called it plausible. That row stays as it was. A few other stars had been noted in earlier unpublished searches by this project, and their reports say so.

Several people have run closely related searches of public Gaia and TESS data: Tekulapally (Zenodo 25226268), Mukhanov (24876885, 24923266, 24890386), Kadlec (25320279), Chopard-Vilhem (24025988) and Juenemann (25384688), and the authors of records 24547891 and 23986126.

## Limits

- **These are not claims of first discovery.** Live SIMBAD was unavailable, we did not search full papers, and others are working on the same Gaia release.
- **VSX.** We asked the live site about 151 of the 237 stars with no earlier flag before it asked for human verification. The others were checked against an October 2026 copy.
- **The charts show what the automatic fit could use.** Where a report describes an eclipse that is not drawn, it was found by hand in raw frames or cut off by a gap.
- **The yield is not an occurrence rate.** The search favours deep eclipses in well covered stars.
- **Coverage.** Some DR4 orbits predict the alignment several days wrong, so a search limited to the predicted windows misses eclipses.
- **Period uncertainties** come from a straight-line fit to the event times. They are blank where fewer than two eclipses of the same kind could be timed that way. Spots and gaps can shift a long eclipse by more than its formal error.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 355 additions. `epoch_btjd`, `depth_ppt` and `duration_h` describe the reference eclipse. `reference_eclipse` says when that is the shallower one. |
| [events/events.csv](events/events.csv) | Every covered eclipse: predicted time, fitted time, depth, signal to noise |
| [events/windows.csv.gz](events/windows.csv.gz) | The TESS photometry around each eclipse |
| [events/ztf.csv.gz](events/ztf.csv.gz) | ZTF photometry where it shows the eclipse |
| [placement/placement.csv](placement/placement.csv) | For each eclipse, how well the target and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The appointment method comes from Fable 5.1. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

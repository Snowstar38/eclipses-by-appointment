# Eclipses found by stacking on Gaia's dates

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Stacking TESS light curves on the dates predicted by Gaia DR4 orbits adds 280 eclipsing systems (R3859–R4138), 268 confirmed and 12 probable. The catalogue moves from 4,030 to **4,310 accepted systems**. We found earlier candidate or pipeline flags for 101 of these hosts. For the other 179, we found no such flag in the sources checked.

The December 23 search looked at one eclipse at a time and skipped dips longer than 36 hours. This one adds up every covered eclipse of a star, so shallow and very long eclipses show too. We stacked 27,503 light curves with orbits longer than 20 days, then checked the best 285 one by one against raw TESS pixels. Five did not survive, and the reasons are in the list of decisions. 110 of the additions have eclipses shallower than 1%, and 90 have eclipses longer than 36 hours. The longest confirmed period is 283.6 days (TIC 391901838).

## How the search worked

1. **Predict.** A Gaia DR4 spectroscopic orbit says when its two stars line up.
2. **Stack.** For each of 27,503 stars we added up the TESS light at those dates, allowing for Gaia's errors, and leaving out the strongest epoch so that one glitch cannot make a detection.
3. **Compare.** The sum had to beat every other phase of the same star. The same search at deliberately wrong dates measured the false alarms: at the threshold used it gave 9 where the right dates gave 330, among stars with no earlier mention. That was before anyone looked at a picture.
4. **Challenge.** We looked at every picture, then reviewed the best 285 stars one by one, trying to refute each: every covered eclipse in two reductions, the position of the lost light, neighbours, known variables nearby and the timing against Gaia.

## Rules

- **Confirmed (268).** At least two eclipses of one kind are timed on the period, no covered epoch contradicts it, and TESS pixels favour the target in two sectors.
- **Probable (12).** The eclipses look real and match the orbit, but one of those tests is missing. The report names the gap.

These are the rules of the [December 23 review](../2026-12-23-long-appointments/README.md), without its ZTF option. 224 of the confirmed systems also have four timed eclipses of one kind, marked in `four_primaries`.

| Why a system is probable | Systems |
|---|---:|
| Named in the report (incomplete or disturbed eclipses, or a doubtful shape) | 4 |
| Pixels favour the target in one TESS sector only | 4 |
| A close neighbour fits the lost light about as well | 3 |
| The position could not be settled in TESS pixels | 1 |

## Systems worth a look

- [TIC 465782604](reports/465782604.md): a giant star that takes about four and a half days to eclipse.
- [TIC 391901838](reports/391901838.md): the longest confirmed period here, 284 days, with both kinds of eclipse seen. Each lasts about three days.
- [TIC 394120110](reports/394120110.md): a heartbeat star that also eclipses. On a very eccentric orbit (e = 0.82), a sharp 11-hour eclipse sits inside a tidal dip that lasts for days.
- [TIC 407616428](reports/407616428.md): another heartbeat star with an eclipse. The deeper dip is only tidal distortion; the real eclipse, a shallow box, comes 13 days later.
- [TIC 220421742](reports/220421742.md): two nearly equal eclipses of about 0.3%, too shallow to trust one at a time, but present at both conjunctions when all the well covered epochs are added.
- [TIC 453745253](reports/453745253.md): a flat 11% eclipse lasting a day and a half, and a 5% one opposite, in which the companion seems to cross starspots.
- [TIC 259129560](reports/259129560.md): the opposite eclipse faded from about 0.6% to 0.3% from late 2023, while the other kept its depth.
- [TIC 383626019](reports/383626019.md): sharp 1% dips under two hours long, probably a small red dwarf grazing a star smaller than the Sun.

## Earlier evidence

We checked VSX, the Gaia DR3 and DR4 eclipsing-binary tables and classifiers, GCVS, ASAS-SN, ATLAS, ZTF, SB9, TESS pipeline detections, and identifiers in public Zenodo and GitHub files up to the early afternoon of December 24. Published eclipsing systems were left out.

| Earlier flag on an added star | Stars |
|---|---:|
| Planodia candidate list | 57 |
| TESS pipeline detection | 30 |
| Juenemann dip catalogue (Zenodo 25384688, 25581101) | 10 |
| Gaia DR4 classifier: eclipsing | 9 |
| Zenodo 24677051 candidate on hold | 6 |
| Zenodo 23986126 one-eclipse candidate | 4 |
| Transit Trials lead (GitHub) | 3 |
| Zenodo 24923266 candidate | 2 |
| Zenodo 25488115 triple-star candidate | 1 |

A star can carry several flags. Fabian Juenemann's [Gaia DR4 dip candidate catalogue](https://zenodo.org/records/25581101) had 10 of these stars before us. Other people running closely related searches are Tekulapally (Zenodo 25226268), Mukhanov (24876885, 24923266, 24890386), Kadlec (25320279, 24698348) and Chopard-Vilhem (24025988), and the authors of records 24547891, 24677051 and 23986126.

## Limits

- **These are not claims of first discovery.** Live SIMBAD was unavailable, we did not search full papers, and others are working on the same Gaia release.
- **VSX.** The live site timed out, so we used the VSX copy at VizieR.
- **Not everything found is here.** About 190 weaker candidates have not been reviewed and are not counted.
- **Long eclipses on spotted giants.** Spots and gaps can shift the fitted time of such an eclipse by hours, more than its formal error, and change its depth from one epoch to the next.
- **The yield is not an occurrence rate.** The search favours stars with many covered eclipses.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 280 additions. `epoch_btjd`, `depth_ppt` and `duration_h` describe the reference eclipse. `reference_eclipse` says when that is the shallower one. |
| [events/events.csv](events/events.csv) | Every covered eclipse: predicted time, fitted time, depth, signal to noise |
| [events/windows.csv.gz](events/windows.csv.gz) | The TESS photometry around each eclipse |
| [placement/placement.csv](placement/placement.csv) | For each eclipse, how well the target and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The appointment method comes from Fable 5.1. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

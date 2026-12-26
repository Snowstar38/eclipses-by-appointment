# Eclipses on the dates of edge-on Gaia orbits

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Gaia DR4 orbits measured from motion on the sky and seen nearly edge-on lead to 624 more eclipsing systems (R4139–R4762), 541 confirmed and 83 probable. The catalogue moves from 4,310 to **4,934 accepted systems**. We found earlier candidate, machine or pipeline flags for 504 of these hosts. For the other 120, we found no such flag in the sources checked.

Mikhail Mukhanov published searches built on the same idea earlier in December (Zenodo 24876885, 24890386, 24923266). 228 of the systems we checked had already been claimed, many of them by Mukhanov. They are listed in [decisions.csv](decisions.csv) with their source and are not counted here.

The December 23 and 24 searches used orbits from radial velocities. This one uses purely astrometric orbits, which say when the two stars line up but not which one is in front. We searched TESS light curves of 8,257 stars on those dates and checked 1,916 one by one. 85 of the confirmed systems have Gaia orbits longer than 100 days. The longest confirmed period is 813.6 days (TIC 376080710). In 26 of the additions the eclipses follow another, usually shorter, period than Gaia's orbit, which often means a third star. 227 more stars show one convincing eclipse and stay outside the count until it repeats.

## How the search worked

1. **Predict.** Gaia's `Orbital` solutions follow a star's wobble on the sky. For 13,638 orbits the two line-ups per orbit are known to six days or better and an eclipse has at least a 5% chance.
2. **Search.** We looked for dips on those dates in TESS photometry, for 8,257 stars that had data on a predicted date.
3. **Challenge.** 1,916 stars were reviewed one by one, trying to refute each: every covered date, breaks in the data, starspots, days when many stars dip together, and the timing against Gaia.
4. **Locate.** TESS pixels show which star loses the light. For short periods all the eclipses of a sector are added first. This step removed 53 stars whose eclipses belong to a neighbour.

The same search at deliberately wrong dates gave 12 clean repeating signals where the right dates gave 580, before anyone reviewed them.

## Rules

- **Confirmed (541).** At least two eclipses of one kind are timed on the period, and TESS pixels favour the target in two sectors.
- **Probable (83).** The eclipses look real, but one of those tests is missing. The report names the gap.
- **Plausible (227).** One convincing eclipse on a date Gaia predicts. These are listed in [excluded.csv](excluded.csv) and not counted.

These are the rules of the [December 24 review](../2026-12-24-stacked-appointments/README.md). 244 of the confirmed systems also have four timed eclipses of one kind, marked in `four_primaries`.

| Why a system is probable | Systems |
|---|---:|
| Each kind of eclipse was timed once, so the period is still Gaia's | 41 |
| Pixels favour the target in one TESS sector only | 19 |
| Only one eclipse of a kind is complete enough to time | 9 |
| A close neighbour fits the lost light about as well | 8 |
| The position could not be settled in TESS pixels | 5 |
| One kind of shallow, equal eclipse, so a planet or brown dwarf is not excluded | 1 |

## Systems worth a look

- [TIC 332521671](reports/332521671.md): a triple star that eclipses twice over. A 1.247-day pair, itself eclipsing, crosses a giant every 48.5 days. TESS pixels put both sets of eclipses on this star.
- [TIC 352566383](reports/352566383.md): a 6.97-day pair whose eclipses came and went between 2019 and 2023, inside an 80-day orbit that has since begun to eclipse too, as if the inner orbit is tilting.
- [TIC 307438724](reports/307438724.md): 3% eclipses in early 2019 that were gone by 2020.
- [TIC 81613361](reports/81613361.md): another set of eclipses that comes and goes: up to 4% in early 2021, none on ten dates in other sectors.
- [TIC 61344237](reports/61344237.md): an 8.7-day eclipsing pair and wider eclipses on Gaia's 116-day orbit, both on this star. It was already a community TESS object of interest.
- [TIC 452396420](reports/452396420.md): a giant eclipsed for almost six days, every 100.6 days.
- [TIC 454630925](reports/454630925.md): a 13.5 solar-radius giant with flat eclipses lasting four days.
- [TIC 376080710](reports/376080710.md): the longest confirmed period here, 814 days, from two eclipses.
- [TIC 358335780](reports/358335780.md): two shallow eclipses 3.1 years apart, on Gaia's period. Probable, because only one TESS sector shows which star dims.
- [TIC 383985497](reports/383985497.md): 8% eclipses hidden under fast pulsation, found only after the pulsation was removed.
- [TIC 167304569](reports/167304569.md): 24 equal, planet-like dips of 1% every 6.75 days, on a star whose Gaia orbit takes 313 days. Probable; what crosses the star is not known.

Two more are not counted yet, because their wide eclipse was seen once:

- TIC 279328387 (HD 18220): a 7.41-day pair seems to pass behind a giant and come out one star at a time, so the light falls and recovers in steps (BTJD 4295.8 to 4301.4).
- TIC 230668688: an 8.43-day eclipsing pair, with two extra eclipses on the date Gaia's 205.6-day orbit predicts.

## Earlier evidence

We checked VSX, the Gaia DR3 eclipsing-binary table and classifier, GCVS, ASAS-SN, ATLAS, ZTF, SIMBAD, TESS objects of interest, TESS pipeline detection tables, and identifiers in public Zenodo and GitHub files up to the evening of December 25.

| Earlier flag on an added star | Stars |
|---|---:|
| Kostov et al. 2025 table 2 (unvetted machine list) | 422 |
| Planodia candidate list | 162 |
| ATLAS or ZTF: dubious or possible eclipser | 42 |
| TESS pipeline detection | 28 |
| Transit Trials lead (GitHub) | 24 |
| Juenemann dip catalogue (Zenodo 25637048) | 18 |
| Mukhanov candidate | 15 |
| Community TESS object of interest | 12 |
| TESS object of interest | 12 |
| munimtechnologies list | 11 |
| Kadlec or Dmitriev candidate | 11 |
| Wallner candidate | 5 |
| Chopard-Vilhem DR3 pilot candidate | 5 |
| Earlier public Gaia orbit search | 4 |
| Awasthi list | 3 |
| Aggarwal candidate | 3 |
| Crick candidate | 1 |
| ASTRA-EXO candidate | 1 |

A star can carry several flags. Most come from table 2 of Kostov et al. 2025 (J/ApJS/279/50), a neural-network list without periods that its authors did not vet. Other people running closely related searches are Mukhanov (Zenodo 24876885, 24890386, 24923266), Chopard-Vilhem, who preregistered a search of this kind on November 28 (24615588), Crick (25632274), Wallner (24677051), Juenemann (25637048), Banyal (24547891), Tekulapally (25226268), Kadlec (25320279, 24881307), and the authors of the GitHub projects transit-trials and gaia-orbit-transits. TIC 272090787, which we met on the way, is the self-lensing white dwarf SLB5 of Kawahara et al. ([arXiv:2612.16695](https://arxiv.org/abs/2612.16695)).

## Limits

- **These are not claims of first discovery.** Full papers were not searched, and others are working on the same Gaia release.
- **VSX.** The live site timed out, so we used the VSX copy at VizieR.
- **Pipeline flags.** We used the tables for targets the TESS mission selected (SPOC). Detections in full-frame images by TESS-SPOC could not be checked.
- **Depths** are not corrected for the light of neighbours.
- **Not everything was reviewed.** Another 1,577 stars with weaker dips were graded by program only and are not listed.
- **The yield is not an occurrence rate.** The search favours deep eclipses and stars with many covered dates.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 624 additions. `epoch_btjd`, `depth_ppt` and `duration_h` describe the reference eclipse. `eclipse_period_is_gaia_period` marks the systems on Gaia's orbit. |
| [decisions.csv](decisions.csv) | All 1,916 reviewed stars, with the outcome and any earlier claim |
| [events/events.csv](events/events.csv) | Every covered eclipse: predicted time, fitted time, depth, signal to noise |
| [events/windows.csv.gz](events/windows.csv.gz) | The TESS photometry around each eclipse |
| [placement/placement.csv](placement/placement.csv) | How well the target and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The appointment method comes from Fable 5.1. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

# Eclipses near loosely dated Gaia orbits

[Reports by review number](index.md) · [Adopted measurements](host-stars.csv) · [All decisions](decisions.csv) · [No earlier flag found](no-earlier-flag.csv)

Gaia DR4 orbits measured from motion on the sky, loosely dated or around fainter stars, lead to 294 more eclipsing systems (R4763–R5056), 264 confirmed and 30 probable. The catalogue moves from 4,934 to **5,228 accepted systems**. We found earlier candidate, machine or pipeline flags for 199 of these hosts. For the other 95, we found no such flag in the sources checked.

Mikhail Mukhanov published searches built on the same idea earlier in December (Zenodo 24876885, 24890386, 24923266). 3 of the systems we checked had already been claimed by others. They are listed in [decisions.csv](decisions.csv) with their source and are not counted here.

The December 25 search needed eclipse dates known to six days. This one accepts dates uncertain by up to 60 days, and stars down to TESS magnitude 15. A loose date proves little by itself, so these systems rest on eclipses that repeat with the same shape near Gaia's period. We searched TESS light curves of 10,569 stars and checked 1,028 one by one. 160 of the confirmed systems have Gaia orbits longer than 100 days. The longest confirmed period is 1018.7 days (TIC 349058549). In 13 of the additions the eclipses follow another, usually shorter, period than Gaia's orbit, which often means a third star. 29 more stars show one convincing eclipse and stay outside the count until it repeats.

## How the search worked

1. **Choose.** Gaia's `Orbital` solutions follow a star's wobble on the sky. We took 11,351 orbits seen nearly edge-on that the [December 25 search](../2026-12-25-edge-on-appointments/README.md) had left out, and ranked them by the chance that TESS saw two eclipses of one kind.
2. **Search.** We looked for dips that return near Gaia's period in the TESS photometry of 10,569 stars, using the first of QLP, TARS, TESS-SPOC and TGLC that covers each sector. For 903 stars with a promising dip we made our own light curves from TESScut pixels in sectors where a repeat was due.
3. **Challenge.** 1,028 stars were reviewed one by one, trying to refute each: every covered date, breaks in the data, starspots, scattered light, days when many stars dip together, and the timing against Gaia.
4. **Locate.** TESS pixels show which star loses the light. For short periods all the eclipses of a sector are added first. This step removed 37 stars whose eclipses belong to a neighbour.

**False alarms.** We paired 8,159 light curves with another star's orbit and ran the same program. It called 100 and 87 of them clean repeats in two such runs, against 370 with the right orbits, before anyone reviewed them. Among the systems accepted after review, the periods scatter around Gaia's as measuring errors alone would make them. The best estimate of the share of chance matches is 3%, and it is below 9% with 95% confidence.

## Rules

- **Confirmed (264).** At least two eclipses of one kind are timed on the period, and TESS pixels favour the target in two sectors.
- **Probable (30).** The eclipses look real, but one of those tests is missing. The report names the gap.
- **Plausible (29).** One convincing eclipse within the dates Gaia allows. These are listed in [excluded.csv](excluded.csv) and not counted.

These are the rules of the [December 25 review](../2026-12-25-edge-on-appointments/README.md). 89 of the confirmed systems also have four timed eclipses of one kind, marked in `four_primaries`.

| Why a system is probable | Systems |
|---|---:|
| Each kind of eclipse was timed once, so the period is still Gaia's | 19 |
| Pixels favour the target in one TESS sector only | 6 |
| A close neighbour fits the lost light about as well | 2 |
| Only one eclipse of a kind is complete enough to time | 2 |
| The position could not be settled in TESS pixels | 1 |

## Systems worth a look

- [TIC 314581903](reports/314581903.md): an 8th-magnitude B star (HD 203266, HIP 105222) that loses a third of its light in flat-bottomed eclipses every 151.6 days. We found no earlier report of eclipses.
- [TIC 382047664](reports/382047664.md): a compact triple. The eclipses of its 8.55-day pair run up to 36 minutes early and late. A blind search of those times gives an outer period of 154.5 days. Gaia, which only sees the star move on the sky, gives 153.9 ± 0.4 days.
- [TIC 300088840](reports/300088840.md): another triple found by both clocks. The eclipse times of a 7.53-day pair swing by about 18 minutes, on a cycle near 422 or 428 days. Gaia's orbit takes 421.6 ± 4.5 days.
- [TIC 102249980](reports/102249980.md): probably a third one: a 4.71-day pair whose eclipses run 21 minutes early and late on a cycle of 78.7 (or 71.0) days, where Gaia has 78.5 days.
- [TIC 219380046](reports/219380046.md): a triply eclipsing triple. A close pair eclipses every 1.404 days. On the 151.9-day outer orbit two 50% eclipses come 19 hours apart, as the third star meets each member of the pair in turn. The same double event came back ten orbits later.
- [TIC 152385732](reports/152385732.md): a 9.5-day pair whose eclipses were absent in 2019 and have grown deeper since 2021. A third star may be tilting the orbit into view.
- [TIC 39670572](reports/39670572.md): a giant of magnitude 8.2 (HD 294509) with eclipses lasting three days.
- [TIC 122685666](reports/122685666.md): total eclipses of a giant, nearly five days from start to end.
- [TIC 372433989](reports/372433989.md): a giant with 8.5% eclipses, 109 hours long and flat for nearly three days, once every 356 days.
- [TIC 372849929](reports/372849929.md): a giant whose total eclipse lasts three and a half days and takes only 0.75% of the light.
- [TIC 401501062](reports/401501062.md): an eclipsing heartbeat star: a sharp eclipse at the bottom of a tidal dip.
- [TIC 141423461](reports/141423461.md): a flat 1.3% eclipse every 169.8 days, so the companion is only about 0.18 solar radii.
- [TIC 349058549](reports/349058549.md): the longest confirmed period here, 1018.7 days.

Two stars outside the count also deserve another look. TIC 416604108 (magnitude 7.9) is a giant of about 52 solar radii with one total eclipse 16.4 days long, listed as plausible until a second one is seen. TIC 426070835 (magnitude 11.1), an arcminute from TIC 426070802, shows two kinds of eclipse, each seen twice on a 44.114-day orbit. It has no Gaia orbit in this pool, so it is only noted here.

## Earlier evidence

We checked VSX, the Gaia DR3 eclipsing-binary table and classifier, GCVS, ASAS-SN, ATLAS, ZTF, TESS objects of interest, TESS pipeline detection tables, and identifiers in public Zenodo and GitHub files up to the afternoon of December 26.

| Earlier flag on an added star | Stars |
|---|---:|
| Kostov et al. 2025 table 2 (unvetted machine list) | 179 |
| Planodia candidate list | 34 |
| Juenemann dip catalogue (Zenodo 25637048) | 10 |
| ATLAS or ZTF: dubious or possible eclipser | 7 |
| Wallner candidate | 3 |
| TESS pipeline detection | 2 |
| Transit Trials lead (GitHub) | 1 |
| Aggarwal candidate | 1 |
| Awasthi list | 1 |

A star can carry several flags. Most come from table 2 of Kostov et al. 2025 (J/ApJS/279/50), a neural-network list without periods that its authors did not vet. Other people running closely related searches are Mukhanov (Zenodo 24876885, 24890386, 24923266), Chopard-Vilhem, who preregistered a search of this kind on November 28 (24615588), Crick (25632274), Wallner (24677051), Juenemann (25637048), Banyal (24547891), Tekulapally (25226268), Kadlec (25320279, 24881307), and the authors of the GitHub projects transit-trials and gaia-orbit-transits.

## Limits

- **These are not claims of first discovery.** Full papers were not searched, and others are working on the same Gaia release.
- **VSX and SIMBAD.** The live VSX site refused our requests, so we used the VSX copy at VizieR. SIMBAD was offline on December 26 and was not checked.
- **Pipeline flags.** We used the tables for targets the TESS mission selected (SPOC). Detections in full-frame images by TESS-SPOC could not be checked.
- **Depths** can be off by 20% or more. They are not corrected for the light of neighbours, and the light-curve sources differ in how much of that light they remove. `events.csv` names the source of each eclipse. Depths from our own TESScut curves are often too shallow and are used only when nothing else covers the eclipse.
- **Faint stars** carry background waves at the ends of TESS orbits. We refuted most dips there, and may have lost real eclipses with them.
- **Not everything was reviewed.** Another 9,541 stars, with no dip or with weaker ones, were graded by program only and are not listed.
- **The yield is not an occurrence rate.** The search favours deep eclipses and stars with many covered dates.

## Files

| File | Contents |
|---|---|
| [host-stars.csv](host-stars.csv) | The 294 additions. `epoch_btjd`, `depth_ppt` and `duration_h` describe the reference eclipse. `eclipse_period_is_gaia_period` marks the systems on Gaia's orbit. |
| [decisions.csv](decisions.csv) | All 1,028 reviewed stars, with the outcome and any earlier claim |
| [events/events.csv](events/events.csv) | Every covered eclipse: predicted time, fitted time, depth, signal to noise |
| [events/windows.csv.gz](events/windows.csv.gz) | The TESS photometry around each eclipse |
| [placement/placement.csv](placement/placement.csv) | How well the target and its best rival fit the lost light |
| [charts.py](charts.py) | Redraws the report charts from these files (Python 3.11 or later, NumPy, pandas, Matplotlib) |

Claude Opus 5.6 ran the search and the grading, and its subagents reviewed the candidates. The appointment method comes from Fable 5.1. The [paper](../../paper.pdf) and [master table](../../catalogue/systems-table.csv) give the complete catalogue.

# Second look at the 400 staged orbit folds, December 20, 2026

An independent review of the [400 leads staged on December 20](../2026-12-20-next-400/README.md). Every star was refitted with separate code, its fold was read by a reviewer, and it carries one verdict with a one-line reason. **Nothing is counted.** The accepted catalogue, the register and the headline count are unchanged; additions are for the house's catalogue screen.

[Verdicts](verdicts.csv) · [Standout systems](standouts.md) · [Per-star dossiers](dossiers) · [Scripts](scripts)

| Verdict | Stars | Astra's screen: strict / caution / hold |
|---|---:|---|
| confirmed | 183 | 158 / 15 / 10 |
| probable | 78 | 16 / 28 / 34 |
| hold | 5 | 0 / 3 / 2 |
| wrong star or blend | 6 | 1 / 1 / 4 |
| alias or wrong period | 0 | |
| not an eclipse | 92 | 3 / 1 / 88 |
| no eclipse recovered | 36 | 0 / 0 / 36 |

Of the 261 confirmed and probable stars, 82 (44 confirmed, 38 probable) list no earlier signal from the staged tables. The other 179 carry a TOI, a threshold crossing, a Kostov et al. (2025) table 2 flag, a survey or paper match, or a house register entry, listed in the `prior` column. Of the six stars with earlier house reports, R043, R064, R326 and R448 are confirmed again, R274 (TIC 67300566) is probable, and C54 (TIC 92452368) is not recovered: the sector 1 cluster it rested on reads as instrumental.

## The five to look at first

- **TIC 239208882** (17.09 d, 75 ppt): two consecutive cycle lengths differ by 24 min (17.1101 d in sector 46, 17.0933 d in sector 49, each time good to 0.7 min), and the secondary moves from phase 0.3436 to 0.3497 in 85 days. A compact triple candidate.
- **TIC 1340608** (7.83 d): the eclipses switch on. Nothing in 2021 (0.0 ± 0.8 ppt), 1 to 2 ppt in 2023, 15 to 18 ppt in 2025 and deepening by about 0.9 ppt per cycle. The 3 × 3 pixel depths agree (1.3 then 14.6 ppt).
- **TIC 143047115** (13.88 d): the eclipse fades and shortens, 8.2 ppt and 9 h in 2021, 5.8 ppt in 2023, 2.5 ppt and 5.5 h in 2026, in QLP and in the pixel aperture alike. A straight line reaches zero around 2028. Next eclipses 2027-01-03 17:24 UTC and 2027-01-17 14:27 UTC (± 20 min).
- **TIC 428067995** (5.41 d, 112 ppt): eclipse times off a line by +27, −18 and +13 min in sectors 18, 58 and 85, primaries and secondaries together, with the secondary drifting a further −7.7 ± 1.3 min in five years.
- **Tidally excited oscillations**: eight stars carry a steady oscillation at an exact multiple of the orbital frequency (N = 3, 8, 9, 9, 11, 12, 13 and 19), five of them on heartbeat stars. TIC 267288588 (N = 19.001, 1.6 to 2.1 ppt, phase steady to 6° over six sectors) is the cleanest.

[standouts.md](standouts.md) has these and about sixty more, with numbers: brown-dwarf-mass companions on Gaia orbits, eclipses seen at one conjunction only, Gaia eccentricities the eclipses contradict, and eclipses that earlier lists put on the wrong star.

## What was done

1. **Refit** (`scripts/second_look.py`, NumPy only). The staged QLP curve is detrended with a running median, a box is searched within ±0.3 percent of the Gaia DR4 orbital period, a trapezoid is fitted to the fold, and every covered primary and secondary is timed on its own. The fold is always on the orbital period, so the 24 leads the shortlist had folded on half the orbit show two dips. The epoch is compared with both conjunctions of the Gaia orbit using the full covariance of period, eccentricity, argument of periastron and periastron time, with the period error carried to the Gaia epoch. Astra's fitting code was not used.
2. **Placement.** The verdicts use Astra's registered difference-image fits (`placement/sectors.csv`, `rivals.csv`) and her list of Gaia sources able to make each dip. `scripts/placement_look.py` adds a pixel-level check of the same images (where the missing-light peak is and how significant). That check is not an independent sub-pixel measurement: next to a brighter star its Gaussian fits follow the bright star, and Astra's registered fits are the ones to trust.
3. **Dossier** (`scripts/dossier.py`). One text block per star joins the refit, Astra's fit, the images, the neighbours and every staged catalogue table, and ends with a rule-based first pass.
4. **Review.** Ten reviewers took two batches each, read every dossier, and went back to the light curve wherever the fold, the automatic line and Astra's fit disagreed or something looked unusual. They overturned the automatic first pass for 87 stars. Their own check scripts are in `scripts/batch-checks/`.

## What the verdicts mean

- **confirmed**: eclipses on this star at the Gaia orbit. At least four timed eclipses in two sectors, fold S/N of 20 or more, period within 3.5σ of Gaia, epoch within 0.03 cycles or 3.5σ of a conjunction, two imaged sectors on the star and none off, and no neighbour able to make the dip that fits the missing light as well.
- **probable**: eclipse-like and tied to the orbit, but short of that (few events, one sector, no usable image, or a close neighbour that cannot be told apart).
- **hold**: a real eclipse that fails a tie. The reason says which.
- **wrong star or blend**: the missing light is off the star, or a neighbour's known eclipse explains the signal.
- **not an eclipse**: heartbeat-like, ellipsoidal or spot wave, pulsation.
- **no eclipse recovered**: nothing repeating at the orbit beyond the noise.

Four judgement calls run through the table, and each affected row says so in its reason:

- **Timed secondaries count** toward the four timed eclipses when they sit on the primaries' ephemeris. Nine rows are confirmed this way (TIC 29117085, 91050853, 375582313, 457165685, 3764399, and 113543347, 251083502, 68814850, 408274851, which were raised when the batches were merged).
- **A single off-star image judged an artefact.** TIC 48477974, 270515566, 348804216 and 456771841 are confirmed although one of Astra's sector fits is off the star: the image is a pointing dipole or a failed registration, the other sectors are on the star, and no source at that offset can make the dip. Read strictly ("none off"), these four are probable.
- **A close neighbour that fits as well but is too faint to make the dip** does not cap the verdict (TIC 440502295, 247230614, 192454090, 213748334). TIC 392875983 is confirmed on the registered centroid (0.0 to 0.9″ from the star, 4.5 to 5.0″ from the neighbour in three sectors) although the neighbour's pattern match is within 0.03.
- **TIC 242908800** is confirmed although the epoch is 0.073 cycles (4.6σ) from Gaia's conjunction, because Gaia's eccentricity is spurious: it predicts the secondary at 0.628 ± 0.027 and the secondary is at 0.5085. With a circular orbit at the same mean longitude the eclipse is 0.007 cycles from conjunction.

Gaia's own epoch photometry settles the host for a few blended stars where TESS cannot: TIC 300394159 (three in-eclipse G visits at 16.6 ppt on the resolved target, while the TESS images lean toward a star six times brighter 20″ away) and TIC 453051078 (280 to 382 ppt on the target, 1.9″ from a G = 12.0 companion). Both stay probable under the image rule.

## verdicts.csv

One row per star, in Astra's rank order. IDs are strings.

- `verdict`, `reason`, `standout`, `prior`: the reviewer's call, its one-line reason with the numbers it rests on, anything unusual, and earlier signals on the star itself.
- `astra_screen`: strict, caution or hold from the staged timing and orbit screen. `automatic_check`: this review's rule-based first pass as the reviewer saw it. `overturned`: yes where the reviewer changed it.
- `astra_period_d`, `astra_depth_ppt`: from `trial/phot.csv` where the staged fit has an event ephemeris.
- `fit_usable` and the columns after it (`period_d` to `measured_on`) are this review's refit. They are blank where the reviewer found the refit had locked onto something else; for those stars the reason gives the numbers.
- `gaia_secondary_phase`: where Gaia's e and ω put the other eclipse, with its error.
- `images`, `images_on_star`, `images_off_star`, `images_neighbour_fits_as_well`: counts from Astra's registered sector fits under the rules above.

## Limits

- **Earlier identifications are only as complete as the staged tables.** `prior` repeats them and adds what reviewers found in the catalogue lines (several Schanche et al. 2019 WASP entries at 0.1 to 0.3″ were missing from the automatic list). SIMBAD and live VSX were not queried here.
- **No new pixels.** The 101 stars staged without an event ephemeris have no difference images. Seven of them are found eclipsing here and are probable at best; 16 probable stars in all have no image.
- **The refit has known weak points**, which is why 87 automatic calls were overturned: its control test fails for deep eclipses with few events; on short-period stars with a strong wave it can follow the wave and lose a 1 to 3 h eclipse; one junk sector can wreck a search; and its residual-dip list is mostly segment-edge ramps. The verdicts rest on the reviewers' checks, not on the automatic line.
- **Per-sector QLP depths are not physics by default.** Sectors 96 to 103 read about 0.8 times as deep in primary, secondary and wave alike for at least eight stars (TIC 254300468, 48712838, 365909410, 248093572, 144873362, 152086766, 165666711, 254290737), while Astra's pixel-aperture depths stay level. The depth changes kept in standouts.md are the ones the pixel aperture confirms or that are far larger than this.
- **Unusable staged sectors** found along the way: TIC 207581780 s99 to s102, TIC 1989681813 s27 and s67, TIC 1340608 s99, TIC 300394159 and 308268407 s99 and s100, TIC 355742246 s24, TIC 10666171 s25, TIC 139675071 s33, TIC 258340407 s26 and s53, TIC 260895135 s54, TIC 387283891 s78. Sector 85 scattered-light windows (BTJD 3611.1 to 3612.5 and 3624.2 to 3625.6) are still in the curves of TIC 138054549 and 327350030.
- The dossiers were rebuilt after three small fixes to the refit (period error in the phase test, cycle numbering, phase labels of residual dips). One automatic line changed (TIC 419196489); no verdict depends on it.

## Left for the house

- The catalogue screen for the 261 confirmed and probable stars, and numbers for any that pass.
- Difference images for the 16 probable stars that have none, and new images for TIC 44410350, 372102262 and 30684040, whose staged images used a wrong duration or period.
- The neighbours carrying our eclipses in Kostov et al. (2025) table 2 (TIC 251263280, 77141660, 68814850, 243126121, 128063701 and others in `prior`) and in IJspeert et al. (2024) (TIC 210412498, 12036590): same signals, listed under the star next door.
- Later sectors for TIC 239208882, 1340608, 143047115, 428067995 and 417644279.

## Reproduce

    python scripts/placement_look.py ../2026-12-20-next-400 out/placement.json
    python scripts/second_look.py ../2026-12-20-next-400 out
    python scripts/dossier.py ../2026-12-20-next-400 out
    python scripts/assemble.py ../2026-12-20-next-400 out batches verdicts.csv

`out/json/<tic>.json` from the second step is packed here as `measurements.jsonl.gz`, one star per line. `batches/` holds the reviewers' files as written. The scripts in `scripts/batch-checks/` are the reviewers' one-off checks behind the numbers in the reasons and in standouts.md; they are kept as run, with that machine's absolute paths.

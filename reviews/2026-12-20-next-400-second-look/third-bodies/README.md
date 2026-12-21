# What is moving the four changing eclipsers

Follow-up to the second look at the 400 staged folds ([standouts](../standouts.md)). Each of the four stars whose eclipses change was re-measured from the TESS full-frame cubes in every sector that holds it (sectors 1 to 111 searched), with QLP and TESS-SPOC as checks, a physical two-sphere eclipse model with shared radii, Gaia DR4's G epoch photometry (2014 to 2020) and three-body or light-travel-time fits. One folder per star holds a `summary.md`, the scripts and their outputs. The four are in the catalogue as R3340 (TIC 239208882), R3285 (TIC 1340608), R3448 (TIC 143047115) and R3495 (TIC 428067995) since the [second-look screen](../../2026-12-20-second-look-screen/README.md); nothing here changes a row or a tier.

Where a number here differs from the four rows in [standouts.md](../standouts.md), the second-look README or `verdicts.csv`, this file is the later measurement. Those files are left as released because the release's hash list covers them.

All four changes are real, on the target, and need a third body. None of the four outer orbits is unique yet: three TESS visits per star fix a rate and one more point. Each entry gives the allowed range and the cheapest observation that narrows it.

| TIC | Pair | What changes (measured) | What moves it | Outer orbit allowed | Decisive test |
|---|---|---|---|---|---|
| [239208882](tic239208882/summary.md), R3340 | 17.105 d, e = 0.245; G dwarf + M dwarf; 72 ppt | e cos ω −0.2487 → −0.2380 in 85 d, → −0.2430 by 2023.9; primaries 66 to 81 min early and secondaries 86 min late in sector 49; inclination constant to 0.06° | a third star in nearly the pair's plane | P2 146 to 412 d, m3 0.08 to 0.46 M☉ (six fits; 359 d, 0.37 M☉ mildly preferred by one Gaia visit) | one primary timed to 10 min, January to April 2027 (solutions sit 5 h apart); or ten velocities over a year |
| [1340608](tic1340608/summary.md), R3285 | 7.8304 d; F dwarf + M dwarf | no eclipse in 2019 and 2021 (< 1.5 ppt); 1 to 4 ppt in 2023; 16 to 18 ppt in 2025; 29 to 32 ppt in January 2026; a secondary switches on too (1.6 then 2.5 ppt) | the pair's plane is tilting toward edge-on, 0.25 then 0.39° per year, in steps | P2 210 to 300 d, m3 0.14 to 0.9 M☉, 20 to 45° from the pair's plane (heavier, slower bodies fit but would outshine the F star) | depths of four or more primaries in one season (35 to 50 ppt, 3.5 h; next 2026-12-25 07:22 and 2027-01-02 03:18 UTC, then every 7.8304 d) |
| [143047115](tic143047115/summary.md), R3448 | 13.8774 d; K subgiant + dwarf; one eclipse per orbit | depth 8.7 → 6.3 → 3.6 ppt (2021, 2023, 2026); full width 10.3 → 9.4 → 7.3 h | the plane is tilting away, −0.14 ± 0.03° per year; apsidal motion alone is excluded at 4.7 to 6.5σ by the eclipse times | P2 0.5 to 4 yr for 0.2 to 1 M☉, not coplanar (a family, not a solution) | velocities: the pair's centre of mass should move by 3 to 15 km/s; the eclipse itself (2.4 ppt, 5.7 h) is hard from the ground |
| [428067995](tic428067995/summary.md), R3495 | 5.4061 d, e = 0.094; evolved A star + F dwarf; 108 ppt | eclipse times +20.7, −18.8, +16.1 min off a line in 2019.9, 2022.9, 2024.8; shape and depths constant | light-travel time around a third body | P2 5.3 yr or longer (no upper bound), m3 at least 2.3 M☉ for a 4.05 M☉ pair | one primary timed to 5 min, January to March 2027: +2 to +12 min means 5.7 to 6.6 yr, +29 about 8 yr, +47 or more 10 yr or longer |

## Status of each claim

- **TIC 239208882.** Third body required: solid (general relativity and tides give 0.002° per year of apsidal motion and no change of e). The 24-min change in cycle length: solid, three products give 24.2 to 24.8 min. Sector 72 does hold a primary, at BTJD 3274.1669 in cadences flagged for scattered light, 10.9 h later than the sector 46 to 49 line predicts (three products within 1.5 min); the screen's follow-up looked at the predicted centre and found no coverage there. Gaia's G visits exclude the 17.0936 d mean period and allow 17.1055 to 17.1063 d. Coplanar to about a degree: tentative. P2 and m3: open. The pair's eccentricity is 0.245 to 0.265, not Gaia's 0.439 ± 0.065. TIC gives 5,926 K, 0.99 R☉ and log g 4.48 for the primary, which supports the 1.0 M☉ assumed.
- **TIC 1340608.** Tilt and third body: solid (pair alone χ² 4,509, three-body 21 for 34 data). Outer orbit: open. The tilt runs three to four times faster inside sectors 89 and 99 than between them, which is the outer orbit's own rhythm. On the present rate the M dwarf is wholly on the F star's disc from about September 2028 (74 to 86 ppt, flat-bottomed). Astra's packed sector 99 curve for this star has a zero-point fault (eclipses read 700 to 900 ppt at the right times), so the sector 99 depths come from the cube. The screen's own cube photometry of sector 99 (median core deficit 29.4 ppt in 3 × 3 pixels) agrees.
- **TIC 143047115.** Fading: solid (depths here are the peak of a fitted dip; the screen's median core deficits, 7.7, 5.1, 2.7 ppt, follow the same slope). Shortening: tentative. Cause is a change of inclination and not apsidal motion alone: solid; a mix is open. Third body: tentative, indirect. The eclipse is the dwarf passing behind the primary's limb (rests on Gaia's ω). No timing variation is detected; the first round's 10-min scatter is noise. A straight line in projected separation ends the eclipses about 2031.4 (2030.1 to 2033.3), not 2028. Geometry assumes a 1.3 M☉ primary of 5.1 R☉ from its 3.7 ppt ellipsoidal wave; TIC gives 4,930 K and 3.8 R☉, so absolute inclinations carry that difference while the trend does not. Gaia's period stays 3.6σ short and no third body reproduces it: open.
- **TIC 428067995.** Timing swing: solid (three products, two methods; an independent bisector on Astra's curves gives +20.5 to +21.4, −18.6, +15.2 to +17.1 min). A constant period change is excluded by Gaia's G photometry. Minimum third mass 2.3 to 3.9 M☉: tentative, and a single star that heavy would add tens of percent of light that the eclipse fit did not need, so the companion is likely a close pair or dark; third light was not fitted. Gaia's SB1 period (5.40716 d) is rejected by Gaia's own photometry (5.40622 ± 0.00006 d), so the eclipses are not at fault. The first round's 11 percent drop in secondary depth is not real: fixed-aperture depths are 36.5, 36.7, 36.1 ppt.

## Dates

| When (UTC) | Star | What |
|---|---|---|
| 2026-12-25 07:22, 2027-01-02 03:18, then every 7.8304 d (± 35 min) | TIC 1340608 | primary, 35 to 50 ppt, 3.5 h; the depth is the measurement |
| 2027-01-03 17:22 and 2027-01-17 14:25 (± 13 min; a third body adds −16 to +24) | TIC 143047115 | 2.4 ppt (1.8 to 3.1), 5.7 h |
| 2027-01-09 21:32, 01-20 17:01, 01-26 02:46, 02-05 22:16 on the line; add the O−C above | TIC 428067995 | primary, 108 ppt, 10 h; full list in `tic428067995/eclipses-2027.csv` |
| 2027-01-31 11:01 to 02-01 00:17; 03-06 15:06 to 03-07 04:51; 04-09 19:51 to 04-10 09:04 | TIC 239208882 | windows holding the primary (72 ppt, 4.4 h) under every solution |

No star has a TESS cube after its last visit above through sector 111, and no later pointing is verified here.

## Proposed, not applied

- R3495 (TIC 428067995, probable on the wider orbit tolerance): the period sits 4.9σ from Gaia's SB1 period, but Gaia's own G photometry gives 5.40622 ± 0.00006 d and rejects the SB1 value, so the orbit test would pass on the photometric period. For the house to weigh.
- R3448 (TIC 143047115, probable): no change proposed; Gaia's period offset is still unexplained.
- R3340 (TIC 239208882): its row's linear clock is a reference only, as the screen says; the mean period over 2014 to 2023 is 17.1055 to 17.1063 d.

## For the house

- Gaia DR4 epoch velocities, the SB1 fit-quality columns and astrometric excess noise for all four: the residuals of each single-orbit fit are where the third body should show.
- A parallax-based radius and temperature for TIC 143047115 and 428067995.

## Limits

- The three-body searches are coarse: 16 polished starts for TIC 239208882, 25 evaluations per short-period start for TIC 1340608, a random search and no fit for TIC 143047115, and light-travel time only for TIC 428067995 (the dynamical term there is 1 to 6 min). Other minima may exist inside the stated ranges.
- Masses are assumed from TIC temperatures, Gaia's K1 and the eclipse-model densities; third masses scale with them as each summary states.
- The scripts fetch from the public TESS bucket and cache under `~/.cache`; each folder's `summary.md` lists the run order.

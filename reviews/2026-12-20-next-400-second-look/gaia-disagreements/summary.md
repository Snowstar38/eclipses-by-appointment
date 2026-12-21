# Eclipses that disagree with Gaia DR4's spectroscopic orbit: which side is at fault

Follow-up to the [second look](../standouts.md) and the house's [screen](../../2026-12-20-second-look-screen/README.md). Four stars were re-measured in every TESS sector that holds them (sectors 1 to 111 searched; full-frame cubes, TESS-SPOC, QLP) and against Gaia DR4's G epoch photometry, which spans the same years as Gaia's velocities. Six more were checked for eccentricity from the staged curves. Nothing here changes a row or a tier; where a number differs from `standouts.md`, `verdicts.csv` or the house's reports, this file is the later measurement.

| TIC | Row | Disagreement | Measured here | At fault | Status | What settles it |
|---|---|---|---|---|---|---|
| 285396965 | held | eclipse 0.045 cycles before conjunction B of an SB2 orbit, e = 0.62 | six eclipses 2020.4 to 2024.6 on one line to 1 min, P = 18.2081664 ± 0.000004 d; five Gaia G visits in eclipse 2016.0 to 2019.3 on the same line, 0.0 ± 0.4 h; no second eclipse above 1 ppt at any phase | Gaia's orbit (T_p, ω or e), by 5.6σ at the least; the orbit did not move | no real change: solid. Which element: open | five or six velocities across four days around one eclipse |
| 444131502 | R3498, probable | period 4.4σ above Gaia's; rival star 2.15″ away | P = 16.68768 ± 0.00002 d, linear to 5 min over 2020.6 to 2025.6; Gaia G: the target loses 18.2 ppt (27σ) at 2015.83, 0.45 h from the TESS line, while the rival and a second neighbour stay flat at the same visit | Gaia's period error; the eclipser is the target | period held since 2015.8: solid (one deep visit). Target not rival: solid | already settled by Gaia G; a seeing-limited eclipse image would repeat it |
| 13495201 | R3421, probable | period 3.65σ above Gaia's | P = 18.39937 to 18.39940 d by product, linear to 1 min; one Gaia G visit in the core at 2016.78 shows 6.3 ppt (3.9σ) on the TESS line | Gaia's period error, or chance | tentative | velocities; or one more Gaia-era archival eclipse |
| 258340407 | R3351, confirmed | period 3.3σ above Gaia's | P = 11.739880 ± 0.000024 d, linear to 4 min; no Gaia G visit in eclipse | Gaia's period error, or chance | open (no direct test) | velocities |

## TIC 285396965

**Times.** Sectors 26, 40 and 80 are the only ones with the star. Each holds two eclipses, so six, not three: 2030.279 lies in quality-flagged frames of sector 26, 3486.932 in scattered light in sector 80, and 3505.1407 is clean. TESS-SPOC SAP times (BTJD, error in minutes, O−C in minutes from the line):

| Cycle | Sector | Mid-eclipse | Error | O−C | Depth (ppt) | Cube 3 × 3 time |
|---|---|---|---|---|---|---|
| −81 | 26 | 2012.07120 | 0.3 | +0.5 | 82.8 | 2012.07112 |
| −80 | 26 | 2030.27900 | 0.3 | 0.0 | 82.6 | 2030.27911 |
| −60 | 40 | 2394.44211 | 0.3 | −0.3 | 82.6 | 2394.44200 |
| −59 | 40 | 2412.65026 | 0.3 | −0.3 | 83.4 | 2412.65102 (flagged frames, ± 10 min) |
| 0 | 80 | 3486.93186 | 0.8 | −0.6 | 84.1 | 3486.93160 (scattered light) |
| 1 | 80 | 3505.14067 | 0.3 | +0.3 | 81.9 | 3505.14066 |

T = 3486.93230 + 18.2081664 n (± 0.000004 d; four products agree to 0.000011 d). Period by epoch: 18.208147 ± 0.000013 (2020.4 to 2021.5), 18.208174 ± 0.000008 (2021.5 to 2024.6). No timing variation above 1 min. The eclipse is V-shaped, 83.0 ppt, 4.8 h from first to last contact (the 4.0 h of the first round is a box width). The lost light sits 2 to 5″ from the aperture's light centroid in all six events, sector 80 included.

**Gaia's own photometry.** 183 G visits, 2014.82 to 2020.04, scatter 2.0 ppt. Five fall in eclipse on four cycles (2016.01, 2016.16 twice, 2018.50, 2019.25) with deficits of 43, 84, 42, 68 and 72 ppt where the TESS template gives 43, 81, 39, 78 and 68; three visits just outside show none. Free fit: P_G = 18.20816 ± 0.00021 d (bootstrap ± 0.0007), eclipse 0.00 ± 0.10 h from the TESS line (bootstrap ± 0.43 h), G depth 1.04 of the TESS depth. The eclipse kept its period and its phase from 2016 to 2024.

**Gaia's orbit.** P = 18.20806 ± 0.00197 d (the eclipse period is 0.05σ away, so this is the same pair), e = 0.623 ± 0.034, ω = 342.4 ± 5.8°, T_p = BTJD 939.442 ± 0.067. The eclipse falls 1.653 d (0.0908 cycles) before T_p; conjunction B is 0.835 d before T_p and conjunction A 1.717 d after it. Eclipse minus conjunction B = −0.818 d = −0.0449 cycles (−7.3σ of the conjunction's 0.111 d error); minus conjunction A = −0.185 cycles.

- Sensitivity of conjunction B: −0.0173 d per degree of ω, +0.033 d per 0.01 of e, 1 d per day of T_p.
- ω alone must move +33.3° (to 15.8°, 5.7σ). The other conjunction would then sit 0.138 cycles later at 0.71 of the separation and should eclipse more deeply; nothing is there (0.01-phase bins of 0.27 to −0.22 ppt across phases 0.10 to 0.22).
- T_p alone must move −0.818 d (12σ). The other conjunction then sits 0.140 cycles later at 1.46 of the separation, which a grazing eclipse would miss. This is the only single-element change that matches one eclipse per orbit.
- The nearest point of Gaia's four-element error ellipsoid that puts conjunction B on the eclipse is 5.6σ away (e 0.50, ω 0.7°, T_p +0.14 d, P +0.0036 d) and again predicts a second eclipse of similar depth 0.19 cycles later. Conjunction A cannot be reached (35σ).
- Counting T_p from J2016.0 instead of J2017.5 does not help (the eclipse would land 0.045 cycles after conjunction B); five other SB2 orbits of the batch pass on J2017.5.

**A real change is excluded.** Moving ω by 33° between Gaia's mean epoch and TESS needs 6.7° per year (general relativity gives 0.0035° per year, so a close third body) and would shift the eclipse by 19.6 h against a fixed period. Gaia's G eclipses, taken in the same years as Gaia's velocities, sit on the TESS line to 0.4 h, and the six TESS eclipses show no timing variation. The offset was already present inside Gaia's own time span.

**Why the SB2 solution is suspect.** K1 = 22.9 km/s with e = 0.62 on an edge-on orbit gives f(m) = 0.0109 M☉, a 0.27 to 0.33 M☉ companion for a 1.1 to 1.5 M☉ primary; two comparable stars seen edge-on would give K1 of 67 to 75 km/s. A companion that small would not show lines in Gaia's spectrometer. The eclipse shape needs a radius ratio of 0.30 or more (rms 3.6 ppt at 0.26, 1.08 at 0.30, 0.82 to 0.95 from 0.32 to 1.2; grazing for every ratio from 0.30 up), so R2 is 0.36 R☉ or more for R1 of 1.2 R☉ or more, larger than a 0.3 M☉ dwarf (about 0.3 R☉). The speed at conjunction gives (a/R1) g = 29 to 33 for a faint companion, with g = (1 ± e sin ω)/√(1 − e²): g of 1.0 to 1.6 for R1 of 1.2 to 1.7 R☉, spanning Gaia's 1.04 (A) and 1.52 (B), so the duration does not pick a conjunction without a measured radius. Status: tentative.

**Second eclipse.** TESS-SPOC SAP covers every phase outside the primary at least once and 94 percent of phases twice or more. The deepest single 2, 4 and 6 h boxes are 1.2 to 1.3 ppt (errors 0.2 to 0.4 ppt) at phases 0.91, 0.23 and 0.95, and the fold shows none of them (0.01-phase bins within ± 0.3 ppt, one bin of −0.7 ppt at phase 0.345). The fold shows no periastron brightening above about 0.3 ppt (the 1.5 d running median removes part of a one-day pulse, and e = 0.62 with a 0.3 M☉ companion predicts only 0.3 to 0.6 ppt, so this does not test Gaia's e).

**Dates.** Mid-eclipse, barycentric UTC, ± 2 min: 2027-01-10 01:09, 01-28 06:08, 02-15 11:08, 03-05 16:08, 03-23 21:08, 04-11 02:07, 04-29 07:07, 05-17 12:07, 06-04 17:07, 06-22 22:06 (full list in `tic285396965-output.txt`). Gaia's elements put periastron 1.65 d after each; conjunction B with Gaia's e and ω puts it 0.83 d after. Velocities at −1, 0, +0.8, +1.7 and +3 d of one eclipse separate the two (the primary's velocity changes by tens of km/s through periastron) and give K1 and e afresh.

## TIC 444131502 (R3498)

**Times.** Sectors 27, 67, 92, 94 only; QLP and cubes. Cube 3 × 3: T = 3796.76447 + 16.687680 n (± 0.000022 d; QLP 16.687656, 5 × 5 aperture 16.687665). O−C: −1.4, −3.1, +5.3, +3.2, −0.8, −4.3 min at cycles −105, −40, −39, 1, 4, 5 (errors 2.3 to 4.1 min; χ² 6.8 for 4). P = 16.687719 ± 0.000042 (2020.6 to 2023.7) and 16.687632 ± 0.000048 (2023.6 to 2025.6): no change. Adjacent pairs give 16.6935 ± 0.0036 and 16.6853 ± 0.0027 d, which fixes the cycle count across the gaps (one cycle more or fewer between sectors 27 and 67 needs 16.44 or 16.95 d). No eclipse at half the period (−0.25 ± 0.17 ppt at phase 0.5).

**Depth.** Fixed 3 × 3 aperture: 15.6, 15.7, 15.7, 15.8, 14.9, 15.2 ppt (± 0.5). The first round's 15 percent fall in sector 94 is QLP's aperture (19.4 to 15.6 ppt there), not the star. On the target alone, after removing the two neighbours' light, the eclipse is 18.7 ppt.

**Gaia G, target and neighbours.** Target: 67 visits, scatter 0.67 ppt. Its deepest visit by far, 18.2 ppt (27σ) at BTJD 325.7084 (2015.83, cycle −208), is 0.45 h from the centre predicted by the TESS line; the visit 1.82 h after another centre (2019.89) shows 2.9 ppt where the template gives 4.4. At the same two visits the rival 2.15″ away (Gaia 6750715113501093632, G = 15.21, 9.3 percent of the target; it would need a 202 ppt eclipse) shows +1.4 and −8.6 ppt on a scatter of 11 ppt, and the second neighbour (…547136, G = 15.79) +1.9 and +1.2 ppt on 2.5 ppt. The eclipser is the target. Carrying one period from the Gaia visits to the TESS epoch, the χ² gain over no eclipse is 725 at the TESS period and 21 at Gaia's; the only other period that reaches the deep visit is 16.6072 d (one more cycle), which TESS excludes. Mean period from 2015.83 to 2023.3: 16.68778 ± 0.00017 d, 4.5σ from Gaia's 16.67368 ± 0.00315; on Gaia's period the eclipse would miss that visit by 2.6 d. The chance that one unrelated deep visit lands within 2.5 h of a predicted centre is 1.2 percent.

**Why not a real change.** The photometric period in Gaia's years equals the TESS period, so the pair's period did not change between the two. A light-travel-time origin for a 0.084 percent period difference would need the pair's velocity to change by 250 km/s.

**The orbit is this pair's.** The eclipse is +0.065 ± 0.030 cycles from conjunction A. Gaia's conjunction B falls 0.694 ± 0.015 cycles after the eclipse, and the deepest box of the fold is at phase 0.690: 0.9 ± 0.3 ppt, positive in five of six cycles (0.6, 2.6, 0.8, 0.7, 0.1, 1.5 ppt) but carried by one (χ² 42 for 6 about the mean; control phases scatter by 0.34 ppt). A secondary there would mean e cos ω ≈ +0.30 (Gaia +0.41 ± 0.08) and would tie the eclipses to the eccentric orbit. Status: open.

**Dates.** Mid-eclipse, barycentric UTC, ± 3 min: 2027-04-18 20:00, 05-05 12:31, 05-22 05:01, 06-07 21:31, 06-24 14:01, 07-11 06:32, 07-27 23:02, 08-13 15:32, 08-30 08:02, 09-16 00:33; candidate secondary 11.51 d after each.

## TIC 13495201 (R3421) and TIC 258340407 (R3351)

- **13495201.** Sectors 54, 81, 92. Cube 3 × 3: T = 3527.61411 + 18.399367 n (± 0.000021; QLP 18.399383, 5 × 5 18.399402), O−C 0.0, −0.6, +0.6, +5.6 ± 3.0, −0.5 min; depths 9.0, 8.0, 7.7, 5.7, 7.5 ppt (± 0.7 to 0.9; no significant trend). TESS − Gaia = +0.00642 d = +3.65σ (349 ppm). The eclipse is on conjunction A (−0.005 ± 0.006 cycles) of an e = 0.635 orbit. Gaia G: the one visit in the core (2016.78, cycle −155, 0.17 h from centre; the line drifts 0.08 h by then) shows 6.3 ppt (3.9σ; template 6.7); on Gaia's period no visit would be in eclipse; 4 percent of trial phases do as well, because this star's G series has unrelated deficits of up to 49 ppt. Apsidal motion cannot make the difference: it would need −12.6° per year, retrograde, and ω would have left conjunction A long ago.
- **258340407.** Sectors 40, 52, 53, 79, 80 in the cubes, 26 in QLP only. Cube 3 × 3: T = 3150.93955 + 11.739880 n (± 0.000024), O−C within 4.4 min (errors 2.3 to 4.1); the sector 79 event at 3456.2 is unusable (flagged frames). TESS − Gaia = +0.01113 d = +3.29σ (949 ppm). Gaia G has no visit in eclipse and a 5 ppt scatter: no test. Gaia's orbit here is weak (K1 14.2 km/s, e 0.10 ± 0.09).
- **Chance.** Over the 266 stars with a period comparison the median |z| is 0.861 where 0.674 is expected, so Gaia's period errors are low by a factor of about 1.28 in this sample. With that factor 2.9 stars are expected beyond 3.25σ and 1.6 beyond 3.5σ; 7 and 5 are seen. Scaled, these two sit at 2.9 and 2.6σ, 444131502 at 3.5σ, 428067995 at 3.8σ. About three such stars are what a 1.28 times error plus chance gives, so these two need no other cause; of the seven seen, 428067995 and 444131502 are the two furthest out, and for both Gaia's own photometry sides with the eclipses. Light-travel time cannot produce any of these differences (105 to 285 km/s of velocity change), and all three stars are linear in TESS to minutes over 3 to 5 years.

## Eccentricity too high (six stars, staged curves only)

Secondary phase gives e cos ω = (π/2)(φ − 0.5); the ratio of the two eclipse widths gives e sin ω (good to about ± 0.03 where a transit is compared with an occultation). `ecc.csv` holds the numbers.

| TIC | Secondary phase | e cos ω, e sin ω (eclipses) | Gaia e, ω | Gaia e cos ω | Reading |
|---|---|---|---|---|---|
| 242908800 | 0.5088 ± 0.0002 | +0.014, +0.035 ± 0.005 | 0.207 ± 0.044, 347 ± 16° | +0.202 ± 0.044 (4.3σ) | e ≈ 0.04; Gaia's e is wrong |
| 249765926 | 0.4994 ± 0.0008 | −0.001, −0.07 ± 0.08 | 0.213 ± 0.077, 181 ± 22° | −0.212 ± 0.074 (2.9σ) | circular to within 0.1 to 0.15; Gaia's e spurious |
| 91775881 | 0.5001 ± 0.0003 | 0.000, +0.024 | 0.151 ± 0.139, 154 ± 51° | −0.135 ± 0.111 (1.2σ) | no conflict: Gaia's e is zero within its error |
| 453043633 | 0.423 ± 0.002 (1.6 ppt candidate, not in the first round) | −0.120, −0.01 ± 0.06 | 0.380 ± 0.092, 151 ± 17° | −0.332 ± 0.096 (2.2σ) | if the candidate is real, e ≥ 0.12 and Gaia's e is high by about 2σ: open |
| 418590444 | 0.5000 | 0.000, +0.001 ± 0.004 | 0.219 ± 0.091, 179 ± 21° | −0.219 ± 0.087 (2.5σ) | circular (e < 0.01), two equal eclipses; Gaia's e spurious, as expected for blended lines of twins |
| 250297978 | 0.5171 ± 0.0001 | +0.027, +0.052 ± 0.007 | 0.101 ± 0.027, 359 ± 16° | +0.101 ± 0.027 (2.8σ) | e ≈ 0.06 at ω ≈ 60°: Gaia's e is about right, its ω is off by 4σ |

A secondary within 0.02 of phase 0.5 forces e cos ω below 0.03, so Gaia's e could stand only with ω within 4 to 8° of 90 or 270°; Gaia's ω is 4.0 to 4.6σ from that in four of the six, and the width ratios allow |e sin ω| of 0.05 at most in the well-measured ones. In three stars (242908800, 249765926, 418590444) Gaia's eccentricity is spurious; in one it is its ω; one is not a conflict; one is open.

## Proposed, not applied

- TIC 285396965: the hold rests on the conjunction test alone. The period identity (0.05σ), the eclipse in Gaia's own G photometry at a fixed phase, and the on-star images say the eclipse is this pair's and the orbit elements are at fault. For the house to weigh.
- R3498: the rival at 2.15″ is excluded by Gaia G, and the period difference is Gaia's.
- For the house: Gaia DR4's SB2 row for TIC 285396965 (K2 or mass ratio, number of transits, fit quality) and epoch velocities for all four stars.

## Limits

- Gaia G tests rest on few visits in eclipse: five for 285396965, one deep and one wing visit for 444131502, one for 13495201, none for 258340407.
- Centroid offsets are flux-weighted over 5 × 5 pixels and cannot separate stars closer than about 5″.
- The shape fit of 285396965 fixes limb darkening and third light; the stellar radius is assumed, not measured.
- The eccentricity table uses stacked folds with a quadratic local baseline; depths there are not for use.

## Files

`lcs.py` (coverage, cube cutouts, products; `lcs-output.txt`), `ecl.py` (template timing, Gaia G, conjunctions), `tic285396965.py`, `tic444131502.py`, `periods.py`, `ecc.py`; each writes `*-output.txt` and its CSVs beside it (`*-events.csv`, `*-gaia-visits.csv`, `tic285396965-fold-bins.csv`, `ecc.csv`). Run from the repository root in that order; cutouts cache under `~/.cache/eba-tess/gaia-disagree`.

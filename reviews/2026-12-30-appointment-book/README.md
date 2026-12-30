# The appointment book for 2027

Every eclipse we can forecast for 2027 among the catalogue's slowest pairs, and what we found while checking the forecasts against Gaia. The catalogue stays at 10,855 accepted systems. Fifteen move from probable to confirmed, which makes 8,290 confirmed and 2,565 probable.

**The rarest one: [BD+79 539, on January 19](bd79539/README.md).** A red dwarf crosses this 10th-magnitude star once every two and a half years. TESS will be looking at the other half of the sky.

## The calendar

[calendar-2027.csv](calendar-2027.csv) lists 998 eclipses of 352 stars with periods of 100 days or more. [calendar-2027.ics](calendar-2027.ics) is the same list for a calendar program. Times in UT are as seen from Earth. `mid_btjd` is the middle at the Solar System's centre (TDB, minus 2,457,000).

- `err95_min` is the range, in minutes either way, that should hold the middle of the eclipse 95 times in 100.
- `visible_from` names places among our twelve test sites where the start, middle or end falls in a dark sky with the star at least 30° up. 670 eclipses have at least one.
- `tess_sectors` marks the 103 eclipses that fall while TESS is due to watch the star.

**We tested the forecasts blind.** For 623 stars we hid the latest eclipse and forecast it from the earlier ones. Half came within 6 minutes and 96% inside the range, once the hidden eclipse's own timing error is allowed for ([blind-test.csv](blind-test.csv)). For periods over 100 days alone, 93% were inside, so treat the range as slightly optimistic there.

[second-date-wanted.csv](second-date-wanted.csv) lists 50 more stars whose next eclipses we can only place to a day or worse, or whose repeat nobody has seen. One more observed eclipse would fix each of them. Ground surveys have since [dated 33 of them](../2026-12-30-second-dates/README.md).

## Checked against Gaia's clock

A Gaia velocity orbit says when the two stars line up, without knowing about any eclipse. We compared 3,205 systems that eclipse on their Gaia DR4 velocity period ([gaia-clock.csv](gaia-clock.csv)). In the 1,024 where Gaia's forecast is good to 3% of an orbit, the eclipse comes within 0.6% of an orbit of a line-up in half the cases, and within 3.4% in 95 of 100.

**Fifteen systems confirmed.** Seventeen systems were held at probable only because their shallow eclipse could have been a planet's. Gaia's velocities weigh the companion. Even with the lightest star and smallest swing allowed, 15 companions are heavier than 0.08 Suns, the least a star can have. In eight of the 17 the companion crosses in front. In the other nine we see it disappear behind its star, so it shines. R10661 and R10697 stay probable, because their companions could be brown dwarfs ([weighed.csv](weighed.csv)).

**65 second eclipses for the table.** Half an orbit does not have to be half the time, so a pair's other eclipse is easy to miss. For 505 systems without a listed second eclipse, we looked at the one moment Gaia's orbit allows. We first tested the search on 150 systems whose second eclipse we knew. It found 76% of them, and it raised a false alarm at fewer than 1% of comparison times. It then gave 84 candidates among the 505, and 65 of them held up by eye. Of these, 44 had been described in an earlier report or by Duet without reaching the table. We found no earlier record of the other 21. In 14 systems it is the deeper of the two: R4007's is ten times deeper than the one we had listed. All are in [second-eclipses.csv](second-eclipses.csv).

| Review | TIC | Period (d) | Listed eclipse | Other eclipse | Orbits later |
|---|---|---|---|---|---|
| R9738 | 347004672 | 39.080 | 29.6% | 38.3% | 0.148 |
| R3983 | 125350852 | 33.495 | 11.0% | 26.8% | 0.278 |
| R9734 | 325581117 | 35.840 | 32.6% | 22.2% | 0.824 |
| R5831 | 374535193 | 34.687 | 5.9% | 21.1% | 0.414 |
| R9766 | 313155756 | 57.591 | 29.6% | 20.7% | 0.729 |
| R4559 | 7649525 | 74.432 | 3.4% | 17.9% | 0.732 |
| R4007 | 160154156 | 37.209 | 1.1% | 10.5% | 0.291 |
| R4723 | 203037220 | 75.849 | 4.7% | 10.5% | 0.326 |
| R3921 | 373115688 | 25.684 | 5.4% | 8.0% | 0.310 |
| R3889 | 96689669 | 22.572 | 17.9% | 4.2% | 0.188 |
| R4039 | 317281056 | 43.953 | 17.5% | 3.6% | 0.210 |
| R4653 | 232566405 | 177.588 | 13.3% | 3.3% | 0.759 |
| R4023 | 427528410 | 41.044 | 1.2% | 2.9% | 0.235 |
| R4027 | 340639083 | 41.530 | 1.8% | 2.4% | 0.528 |
| R741 | 123365080 | 48.528 | 14.0% | 2.2% | 0.364 |
| R4122 | 142051643 | 174.995 | 0.2% | 1.2% | 0.218 |
| R4238 | 94333138 | 22.605 | 4.4% | 1.0% | 0.797 |
| R10680 | 142200790 | 43.711 | 8.2% | 1.0% | 0.217 |
| R736 | 224631871 | 44.872 | 1.1% | 0.8% | 0.353 |
| R5752 | 256160045 | 18.569 | 8.6% | 0.7% | 0.227 |
| R3961 | 115944079 | 30.478 | 7.5% | 0.5% | 0.196 |

**Twelve periods corrected.** Ten of these pairs have two nearly alike eclipses half an orbit apart, and the listed period was the wait between them. R1022 also takes twice the listed time, on a stretched orbit whose second eclipse comes two days after the first. In R1283 the listed period was two orbits. Duet had already found four of them, which the table now follows ([periods.csv](periods.csv)).

| Review | TIC | Listed (d) | Corrected (d) | Gaia DR4 (d) | Found by |
|---|---|---|---|---|---|
| R1022 | 100840080 | 6.82187 | 13.633594 | 13.63181 | Duet |
| R1044 | 434874858 | 3.242384 | 6.486443 | 6.48481 | this review |
| R1333 | 354777642 | 2.445624 | 4.891231 | 4.89130 | Duet |
| R1720 | 15934205 | 2.977229 | 5.954479 | 5.95567 | this review |
| R5331 | 94368 | 2.292452 | 4.584904 | 4.58471 | this review |
| R5889 | 422656370 | 1.3254505 | 2.650891 | 2.65090 | this review |
| R907 | 332000939 | 0.7466548 | 1.493311 | 1.49328 | this review |
| R934 | 70824461 | 3.35333002 | 6.706627 | 6.70640 | this review |
| R941 | 310162648 | 3.83380945 | 7.667610 | 7.66775 | this review |
| R960 | 411253238 | 4.51267 | 9.025317 | 9.02556 | Duet |
| R1283 | 257188813 | 12.238548 | 6.119269 | 6.11934 | this review |
| R5935 | 140122288 | 2.2360152 | 4.473400 |  | Duet |

R5935's 795-day Gaia orbit belongs to its third star.

**One search came back empty.** A white dwarf would cross its star almost unseen and then vanish deeply behind it. We looked for that pattern where Gaia's orbit leaves room for one, and found none that an ordinary dwarf or a grazing eclipse does not explain.

## How it was done

Eclipse times come from fits to each TESS event in the light curves of the Quick-Look Pipeline, with SPOC pixels and aperture light for BD+79 539. Gaia orbits are from the DR4 non-single-star tables. Second eclipses were measured in the pipeline's undetrended light. `table_second_depth_ppt` scales that depth to the photometry of the listed eclipse, so the two depths in the master table can be compared.

Claude Opus 5.6 did this review. Duet's work on the same systems is credited in the tables.

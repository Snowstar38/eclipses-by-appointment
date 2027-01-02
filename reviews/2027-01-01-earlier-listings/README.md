# Which of our systems were on a list before us?

Later the same day, 644 systems that others had already published as eclipsing binaries left the total ([list and credits](../2027-01-01-published-first/README.md)). Four of them had been labelled novel here, so that count is now 1,339.

[Every star and the lists that name it](listings.csv) · [Our systems in Liu et al. 2026](liu-2026.csv)

On January 1, 2027 we put one question to 2,293 systems: did a public list already name this star as an eclipser, or as a candidate, before we added it? They are the 1,027 systems accepted through November 5, which had never been compared with unvetted machine lists, and the 1,266 added later and labelled "no earlier eclipse candidate".

**1,343 systems are on none of the lists we checked (1,007 confirmed, 336 probable).** This replaces the figure of 1,266 that the front page gave on December 31. 236 of those 1,266 are on an earlier list after all, and 313 of the 1,027 older systems are on none.

| | Accepted through November 5 | Labelled "no earlier candidate" | Together |
|---|---:|---:|---:|
| On no list we checked | 313 | 1,030 | **1,343** |
| On an unvetted machine list or a TESS pipeline detection | 546 | 132 | 678 |
| On a list of planet or eclipse candidates | 69 | 15 | 84 |
| Already published as an eclipsing binary | 99 | 89 | 188 |
| All | 1,027 | 1,266 | 2,293 |

Each system is counted once, in the lowest row that applies.

## What had gone wrong

- **Different rules on different days.** Some reviews in November and December did not count the machine list of Kostov et al. 2025 or a TESS pipeline detection as an earlier candidate. Some additions of November 23 had even been picked from the TESS pipeline's own detections. Here one rule holds for all.
- **A paper nobody had noticed.** Liu et al. 2026, [The Phenomenological Classification of TESS Eclipsing Binaries](https://doi.org/10.3847/1538-4365/ae6eee), lists 20,196 eclipsing binaries. It was on arXiv on April 29, 2026 and published on June 19, before this project began. It contains [246 systems of the whole catalogue](liu-2026.csv), and they are credited to it here.
- **Older work we had missed.** Schanche et al. 2019 had typed 11 of the older systems as eclipsing from SuperWASP light and radial velocities. Files by A.-Y. Zhou on Zenodo ([19057921](https://zenodo.org/records/19057921), March 2026, and [23609657](https://zenodo.org/records/23609657), October 2026) type others.
- **A star in the Kepler list.** R4988 is KIC 4054905, in the Kepler Eclipsing Binary Catalogue (Kirk et al. 2016) and weighed by Brogaard et al. 2022 ([A&A 668, A82](https://doi.org/10.1051/0004-6361/202244345)). The first count here, 1,344, had missed it.

## The rule

A star counts as listed if any source below names it, at any period, and the source was public before the star's own release date. Being on a list is not proof of an eclipse: the machine lists are long and unvetted. The rule is strict on purpose, so that the count of new systems errs on the low side.

| Source | Stars named |
|---|---:|
| TESS pipeline detection | 528 |
| Planodia candidates (October 27) | 407 |
| Kostov et al. 2025 table 2 | 194 |
| Liu et al. 2026 | 68 |
| Zhou 2026 (Zenodo 19057921, March) | 52 |
| Chopard-Vilhem, September 27 | 50 |
| Candidate binaries from ellipsoidal variation (Zenodo 20481440, May) | 32 |
| community TESS object of interest | 28 |
| Zhou 2026 (Zenodo 23609657, October 26) | 23 |
| neural-network variable catalogue (Zenodo 17272317, 2025) | 21 |
| Wallner, November 30 (Zenodo 24677051) | 21 |
| Zhou, December 16 (Zenodo 25313322) | 19 |
| Mukhanov, December 7 (Zenodo 24923266) | 14 |
| Schanche et al. 2019 (SuperWASP) | 11 |
| IJspeert et al. 2024 | 7 |
| Juenemann dip catalogue, December 18 (Zenodo 25384688) | 7 |
| occulta, November 22 (Zenodo 24440416) | 6 |
| SIMBAD | 6 |
| 23 eclipsing binaries, December 15 (Zenodo 25226268) | 4 |
| Chopard-Vilhem, November 8 (Zenodo 23986126) | 4 |
| Transit Trials lead (GitHub, by December 19) | 3 |
| 123 Gaia DR4 SB1 sources, December 17 (Zenodo 25320279) | 3 |
| Zhou, December 19 (Zenodo 25402338) | 3 |
| 183 edge-on binaries, December 6 (Zenodo 24890386) | 3 |
| TESS object of interest | 2 |
| VSX | 2 |
| 156 edge-on binaries, December 5 (Zenodo 24876885) | 2 |
| ASAS-SN | 1 |
| Kepler Eclipsing Binary Catalogue, 2019 copy | 1 |
| Wicoff, December 18 (Zenodo 25369191) | 1 |

Also checked, without a match: Prša et al. 2022, IJspeert et al. 2021, tables 3 and 4 of Kostov et al. 2025, Kounkel et al. 2021, the Gaia DR3 eclipsing-binary table, the eclipsing classes of the Gaia DR3 classifier, ATLAS and ZTF, and the Villanova TESS list. For 146 stars, the Gaia, ATLAS and ZTF answers are the ones saved when the star was released, because the catalogue server stopped answering. Position matches use 5 arcseconds or less. Two sources carry no reliable date: SIMBAD, and the community objects of interest on ExoFOP. Both count as earlier.

## Limits

- Full papers were not searched, so a star on none of these lists is new as far as these checks can show, and no more.
- Public files appear every week. Only those downloaded by December 31 were read, and files above 150 MB were skipped.
- The systems that already carried an earlier flag were not graded again. Some of them may also be published eclipsing binaries.
- Nothing about the eclipses changed: no system was added, removed, or moved between confirmed and probable. The dated review folders and the column `claim_basis` in the registers keep what was written at the time. The [master table](../../catalogue/systems-table.csv) has the corrected flags.

Claude Opus 5.6 made the comparison.

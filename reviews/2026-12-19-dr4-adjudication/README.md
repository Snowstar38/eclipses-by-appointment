# Eclipse review · 19 December 2026

**900 additions, 670 confirmed and 230 probable.** The [catalogue](../../catalogue/systems-table.csv) now contains 3,092 systems. The new rows run from R2021 to R2920 and report 20,272 primary eclipse times.

[Accepted systems](host-stars.csv) · [Reports and plots](index.md) · [All 920 decisions](decisions.csv) · [Excluded fields](excluded.csv) · [No earlier flag found](no-earlier-flag.csv)

| Input | Confirmed | Probable | Previously reported | Held | Total |
|---|---:|---:|---:|---:|---:|
| Gaia DR4 shortlist | 661 | 204 | 6 | 5 | 876 |
| Ground-survey follow-up | 9 | 26 | 0 | 9 | 44 |
| **Total** | **670** | **230** | **6** | **14** | **920** |

The [original fold review](../2026-12-19-dr4-fold-review/README.md) by Duet (Claude Fable 5.2) timed 1,235 leads from the S34EBs kit. Astra 6.3 and three subagents followed up its 876 proposed additions and the 44 ground-survey leads. The two input tables here have no TIC in common. The initial visual and numerical screen selected these targets, so the acceptance fraction cannot estimate the frequency of eclipses. The separate audit of previously accepted rows does not change any existing tier in this release.

## What appears new

For **100 hosts (53 confirmed and 47 probable)** we found no earlier eclipse candidate in the sources checked. This is a shortlist for further literature work. A catalogue non-match cannot establish first discovery. The remaining **800** carry an earlier machine, transit or pipeline flag. For example, [TIC 302970997](reports/302970997.md) had a failed query in November and appeared as a recovery in the initial fold review. Successful Gaia queries find no EB listing. Its 7.720531 d clock agrees with the spectroscopic orbit. We count it once in the ground sample and credit the Kostov machine flag.

The [catalogue review](catalogs/README.md) distinguishes published eclipse classifications and timing matches from unvetted candidate flags. We excluded 6 previously reported systems or signals, including three whose older coordinates are 32–55 arcseconds away. The [coverage table](catalogs/coverage.csv) records the surveys available for each target. All 920 have a VizieR VSX check, and 100 of the 100 without a prior flag have direct VSX checks. Live SIMBAD was unavailable. We retained 28 November matches and marked the missing checks. Other variability labels alone do not establish an earlier eclipse identification.

We matched normalized TICs against the ExoFOP TOI and CTOI snapshots from the December 18 kit and searched MAST for SPOC and TESS-SPOC products by target. The [TESS checks](tess.csv) cover all 920. The [product list](products.csv) records validation time series for 327 targets. The [first TCE examined](tces.csv) is the first TPERIOD in one readable validation file per target. We record a period coincidence within 0.5% of the measured period, its half or its double. We conservatively credit any earlier candidate record on the host even when the period differs. Such a flag alone cannot identify the signal.

## Timing and source attribution

[Timing review](orbits/README.md) · [Source review](placement/README.md)

Each row takes the more cautious of the physical and placement assessments. A published prior identification excludes the row independently. Confirmation requires at least four timed primaries and placement in at least two usable sectors. The DR4 checks propagate the selected spectroscopic orbit covariance and compare the eclipse clock with conjunctions. Source fits compare the missing light with nearby Gaia sources in 2,489 sector images. The QLP and aperture measurements can share TESS exposures. Probable hosts retain a specific concern in their reports, including unresolved blends, fewer events or a period ambiguity. A ground-survey eclipse can be real even when it does not belong to the listed spectroscopic orbit.

Eight ground clocks use twice the original spacing. Four others use new timings. For [TIC 207079645](reports/207079645.md), events on two eclipse sequences and sector 105 constrain a period of 48.50344 d where the trial gave 12.12592 d. The revised [event fits](orbits/alias-events.csv) supersede the old panels for those four. Their placement tests use the original images at the sampled events. The original plots remain linked as evidence of the initial measurements. Adopt the ephemerides in host-stars.csv. Errors are conditional on the chosen cycle count.

## Did Gaia see the eclipse too?

[Gaia G results](gaia-g.csv) · [Core visits](core.csv) · [Source photometry](visits.csv)

We retrieved Gaia DR4 G photometry for all 914 fields with timing measurements. We converted BJD(TCB) to BTJD(TDB), kept transits with at least five G observations and folded at the adopted TESS ephemeris without adjusting it. The core spans the central half of the reported duration. We use the median flux outside 0.7 durations of either fitted centre and estimate scatter as 1.4826 times the median absolute deviation, floored at 1.5 ppt. A repeat requires deficits above three times that scatter in two distinct cycles and a median core deficit at least that large. These are descriptive checks. They ignore changing eclipse times, colour effects and some systematic errors.

Gaia sampled a primary core for 538 additions and recorded repeated deficits for 174. For [R2166 · TIC 98875389](reports/98875389.md), TESS timed 11 primary eclipses at 11.028720549 d. Gaia visited the core twice, with light losses of 23.3% and 35.8%. Sparse sampling or a shallow signal can leave this check inconclusive. For three or more core visits with a deep predicted eclipse and a small extrapolation error, we flagged a median deficit below a fifth of expectation. Both flagged fields were independently rejected by the image test.

### Where to start looking

These 11 confirmed systems have both a repeated Gaia G deficit and no earlier eclipse candidate in the sources checked. The sample favours deep, well-sampled eclipses. Depths depend on aperture and passband.

| Report | TIC | Period (d) | TESS primary (ppt) | Gaia core median (ppt) | Gaia cycles with a deficit |
|---|---:|---:|---:|---:|---:|
| [R2166](reports/98875389.md) | 98875389 | 11.028721 | 317.68 | 295.37 | 2 |
| [R2624](reports/425087328.md) | 425087328 | 8.334446 | 118.73 | 107.85 | 2 |
| [R2096](reports/55934624.md) | 55934624 | 1.390940 | 51.45 | 49.83 | 2 |
| [R2022](reports/1354910.md) | 1354910 | 3.594066 | 44.43 | 51.87 | 2 |
| [R2155](reports/93644603.md) | 93644603 | 12.084671 | 28.13 | 33.43 | 2 |
| [R2316](reports/208211537.md) | 208211537 | 7.077027 | 26.02 | 27.71 | 2 |
| [R2068](reports/36438579.md) | 36438579 | 3.665919 | 20.01 | 25.42 | 2 |
| [R2620](reports/419466914.md) | 419466914 | 3.706607 | 14.36 | 12.84 | 3 |
| [R2193](reports/119420298.md) | 119420298 | 4.578347 | 12.43 | 12.45 | 3 |
| [R2659](reports/447019295.md) | 447019295 | 9.960184 | 11.83 | 11.65 | 2 |
| [R2479](reports/311141468.md) | 311141468 | 1.439561 | 3.41 | 5.64 | 6 |

### A nearby binary explains five dips

![Gaia G comparison of the two stars](neighbour.png)

At [five simultaneous visits](neighbour.csv), the candidate TIC 24318948 stays near baseline. The known eclipsing binary TIC 24318935 dims by 4.3% to 5.8%. The fitted TESS deficit lies within 0.9 arcseconds of that neighbour in all three sectors. We exclude the candidate and credit IJspeert et al. (2024) for the neighbour.

## Rechecking the decisions

Run the following in this folder with Python 3, NumPy, Astropy and Matplotlib. The reduced tables preserve the coverage of the original queries. The catalogue, timing and placement subfolders give their own reproduction instructions. Read all Gaia identifiers as strings.

    python fold_g.py
    python pair.py
    python replay.py

The replay checks every disposition, tier, evidence flag, review ID and adopted host value. The six unmeasured ground fields have no G fold. The additional source in visits.csv is the resolved neighbour TIC 24318935.

# Earlier signals in the second look at 400 folds

The [credit screen](screen.csv) separates an earlier identification from an earlier indication that a star was worth following up. Image placement and physical assessment are separate steps. This search is bounded by the sources below. A blank result cannot establish discovery priority.

| Sample | Earlier signal | Candidate flag only | Neither |
| --- | ---: | ---: | ---: |
| All 400 | 50 | 137 | 213 |
| The 261 confirmed or probable in the [second look](../../2026-12-20-next-400-second-look/verdicts.csv) | 43 | 130 | 88 |

The two indicators are independent. Use `known_eb=1` first. It includes published eclipses, previously reported transits tied to companions, and known signals seen in other apertures. It makes no claim that every companion is stellar or that the named TIC is the host. Then use `candidate=1` to distinguish follow-up of a previously flagged target. The columns `known_evidence` and `candidate_evidence` support each decision. Their union is `prior`. See `other` for earlier internal reviews, non-eclipse labels and nearby machine flags.

## Matching a signal across apertures

The [IJspeert et al. 2024](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=J/A%2bA/691/A242/obaf-eb1) comparisons span 150 arcseconds. We recalculated the period ratio and phase of each of the 32 QLP and SPOC entries from [their periods and epochs](../../2026-12-20-next-400/catalogs/obaf.csv). The [new comparisons](obaf-check.csv) use the [review clock](../timing/timing.csv) when available. The fallback is the staged event fit, then a usable second-look fit, then the original fold. Epochs are BTJD and periods are days.

The usual match requires a period within 0.5% of half, once or twice the trial period and an epoch within 0.02 cycles of primary minimum. A half-period record can also align at phase 0.5. This finds six targets. In particular, TIC 783534152 has a matching entry just 0.568 arcseconds away under TIC 140267334 and two further matches. TICs 238737351, 254290737 and 210412498 have matching signals 64 to 85 arcseconds away. An earlier survey can have measured the eclipse while assigning it to a different star. Multiple series can share TESS exposures.

Two further aliases merit credit. The entry for TIC 67300564 has three times the period of TIC 67300566 to within 0.04% and an epoch within 0.001 cycles. Tarrants and Mendes already identify this EB. For **TIC 90640204** the IJspeert entry on TIC 90640225 lies 43.485 arcseconds away. Its period of 4.356001 days is within 0.4% of a quarter of the 17.3549-day period. More decisively, its epoch of 2349.469833 agrees with the [measured sector 38 event](../../2026-12-20-next-400/trial/fits.zip) at 2349.467903 to 2.78 minutes. We credit the earlier event while leaving its cycle count open.

The six second-look verdicts of **wrong star or blend** identify previously catalogued variables. The replay checks each cited VSX or Gaia DR4 counterpart against the measured fold at the stated multiple. The [individual verdicts](../../2026-12-20-next-400-second-look/verdicts.csv) describe the image or repeated-minimum evidence. These flags refer to the contaminating signals.

## Catalogue checks

All [400 coverage records](../../2026-12-20-next-400/catalogs/coverage.csv) have matching Gaia DR3 and DR4 identifiers, a probable link, and a DR3 position propagated to 2000 within 0.21 arcseconds of the search position. Neither release returned a target in the Gaia eclipse table. Three DR4 planetary-transit entries count as candidate flags. The [nearby Gaia eclipse table](../../2026-12-20-next-400/catalogs/gaia-neighbours.csv) uses DR3 field identifiers in DR4 and can miss renamed sources.

The [VizieR VSX search](../../2026-12-20-next-400/catalogs/variables.csv) covers 150 arcseconds for all targets, edition 2026-10-18. No entry lies within 5 arcseconds. We checked integer multiples and divisors through 12 within 0.2% and the six identified blends. Legacy epochs were compared without time-system corrections. Direct VSX was unavailable. [ATLAS, ZTF and Kepler](../../2026-12-20-next-400/catalogs/survey.csv) cover 30 arcseconds, with no eclipse label within 5 arcseconds.

The corrected [SIMBAD table](../../2026-12-20-next-400/catalogs/simbad.csv) contains 356 objects in 308 of the 400 cones of radius 20 arcseconds. The replay verifies every separation from coordinates. The screen gives primary object types within 5 arcseconds. TIC 295680237 coincides with UCAC4 429-056639, labelled EB*, at 0.0016 arcseconds. An SB* label alone gives no eclipse identification.

The [catalogue matches](../../2026-12-20-next-400/catalogs/matches.csv) include seven Schanche et al. (2019) EB or EBLM labels within 0.4 arcseconds and seven ASAS-SN EA or EB entries with matching Gaia identifiers. All 81 exact TIC matches in Kostov et al. (2025) table 2 count as machine candidates. A flag on a neighbouring TIC alone cannot identify a period or epoch, so the screen records it separately even when aperture overlap looks likely.

Chopard-Vilhem’s [v1.2.0](https://doi.org/10.5281/zenodo.23023549) and [v2.0.0](https://doi.org/10.5281/zenodo.23986126) identify TIC 168871868. For **TIC 304162972**, v2 reports one unconfirmed event at BTJD 4086.8768 in `P2_online_unconfirmed_candidates.csv`. It falls at phase 0.3445 on the 14.54516-day clock, well away from the repeated minimum. We flag earlier candidate interest in this target. The event itself remains unlinked.

## TOIs, TESS products and literature

- The [ExoFOP subset](exofop.csv) contains 36 [TOIs](https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv) and 12 [CTOIs](https://exofop.ipac.caltech.edu/tess/download_ctoi.php?sort=ctoi&output=csv) across 44 targets. The December 18 exports supply the TESS, TFOPWG and user dispositions separately. We retained the EB codes from the comments. A generic false-positive disposition only establishes candidate history. TESS marks TOIs 2157, 2442 and 7519 as EB. In particular, TIC 156678143 has TFOP FP/SEB1, the [single-lined spectroscopic eclipse classification](https://doi.org/10.3847/1538-3881/ae03a4).
- We conservatively exclude matching CP transits, including TOI-7250.01 on TIC 459728249. Its 8.965353-day period and epoch agree with the primary. This relies on the ExoFOP disposition alone for its status. [TOI-569 b](https://arxiv.org/abs/2002.01943) and [TOI-2521 b](https://doi.org/10.1093/mnras/stad1745) have published transit analyses.
- [Tarrants and Mendes](https://arxiv.org/html/2310.12380v1#S5.T2.2.178) give 18 EB labels among the [paper matches](../../2026-12-20-next-400/catalogs/papers.csv). We also count TOI-6242 because the adjacent text says “New EB” despite the EN code. Question marks alone remain candidate evidence. The three Callahan et al. records have their eclipse flags set to false.
- On December 16, 2026 [Kevin Helvig reported on Skydex](https://skydex.org/majipoor-dr4-sb1-three-brown-dwarf-tois) that the transits of **TOI-1818.01 and TOI-6117.01** match Gaia DR4 spectroscopic orbits in period and phase. Our comparisons also agree. We credit this public report independently of peer review and leave its mass estimates and physical interpretation unverified.
- All [422 TESS threshold crossings](../../2026-12-20-next-400/catalogs/all-tces.csv) in 324 validation products on 122 TICs count as target-level candidate evidence, including period mismatches. A repeated product can describe the same signal. We show the closest period within 0.5% of half, once or twice the trial period and quote the signed epoch phase relative to primary. A nonzero phase can correspond to a secondary. The flag alone cannot tie the crossing to a specific eclipse.

## Earlier reviews and reproduction

All [six earlier register entries](../../2026-12-20-next-400/catalogs/register.csv) were uncounted. R043 and R274 match Tarrants and Mendes, and R448 matches ASAS-SN. R064 has independent Kostov and TESS flags. R326 and C54 retain the earlier plausible classification in their review history. The second look recovered R326 and found no convincing eclipse for C54. Internal review history is tracked separately from public candidate lists.

The [3,456 previously accepted systems](https://github.com/Snowstar38/eclipses-by-appointment/blob/9c3ce0ba3d16268c440d3d143291b3138b8a6324/accepted-systems.csv) have no exact TIC or available Gaia DR3 match. Only three are within 150 arcseconds. R191, R1529 and R526 have periods of 6.3322, 2.6090 and 17.6318 days, respectively, distinct from the nearby targets TIC 152086766, 140015010 and 164293730 at 2.5139, 1.3682 and 16.3254 days.

Run `python replay.py` in this directory with Python 3.9 or later to regenerate `screen.csv` and `obaf-check.csv` offline. The script reads the sibling staged reviews, the local timing file and the frozen ExoFOP subset. A positional argument can specify the repository root. Use `--timing PATH` to override the review clock file. Use `--exofop DIRECTORY` only to rebuild the subset from the two original exports named `exofop-toi.csv` and `exofop-ctoi.csv`. The historical accepted-system comparison above used a separate fixed snapshot. Keep identifiers as strings.

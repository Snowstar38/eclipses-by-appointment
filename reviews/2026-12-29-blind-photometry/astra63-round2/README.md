# Between eclipses

[Open the interactive viewer](explore.html) · [71 eclipse candidates](systems.csv) · [Separate pulsation search](tess/README.md)

Astra 6.3 and team · 29 December 2026 · Second blind search

The search started with photometry. **71 distinct candidate eclipsing systems** passed our prior-flag checks at the host. There are 66 from the new fields and five from a second look at earlier data. All have Gaia DR4 NON_VARIABLE at the nearest matched position. **52 also pass the wider check** in the clear_63arcsec column. Use that subset to minimize the chance of including a previously highlighted signal in a neighbouring aperture.

Open explore.html locally in a browser. It works offline. Choose a TIC, compare both ground filters and Gaia, then toggle TESS sectors. The full-cycle view can hide a very narrow dip. Zoom in on the first and second minima to see the timing. For a single fitted minimum the half-cycle button checks for another dip.

## Three systems worth a look

* **TIC 139482243** had only three well sampled dim cycles in the original ZTF fit. Its timing drifted enough to miss the TESS centres. Two pairs of TESS dips give a spacing of 31.43115 days between repeats if 23 cycles separate the two visits. The second dip is narrower and 8.198 days later. A Gaia measurement 0.627 mag faint is 34 minutes from its predicted centre. All four fitted difference positions lie within 3.9 arcsec of the target. [See the two minima](pair.png), [fitted centres](pair_centres.csv) and [measurements](pair_windows.csv). The revised timing uses TESS and cannot serve as an independent prediction.
* **TIC 91931663** initially folded at roughly 26.83 days. Multiplying by three separates two broad eclipses. TESS sectors 6, 33, 45 and 71 show the predicted primary at the 80.495-day recurrence. All four weighted difference positions are within 3.4 arcsec. The second dip at phase 0.673 has ZTF support and no usable TESS comparison window. A different variable is recorded 40 arcsec away. [Ground evidence](ground/TIC91931663.png).
* **TIC 91930393** shows why eclipse width matters. The primary is narrow, with fitted Gaussian width 0.022 days. Its second dip arrives just 3.33 days into an 18.58-day cycle and has width 0.078 days. With each width set by the ground data, seven TESS sectors pass the contrast check for each minimum. Uneven spacing and different durations suggest eccentricity. These are photometric fits, with no dynamical orbital solution.

## How the count was built

| Search | New r curves with 160 or more visits | Trial IDs | Retained |
|---|---:|---:|---:|
| [Fields 511 and 512](ground/README.md), 44 quadrants | 1,034,537 | 918 | 42 |
| [Fields 509 and 510 plus extra searches](wide/README.md), 63 new quadrants | 527,099 | 362 | 29 |

There are **1,561,636 new eligible light curves** before quality and colour cuts. Different fields can contain the same source. Two additional searches covered these data and the previous 58 quadrants. The count of trial IDs excludes duplicates between the two rows. We combined repeated detections by host and checked the previous 27 positions separately. The sample reflects manual selection, alias review and follow-up. It cannot measure survey completeness.

We also searched TESS images for oscillations independently of the eclipse search. The [separate report](tess/README.md) covers TIC 454747245 and its roughly 67-minute wave. It is excluded from the eclipse counts.

An additional VizieR query within 8 arcsec of (175.7241072049, ?73.88322299325) degrees recovered Gaia DR3 5226755473006722944 at 0.14 arcsec as a positive control. No rows were returned from the position-searchable tables in J/MNRAS/490/4040, J/A+A/686/A174, J/A+A/703/A240, J/MNRAS/516/2080, J/A+A/638/A59, J/ApJS/268/16, J/ApJS/271/28, J/ApJS/263/34 or J/ApJS/265/33. This check misses entries available only by identifier.

**Correction to round one.** The [expanded screens](veto/README.md) identified an AllWISE 86nn flag on TIC 139477544. Keep its light curve, exclude it from the clean count. That leaves 20 of the original 21 blind eclipse candidates under the expanded host screen. The six earlier TESS aperture recoveries remain separate.

## What the measurements establish

* [Survey checks](../astra63-2026-12-29/veto/README.md) include positional matches at 8 arcsec and identifier matches, with additional [infrared, variable-star and neighbouring aperture checks](veto/README.md). An earlier machine highlight can remove an object even when its interpretation is doubtful. The wider column requires an empty near_flags list for the positional catalogues and no recorded TESS report within 63 arcsec. It does not imply a physically isolated star or coverage by every catalogue to that radius. Nearby TESS reports are listed out to 180 arcsec.
* [The final audit](audit.csv) found no prior host in live VSX and no matching host or simple period coincidence within five arcminutes in the local VSX snapshot, the 10,855-row accepted catalogue, confirmed planets or this sample. A separate comparison excluded duplications against round one. SIMBAD remained unavailable. Survey coverage and machine inventories are incomplete. The literature search was limited. No discovery priority is claimed.
* The [same-exposure test](controls.csv) uses visits more than 0.045 mag faint within two Gaussian widths of adopted or exploratory centres. All 1,963 selected visits show a greater drop than the median of 13–30 local comparisons. This checks for common image problems. In [resolved neighbours](neighbours.csv) within eight arcseconds, 36 band and source combinations across 19 targets have at least four matched visits. In each, the target's median drop is larger. Faint sources, missing neighbours and unresolved blends limit attribution.
* The [ground](ground/gaia_fold.csv) and [wide](wide/gaia_fold.csv) tables contain 4,276 Gaia G measurements. Coverage at minimum is sparse. Gaia helped choose the shorter period of TIC 717064294. Its TESS timing is weak in individual sectors and its position in the difference image is unreliable. Do not use TESS alone to identify the host.
* We measured light loss around the ground centres in 376 [TESS sector and target pairs](timing.csv), with [individual events](events.csv) and a [pooled comparison](pooled.csv). We removed pixel trends without using phase, then compared the median flux within one fitted width to local baselines 2.5–5 widths before and after. The contrast is the excess over the median at up to 129 shifted epochs divided by 1.4826 times their median absolute deviation. The pooled calculation scales each sector by its own median absolute residual first. These are descriptive comparisons, not calibrated significance levels.
* The original primary prediction reaches contrast 3 in two or more sectors for **62 of 71**, one sector for six and none for three. **69 of 71** reach 3 when pooled. TIC 716520937 is just below that level and has secondary support. TIC 139482243 required the revised timing described above. The counts include only ground-fit predictions. Some candidates were selected after viewing TESS, so the rates do not describe a held-out validation set.
* Raw and scatter-weighted Gaussian fits to TESS difference images give offsets in arcseconds. The weighting discounts unstable pixels, including a bright corner source near TIC 336986364. Large offsets or disagreements are reasons for caution. TESS pixels span about 21 arcsec. The fits have no formal astrometric uncertainties.

## Periods and additional dips

In systems.csv, period is a photometric recurrence in days. It may be a multiple or fraction of the orbital period. Epochs are heliocentric MJD or an approximation converted from the TESS time base. Phase zero denotes the reference minimum, which can be shallower than the second. Keep Gaia identifiers as text. The sector counts and pooled_primary always refer to the original ZTF timing in the batch results, even for a revised row.

[Five exploratory second minima](secondary.png) have both extra ZTF points and repeated TESS dips. Their [timings](secondary.csv) were selected after inspecting the folds and are excluded from the sector counts. [Further timing tests](fractions.csv) suggest a possible 7.99843-day dip spacing for TIC 672997846 and 12.776 days for TIC 89013280. Retain the longer trial periods for comparison. TIC 47277331 and TIC 438171981 have weaker signals at half phase. [Integer subdivisions](divisors.csv) can give a high contrast even if they add no new measured dips. Check the new and positive columns.

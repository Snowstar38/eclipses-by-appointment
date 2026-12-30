# Eclipses missed by the survey lists

**Updated after the [second catalogue audit](../astra63-round2/veto/first.csv).**
20 of the 21 blind candidates pass the expanded host checks. Exclude
TIC 139477544 from any unflagged count. [AllWISE](../astra63-round2/veto/TIC139477544-irsa.csv)
reports variability code 86nn at 0.39 arcsec. Halo contamination may
affect the infrared measurements. The flag alone gives no eclipse period.
The evidence and counts below retain the original sample for comparison.

**21 candidate systems from a blind search of ZTF DR24**, all labelled
NON_VARIABLE by Gaia DR4. [The full table](systems.csv) also includes six
separate TESS candidates where the light appeared in an already flagged
neighbouring aperture. The two samples address different questions.

| Search | Starting material | Retained | Visual evidence |
|---|---|---:|---|
| [ZTF first pass](ground/README.md) | 348,499 r light curves, 34 quadrants | 10 | [ZTF and TESS](ground/comparison.png) |
| [ZTF extension](extension/README.md) | 271,139 more r light curves, 24 quadrants, plus a sparse search of the first fields | 11 | [ZTF and TESS](extension/comparison.png) |
| [TESS neighbours](offset/README.md) | Off-target signals in Opus 5.6's three hidden-pair searches | 4 | [Period and twice the period](offset/folded.png) |
| [TESS third sample](tess/README.md) | Separate set of 813 two-sector positions excluded from the preceding search | 2 | [TIC 438206086](tess/phase-2.png) · [TIC 363464832](tess/phase-1.png) |

The 619,638 count is for r light curves with at least 160 visits before
quality and colour cuts. It is not a count of unique stars with good coverage.
All measurements here come from public data. Nothing was submitted for publication.

## Where to look first

* [TIC 345669034](ground/TIC345669034.png) repeats every 13.58167 d. The
  primary costs the system about 0.41 mag in both filters. The shallower
  eclipse comes 65.9% of the way around. TESS catches both in three sectors.
* [TIC 91518362](extension/TIC91518362.png) took 19 times its trial spacing
  to separate the two minima. At 82.774 d the ZTF fit predicts two primary
  dips seen by TESS in sectors 6 and 33 and a second minimum seen in sector 71.
  Sparse coverage leaves other periods possible.
* [TIC 269204277](extension/TIC269204277-Gaia.png) has a broad dip every
  33.782 d. Three faint ZTF measurements suggested another dip 9.6 d later.
  A Gaia G measurement also fell there. The [TESS comparison](windows.png)
  shows that narrow dip in sectors 6, 33 and 87. The different widths and
  unequal spacing make an eccentric binary worth investigating.
* TIC 144665854 has a 41.002 d ground recurrence almost locked to the
  observing day. The TESS test at those centres was inconclusive. Sectors
  6 and 98 both show a dip halfway between them. Use 20.501 d as a possible
  dip spacing and test both periods before assigning an orbit.

## How strong is the evidence?

The 21 ZTF systems were selected and fitted in r and g before the TESS
comparison. In [514 selected exposures](extension/controls.csv), each target
faded by at least 0.063 mag more than the median of nearby stars.
The [Gaia time series](extension/gaia_fold.csv) contain 16 measurements
on 11 systems more than 0.075 mag faint within 0.08 d of fitted minima.
These are descriptive checks. A lack of Gaia coverage is common.

Using the ground periods unchanged, **17 of 21** have a primary loss at
least three robust scatter estimates above the shifted-time median in
two or more TESS sectors after pixel correction. TIC 715906742, 102282533
and 269204277 have one such sector each. TIC 144665854 has none at the
ground centres. Additional windows in [this plot](windows.png) were examined
separately and do not contribute to the count. TIC 435932348's suggested
secondary remains weak. [Methods and limitations](offset/README.md)
include both the original and corrected measurements. No threshold here
is a calibrated false-alarm probability.

## What “no prior flag” means here

The [survey checks](veto/README.md) reject matches at the host by ID or
within 8 arcsec, including unvetted machine lists. All 27 positions passed
the final live VSX check. The [final audit](audit.csv) found no duplicate
at the position or simple period match within 5 arcmin in the local VSX
snapshot, the 10,855-row accepted catalogue, NASA's confirmed planets or this sample.
SIMBAD was unavailable. Survey coverage, machine lists and TCE inventories
are incomplete. No full literature search was performed. These are candidates
for follow-up, with no claim of discovery priority.

**19 of the 21 blind candidates** also have no flag in the recorded 63 arcsec
neighbour list. The two exceptions, TIC 139645549 and 139477544, have
Kostov machine flags 10.02 and 14.78 arcsec away. The flagged neighbours
remain steady in same-visit ZTF checks. In contrast, each of the six TESS
recoveries may be a previously flagged signal on the wrong star. Keep these
separate for any count of completely overlooked signals.

Coordinates are degrees. Periods in days are photometric recurrences and
can differ from orbital periods. Epochs use the time scale in each row.
The Gaia column is the nearest DR4 source, ambiguous for TIC 272656085
and 363464832. Keep long IDs as text. Open each row's source CSV for the
full match list, evidence and caveats.

# ZTF DR24 extension and independent Gaia timing check

**results.csv** contains eleven additional eclipsing-system candidates.
It gives adopted photometric periods in days, epochs in heliocentric MJD
and Gaussian depths in magnitudes. Digits retained for folding do not
imply corresponding precision. Each TIC has its own fold. Only ZTF data
were used for the fits. Blue diamonds are the independent Gaia G epochs.

## What survived

The 24 additional quadrants contained 271,139 r light curves with at
least 160 epochs before quality, brightness and counterpart cuts.
The extension returned 193 distinct trial signals from these fields.
A new sparse pass also returned 26 additional signals in the earlier
34 quadrants after removing every detection in ../ground/candidates.csv.

Of these 219 signals, 204 passed the Chen ZTF tables, 63 advanced
through the broad prior checks, 43 of those had Gaia or other flags,
two were ambiguous and 18 cleared the remaining screens. We retained
11 after checking repeated minima in both bands and testing aliases.
SIMBAD was unavailable. The VSX snapshot, sector lists and published
searches in ../veto/README.md have limited coverage. None of the 11
had a prior flag in these checks. All had Gaia DR4 NON_VARIABLE.
Neither priority nor source localization is proven.

The seven remaining rows in checks.csv are excluded. TIC 715700924
falls near the recurring 1.035-day survey feature. TIC 293634087,
285000370, 200514104, 80774277, 52371241 and 436099158 have ambiguous
periods, weak phase agreement or isolated outliers that dominate a fit.
The earlier files candidates.csv, broad.csv, dr4.csv and checks.csv
preserve trial periods, including aliases.

## Reading the unusual folds

- TIC 91518362 has two groups of faint visits, one at each of two
  residues modulo 19 in the trial cycle counts. The resulting 82.774-day
  fold has a second minimum near phase 0.421. Sparse sampling leaves
  room for aliases. TIC 247960688 similarly separates at 13 times its
  trial period. Its fitted depths extrapolate past the measurements.
- TIC 139477544 has a tentative second minimum at phase 0.872. The
  deeper event was sampled on just two r cycles. The Kostov flag 14.78
  arcsec away belongs to TIC 139477551. Its ZTF objects 511205300014098
  and 511105300008402 stayed within 0.05 mag of their medians in ten
  r and ten g visits in the two windows. TIC 102282533 has a Gaia
  neighbour at 3.89 arcsec. Unresolved blending remains possible.
- TIC 269204277 has a broad minimum every 33.782 days and three
  additional faint ZTF points about 9.6 days later. A Gaia point
  independently falls 0.179 mag below baseline 9.557 days later,
  bracketed by near-baseline measurements at 9.483 and 9.733 days.
  See TIC269204277-Gaia.png. The second feature remains provisional.
- TIC 144665854 repeats close to an integer number of days. The
  intervening half-cycles were not sampled at the expected centre.
  Single-train periods may also be half an orbital period.

## Independent checks across both ZTF searches

For the original ten and these eleven, gaia_fold.csv contains 1,163
[Gaia DR4 epoch measurements](https://cdn.gea.esac.esa.int/Gaia/gdr4/Photometry/EpochPhotometry/)
with at least five G observations and flux/error above 25. We converted
the TCB times to UTC and subtracted the solar barycentric displacement
along each sight line. Sixteen transits on eleven stars dimmed by more
than 0.075 mag within 0.08 days of a fitted minimum. This is a descriptive
count chosen after inspection. Many eclipses have no Gaia coverage.

controls.csv compares 514 ZTF exposures selected for a target drop
above 0.085 mag within two fitted widths, within 0.16 days of fitted
secondary centres, or within 0.12 days of the additional TIC 269204277
feature. For every selected exposure the target dimmed at least 0.063
mag more than the median of 19 to 30 nearby comparison stars on that
exposure. This tests common changes in the field, not local blends.

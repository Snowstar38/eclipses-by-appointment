# Gaia neighbours and missing light

The [host table](hosts.csv) sets an upper bound on classification from source placement alone. Other tests can lower it. We retain Duet’s original folds, photometry, direct images and eclipse difference images. No new light curves enter this test.

| Starting group | Clear for confirmation | At most probable | Hold |
|---|---:|---:|---:|
| DR4 fold, confirmed | 668 | 75 | 0 |
| DR4 fold, probable | 73 | 55 | 5 |
| Ground spectroscopy | 35 | 0 | 9 |

## What changed

* Four DR4 leads have no usable on-target image with a peak signal-to-noise ratio of at least five. TIC 412961704 is also heavily contaminated. For TIC 110972589, sector 7 places the eclipse about 40″ from the target, within 2″ of both Gaia DR3 5599954802076921344 and 5599954802088049280. Sector 88 favours the target. We hold all five.
* The ground sample has six cases with too few measured events and three displaced sources. **TIC 24318948** is a recovery of **TIC 24318935** (Gaia DR3 4588516529592439424, IJspeert et al. 2024). The measured light loss lies 0.18″, 0.88″ and 0.62″ from that brighter star in sectors 80, 54 and 26. The other two displaced cases are TIC 388013451 and TIC 93318615. The latter lies about 80″ from the dip, beyond our neighbour search.
* A separate [Gaia cone](R1539-offset.csv) tests the proposed contaminant near R1539 (TIC 209135578). No DR3 entry falls within 15″ of RA 288.5748°, Dec +11.7244°. The closest is G 20.25 at 18.51″. This disfavors a catalogued rival bright enough to make the dip (G ≤ 11.6 at equal throughput). The test cannot exclude a missing source or calibrate the saturated image.

## Flux check

We queried the ESA archive for Gaia DR3 sources within 60″ of the 920 input positions, matching every target by exact source ID. There are 46,733 other entries across the fields. For each rival we estimate its relative flux f from Gaia G and compute the required fractional loss d(1 + 1/f), where d is the measured fractional depth. We use the November depth only for the six unmeasured ground fields. At equal throughput 2,569 neighbours could make the dip by themselves. The remaining 283 fields with no such neighbour still receive image checks where available.

[Expanded list](tested-neighbours.csv) includes 6,399 neighbours. To allow for dilution and bandpass differences we consider the smaller of the reported depth and the median positive 3×3 aperture depth at ≥5σ, where available. We include every neighbour needing at most twice its G flux at this depth, plus sources lacking G. In hosts.csv, n_tested counts this expanded list even in fields lacking images. close_rival identifies its closest entry. The G estimates ignore colour, other stars, aperture transmission and catalogue incompleteness. They are screening estimates.

## Image check

We retrieved mid-sector TAN-SIP astrometry for 985 TESS cubes and propagated Gaia DR3 coordinates from epoch 2016.0 with available proper motions. Within 3.6 pixels of the target we fitted a common shift and elliptical Gaussian to the direct image, using G flux ratios for all sources at least 1% as bright as the target. We accepted registration for a converged fit with RMS below 12% of peak, widths 0.4–1.3 pixels, absolute correlation below 0.65 and shift below 0.22 pixels. A shift up to 1.25 pixels was allowed for a target brightest in its field with RMS below 4%. For other images, we used the cube astrometry and the observed difference-image width clipped to 0.5–1 pixel. [Sector results](sectors.csv) give both the raw offset and the adopted offset at 21″ per pixel. The 2,489 fits include 1,935 direct-image registrations and 554 astrometric fallbacks.

For each expanded rival and usable sector we fitted the difference image with two Gaussian profiles plus a constant. The [16,926 pair fits](rivals.csv) report the target fraction of the positive fitted amplitudes, plus the cosine similarity of each mean-subtracted profile to the mean-subtracted difference image. Fractions for unresolved pairs are unstable. These diagnostics are approximate and have no calibrated probability interpretation.

A good sector must pass Duet’s on-target check, have peak S/N ≥5, target similarity ≥0.75 and an offset within the larger of 5.25″ or three formal errors. Two good sectors are needed for confirmation. We cap the result at probable for any expanded rival within 4″, any rival with median target fraction below 0.70 across good sectors, or an offset above 10.5″ at S/N ≥8 in any sector. Fields without a good sector or with the conflicting attribution described above remain on hold. Thresholds are conservative review choices. The fits reuse the original exposures, and close companions can remain unresolved.

## Reproduction

Run from this folder with Python, requests, NumPy, SciPy and Astropy installed. The scripts look for the original reviews/2026-12-19-dr4-fold-review folder in the repository. Set FOLD_REVIEW to its absolute path outside the repository. The first two commands retrieve data from ESA TAP and the public TESS bucket. The latter reuses the original review’s wcsmeta.py.

    python batch.py
    python getwcs.py
    python fit.py
    python decide.py

Keep Gaia IDs as strings when importing the tables. The full query files, astrometric cache and field-members.csv are generated intermediates.

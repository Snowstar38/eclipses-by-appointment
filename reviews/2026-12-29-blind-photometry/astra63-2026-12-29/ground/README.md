# Blind search of ZTF DR24 photometry

Use **results.csv** for the adopted photometric periods in days and the
TIC-numbered PNGs for the folded measurements. The search began with the
[IRSA light curves](https://irsa.ipac.caltech.edu/data/ZTF/lc/lc_dr24/)
before any stellar classification or binary catalogue was consulted.
Each field, CCD, quadrant and band is specified in fetch.py.

Across 34 quadrants, 348,499 r light curves had at least 160 epochs
before quality, brightness and counterpart cuts. Of 422 distinct initial
detections, 85 advanced to the DR4 cone check. Ten cleared the
implemented screens and show repeated dips in both bands.

## Reading the results

TIC 345669034 has two unequal eclipse trains. The initial fold at
2.26349 days put virtually every deep point on an even cycle. Multiplying
by six separates the short deep eclipse from the broader shallow one.
With the primary set to zero, the secondary lands at phase 0.659.
Separate fits in r and g give 13.581717 and 13.581461 days.
TIC 102282786 has a second pair of clearly separated minima at phase
0 and 0.454, again suggestive of eccentricity. TIC 144615078 has a more sparsely
sampled second minimum near phase 0.527. These are descriptive
Gaussian fits to sparse data. The fitted depths are in magnitudes and the
epochs are heliocentric MJD. Extra digits facilitate refolding over years.

The single-train periods may be harmonics of the orbital periods. In
particular TIC 715780338 and TIC 715899638 may have two similar minima
per orbit. TIC 435932348 shows a possible second dip near phase 0.71
on only a handful of visits. TIC 156288337 is especially sparsely sampled.
Counts of cycles require at least one point more than 0.085 mag faint
within two fitted Gaussian widths, or more than 0.10 mag faint within
0.18 days of each centre for the double fits. A cycle seen in both
bands contributes to each band count.

For TIC 139645549 the nearby machine flag 10.02 arcsec away belongs to
TIC 139645547. Its own ZTF source stays within 0.052 mag of its median
in nine r and nine g measurements within 0.07 days of our predicted
eclipses (neighbour.py). The candidate itself fades by roughly half
a magnitude. This check does not exclude unresolved blends.

## Search and checks

The first 22 quadrants (152,064 eligible r curves) also had a Fourier search with g-band and
split-time validation. No sinusoid-only hit cleared all screens.
The eclipse search paired sources within 0.8 arcsec with no second
qualifying g source within 3 arcsec. It tested integer cycle counts
between faint visits. The main scan required at least eight r and four
g points in a common window. A narrower pass accepts six r and three
g points. A sparse pass joins both filters, requiring at least eight
deep points on seven cycles. Both bands contribute to selection.
Tail probabilities in checks.csv are fixed-window diagnostics before
period refinement and do not account for the search trials.
The g_agree field compares sinusoidal peaks, which often miss eclipses.

The screens include the [Chen et al. ZTF periodic and suspected lists](https://doi.org/10.3847/1538-4365/ab9cae),
ATLAS including dubious candidates, the shared veto tables, cached VSX,
Gaia DR3 and DR4, and the additional checks in ../veto/final.py.
All adopted targets have Gaia DR4 NON_VARIABLE and no matched prior flag
within the shared 8 arcsec screen. SIMBAD was unavailable. The VSX
snapshot and survey coverage have limits. Treat these as candidates
without a prior flag in the checked sources, with no claim of priority.

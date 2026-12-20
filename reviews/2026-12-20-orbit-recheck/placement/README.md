# Where did the light go?

[Open the offline viewer](inspect.html) · [Placement limits](hosts.csv) · [Sector measurements](sectors.csv) · [Rival fits](rivals.csv)

Download the HTML file and open it locally. Each panel pair shows the same TESS pixels outside eclipse and the light missing during eclipse. The turquoise ring marks the target. The white cross marks the measured deficit. The viewer and host table give an upper limit from placement alone. The review's overall decision can be lower.

## Three fields to look at

- [TIC 198181362](inspect.html#198181362). Switch on the shared intensity scale. From sectors 55 to 83, the fitted depth in a 3 × 3 aperture increases from 6.33 ± 0.66 to 47.04 ± 0.49 ppt. All five deficit positions lie within 2″ of the target. The only rival in our expanded screen lies 47.89″ away. The aperture check reuses the exposures. Depth changes can also reflect changing throughput or dilution.
- [TIC 429808508](inspect.html#429808508). All three measured deficits are displaced by about 14″. In sectors 43, 71 and 44 respectively they fall 0.65″, 0.74″ and 0.77″ from Gaia DR3 3370767299716044800. The fitted target share never exceeds 0.008 against that rival.
- [TIC 320524760](inspect.html#320524760). The 60″ search radius would miss the source. All three images locate the deficit beyond 66″ from the target. A [120″ query](wide320524760.csv) puts Gaia DR3 1418010944861247232 within [3.3″](distant.csv) of all three centroids.

## Coverage and measurements

Among 540 targets, 511 have fitted clocks. We obtained 1,507 target-sector patches of 11 × 11 pixels from the public TESS FFI cubes, covering 6,526 imaged events. Seven patches lacked events with adequate bracketing. Of the 1,456 fits passing the initial signal and image checks, 1,168 used direct-image registration and 288 used the cube WCS. Three have an entire row of blank pixels and are excluded from placement. The final limits are 426 clear for confirmation, 64 at most probable and 50 holds, including all 29 without an ephemeris.

The pixel extraction and source fits adapt the December 19 fold review and its independent placement test. We prioritized sectors with the most timed primary events, taking one from each cadence era (1–26, 27–55, 56 onward) and then filling up to three while preferring sectors separated by at least three sector numbers. A complete array patch must fit around the QLP aperture. For TIC 198181362 we added sectors 59 and 83 to test the apparent change in depth.

We applied the timing review's corrections to the QLP timestamps. For 1,421 patches the QLP and FFI frame counts matched. For the other 86 we aligned valid QLP times to the nearest cube midtimes within 0.45 cadence, requiring unique matches and over 95% coverage. We rejected flagged cadences and subtracted the median of the faintest third of pixels per exposure. For each accepted event the in-eclipse image averages at least two frames within a quarter duration or 0.012 d of the fitted linear clock, whichever is larger. The comparison averages two equal-weight shoulders beginning 0.6 durations away, extending another duration or 0.12 d, whichever is larger, each with at least three frames. We averaged the shoulder-minus-core images over events. The aperture measurements use the 3 × 3 square centered on the rounded QLP position, masked detrending and a fitted trapezoid amplitude.

The missing-light location comes from a circular Gaussian plus constant on a 5 × 5 box around the brightest difference pixel within 3.2 pixels of the expected position. Its formal error uses 25 noise perturbations with per-pixel variance estimated from the shoulders. These errors omit registration systematics and correlated noise. The S/N in the sector table refers to that peak pixel.

## Gaia neighbours and registration

The 60″ Gaia DR3 cones contain 27,932 neighbour entries. All 540 targets have matching TIC Gaia, DR3 and DR4 identifiers. The DR4 neighbourhood table does not mark four as probable matches. Propagating available DR3 proper motions 1.5 years to DR4 gives offsets of at most 2.26 mas for those four and 23.2 mas over all 540. The [input table](targets.csv) retains these offsets and the G differences. Preserve the IDs as strings.

For relative flux f from Gaia G and depth d in fractional flux, the estimated required loss from a rival is d(1 + 1/f). At equal throughput, 2,234 neighbours could explain the measured dip or the initial trial depth if unmeasured. To allow for colour and dilution, we repeated the screen with the lesser of this depth and the median positive 3 × 3 depth at ≥5σ, where available. We tested all rivals needing up to twice their own flux, plus those without G, giving [4,719 neighbour entries](tested-neighbours.csv). This is an approximate screen. It cannot rule out missing or unresolved sources.

The reference position uses the FFI cube TAN-SIP WCS near mid-sector, with fallback cadence choices in wcsmeta.py. After projecting proper-motion-corrected Gaia DR3 positions, we fitted a common shift and elliptical Gaussian to the direct image within 3.6 pixels, using G flux ratios of at least 0.01. The fit must converge with residual RMS below 12% of peak, widths of 0.4–1.3 pixels, absolute correlation below 0.65 and shift below 0.22 pixels. A shift up to 1.25 pixels is allowed for the brightest source if RMS is below 4%. Otherwise the cube coordinates and a circular profile of width 0.5–1 pixel are used. Offsets use 21″ per pixel.

For each expanded rival in a usable patch, a two-profile fit to the difference image compares that neighbour with the target. The 12,438 fits list the target share of positive amplitudes and separate cosine similarities after mean subtraction. These are diagnostics. Nearly coincident profiles can have very unstable shares.

## How the limits work

1. We discarded sectors with an entire blank row or column in both images. These were TIC 449623596 sector 38, TIC 293940453 sector 44 and TIC 68541169 sector 44. In the last, six rows including the center are blank. The apparent 14″ displacement is unreliable. Each field has two other well-placed images. Raw measurements remain available.
2. A match requires peak S/N ≥5, target similarity ≥0.75 and a target offset no larger than the greater of 5.25″ or three formal errors, capped at 8″.
3. No matches means hold. At S/N ≥8 an offset exceeding both 10.5″ and three formal errors also means hold. When the WCS alone set the position and the rejected scene shift exceeded 5.25″, we [checked actual eclipse-frame astrometry](frame-offsets.csv) for such displacements. In sector 38 of TIC 335676718 and TIC 402921134 the projected position changed by over 8″ from the reference and came within 5.25″ of the deficit in one eclipse frame. The sector is inconclusive. We require two other matched sectors and cap both stars at probable.
4. A single match, expanded rival within 4″, minimum median target share below 0.70, a stronger pixel beyond the search radius in every matched sector, or another S/N ≥8 offset above 10.5″ caps placement at probable. So would a cross-release mismatch over 100 mas or 0.3 mag.

## Reproduction

From this folder with Python, NumPy, SciPy and Astropy, replay the scene fits, frame checks, limits and viewer offline.

    python fit.py
    python frames.py
    python decide.py
    python viewer.py

The inputs are targets.csv, images.jsonl.gz, gaia.csv, wcs.json, checks.json and wide320524760.csv. Each compressed JSON line holds one TIC, its timing-input digest, and its sector stacks including direct, difference and noise arrays, event cycles and centroid measurements.

For fresh retrieval install requests, retain the adjacent timing and queue files, and set QLP to the directory with one folder per TIC holding sNNNN.fits files. Set PIX_CACHE to a scratch directory for raw patches. Run batch.py, acquire.py, getwcs.py, pack.py and fit.py, then pointing.py before the remaining three replay commands. ESA TAP and the public TESS S3 mirror must be reachable. The optional WCS_SEED file supplies previously retrieved cube astrometry.

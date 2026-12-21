# Which star eclipses?

[Placement limits](hosts.csv) · [New sector fits](new-sectors.csv) · [Pair fits](new-rivals.csv) · [Joint sky fits](joint.csv) · [Gaia follow-up](../followup/gaia-g.csv)

These are upper limits from source placement. A good image alone cannot establish a binary. The overall decisions include the timing, orbit, review and catalogue checks.

| Second-look verdict | Clear for confirmation | At most probable | Hold |
|---|---:|---:|---:|
| Confirmed | 169 | 14 | 0 |
| Probable | 32 | 41 | 5 |
| Other | 17 | 11 | 111 |
| Total | 218 | 66 | 116 |

## The image record

We used the [earlier field catalogue and registered difference images](../../2026-12-20-next-400/placement) with the [December 20 placement method](../../2026-12-20-orbit-recheck/placement/README.md). Among the 400 fields we replaced or supplemented the measurements of 24. These include the 16 probable systems with zero registered images, the three requested clock corrections and the fields with additional coverage. The overlap is TIC 372102262.

[The replacement file](remeasured.jsonl.gz) contains one JSON line per field. It gives the imaging clocks, direct and missing-light images, formal noise, event cycles and fits. Across its 122 primary and 25 secondary sector windows, 375 primary and 65 secondary events have sufficient bracketing data. Fourteen windows use additional FFI cube times without QLP. Five match QLP times to FFI frames because their cadence counts differ. The other 128 use QLP timestamps. The 93 fits reaching the peak-pixel threshold include 73 primary and 20 secondary fits, with 1,926 rival comparisons. See [new neighbours](new-neighbours.csv) for each target and the flux-screened rivals in these fields.

The image test used the clocks available before the final event refits. The stored values are for reproduction. Use the review timing table for ephemerides. For 19 fields we tested all predicted cycles with data, so individual-event timing significance did not select which windows entered the stacks. The trial clocks come from the [independent refit](../../2026-12-20-next-400-second-look/measurements.jsonl.gz), the [staged fits](staged.csv) or explicit overrides in retrieve.py. TIC 88846309 excludes the spike at BTJD 3217.6–3217.9. TIC 30684040 excludes ramps at 3856.5–3857.3 and 3869.4–3870.4. For 1340608, 191851104, 300394159, 348804216 and 48477974 the original primary stacks are retained and only later sectors are new. For those five, the clock in the replacement file describes the new sectors. The older ones retain the original event numbering.

## Reading the placement limits

The nominal flux budget uses Gaia DR3 G. The expanded screen includes missing G and rivals requiring up to twice their own light at equal throughput, using the lesser of the nominal and median well-measured aperture depths. Target share is the fraction of positive amplitudes in a two-profile fit. It becomes unstable for nearly superposed profiles. Treat formal uncertainties as approximate. The data cannot exclude unresolved multiples or substantial colour and aperture effects.

A sector must have a peak at least five times its formal noise, target similarity at least 0.75, and centroid offset within 5.25″ or three formal errors, whichever is larger, capped at 8″. Blank detector rows or columns exclude a sector. This removes sectors 56 and 83 for TIC 120295227, leaving only sector 16. Confirmation normally needs two matches, no rival inside 4″ in the expanded screen, a median target share of at least 0.70 against each rival, and no strong contradictory image. We held displacements above both 10.5″ and three formal errors at peak S/N ≥8 unless a documented review qualified the result. The [decision script](decide.py) names every exception. The counts and offsets in hosts.csv use matched primary sectors only.

- **TIC 1340608.** The sector 99 QLP failure was bypassed with cube timestamps. Two events have full bracketing images. The registered deficit is 0.23″ from the target in sector 99 and 0.58″ in sector 89. The 3 × 3 depths are 28.04 ± 0.43 and 14.56 ± 0.23 ppt respectively. The nearby G 17.52 star is unresolved. Even the lower three-sigma depths would require more than twice its G flux in both sectors at equal throughput. We allow confirmation with this bandpass caveat.
- **Corrected clocks.** TIC 30684040 has four matched primary sectors at the revised period, including a sector 92 offset of 2.52″ and minimum target share of 0.805. TIC 44410350 matches three times with a 12 h primary window. Its 22 h secondary in sector 66 gives residuals above five formal errors in 97 of 121 pixels, of both signs. TIC 372102262 matches five times with a 23.5 h primary window, but its secondary in sector 65 has a 17″ displacement. We capped both long-duration cases at probable. TIC 301891357 has only one primary lacking a trailing shoulder. Its three placed secondary images warrant at most probable.
- **Discordant sectors.** We capped at probable when otherwise placed targets had evidence for a compromised image. Examples include a direct-to-deficit offset of only 0.1″ despite the 34.9″ WCS offset in sector 55 of TIC 456771841, and opposite-sign residuals in sector 58 of TIC 417644279 against 16 matched sectors. TIC 423903685 has two matches and an anomalously broad 1.53-pixel Gaussian width in sector 83. Its joint center is 0.75″ from the target. A close rival remains unresolved.
- **Gaia support.** [Resolved visits](../followup/gaia-near.csv) support probable limits for TIC 70663347, 300394159, 453051078 and 144873362. For 300394159, the seven in-window visits on three cycles have a median deficit of 15.41 ppt, compared with 0.35 ppt in eight visits on the brighter neighbour. The new sector 111 image matches the target within 1.26″. In 453051078 the central medians are 306.54 and −1.85 ppt respectively. For 70663347, two full-window visits on two cycles average 11.59 ppt against −3.77 ppt on the rival. For 144873362 three target measurements on two cycles have a median deficit of 20.47 ppt. An unresolved origin for some of the TESS signal remains possible.

## Combining faint or conflicting sectors

For 15 selected fields [joint.py](joint.py) projects a common sky offset into each detector plane using its local TAN-SIP transformation and registration. It fits a circular profile of width 0.70 pixels with a constant per image, weighting by inverse pixel variance with a floor from the median absolute deviation. The fixed-position signed template amplitudes divided by their formal errors are summed over sectors and divided by the square root of their number. This score is a diagnostic, not a calibrated significance. The search compares the target, each screened rival and positions on a 4″ grid inside 50″, refining the largest grid match. The outer comparison uses grid points beyond 33″. We repeated the fit with widths 0.55 and 0.90 pixels and with constant spatial weights in each sector. [Individual scores](joint-sectors.csv) expose the sector contributions.

For TICs 191851104, 26173467 and 111014008 all four estimates lie within 5.25″, the nominal target score exceeds six and the outer comparison, and the target beats any tested rival by over three score units. These three are probable from joint evidence only. The limits were chosen in review and have no external calibration. A joint fit cannot independently corroborate a single-sector measurement made on the same photons.

The five placement holds among the 78 second-look probables are TIC 190223929, 372441593 and 406115330 with unresolved competitive rivals, 12036590 with no matched sector and a joint center sensitive to the profile width, and 2489019 with conflicting sectors and similar sensitivity.

## Replay

Use Python 3.11 or later with NumPy, SciPy and Astropy. From this folder run the following, keeping both previous December 20 reviews and the orbit recheck beside this review. Set REVIEWS to the parent of those folders if working elsewhere.

    python refit.py
    python joint.py
    python decide.py
    python verify.py

These commands use the image stacks, saved WCS and earlier review files offline. The checks also use the companion Gaia follow-up. For optional raw retrieval install requests and set PIX_CACHE to a working directory, QLP to the folder with TIC subdirectories holding sNNNN.fits products and FFI_DIR to the working folder containing later.csv, series and cubes from the follow-up acquisition. Run retrieve.py, ffi.py and pack.py in order before the four replay commands. The acquisition uses the same public TESS S3 range reader and the staged time-correction table. All Gaia identifiers must be read as strings.

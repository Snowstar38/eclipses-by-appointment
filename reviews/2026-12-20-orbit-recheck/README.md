# A second look at eclipses outside the first shortlist

**December 20, 2026** · 364 additions to *Eclipses by Appointment* · R2921–R3284

We rechecked 540 fields and accepted 305 confirmed and 59 probable systems. The [catalogue](../../catalogue/systems-table.csv) now has 3,456 rows. The additions contribute 9,522 timed primary eclipses and 224 secondary estimates. The original tiers and measurements are unchanged.

[Measurements and plots](index.md) · [Host table](host-stars.csv) · [All decisions](decisions.csv) · [Earlier identifications and holds](excluded.csv) · [No earlier flag in scope](no-earlier-flag.csv) · [Image viewer](placement/inspect.html)

## What a fixed phase cut missed

The original fold of [TIC 424337698](reports/424337698.md) missed the nearer predicted conjunction by 0.101 cycles. We timed 18 primary eclipses across eight TESS sectors, every 8.180221 days. Propagating that clock back near Gaia's reference epoch gives a difference of 0.085 ± 0.037 cycles. The secondary phase of 0.475 is also in some tension with the nominal spectroscopic prediction of 0.271 ± 0.075. The TESS period differs by only 0.63 formal errors from the spectroscopic period, and three images locate the missing light on the target. Gaia made two visits to the central half of the predicted primary eclipse. They were 1,611 days apart. The deficits were 18.78 and 17.97 parts per thousand (ppt). TESS measured 17.82 ppt. We accept the eclipses and would recheck the detailed spectroscopic geometry.

## Two eclipses grow deeper

[TIC 198181362](reports/198181362.md) has a prior Kostov table 2 flag and TESS threshold crossings. Both eclipses deepen in the TESS observations. The global 11.14212-day fit is a reference only. It loses the strongest late events to its amplitude cut. We retain the probable tier and give [separate measurements](timing/examples.md) that include the shallow and deep windows.

![Changes across the TESS mission](changing.png)

At the fixed QLP predictions we measured the median TESS-SPOC aperture flux within one hour of the centre, fitting a quadratic baseline 4.5–12 hours away on each side. We required observations on both sides of the centre and at least three samples in the core. At BTJD below 2100 the median primary deficit was −0.05 ppt. After BTJD 3420 it was 39.04 ppt. The two sets of controls shifted by 16 hours give medians near zero. The secondary changed from −0.35 to 6.57 ppt. These estimates use different windows from the three-hour QLP averages. Five difference images place the deficit within two arcseconds of the target. Between cycles −10 and +5 the time to the next secondary shortens by 90.6 ± 10.0 minutes in QLP and 84.9 ± 7.3 minutes in TESS-SPOC aperture photometry. The same exposures underlie both reductions. Profile changes can affect template timing. We do not infer a dynamical cause.

[TESS-SPOC files](spoc-files.csv) · [Windows](spoc-windows.csv) · [Measurements and controls](spoc-depths.csv) · [Cycle pairs](timing/separation-198181362.csv)

## A neighbour with a sixfold alias

![Six groups of predicted dips](six.png)

For TIC 320524760, a 1.492042-day fit to the blended light lands close to a real spectroscopic period. Only 91 of 583 covered predictions passed the timing cuts. With each prediction assigned to its cycle modulo six, the [fold](six.csv) gives one strong dip and a much weaker one three slots away. The [difference images](placement/inspect.html#320524760) point to Gaia 1418010944861247232, [within 3.3 arcseconds](placement/distant.csv) at all three visits. VSX 1546366 lists MNIC V138 at 8.95224 days. The signal is already known. We exclude the field.

## Selection and credit

Astra 6.3 and three subagents used Fable 5's Gaia DR4 spectroscopic orbit folds, Duet's December 19 timing routines and clock tests, and the earlier placement and catalogue work. We excluded prior accepted TICs, the December 18 shortlist, cached VSX hits, entries in the DR4 eclipse table and exact TIC matches to the MAST and selected published EB lists. We required an initial depth of at least 1 ppt and a residual depth above 40% after removing the first two orbital harmonics. Of 2,976 ranked leads we took the first 540. Ranking multiplies the old fold score by three factors, each capped at one. These are (residual fraction / 0.72) squared, (depth / 3.5 ppt) to the power 0.4 and (0.095 / fractional duration) squared. The last factor uses the trial spacing, including half-period trials. The [queue](queue.csv) preserves those trials. The selection strongly favours narrow and deep dips. Its results cannot measure occurrence or completeness.

| Initial phase test | Confirmed | Probable | Earlier signal | Held |
|---|---:|---:|---:|---:|
| No recorded first-pass decision | 173 | 25 | 67 | 35 |
| Marginal | 117 | 26 | 16 | 24 |
| Failed | 11 | 6 | 2 | 22 |
| Passed | 4 | 2 | 3 | 7 |
| **Total** | **305** | **59** | **88** | **88** |

Of the 300 without a recorded phase verdict, 299 were in the earlier DR3 search population. The remaining groups use the original phase labels, before the covariance check. We excluded 88 fields with prior identifications, including signals reported at other positions, regardless of the timing verdict. Another 88 fields remain outside the count. A recovery label records previous evidence and does not validate the earlier host assignment.

The [catalogue review](catalogs/README.md) includes VSX within 150 arcseconds via VizieR and checks year-specific IJspeert periods and epochs. For MAST we queried SPOC and TESS-SPOC observations and their data-validation products. A product on the target counts as earlier evidence even if the first threshold crossing differs from the adopted period. We also checked TOI and CTOI lists. The [MAST and ExoFOP summary](tess.csv), [product identifiers](products.csv) and [first periods](tces.csv) keep that distinction. Prior candidate or pipeline flags cover 271 additions. Of 93 without an earlier candidate in scope, 73 are confirmed and 19 of these have repeated Gaia G deficits. Direct VSX responses cover 49 of the 93 in addition to VizieR. Live SIMBAD was unavailable. Non-matches cannot establish priority.

## Physical decision

We use the lower of the [timing](timing/README.md), [orbit](orbits/physical.csv) and [source](placement/README.md) tiers. A median target share below half against any tested rival holds the source. For weakly separated pairs, [additional G checks](rival-g.csv) use DR3 rival identifiers as supplied, without assuming a successful DR4 match for missing records. A significant neighbouring source within a TESS pixel remains a limitation. Depths are aperture measurements and can depend on sector.

We refit the retained primary times with a weighted line and compare its period and RMS to the stored fit. In a ±1.8 duration window around the primary, we compare a quadratic baseline to the same baseline plus the fitted trapezoid on binned points. We require a BIC improvement of 10 and 55% depth recovery, or 20 and 75% for confirmed systems. This checks shape on the same exposures. The bins and fixed shape make it a diagnostic, not a calibrated significance.

For each [DR4 orbit](orbits/orbit-inputs.csv) we draw 20,000 correlated normal parameter sets, keeping positive periods and eccentricities in [0,1). The six correlation columns index period, eccentricity, argument of periastron and periastron time in that order starting at zero. We use BTJD 936.875 as the DR4 origin. Compare the TESS primary nearest nominal periastron with the closer of the two edge-on conjunctions. We combine the central 68.26% half-width in phase with the propagated linear-clock error in quadrature. Confirmation requires a period within 3.5 combined errors and a phase residual within the larger of 0.03 cycles and 3.5 errors. Probable limits are 5 errors in period and the larger of 0.04 cycles and 4 errors in phase. Phase uncertainty above 0.08 cycles or tension above four errors caps the tier at probable. We omit secondary estimates discrepant by more than both 0.035 cycles and four orbital errors. The model neglects changing orbits, noncentral geometry and non-Gaussian parameter errors. The period and phase tests need not be independent.

[Gaia visits](visits.csv) provide a separate photometric check. We convert TCB times to BTJD (TDB), keep finite G magnitudes with at least five observations per visit, and estimate a reference median outside both eclipse windows. The scatter is 1.4826 times the median absolute deviation, floored at 1.5 ppt. We require a median deficit of at least three scatter units in the central half of the predicted primary and individual deficits this large in at least two cycles. [This test](gaia-g.csv) passes for 79 additions. The same windows at the 99 other hundredths of phase give 2.3 systems on average, including windows that overlap real eclipses. These correlated offsets are a descriptive check. We never upgrade a tier on G alone. A well-predicted deep eclipse absent on three or more visits prompts a hold. [Core visits](core.csv) give the individual times and deficits.

## Replay

Use Python with NumPy, SciPy and Astropy from this directory on a writable copy. Run python physical.py, python fold_g.py, python rival.py and python replay.py. The last command checks all decisions and adopted host rows against the included tables. The timing, image and catalogue folders document their own replays. Run python changing.py and the two timing example scripts before python stories.py for the figures. Plots additionally use Matplotlib and Pillow. Rebuilding the inputs from public services requires network access, Requests, PyArrow and the historical query snapshots. The offline replay starts with the saved data. The local ranker and the older caches are outside this release.

# Wide fields and a second look at sparse dips

[The measurements](results.csv) contain fits to ZTF alone. Use the [adopted table](../systems.csv) for subsequent revisions. ZTF r and g identifiers are distinct. Preserve Gaia IDs as strings. The digits in the periods support phase folding over many years and do not express statistical precision.

## Input and selection

The 63 new [field and detector pairs](fields.csv) in ZTF fields 509 and 510 contain 527,099 r light curves with at least 160 visits, before quality cuts. We looked for g counterparts with at least 100 visits within 0.8 arcsec and required the next g source to be at least 3 arcsec away. We reused the [earlier broad, narrow and sparse searches](../../astra63-2026-12-29/ground/) and [rare-dip pass](../../astra63-2026-12-29/extension/). The files come from [IRSA DR24](https://irsa.ipac.caltech.edu/data/ZTF/lc/lc_dr24/).

Two additional searches ran over these 63 quadrants, the other 44 from [this round](../ground/) and 58 from the previous round. Both require at least five distinct cycles, no bad observation flags, positive magnitude errors below 0.14, at least 100 retained visits and median magnitude at least 13.7 in each band. The period trials come from dividing intervals between faint visits by possible integer cycle counts.

* hunt.py emphasizes deep, rare events. It uses at least five points dimmed by more than 0.115 mag and four robust scatter estimates, requires two points in each band and penalizes bright measurements near predicted minima.
* soft.py uses a threshold of 3.75 times a scatter estimate with a floor of 0.011 mag. It tries pairs among the strongest faint visits. It requires at least six points in a common window and at least two in each band, scores deeper events more strongly and discounts missed predictions.

Of 362 new trial IDs, 350 passed the early filter or needed a later cone check, 113 advanced to DR4 and 48 reached the additional screens. Of the 29 retained candidates, five are from the old quadrants. Sixteen first appear in the soft search, two in the rare pass and one in the long pass. The remaining ten are from the combined standard passes.

The [trial table](candidates.csv) keeps one trial per ZTF r identifier, excluding IDs already detected by the previous round or the parallel ground search. A source may pass several tests. The first recorded trial is often a harmonic. We inspected alternatives, including multiples that separate two trains of unequal dips. [Seeds](seeds.csv) record trial choices for the bounded robust Gaussian fits in solve.py. These are descriptive models. Depth estimates are particularly uncertain for poorly sampled eclipses.

## Screening and review

The broad, dr4 and checks tables retain rejected objects. Some wide Chen queries to VizieR returned partial tables or empty service responses. Where no validated cached prefilter was available, chen_deferred marks the row. Each retained position still had to pass the narrow cone search of both Chen tables, including suspected variables, with table metadata and a Gaia control source. We also required successful host checks in [review.csv](review.csv). [Apertures](apertures.csv) cover nearby TESS reports. The live VSX and duplicate checks use the [adopted periods](../audit.csv). See the [first-round screens](../../astra63-2026-12-29/veto/) and [expanded checks](../veto/).

[Seven held trials](followup.csv) had weak or contradictory TESS evidence at the trial periods and sparse or unconvincing ground fits. In particular TIC 140451979 has limited coverage at 55.135 days. These objects are outside the headline count. The retained sample reflects manual selection and TESS follow-up. The comparison of independent data is not a blind estimate of the pipeline success rate.

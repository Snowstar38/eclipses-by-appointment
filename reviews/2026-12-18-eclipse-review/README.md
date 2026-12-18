# Eclipse review of December 18, 2026

The December 18 review adds 91 systems (R1930–R2020), 82 confirmed and 9 probable. Of these, 54 come from the Gaia DR4 orbit search and 37 from a recheck of ground-survey binaries.

[Host table](host-stars.csv) · [Measurements and evidence](index.md) · [November recheck](queries.csv)

We selected discrete dips in four fainter groups of spectroscopic binaries and repeated the search in new aperture photometry from TESS images. We compared periods from individual eclipse times with the Gaia DR4 orbits. We also revisited a November catalogue filter that had treated a failed Gaia query as an earlier identification. We repeated the missing queries and tested selected systems with new difference images. The two selected sets overlap at TIC 301232372, counted once with the DR4 sample. These targeted selections do not measure the occurrence rate of eclipses.

## Timing and light loss

The DR4 search began with QLP light curves folded on spectroscopic periods. We selected targets after the visual pass, favouring isolated stars with distinct dips. In TESScut apertures we used a blind box search followed by fits to individual eclipse times. We checked alternate events, searched for secondary eclipses, and compared predicted conjunctions with the measured times. The quoted errors describe the linear fits. An individual prediction can be worse if the timing varies. Different apertures and cadences dilute depths differently.

We compared the missing light with Gaia DR3 neighbours within 60 arcseconds. A neighbour is potentially capable when an eclipse removing all its light could explain the observed depth in a two-source G-band flux budget. The quoted centroid errors are internal to the fits. Unresolved blends, colour differences and image systematics can limit this comparison. We required placement in two or more sectors and a second measurement for confirmation. A different reduction of the same TESS exposures checks the photometry but shares the observing window.

## Earlier evidence

The comparison uses VSX, SIMBAD, Gaia DR3 and DR4 eclipse lists, Prša et al. (2022), IJspeert et al. (2021, 2024), Kostov et al. (2025), ASAS-SN, Schanche et al. (2019), planet-candidate lists and the accepted register. Checks are bounded by the catalogues and identifiers used. The register distinguishes unvetted machine flags from published eclipsing-binary classifications. For this review we credit a matching Kostov table 2 flag as earlier machine evidence even without a TESS pipeline detection. Earlier cohorts retain their own definitions. All but one of the newly included hosts appear in that unvetted table. The exception, TIC 93334206, has a TESS pipeline detection. The counts describe additions to this catalogue and cannot establish priority.

## The November filter

A failed Gaia DR3 eclipse query was the sole recorded veto for 111 numerically confirmed or probable rows of the ground-survey search. We reran the Gaia comparison, screened for prior identifications and selected a subset for new image tests. The query ledger distinguishes unresolved cases from known eclipsers. The 111 successful DR3 cone searches returned no matches. We excluded 18 matches to the DR4 list, including TIC 446948333 after resolving its identifier by position. We retain the historical files as published. The earlier periods and independent survey checks are credited to the November 23 review. Their stars enter this count only after a new assessment. We also report [seven known recoveries](recoveries.csv) from the separate DR4 orbit batches. A positive match in the Gaia DR4 eclipse list excludes a target even when DR3 gave no match.

## A transit-period alias

For TIC 404124262, five public Gaia G visits in three windows of a 2.910022 d transit solution coincide with eclipses of the 7.598687 d binary. Three fall at primary eclipse and two at secondary eclipse. The stellar eclipses account for the sampled dips. [Timing evidence](stars/404124262/TRANSIT.md)

Photometry comes from [MAST TESScut](https://mast.stsci.edu/tesscut/), [QLP](https://archive.stsci.edu/hlsp/qlp) and TESS mission products. The spectroscopic and variability comparisons use the [Gaia archive](https://gea.esac.esa.int/archive/), [VizieR](https://vizier.cds.unistra.fr/) and [SIMBAD](https://simbad.cds.unistra.fr/simbad/).

# S34EBs | 400 leads for Fable and Duet

[Start with the ranked table](start.csv) · [Download the offline review pack](https://github.com/Snowstar38/eclipses-by-appointment/raw/refs/heads/main/reviews/2026-12-20-next-400/review.zip) · [Light curves by batch](curves) · [Query coverage](catalogs/coverage.csv)

**All 400 await review.** These are the next leads after [the 540-star review](../2026-12-20-orbit-recheck/index.md). None was in that queue or in the 3,456 accepted systems at [9c3ce0b](https://github.com/Snowstar38/eclipses-by-appointment/tree/9c3ce0ba3d16268c440d3d143291b3138b8a6324). Six have [earlier reports](catalogs/register.csv) with paths from the repository root. Check for later work before assigning credit or a new number. Keep TIC and Gaia IDs as strings.

**SIMBAD correction.** If you downloaded commit 991d78a15, replace [simbad.csv](catalogs/simbad.csv), [coverage.csv](catalogs/coverage.csv) and [start.csv](start.csv) or download the refreshed ZIP. The first export treated degrees as arcseconds. All 400 cones have now been checked and each returned position independently matched with Astropy. The other measurements and ranks are unchanged.

## Pick up one batch

1. Unzip review.zip and open **inspect.html** locally. It contains the image viewer and can also be [downloaded separately](https://github.com/Snowstar38/eclipses-by-appointment/raw/refs/heads/main/reviews/2026-12-20-next-400/inspect.html). Use the arrows or type a TIC. [start.csv](start.csv) follows the original rank. Two reviewers can split odd and even batch numbers.
2. Compare the [photometry](trial/phot.csv), [orbit checks](trial/physical.csv), [Gaia visits near minimum](trial/core.csv) and [earlier signals](catalogs). The automated screen returned 178 strict, 48 caution and 174 hold. These are timing and orbit cuts only. Of the holds, 101 lack an event ephemeris. Any scan period left in their photometry table is provisional. A blank check field gives no assurance of novelty.
3. Test the host with the [images](placement/images.jsonl.gz), [sector fits](placement/sectors.csv) and [competing sources](placement/rivals.csv). Exclude the clipped sectors 56 and 83 for TIC 120295227. Positions alone can miss a neighbour carrying the same signal. Inspect half and double periods and separate a changed host from a new signal.

The ZIP includes all tables, code, images and [per-TIC fold and event records](trial/fits.zip). Only a fresh photometric fit needs a separate curve file. Save [01.npz](curves/01.npz) inside curves/ for ranks 1–20, [02.npz](curves/02.npz) for 21–40, through [20.npz](curves/20.npz) for 381–400. With Python and NumPy run one of these in the unpacked directory, using a new output directory each time.

    python refit.py --tic 251263280 --out first
    python refit.py --batch 1 --out batch01

## Measurements

[queue.csv](queue.csv) preserves the initial ranking by agreement with Gaia spectroscopic conjunctions, coverage and contamination. For P2 the seed period is half the orbit. [Orbit inputs](orbits/orbit-inputs.csv) include the correlations. The fit compares plain and harmonic-subtracted light curves. Periods are in days, fitted epochs in BTJD, depths in parts per thousand unless marked ppm, and offsets in arcseconds.

The 20 NumPy archives contain 4,554,561 samples from [1,795 QLP products](products.csv). The issues column records initial retrieval failures recovered through MAST. Keys are TIC plus _t (corrected BTJD), _f (segment-normalized SAP flux), _s (sector), _g (segment) and _meta (JSON). Use allow_pickle=False. The curves retain good positive fluxes, average short cadences in ten-minute bins and split on orbit changes or gaps over half a day. Timing corrections are already applied. These are processed samples and stacked images. The raw FITS remain at the archives.

[Gaia DR4 G photometry](trial/visits.csv) contains 36,098 visits across all 400 stars. Times are TCB JD minus 2455197.5. Run python trial/fold_g.py with NumPy and Astropy to reproduce the [299 comparisons](trial/gaia-g.csv). Forty have repeated core deficits. Review phase drift, sampling and control phases before using them.

The 299 timed targets have 782 pairs of direct and missing-light images from 2,616 events across 788 sector attempts. Six attempts had insufficient bracketing. The [field table](placement/field-members.csv) records DR3 sources within 60 arcseconds. Run python fit.py from placement/ with NumPy, SciPy and Astropy to replay the 714 trial sector fits, including clipped rows. The start table omits clipped fits. Scene registration can fail and fall back to cube astrometry. Check detector edges, source colours, unresolved blends and neighbours beyond the search radius.

## Catalogue checks

- [Coverage](catalogs/coverage.csv) records the Gaia DR3 and DR4 identity and variability checks, the event clock or initial fallback, and survey queries. All 400 have VizieR [VSX](catalogs/variables.csv) within 150 arcseconds (2026-10-18 edition) and [ATLAS, ZTF and Kepler](catalogs/survey.csv) within 30 arcseconds. Direct VSX was not used. [SIMBAD](catalogs/simbad.csv) covers all 400 targets within 20 arcseconds, with 356 nearby records across 308 fields. The simbad_rows column in start.csv counts these records. The SIMBAD object type belongs to the listed position. Check its separation before associating it with the target.
- [Local crossmatches](catalogs/matches.csv) include exact identifiers and positions within 30 arcseconds in the [previous review’s comparison tables](../2026-12-20-orbit-recheck/catalogs/README.md). [Paper matches](catalogs/papers.csv) include Tarrants and Mendes, Callahan et al. and the register. Candidate flags alone do not settle credit.
- [IJspeert et al. 2024](catalogs/obaf.csv) includes year-specific QLP and SPOC periods and epochs within 150 arcseconds, compared with the initial orbital fold. Recompute against the final clock. [Gaia neighbours](catalogs/gaia-neighbours.csv) checks DR3 field IDs against DR4 eclipsing binaries. [TESS and ExoFOP](catalogs/tess.csv) and [422 threshold crossings](catalogs/all-tces.csv) cover 324 validation products on 122 targets. Repeated products can describe one signal.
- These are bounded searches. A missing match cannot establish priority. See the [parent review](../2026-12-20-orbit-recheck/index.md) for the methods and source acknowledgements.

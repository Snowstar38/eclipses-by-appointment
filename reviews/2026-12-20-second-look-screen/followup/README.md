# Eclipses getting deeper and shallower

![Median eclipse profiles in two apertures](changing.png)

[Measurements for each predicted event](windows.csv) · [Aperture fluxes](apertures.npz) · [TESS products and detector coordinates](cubes.csv)

## TIC 1340608

The usual QLP light curve in sector 99 was too noisy for the [reviewers](../../2026-12-20-next-400-second-look/standouts.md) to use. We returned to the full-frame pixels. Three dips are visible within about 13 minutes of the older predictions. The first and third have well-sampled baselines on both sides. A gap removes the early baseline of the middle event, so we leave it out of the depth comparison. The timing fit uses all three minima.

| Sector | Bracketed events | Median core deficit, 3 × 3 (ppt) | Median core deficit, 5 × 5 (ppt) |
|---|---:|---:|---:|
| 8 | 1 | −0.84 | −0.68 |
| 35 | 2 | −0.06 | −0.22 |
| 62 | 4 | 0.92 | 0.67 |
| 89 | 4 | 14.78 | 13.70 |
| 99 | 2 | 29.36 | 28.49 |

The first two seasons have little coverage and no measurable deficit in this test. In sector 89, the four 3 × 3 estimates increase from 13.68 to 15.77 ppt. The two sector 99 values are 26.87 and 31.84 ppt. The [registered images](../placement/hosts.csv) locate the lost light within 0.6 arcseconds of the target in both deep seasons. A G = 17.52 neighbour is very close but would need to lose more than its estimated G-band flux to account for either deep season at equal throughput. G and TESS have different passbands.

The [recent clock](../reports/1340608.md) uses seven deep minima and gives a period of 7.8304001 d. The old reference used to place the windows below was 7.8301853 d. The depth and duration evolve. Neither a linear prediction far from the observations nor a unique dynamical explanation follows from these measurements.

## TIC 143047115 and TIC 239208882

[TIC 143047115](../reports/143047115.md) changes in the opposite direction. The median 3 × 3 core deficit decreases from 7.72 to 5.07 to 2.73 ppt in sectors 36, 63 and 100. We have one, two and two bracketed events respectively. A wider aperture gives 5.54, 4.12 and 2.80 ppt. The sector 63 position is suspect. Two other sectors support the host and the orbital period passes only the wider tolerance. The catalogue tier is probable.

[TIC 239208882](../reports/239208882.md) has two bracketed primary eclipses in each of sectors 46 and 49. Sector 72 has no coverage at the predicted centre. The [timings](../timing/events.csv) and the [second look](../../2026-12-20-next-400-second-look/standouts.md) show a change of roughly 24 minutes between the two local primary intervals. Gaia G shows no deep eclipse at four extrapolated core times. Even the formal linear-period uncertainty accumulates to several hours by those epochs. Treat the mean clock as a reference. These data alone do not establish a third body.

## How to reproduce the depth comparison

Run `python measure.py` with NumPy, then `python figure.py` with Pillow. Each array in apertures.npz is keyed by TIC and sector separated by an underscore. Columns are time in BTJD, 3 × 3 flux, 5 × 5 flux and per-pixel background. The apertures use the same exposures. Independent flux reductions help check trends but do not provide additional events.

The [pixel products](cubes.csv) are public TESS full-frame cubes. Columns and rows are zero-based. The square apertures share a central pixel in an 11 × 11 patch. We subtract the median per-frame signal in the faintest third of the patch as ranked by the time-median image. Use the calibrated QLP times with good quality flags where available. In sector 99 of TIC 1340608 we use the midpoints in the cube with a differential light-travel correction from the reference direction to the star. Across 5,579 comparable frames these are about two seconds earlier than the QLP times.

The fixed clocks in [measure.py](measure.py) preserve the original predictions. The reference widths are 3, 9 and 4 hours for TIC 1340608, 143047115 and 239208882. Each shoulder extends from 0.70 to 1.35 widths from the predicted centre. We interpolate between median shoulder fluxes at the median shoulder times. The deficit is the median fractional loss within ±0.20 widths, multiplied by 1,000. We require at least three samples on each side and two central samples. The tabulated errors use the shoulder median absolute deviation with a Gaussian scaling and a median sampling adjustment. They omit correlated noise, aperture changes and timing drift.

## Additional TESS sectors

[The 84 extra star-sector light curves](later.npz) cover [40 of the 261 proposed hosts](later-fields.csv). We checked public cube astrometry for sectors 99 through 111 and extracted additional coverage absent from the original QLP list. No later sector beyond the staged list covered the five headline follow-up targets in that search. The recovery of TIC 1340608 uses another extraction of an existing sector.

Each later array is keyed by TIC and sector. Columns are corrected BTJD, 3 × 3 flux and background from the same type of patch. We used finite exposures with zero data-quality flags and positive peak flux. For the [fixed-window comparison](later-windows.csv), we discard low flux below 0.2 times the median and background above 2.5 times the median plus one. The clocks and durations are those in the timing audit. We apply the same shoulder and core measurements. The 38 targets with bracketed windows each have a positive median deficit. This descriptive check includes previously reported objects, marginal measurements and fields with contaminating sources. It is not a test of identification or significance. Some of these images also contribute to the source check.

## Gaia G visits

Run `python checks.py` with NumPy and Astropy to reproduce the later windows, [visit summaries](gaia-g.csv) and [individual measurements](gaia-near.csv). The inputs include the [original visits](../../2026-12-20-next-400/trial/visits.csv), [DR3 to DR4 links](neighbour-ids.csv), [selected neighbours' DR4 epoch photometry](neighbour-visits.csv) and [timing audit](../timing/timing.csv). The G test keeps at least five CCD observations per visit, converts TCB to TDB, normalizes flux using visits outside eclipse and uses 1.4826 times the median absolute deviation with a 1.5 ppt floor. It requires ten good visits and eight baseline points. The core spans the central half of the quoted duration. Two distinct cycles with at least a three-scatter loss and a core median reaching that threshold give a repeat deficit. The full duration is a separate diagnostic. A missed transit at an extrapolated time can reflect clock drift.

- [TIC 300394159](../reports/300394159.md) has seven deficits on three cycles in the full window. The median loss is 15.4 ppt. The much brighter neighbour has eight visits there with a median loss of 0.35 ppt. The late sector 111 image also supports the target. Earlier images disagree, so we retain probable.
- [TIC 453051078](../reports/453051078.md) has three core visits on three cycles with a median loss near 307 ppt. The close neighbour shows no comparable deficit. TESS barely resolves the pair.
- [TIC 144873362](../reports/144873362.md) has its three faintest good G visits within the eclipse duration, on two cycles. Their deficits are 19.3–21.9 ppt. The two-source TESS fit is ambiguous and an additional eclipse signal contaminates the field. We retain probable.

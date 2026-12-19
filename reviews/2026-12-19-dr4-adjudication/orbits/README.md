# Orbit, timing and shape review

[Physical checks](physical.csv) cover the 876 proposed additions and the 44 additional ground-survey TICs. These are physical recommendations before the catalogue and source checks. Use the release register for the final dispositions.

| Source | Confirmed | Probable | Held |
|---|---:|---:|---:|
| DR4 fold | 741 | 135 | 0 |
| Ground survey | 9 | 26 | 9 |

The old photometric solutions are retained in the original fold review. The proposed ephemerides here use `period_days`, `period_err_days`, `epoch_btjd`, `duration_h`, `depth_ppt`, `primary_events`, `sectors` (primary detections), and the two secondary columns. Primary denotes the eclipse timed at phase zero. Depth is measured in the aperture and depends on dilution. The errors assume the adopted cycle numbering and a constant clock.

## Gaia comparison

[Orbit inputs](orbit-inputs.csv) contain the period in days, eccentricity, argument of periastron in degrees, and time of periastron in days from the DR4 reference epoch. These are parameters 0–3 in that order for the six correlations. For every DR4 candidate we matched the source ID, solution type and period to the selected orbit. For the ground list we also looked up spectroscopic solutions by the tabulated source ID. That extra check is incomplete for renamed sources. A ground eclipse can have a very different period from the listed spectroscopic orbit. In that case the phase comparison has no physical interpretation.

For each orbit, add 936.875 d to the time of periastron for BTJD. Compute edge-on conjunctions at true longitude 90° and 270°. Compare the nearest of these with the eclipse extrapolated to the vicinity of periastron. Draw 20,000 correlated normal samples of the four parameters, retaining positive periods and eccentricities in [0,1). The orbit uncertainty is half the central 68.26% interval after unwrapping the residual around its nominal value. Combine it in quadrature with the error propagated from the TESS reference time and period, neglecting their covariance near the timing pivot. `dphi` and `sigma_phase` are in cycles. `dP_sigma` is the signed TESS minus Gaia period difference in combined standard errors. This is a consistency check on a selected sample. It assumes edge-on geometry and ignores non-linear evolution of the ephemeris.

All 876 DR4 candidates pass the broad phase test (within 0.04 cycle or four errors) and period test (within five errors). The median absolute offsets are 0.0081 cycle and 0.69 period errors. The stricter confirmation thresholds are 0.03 cycle or 3.5 phase errors, and 3.5 period errors. We kept the original visual cautions. TIC 81104046 and 305686480 exceed four formal phase errors despite meeting the absolute tolerance. Both remain probable here.

Compare the measured separation of the eclipses with the two conjunctions of the same orbit. Suppress an originally reported secondary when the separation disagrees by more than both 0.035 cycle and four orbit errors. This removes seven reported secondaries, including the fit to the primary at phase 1 for TIC 1981138792. Keep the two strong additional discrepant dips in TIC 21663775 and 404516445 open for further analysis. The original register already omitted the former secondary. Neither star rises above probable here.

## Shape and timing

We refit the archived primary bins within 1.8 durations of the dip, masking the other eclipse when distinct. We compared a local quadratic trend with the same trend plus a free amplitude for the tabulated trapezoid. The BIC difference favours a dip in all 876 DR4 cases (minimum 18). This is a check of the selected profiles. The template and data share a fit, the bins may be correlated, and a strong feature can include tidal variability. TIC 224292846 falls to probable because only five of eleven events were timed and the binned fit recovers 61% of the listed depth.

We refit all archived times marked used with inverse-variance weights and a 0.0002 d error floor. Each used cycle occurs once per target. The largest period shift among the 876 is 0.873 times the larger of the two formal period errors. Nine are annotated where the archived used flags differ from the clipped counts, or the refit RMS differs from the reported value by more than 0.05 min. Original counts and clocks are retained there. The `shape_*`, `n_used`, `n_tabled`, `refit_*`, `fold_snr`, `odd_even_sigma`, and numbered parity columns always describe the original solution, even where replaced.

## Ground period choices

Fit a common timing slope and a separate offset for alternate eclipses. The `sector_lag_min_depth_ppt` entries give each sector, odd minus even median time residual in minutes and depth difference in ppt. Four targets have timing offsets of the same sign in multiple sectors above four formal errors overall. Four more show recurring depth differences within sectors. We adopt twice the spacing for these eight. For TIC 409899510, depth changes between sectors weaken the pooled contrast, but sectors 61, 88 and 99 individually have 6–12 ppt deeper even eclipses. In the eight revised clocks, errors include excess scatter, depths are median fitted event amplitudes scaled by template depth, durations still refer to the original combined template and RMS includes both eclipses. Eleven further ground measurements give a dip spacing with an open factor of two. Those remain probable here. The nine holds are six without two timed dips and three placed off target.

### Four new event fits

[Times](alias-events.csv) and [revised clocks](alias-clocks.csv) supersede the original trial folds for these four systems. We fit each eclipse with a cadence-integrated trapezoid and a linear local baseline in QLP SAP flux, plus a sector 105 TESScut 3×3 aperture with the cutout median removed for TIC 207079645. Timings have a minimum error of 0.0004 d and a 0.003 d floor on the partial sector 19 event. The linear fit gives each eclipse family its own intercept and uses a shared period. All four remain probable pending additional checks.

| TIC | Days | Evidence |
|---|---:|---|
| 104878765 | 40.385473 | The 18 cycles between sectors 59 and 86 match the Gaia SB1 period within one error. A partially observed eclipse in sector 19 agrees 27 cycles earlier. |
| 129685882 | 13.255773 | Four primaries and three secondaries in sectors 18 and 58 fit to 0.28 min RMS. The 5.306 d Gaia SB1 solution is discrepant. |
| 220144004 | 11.092498 | Three primaries and two secondaries in sectors 6 and 87 give 0.57 min RMS. |
| 207079645 | 48.503437 | The 727.55 d interval between sectors 1 and 28 repeats between sectors 68 and 95 for longer eclipses. The sector 105 event at BTJD 4224.076 falls 22 orbits after the sector 68 event. Shorter aliases predict dips absent from the light curves. |

## Reproduction

Run `python physical.py PATH_TO_FOLD_REVIEW` here with NumPy. Supply the path to the original `reviews/2026-12-19-dr4-fold-review` folder. This reads the enclosed orbit inputs and alias clocks. The optional `python gather.py` and `python aliases.py` rebuild the four clocks from [QLP](https://archive.stsci.edu/hlsp/qlp) and [TESScut](https://mast.stsci.edu/tesscut/) using Astropy and SciPy. The archived extraction script `inputs.py` records how the bundled orbit inputs were selected from the shortlist kit and a local PyArrow copy of Gaia DR4 NSS. Random samples are seeded per TIC. Numerical libraries can differ in their eigenvector conventions.

# Timing and orbital comparison

[Adopted measurements](timing.csv) · [Local event checks](events.csv) · [Sector 99 input for TIC 1340608](ffi-1340608.csv)

Of 400 distinct targets, 216 pass this photometric confirmation screen, 49 reach probable and 135 are on hold. These are **ceilings before catalogue integration**. Placement, the house minimum of four timed primaries, and the search for previous reports can change the outcome. No addition is counted here.

## What was tested

The [second look](../../2026-12-20-next-400-second-look/README.md) proposed 183 confirmed and 78 probable stars. I checked all 261 and the five individual holds against the [staged photometry and Gaia inputs](../../2026-12-20-next-400/README.md). I retained the 134 other dispositions as holds without assigning a clock. The original label is in `verdict`.

Each of the 266 clocks has a fresh local check in the staged QLP time series. The adopted clock comes from the second-look event fit for 202 stars, the staged trial for 40, and local refits for 24. Choice of fit used the reviewers’ individual notes and checks. For example, the second-look cycle alias for TIC 199955559 misses the first sector. TIC 1989681813 has corrupt early sectors. TIC 372102262 has a day-long eclipse. TIC 359321688 has a short dip superimposed on a much broader wave. TIC 90640204 needs removal of a neighbouring signal at 0.567366 d. `screen.py` lists overrides, and `local.py` specifies interval masks, template widths and flat fractions. The archived clocks retain their source reductions and time standards. Local tests use the staged times directly.

The confirmation test requires a fold signal to noise of at least 20, at least four timed eclipses spanning at least two sectors with primary timings, and an orbital match. In this screen, ten stars reach four events by including independently timed secondary minima. They are TICs 29117085, 91050853, 375582313, 457165685, 3764399, 113543347, 251083502, 68814850, 408274851 and 406115330. Catalogue integration separately enforces its primary-only minimum. Shallow, sparsely observed or badly distorted signals remain probable even when recognizable.

## Orbital test and exceptions

I used the [staged orbital comparison](../../2026-12-20-next-400/physical.py) with the adopted epoch, period and covariance. The nearest primary cycle at the Gaia periastron epoch is compared with the two edge-on conjunctions. The code draws 20,000 correlated sets of period, eccentricity, periastron argument and periastron epoch, discards unphysical draws, and uses the central 68.26% width divided by two in phase. That uncertainty and the propagated photometric error are combined in quadrature. The eclipse spacing, when measurable, is an additional diagnostic. Edge-on conjunctions and a constant period are approximations.

* For confirmation the absolute period difference must be below 3.5 combined standard errors. The epoch must lie within 0.03 cycles or 3.5 combined errors of conjunction.
* For probable the corresponding limits are 5 errors in period and 0.04 cycles or 4 errors in phase. TICs 13495201, 143047115, 444131502, 428067995 and 359321688 require the wider period cut. TIC 249765926 requires the wider phase cut. Its nearly equal spacing also suggests that the published eccentric solution overstates the displacement from phase 0.5.
* TIC 285396965 remains on hold. Its epoch misses conjunction by 0.0453 cycles or 7.44 errors.
* TIC 242908800 is the explicit exception. The eccentric solution misses the primary by +0.0726 cycles (4.56 errors) and predicts the other dip at phase 0.628 ± 0.027. The observed phase is 0.509. At the same mean longitude, setting eccentricity to zero leaves a +0.0066 cycle offset. The two eclipses, period agreement and the resolved Gaia G deficits support identification, while the eccentric solution is in dispute. The circular comparison is a sensitivity test with no new orbital fit.

## Local fits and limits

For every sampled event, `local.py` compares a trapezoid against a local polynomial background, normally quadratic, within ±2.1 template widths or ±0.22 of an orbit, whichever is shorter. It tries 79 shifts across ±0.34 widths, solves for signed depth and refines an interior optimum by quadratic interpolation. The timing error uses local curvature and residual noise with a 0.5 min floor. Partial windows use simpler baselines. The automated `good` test requires bilateral coverage, at least 65% of the nominal in-eclipse sample count, positive depth at signal to noise ≥3, an interior solution and a nominal time error below 20% of the assumed duration. The shape is fixed except for TIC 1340608, where 17 widths are compared. Correlated noise, exposure smearing, detrending and template mismatch can exceed these formal errors.

For local ephemerides the selected centers enter an inverse-variance straight-line fit against integer cycle. The reference epoch is near the weighted mean cycle, and uncertainties are scaled up if reduced chi-squared exceeds one. Four stars use one primary for the epoch and a line through the secondary minima for the period. TIC 301891357 has an almost complete primary at signal to noise 24.5, accepted despite incomplete baseline on one side. TIC 259151170 also has a partial primary. TIC 258976854 has a second interrupted primary and weak recurring secondary events. TIC 156878282 uses just two weak minima around one deep event in sector 81. Extension to sector 92 is uncertain. All four remain probable, with no primary timing RMS.

`events.csv` includes 4,812 diagnostic windows. Its `n` and `shift_h` refer to the **initial** template clock. The adopted epoch may have a different cycle origin. `btjd` is the fitted center, `fixed_depth` and `fixed_err` are the signed depth and error at zero shift, and `snr` is evaluated at the fitted shift. `used_for_clock` marks only the points entering a **local** clock, including the single primary used for an epoch. For the other 242 clocks all flags are zero. Their timing membership is in `trial/fits.zip` or `measurements.jsonl.gz` in the source reviews. Diagnostic windows can include rejected dips and alternate tests.

TIC 1340608 has no useful QLP sector 99 curve. The compact input here contains 678 good samples from the independent [full-frame follow-up](../followup/README.md), within 0.30 d of the original staged clock and with sky below 300. The flux is the central 3 × 3 sum after local sky subtraction. Cadences are corrected from the cube reference to target BTJD. Four deep events in sector 89 and three in sector 99 give 7.83040009 ± 0.00001753 d and 1.09 min RMS. The median of these seven peak depths and widths summarizes two different seasons. The much shallower early events do not constrain this fit. The follow-up uses its own fixed windows for depth comparisons. For this star and TICs 143047115, 239208882 and 428067995 a single period or profile can hide real changes. The drifting secondary of TIC 239208882 is deliberately omitted from single-phase results.

## Reading the table

* `source` describes the timing fit. `profile`, `secondary_source` and `snr_source` track independent choices. A review estimate is a value or midpoint from the individual second-look notes. The period and epoch errors are in days. `timing_pivot` is the weighted cycle center relative to the published epoch. For cycle n the epoch variance is the quoted epoch variance plus (n² − 2n × pivot) times the period variance.
* `primary_events` and `sectors` count adopted primary timings and their distinct sectors. `period_from` identifies the timing series used for period. Here primary means the reference minimum. The other minimum can be slightly deeper. Depths are positive deficits in parts per thousand, and duration is the template’s first-to-last contact width in hours. A secondary phase with zero timed events denotes fold evidence alone. A blank can indicate ambiguity or rejection. `secondary_events` uses the second-look timing count when available, otherwise the local check at the adopted secondary candidate.
* `fold_snr` is the second-look search statistic, the staged depth divided by its error or the local signed fixed-center statistic, according to `snr_source`. In the latter, individual signed depth-to-error ratios are summed and divided by the square root of the number of nonpartial windows. The single near-complete event for TIC 301891357 is the exception. `local_snr` and `local_secondary_snr` report the independent local checks. These measures have different sensitivity to stellar variability and are descriptive. They are not calibrated false-alarm probabilities.
* `dP_sigma` measures photometry minus Gaia in combined errors. `dphi`, `sigma_phase`, `predicted_secondary`, `secondary_delta`, and `circular_dphi` use cycles. `z_phase` is the signed normalized epoch offset. `samples` counts retained draws. `circular_dphi` uses the same conjunction side and fixed mean longitude.

## Reproduction

With both parent reviews present beside this review, run in this directory with Python and NumPy.

```
python local.py
python screen.py
python verify.py
```

Outside the repository, set `REVIEW_ROOT` to the directory containing both parent reviews. The local script requires the compact sector 99 input. The verification checks identity joins, timing counts, orbital gates and exceptions, and independently solves the local periods. A fresh replay using Python 3.14.4 and NumPy 2.4.2 reproduced both tables byte for byte. Numerical libraries can change the last digits.

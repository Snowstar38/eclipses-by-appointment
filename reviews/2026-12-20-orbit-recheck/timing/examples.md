# Two tests of a linear eclipse clock

## TIC 198181362 gains both eclipses

[QLP event windows](events-198181362.csv) · [Grouped depths](growth-198181362.csv) · [Individual times](timings-198181362.csv) · [Within-cycle separations](separation-198181362.csv)

Across 35 listed QLP sectors the primary becomes prominent first. The secondary follows. A fixed template can miss both ends of this transition. In particular the strongest late primaries exceed the event amplitude cut of three times the global depth. The [global fit](stars/198181362.json) supplies a reference period of 11.14212277 d, epoch BTJD 3473.670706 and a secondary phase of 0.5381473. Its depth, timing RMS and event count describe one fit to a changing light curve.

We remeasured every well-covered predicted window without selecting on depth. The central three hours show the following mean deficits in parts per thousand relative to a local linear baseline.

| TESS sectors | Primary windows | Mean primary | Secondary windows | Mean secondary |
|---|---:|---:|---:|---:|
| 14–25 | 15 | −0.26 ± 0.15 | 19 | 0.11 ± 0.16 |
| 41 | 1 | −0.39 ± 0.53 | 2 | −0.87 ± 0.45 |
| 48–52 | 8 | 2.03 ± 0.33 | 9 | 0.13 ± 0.22 |
| 54–59 | 11 | 5.54 ± 0.31 | 12 | 0.33 ± 0.36 |
| 75–80 | 9 | 26.12 ± 1.41 | 9 | 3.29 ± 0.67 |
| 81–86 | 12 | 32.19 ± 0.32 | 14 | 5.64 ± 0.26 |

Use ±10 h of normalized QLP SAP photometry, retaining one segment per window, at least 2.5 h of coverage on each side between 4 and 10 h from the prediction, and 80% coverage of the central four hours. Fit both linear and quadratic baselines to the sides with iterative clipping. Average the signed deficit within ±1.5 h, giving equal weight to each window in a group. Errors are the larger of the standard error across windows and propagated white noise estimated from the sides. The quadratic alternative gives 32.28 and 5.74 ppt for the last group. The fixed windows are sensitive to phase shifts and should be distinguished from peak depths. They establish a large change over the available coverage. They do not pinpoint when eclipses first began.

### The secondary changes its distance from the primary

Fit a symmetric trapezoid averaged over ten samples per cadence with 95% of each half-duration in ingress or egress. Vary center, duration, signed peak depth and a local linear baseline. Attempt all covered events and report a time when the positive amplitude reaches five formal errors, the center is inside ±1.49 h and the duration is within 1.01–6.99 h. For the two TESS-SPOC series, use the same timing model with a local quadratic normalization before fitting and the cadence of those products. Error estimates use the least-squares covariance scaled up for excess scatter. The grouped fit widths and depths include smearing from timing shifts.

In each cycle with two good times, subtract the primary time from the secondary time. Compare this interval with the reference of 0.5381473 periods. The offsets from that reference in minutes are shown for three illustrative cycles.

| Cycle | Primary / secondary sectors | QLP | TESS-SPOC SAP | TESS-SPOC PDC |
|---:|---|---:|---:|---:|
| −10 | 75 / 76 | +78.9 ± 7.6 | +75.9 ± 6.0 | +76.4 ± 5.9 |
| 5 | 81 / 82 | −11.6 ± 6.4 | −9.0 ± 4.3 | −6.4 ± 4.3 |
| 14 | 85 / 85 | +26.6 ± 4.3 | +26.4 ± 3.8 | +27.1 ± 3.6 |

Between cycles −10 and 5 the interval shortens by 90.6 ± 10.0 min in QLP, 84.9 ± 7.3 min in TESS-SPOC SAP and 82.8 ± 7.3 min in PDC. It lengthens again by cycle 14. All three reductions share exposures and their errors cannot be treated as independent. A constant timing offset cancels within each pair. A changing eclipse profile, uncertainty in the local clock, correlated noise or variation of the orbit can affect the measured separation. These observations alone cannot assign a dynamical cause.

For an offline replay with NumPy and SciPy run `python growth.py`, then `python separation.py`. They use the [QLP windows](windows-198181362.npz) and the adjacent review’s TESS-SPOC windows. After fetching the listed QLP files, `python growth.py --extract` also rebuilds the windows.

## TIC 14257439 and a wave near 1.5 cycles per orbit

[Per-sector comparison](beat-14257439.csv) · [Fold and times](stars/14257439.json)

The weighted fit with a free odd-cycle intercept gives 3.26 min of alternating lag, 7.84 formal errors. But the largest wave between eclipses runs at 1.488–1.498 cycles per orbit by sector. Over short stretches its slope tends to reverse between successive eclipses. A local template fitted on a slant can slide in time.

Fit the first three orbital harmonics and a level per segment to samples outside ±0.075 phase of both zero and half phase. In each sector find the strongest remaining Lomb–Scargle peak from 0.05 to 10 cycles per day, then fit the harmonics and that sinusoid jointly, refining its frequency. The wave fit sees no eclipse samples. Compare fixed-template timings of the same 81 dips using just the harmonics versus including the extra wave. In this separate unweighted comparison the mean odd-minus-even lag falls from 4.77 to 0.41 min and the RMS about the mean from 3.13 to 0.88 min. The apparent depth alternation reverses sign between sectors and also shrinks after correction. A wave can account for most of the effect. The timing diagnostic does not identify the origin of the wave.

Run `python beat.py` with Astropy and SciPy after downloading the five QLP products for this field. The catalogue screen and final register determine whether this field qualifies for inclusion.

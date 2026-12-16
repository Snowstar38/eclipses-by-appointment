# How much G light survives eclipse in TIC 240075581?

The earlier 7.3% estimate describes a bright, out-of-eclipse system with
stable stars. **A simple tidal model still requires at least 6.3% on
average over Gaia visits.** Allow arbitrary surface brightness changes
and the direct floor falls to 3.5%, below the nominal 4.2% inferred from
the outer orbit. Photometry alone leaves that possibility open.

## Two near misses of the eclipse centres

I selected the nearest visit to each conjunction by the earlier TESS clock,
without using brightness to choose visits or extrapolating to minimum.
Fluxes are relative to the median of 69 Gaia G transits.

| BTJD | Absolute phase offset | Flux | Nearby bright flux | Drop |
|---:|---:|---:|---:|---:|
| 1739.81286 | 0.01459 | 0.969893 | 1.002422 | 3.25% |
| 1720.96520 | 0.00070 | 0.961866 | 1.001788 | 3.99% |

Each bright comparison occurred 107 minutes away. Only one visit samples
the first eclipse within 0.03 cycles. These two comparisons are a check
on the scale of the variation. The calculation below uses all 28 visits
farther than 0.15 cycles from either conjunction to estimate a common
bright level Q = 1.002016.

## Count the foreground stars

Let R be constant light outside the pair, and A and B the two eclipse
fluxes above. A different star is in front each time. Suppose the sum
of those two foreground contributions is at least m times the bright
pair flux Q − R. Any visible part of either background star adds light.
Then A + B ≥ 2R + m(Q − R), so

    R ≤ min(A, B, (A + B − mQ)/(2 − m)).

The pair fraction is 1 − R/Q at the bright level. Its equal-visit mean
is 1 − R/H, where H = 0.9964265 is the harmonic mean of the 69 fluxes.
An astrometric fit can weight visits differently.

| m | Bright floor | Mean floor | Noise test on mean floor |
|---:|---:|---:|---:|
| 1.0 | 7.21% | 6.69% | 6.16–7.22% |
| 0.8 | 6.01% | 5.48% | 5.04–5.93% |
| 0.5 | 4.81% | 4.27% | 3.92–4.63% |
| 0 | 4.01% | 3.47% | 3.07–3.86% |

At a **fixed** 4.2% mean share, the two foreground contributions together
could supply at most 47.7% of the bright pair light (noise test 36.6–58.8%).
Partial eclipses leave less room. The two outer faces could be unusually
dark from spots or irradiation contrasts. Opposing variations of individual
stars could cancel in their combined light. These observations cannot
exclude that geometry. Variable third light also breaks the argument.

## How far does a smooth tidal variation get?

Give each unobscured star flux qᵢ − cᵢ cos²(2πφ), cᵢ ≥ 0, with conjunctions
at phases 0 and 0.5. Fit the total unobscured model Q₀ − C cos²(2πφ)
by equal-weight least squares outside ±0.12 cycles of both minima (38 visits).
The two foreground stars supply at least Q₀ − R − C together, giving
R ≤ A + B − Q₀ + C. The fit gives C = 0.42% of median system light,
compared with about 2.5% needed for a 4.2% mean pair share. This gives
R ≤ 0.93361 and a **6.30% mean floor** (noise test 5.66–6.92%).
Varying the cut from 0.10 to 0.15 in steps of 0.01 gives 6.30–6.65%,
clipping negative fitted C to zero. Eclipse wings may inflate C.
Higher harmonics and asymmetric brightness patterns remain untested.

## Reproduction and uncertainty

Run `python bound.py` with NumPy and pandas. It reads the cached
[Gaia transits with TESS-based phases](../r1842/gaia_colours240.csv).
Noise ranges are 2.5th–97.5th percentiles from 30,000 Gaussian flux
perturbations at fixed times, adding the full bright-visit scatter
(0.171%, already including measurement noise) in quadrature to quoted
errors. Sharing that extra noise within observing groups separated by
gaps over a day gives 5.60–6.98% for the tidal floor. These describe
sensitivity to flux errors only. They omit orbital errors, model choice
and any unobserved changes in the stars.

Dropping one time group at a time from the tidal baseline gives
6.25–6.41%. For stable stars, removing the densest group of 21 visits
from Q and H changes 6.69% to 6.74%. Shifting the clock by up to
±0.01 cycles gives 6.44–6.69% with all visits. None of these tests
creates additional independent observations of the first minimum.

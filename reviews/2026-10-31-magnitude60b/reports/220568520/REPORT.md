# TIC 220568520: CONFIRMED

**Published first as an eclipsing binary by Grieves et al. 2021; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

Full bounded review: COMPLETE. Physical outcome and catalogue novelty are separate. This review applies current section2.7 and does not promote the historical screening label automatically.

1. **Raw events: pass.** Free trapezoid fits to quality-zero raw QLP SAP_FLUX show 5 distinct eclipse events in selected sectors[1, 30, 97]. The raw-event plot and numeric raw-windows.csv were inspected. Broadly repeated morphology is retained even when individual shallow fits are noisy. Local linear baseline, free depth, center, duration and ingress were fitted; QLP detrended flux is not used as the deciding raw check. Representative selection is at most three spread available QLP sectors, with coverage/window requirements recorded by the script. Uncovered or flagged windows were never called nulls.
2. **Eclipse timing: pass.** 4 same-kind midtimes give P=18.5572206314 +/-0.0000259597d, reference eclipse epoch BTJD1337.7203277, kind: Selected repeating eclipse, primary by convention; deeper/secondary identity not independently established. Singular center-covariance fits flagged timing_usable=false are excluded from ephemeris and remain documented in measurements.json. Historical event coordinates in difference-image JSON were predictions and are not used as measured timings. Cycle counts were seeded by historical photometric search period, then fit freely across the selected baseline. This is not a blind all-alias search. Error meaning: Linear timing fit using conservative per-event max(formal trapezoid covariance error, half cadence); covariance inflated when reduced chi square exceeds one. Not calibrated coverage or total uncertainty; pipeline timing offsets, trapezoid shape and baseline model systematics are not calibrated.
3. **Target attribution: pass at TESS image resolution.** Historical S2 deficit peak[8, 7] vs target pixel[8, 7]; deficit-target separation2.121arcsec. Full saved difference image, original cutout identity and capable neighbours were audited. PSF-scaled image fractional residual0.083. Capable neighbours: None within60arcsec under the approximate G-band flux-budget test.
4. **Alternative reduction: pass.** Background-subtracted target-centered TESScut aperture gives 1x1/3x3/5x5 depths19.851/19.780/19.532ppt, with 2 stacked events. QLP selected-kind fitted median19.549ppt. This separately extracted cutout is an alternative reduction of the same TESS photons, not independent observing occasions. Dilution, aperture differences and, where relevant, mixed primary/secondary stacks prevent a claim of equal intrinsic depths.
5. **Gaia orbital geometry: pass with stated limitations.** DR34720752559677245440, P=18.5622394903+/-0.0104861800d, e=0.056200, omega=167.8786deg. Closest edge-on conjunction offset-0.168961d (-0.009102phase), full-SB1-covariance linear propagated Gaia uncertainty0.673811d at the measured epoch. Near-Gaia-reference projected eclipse offset0.087001d (photometric period projection allowance0.001324d). The approximate central duration5.56h vs observed median4.93h permits noncentral geometry; this radius/minimum-mass estimate is not a detailed binary fit. Full covariance and assumptions are in gaia-geometry.json. No arbitrary sigma veto is used.

**Deciding limitations and interpretation:** Repeated flat-bottomed raw eclipses over sectors1/30/97. Near-gap asymmetric sector97 cycle141 has singular center covariance and is excluded from timing; sector1 cycle0 and clean sector97 cycle142 are retained. No capable neighbor under approximate flux-budget screen.

**Next check:** Optional resolved photometry or updated spectroscopy for improved binary parameters; no missing bounded admission check.

Catalogue novelty: central seven-group result applies; see ../../catalogues/coverage-matrix.csv. A separate source in the search cone does not establish a target match. This physical report does not assert exhaustive literature priority.

Measured events (errors are the conservative fit inputs, not calibrated coverage):

| Sector | Historical photometric cycle | Measured midpoint BTJD | Timing error d | Fitted depth ppt | Timing status |
|---|---|---|---|---|---|
| 1 | 0 | 1337.7113666 | 0.010417 | 19.091 | usable; same-kind selection applies |
| 30 | 42 | 2117.1253104 | 0.003472 | 20.007 | usable; same-kind selection applies |
| 30 | 43 | 2135.6805095 | 0.003472 | 20.447 | usable; same-kind selection applies |
| 97 | 141 | 3954.2926804 | 73390.275727 | 16.439 | excluded singular timing fit |
| 97 | 142 | 3972.8456113 | 0.001157 | 17.540 | usable; same-kind selection applies |

Evidence (original source layout; use the public evidence links below for exported locations): measurements.json, raw-events.png, raw-windows.csv, shared-qlp QLP FITS; historical/diff_s02.json, historical/diff_s02.png and historical/gaia.json; ../gaia-geometry.json; ../helper-audit.md; ../SHA256SUMS.json. Original cutout retained at [local path omitted] Historical pipeline definitions are diffstack.py and c3_sapdepth.py in the source sb1-scale tree. No historical evidence overwritten.


Stable review key: R303. [Deciding evidence](../../evidence/220568520/) and [catalogue coverage](../../catalogues/coverage-matrix.csv). The export manifest maps original hashes to sanitized files. Analysis scripts are archival and require the recorded external data; local paths are omitted.

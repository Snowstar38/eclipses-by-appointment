# TIC 329559935: CONFIRMED

**Published first as an eclipsing binary by Zhou 2026, March; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

Full bounded review: COMPLETE. Physical outcome and catalogue novelty are separate. Current section 2.7 five-check standard applied; historical screening is not itself admission evidence.

1. **Raw flux: pass.** 12 fitted event windows in sectors [80] were examined in raw-events.png and numeric raw-windows.csv. Repeated localized ingress/egress depressions and surrounding baseline were visually inspected; trapezoid fits alone are not the eclipse interpretation. QLP raw SAP_FLUX with quality zero is used for these measurements. Coverage requirements are in review_measure.py; uncovered/flagged windows are not clean nulls. At most three spread available sectors were initially selected; no mandatory all-event or all-sector analysis is implied.
2. **Measured timing: pass.** 5 same-kind measured centers give P = 2.6037352194 +/- 0.0001586838 d and reference epoch BTJD 3480.4072501. Epoch kind: Odd historical half-period cycles; deeper eclipses. Predicted historical centers only seed windows and cycle counts, not measured timings. Within-sector recurrence/parity tests are retained in alias-audit.json; this is not an exhaustive blind alias scan. Error meaning: Linear timing fit using conservative per-event max(formal trapezoid covariance error, half cadence); covariance inflated when reduced chi square exceeds one. Not calibrated coverage or total uncertainty; pipeline timing offsets, trapezoid shape and baseline model systematics are not calibrated. Partial/singular fits remain documented and excluded; the epoch may denote a selected repeating eclipse rather than an independently established deeper primary.
3. **Source attribution: pass at TESS resolution.** Original cutout WCS/Gaia identity audited in pixel-audit.json. Saved sector 80 deficit-target distance 0.081 pixel; full deficit image examined against every flux-capable listed source. Capable neighbors: Gaia 4253888274641830912: separation 26.962 arcsec, required intrinsic fractional eclipse 0.1384, deficit distance 1.362 pixel; Gaia 4253888996196371968: separation 47.822 arcsec, required intrinsic fractional eclipse 0.9953, deficit distance 2.243 pixel; Gaia 4253888240282092416: separation 51.643 arcsec, required intrinsic fractional eclipse 0.7951, deficit distance 2.503 pixel; Gaia 4253888377721051648: separation 57.036 arcsec, required intrinsic fractional eclipse 0.5436, deficit distance 2.733 pixel; Gaia 4253888201559031424: separation 57.314 arcsec, required intrinsic fractional eclipse 0.5383, deficit distance 2.821 pixel; Gaia 4253888240282111232: separation 59.694 arcsec, required intrinsic fractional eclipse 0.4583, deficit distance 2.845 pixel Required intrinsic fractional eclipse and observed blended pixel fractional loss have different dilution and are not directly compared to exclude neighbors. The approximate G-band budget and saved 60 arcsec cone limit this check.
4. **Alternative reduction: pass.** Separately extracted background-subtracted target-centered TESScut 1x1/3x3/5x5 apertures show depths 54.387/43.686/32.724 ppt from 11 stacked events; current selected-kind QLP median 87.969 ppt. These are reductions of the same TESS photons, not independent observing occasions. Dilution, aperture differences and mixed primary/secondary stacks can change depth; no claim of equal intrinsic depths is made.
5. **Gaia orbital geometry: pass with limitations.** DR3 4253888270275983360, P = 2.6038620064 +/- 0.0002119814 d, e = 0.081014, omega = 116.3438 deg. Closest edge-on conjunction is offset -0.048017 d (-0.018441 phase), with full SB1 covariance linear propagated uncertainty 0.202816 d at measured epoch. Projection near Gaia reference gives offset 0.102480 d; photometric period projection allowance 0.188358 d excludes covariance and model systematics. Approximate central duration 5.84 h versus fitted median 3.70 h is an illustration using TIC radius/mass and a minimum-mass main-sequence companion, not a fitted geometry. No arbitrary sigma veto; gaia-geometry.json preserves all assumptions and both conjunctions.

**Deciding interpretation and limitations:** Only sector 80 supplied usable selected QLP data. Unequal alternating depths (odd median about 87.97 ppt; even about 41.28 ppt) establish the doubled orbital period, with five measured odd deeper eclipses spanning cycles -1 to 15. Half-period recurrence mixes two unequal eclipse types. Measured 2.603735 d agrees with Gaia 2.603862 d within the descriptive timing uncertainty; queue 2.60568 d is a historical search value, not adopted. Target deficit 0.081 pixel versus capable neighbors beyond 1.362 pixels.

**Next check:** Optional resolved photometry or spectroscopy for precision characterization.

Catalogue novelty: see central ../../catalogues/coverage-matrix.csv; this report does not establish exhaustive literature priority. Current observed repeats remove a single-cycle availability question; the short-baseline cases explicitly state their evidence.

| Sector | Historical photometric cycle | Measured midpoint BTJD | Timing input error d | Depth ppt | Timing status |
|---|---|---|---|---|---|
| 80 | -1 | 3480.4076100 | 0.0011574 | 89.887 | used |
| 80 | 0 | 3481.7081686 | 0.0011574 | 40.781 | other eclipse parity; excluded from same-kind ephemeris |
| 80 | 1 | 3483.0105084 | 0.0011574 | 87.969 | used |
| 80 | 2 | 3484.3132274 | 0.0011574 | 44.308 | other eclipse parity; excluded from same-kind ephemeris |
| 80 | 8 | 3492.1245218 | 0.0011574 | 38.674 | other eclipse parity; excluded from same-kind ephemeris |
| 80 | 10 | 3494.7283572 | 0.0011574 | 49.196 | other eclipse parity; excluded from same-kind ephemeris |
| 80 | 11 | 3496.0300255 | 0.0011574 | 85.232 | used |
| 80 | 12 | 3497.3318479 | 0.0011574 | 41.278 | other eclipse parity; excluded from same-kind ephemeris |
| 80 | 13 | 3498.6331281 | 0.0011574 | 88.381 | used |
| 80 | 14 | 3499.9358438 | 0.0011574 | 49.396 | other eclipse parity; excluded from same-kind ephemeris |
| 80 | 15 | 3501.2371534 | 0.0011574 | 87.212 | used |
| 80 | 16 | 3502.5409560 | 0.0011574 | 40.690 | other eclipse parity; excluded from same-kind ephemeris |

Evidence (original source layout; use the public evidence links below for exported locations): measurements.json, raw-events.png, raw-windows.csv, historical/diff_s80.json, historical/diff_s80.png, historical/gaia.json; batch ../pixel-audit.json, ../alias-audit.json, ../gaia-geometry.json, ../helper-audit.md and ../SHA256SUMS.json. Raw cutout: [local path omitted] Historical extraction definitions: [local path omitted] and c3_sapdepth.py. Reused source hashes in source-hashes.json; no historical evidence overwritten.


Stable review key: R396. [Deciding evidence](../../evidence/329559935/) and [catalogue coverage](../../catalogues/coverage-matrix.csv). The export manifest maps original hashes to sanitized files. Analysis scripts are archival and require the recorded external data; local paths are omitted.

Direct public evidence: [measured events](../../evidence/329559935/measurements.json), [raw eclipse plots](../../evidence/329559935/raw-events.png), [raw flux windows](../../evidence/329559935/raw-windows.csv), [Gaia geometry](../../analysis/batch06/gaia-geometry.json), [independent audit](../../analysis/batch06/helper-audit.md), [difference image](../../evidence/329559935/historical/diff_s80.png).

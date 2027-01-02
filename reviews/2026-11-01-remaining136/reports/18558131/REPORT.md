# TIC 18558131: CONFIRMED

**Published first as an eclipsing binary by Zhou 2026, March; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

Full bounded physical review: **COMPLETE**. Physical classification is separate from catalogue recovery/novelty; historical screening was not an admission verdict.

1. **Raw events.** 6 free-center trapezoid measurements from quality-zero QLP SAP_FLUX in sectors [8, 62, 99]; 5 enter the reported ephemeris. Representative raw light curves and numerical windows show repeated eclipse morphology. Predictions guided the windows and are not measurements. Flagged or uncovered windows are not clean nulls.
2. **Timing and aliases.** Measured recurring-eclipse timing supported. Selected primary and unequal secondary morphology support the quoted orbital period; half/double hypotheses were checked. P=5.3393948228 +/- 0.0000376320 d; reference BTJD=1525.8665377. Epoch kind: Selected repeating eclipse, primary by convention; deeper/secondary identity not independently established. Linear timing fit using conservative per-event max(formal trapezoid covariance error, half cadence); covariance inflated when reduced chi square exceeds one. Not calibrated coverage or total uncertainty; pipeline timing offsets, trapezoid shape and baseline model systematics are not calibrated. The formal error column is the local free-center model covariance; the input error adds a half-cadence floor. Singular/unidentifiable centers are excluded. Cycle/parity counts are in [../alias-audit.json](../../campaign/batch06/alias-audit.json). The epoch kind above states whether the fitted events are identified as deeper primary or selected eclipse by convention. The bounded half/double check does not prove all possible aliases absent.
3. **Attribution.** Fresh difference stack in sector 35 has 4 events; target coordinate [7.723498086785394, 7.66106304495762], deficit [7.596665512534231, 7.668929771258732]; offset 0.127 pixel. The image-model fractional residual 0.697 is not a localization uncertainty. Every capable Gaia neighbor in the retained 60-arcsec table was inspected: None under the approximate G-band brightness screen within 60 arcsec. The intrinsic loss proxy uses a pairwise G-band flux budget and cannot be directly compared with diluted pixel fractional loss. Close blends and passband/aperture response limit exclusion claims. Repeated deep eclipses and shallower secondary near phase 0.500; compact target deficit. The nearby known EB Gaia 5634548560328478848 at 48.69 arcsec has period 0.64499 d, unlike this 5.33939 d signal, and is too faint under the G-band loss budget. It is a contamination alert, not a target catalogue recovery.
4. **Alternative reduction.** Fresh TESScut background-subtracted target-centered 1x1/3x3/5x5 depths are 157.64/155.14/159.17 ppt; selected QLP fitted median 169.47 ppt. This reruns the historical extraction primitive using the fresh ephemeris and measured duration, with identity and source hashes checked. The retained QLP sectors do not include this cutout sector. This cutout is a distinct observing occasion on the same instrument; it is an alternative extraction of that sector FFI data, without a direct same-sector QLP comparison here. Distinct sectors are distinct observing occasions on one instrument. Depth differences can reflect dilution, aperture and background response; intrinsic binary depth is not inferred.
5. **Gaia geometry/physical plausibility.** Exact DR3 source 5634548598985801088, orbital P=5.3397027022 d, e=0.04065. Closest edge-on conjunction offset=0.01833 d (0.00343 phase), full source-specific covariance linear timing allowance=0.06402 d. Mass function=0.11753 solar masses; adopted primary mass=1.39, minimum secondary mass=0.835. Rough central duration=6.49 h versus observed median=4.83 h. Radius and main-sequence companion assumptions make this a plausibility calculation, not a fitted geometry or calibrated significance veto. Shorter observed duration can reflect impact parameter and model assumptions. Orbit agreement does not establish ownership among unresolved sources.

**Secondary phase check:** Pooled raw-window free-center phase=0.4996555857506564, depth=54.45643492248451ppt. Formal pooled trapezoid covariance only; sector normalization, red noise and shape systematics uncalibrated. Weak secondary fits (especially314713331) describe inspected narrow dips and are not independent primary-eclipse evidence or calibrated detection significances. See [../secondary-phases.json](../../campaign/batch06/secondary-phases.json) and [../secondary-contact.png](../../campaign/batch06/secondary-contact.png).

**Deciding limit:** Repeated deep eclipses and shallower secondary near phase 0.500; compact target deficit. The nearby known EB Gaia 5634548560328478848 at 48.69 arcsec has period 0.64499 d, unlike this 5.33939 d signal, and is too faint under the G-band loss budget. It is a contamination alert, not a target catalogue recovery.

**Next check:** Optional resolved photometry and spectroscopy for precision physical parameters.

Catalogue recovery is recorded centrally in [../../shared-catalogues/coverage-matrix.csv](../../campaign/shared-catalogues/coverage-matrix.csv). A successful cone with no exact eclipsing target classification is distinct from a failed query; known recoveries must not count as new additions. No exhaustive literature priority claim is made.

| Sector | Search cycle | Measured midpoint BTJD | Formal center error d | Timing input error d | Depth ppt | Timing status |
|---|---:|---:|---:|---:|---:|---|
| 8 | 1 | 1525.8664011 | 0.000237771 | 0.0104168 | 152.40 | selected |
| 62 | 276 | 2994.2002719 | 0.000192538 | 0.0011574 | 171.02 | selected |
| 62 | 277 | 2999.5394894 | 0.000194959 | 0.0011574 | 169.47 | selected |
| 62 | 278 | 3004.8789373 | 0.000190938 | 0.0011574 | 171.37 | selected |
| 62 | 279 | 3010.2181278 | 0.000182451 | 0.0011574 | 168.96 | selected |
| 99 | 477 | 4067.4283471 | 116392 | 116392 | 136.30 | excluded center covariance |

Evidence: [measurements.json](../../campaign/batch06/18558131/measurements.json), [raw-windows.csv](../../campaign/batch06/18558131/raw-windows.csv), [raw-events.png](../../campaign/batch06/18558131/raw-events.png), [fresh-pixels/diff_fresh.json](../../campaign/batch06/18558131/fresh-pixels/diff_fresh.json)/png, historical original receipts, [../download-receipts.json](../../campaign/batch06/download-receipts.json), [../identity-check.json](../../campaign/batch06/identity-check.json), [../alias-audit.json](../../campaign/batch06/alias-audit.json), [../gaia-geometry.json](../../campaign/batch06/gaia-geometry.json) and [../helper-audit.md](../../campaign/batch06/helper-audit.md). Original inputs and fresh outputs are covered by [../SHA256SUMS.json](../../campaign/batch06/SHA256SUMS.json) and [../source-hashes.json](../../campaign/batch06/source-hashes.json).


Stable review key: R596.

Deciding evidence and numeric artifacts:
- [fresh-pixels/diff_fresh.json](../../campaign/batch06/18558131/fresh-pixels/diff_fresh.json)
- [fresh-pixels/diff_fresh.png](../../campaign/batch06/18558131/fresh-pixels/diff_fresh.png)
- [fresh-pixels/gaia.json](../../campaign/batch06/18558131/fresh-pixels/gaia.json)
- [fresh-pixels/run.log](../../campaign/batch06/18558131/fresh-pixels/run.log)
- [historical/diff_s35.json](../../campaign/batch06/18558131/historical/diff_s35.json)
- [historical/diff_s35.png](../../campaign/batch06/18558131/historical/diff_s35.png)
- [historical/gaia.json](../../campaign/batch06/18558131/historical/gaia.json)
- [measurements.json](../../campaign/batch06/18558131/measurements.json)
- [phase-check.json](../../campaign/batch06/18558131/phase-check.json)
- [raw-events.png](../../campaign/batch06/18558131/raw-events.png)
- [raw-windows.csv](../../campaign/batch06/18558131/raw-windows.csv)

[Batch audits and scripts](../../campaign/batch06/INDEX.md). [Depth correction provenance](../../campaign/depth-audit/README.md).

# TIC 5903277: CONFIRMED

**Published first as an eclipsing binary by Zhou 2026, March; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

Full bounded physical review: **COMPLETE**. Physical classification is separate from catalogue recovery/novelty; historical screening was not an admission verdict.

1. **Raw events.** 6 free-center trapezoid measurements from quality-zero QLP SAP_FLUX in sectors [8, 36, 99]; 6 enter the reported ephemeris. Representative raw light curves and numerical windows show repeated eclipse morphology. Predictions guided the windows and are not measurements. Flagged or uncovered windows are not clean nulls.
2. **Timing and aliases.** Measured recurring-eclipse timing supported. Selected primary and unequal secondary morphology support the quoted orbital period; half/double hypotheses were checked. P=9.7333876663 +/- 0.0000129249 d; reference BTJD=1519.8951780. Epoch kind: Selected repeating eclipse, primary by convention; deeper/secondary identity not independently established. Linear timing fit using conservative per-event max(formal trapezoid covariance error, half cadence); covariance inflated when reduced chi square exceeds one. Not calibrated coverage or total uncertainty; pipeline timing offsets, trapezoid shape and baseline model systematics are not calibrated. The formal error column is the local free-center model covariance; the input error adds a half-cadence floor. Singular/unidentifiable centers are excluded. Cycle/parity counts are in [../alias-audit.json](../../campaign/batch06/alias-audit.json). The epoch kind above states whether the fitted events are identified as deeper primary or selected eclipse by convention. The bounded half/double check does not prove all possible aliases absent.
3. **Attribution.** Fresh difference stack in sector 62 has 3 events; target coordinate [7.326853365408729, 7.5975558525549065], deficit [7.153078836664321, 7.691826662532669]; offset 0.198 pixel. The image-model fractional residual 0.577 is not a localization uncertainty. Every capable Gaia neighbor in the retained 60-arcsec table was inspected: None under the approximate G-band brightness screen within 60 arcsec. The intrinsic loss proxy uses a pairwise G-band flux budget and cannot be directly compared with diluted pixel fractional loss. Close blends and passband/aperture response limit exclusion claims. Repeated eclipses with unequal secondary near phase 0.495. Compact target-centered deficit; no flux-capable Gaia neighbor within 60 arcsec under the approximate G-band screen.
4. **Alternative reduction.** Fresh TESScut background-subtracted target-centered 1x1/3x3/5x5 depths are 59.09/55.30/50.73 ppt; selected QLP fitted median 57.22 ppt. This reruns the historical extraction primitive using the fresh ephemeris and measured duration, with identity and source hashes checked. The retained QLP sectors do not include this cutout sector. This cutout is a distinct observing occasion on the same instrument; it is an alternative extraction of that sector FFI data, without a direct same-sector QLP comparison here. Distinct sectors are distinct observing occasions on one instrument. Depth differences can reflect dilution, aperture and background response; intrinsic binary depth is not inferred.
5. **Gaia geometry/physical plausibility.** Exact DR3 source 5436115058297930624, orbital P=9.7313526090 d, e=0.01829. Closest edge-on conjunction offset=0.28129 d (0.02891 phase), full source-specific covariance linear timing allowance=0.18692 d. Mass function=0.12041 solar masses; adopted primary mass=1.44, minimum secondary mass=0.861. Rough central duration=7.92 h versus observed median=4.39 h. Radius and main-sequence companion assumptions make this a plausibility calculation, not a fitted geometry or calibrated significance veto. Shorter observed duration can reflect impact parameter and model assumptions. Orbit agreement does not establish ownership among unresolved sources.

**Secondary phase check:** Pooled raw-window free-center phase=0.4952360274681802, depth=20.356940954848675ppt. Formal pooled trapezoid covariance only; sector normalization, red noise and shape systematics uncalibrated. Weak secondary fits (especially314713331) describe inspected narrow dips and are not independent primary-eclipse evidence or calibrated detection significances. See [../secondary-phases.json](../../campaign/batch06/secondary-phases.json) and [../secondary-contact.png](../../campaign/batch06/secondary-contact.png).

**Deciding limit:** Repeated eclipses with unequal secondary near phase 0.495. Compact target-centered deficit; no flux-capable Gaia neighbor within 60 arcsec under the approximate G-band screen.

**Next check:** Optional resolved photometry and spectroscopy for precision physical parameters.

Catalogue recovery is recorded centrally in [../../shared-catalogues/coverage-matrix.csv](../../campaign/shared-catalogues/coverage-matrix.csv). A successful cone with no exact eclipsing target classification is distinct from a failed query; known recoveries must not count as new additions. No exhaustive literature priority claim is made.

| Sector | Search cycle | Measured midpoint BTJD | Formal center error d | Timing input error d | Depth ppt | Timing status |
|---|---:|---:|---:|---:|---:|---|
| 8 | 0 | 1519.8956711 | 0.000459918 | 0.0104169 | 58.54 | selected |
| 8 | 2 | 1539.3627294 | 0.000185141 | 0.0104169 | 52.07 | selected |
| 36 | 79 | 2288.8325716 | 0.000523046 | 0.00347216 | 66.34 | selected |
| 36 | 80 | 2298.5662883 | 0.000425782 | 0.00347216 | 63.53 | selected |
| 99 | 260 | 4050.5753059 | 0.00041353 | 0.00115747 | 55.89 | selected |
| 99 | 262 | 4070.0434111 | 0.00035204 | 0.00115747 | 55.79 | selected |

Evidence: [measurements.json](../../campaign/batch06/5903277/measurements.json), [raw-windows.csv](../../campaign/batch06/5903277/raw-windows.csv), [raw-events.png](../../campaign/batch06/5903277/raw-events.png), [fresh-pixels/diff_fresh.json](../../campaign/batch06/5903277/fresh-pixels/diff_fresh.json)/png, historical original receipts, [../download-receipts.json](../../campaign/batch06/download-receipts.json), [../identity-check.json](../../campaign/batch06/identity-check.json), [../alias-audit.json](../../campaign/batch06/alias-audit.json), [../gaia-geometry.json](../../campaign/batch06/gaia-geometry.json) and [../helper-audit.md](../../campaign/batch06/helper-audit.md). Original inputs and fresh outputs are covered by [../SHA256SUMS.json](../../campaign/batch06/SHA256SUMS.json) and [../source-hashes.json](../../campaign/batch06/source-hashes.json).


Stable review key: R592.

Deciding evidence and numeric artifacts:
- [fresh-pixels/diff_fresh.json](../../campaign/batch06/5903277/fresh-pixels/diff_fresh.json)
- [fresh-pixels/diff_fresh.png](../../campaign/batch06/5903277/fresh-pixels/diff_fresh.png)
- [fresh-pixels/gaia.json](../../campaign/batch06/5903277/fresh-pixels/gaia.json)
- [fresh-pixels/run.log](../../campaign/batch06/5903277/fresh-pixels/run.log)
- [historical/diff_s62.json](../../campaign/batch06/5903277/historical/diff_s62.json)
- [historical/diff_s62.png](../../campaign/batch06/5903277/historical/diff_s62.png)
- [historical/gaia.json](../../campaign/batch06/5903277/historical/gaia.json)
- [measurements.json](../../campaign/batch06/5903277/measurements.json)
- [phase-check.json](../../campaign/batch06/5903277/phase-check.json)
- [raw-events.png](../../campaign/batch06/5903277/raw-events.png)
- [raw-windows.csv](../../campaign/batch06/5903277/raw-windows.csv)

[Batch audits and scripts](../../campaign/batch06/INDEX.md). [Depth correction provenance](../../campaign/depth-audit/README.md).

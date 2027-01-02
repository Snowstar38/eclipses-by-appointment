# TIC 260765760: CONFIRMED

**Published first as an eclipsing binary by Zhou 2026, March; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../2027-01-01-published-first/README.md)

Full bounded physical review: COMPLETE. Catalogue novelty is separate from this verdict.

Raw QLP SAP_FLUX contains 5 complete free-center fitted eclipses in representative sectors[15, 56, 83]. Predicted historical centers guided extraction, not timing points. Fits use local linear baselines and trapezoid shapes; quality-zero cadences only. Flagged, partial and uncovered windows are not clean nulls. [raw-events.png](../../campaign/batch02/260765760/raw-events.png), [raw-sector-fold.png](../../campaign/batch02/260765760/raw-sector-fold.png) and [raw-windows.csv](../../campaign/batch02/260765760/raw-windows.csv) show the actual observations.

Measured recurrence P=17.0152689354 +/- 0.0000262557d. Named reference epoch BTJD1728.5094459: selected eclipse kind at phase zero, not an assumed deeper primary. The legacy primary_epoch_btjd column carries this epoch. Linear timing fit using conservative per-event max(formal trapezoid covariance error, half cadence); covariance inflated when positive-degree-of-freedom reduced chi square exceeds one. With only two centers, no reduced chi square or measured residual scatter exists; covariance propagates input timing allowances. Not calibrated coverage or total uncertainty; pipeline timing offsets, trapezoid shape and baseline model systematics are not calibrated. Consecutive same-kind measured pairs: 2. Same-sector parity and actual coverage are in [alias-coverage.json](../../campaign/batch02/260765760/alias-coverage.json). Other-kind free fits: 3 midpoints; measured phase range -0.46780 to -0.46769. See [secondary-timing.json](../../campaign/batch02/260765760/secondary-timing.json). The exact-half-phase baseline estimates are not interpreted as clean depths where they overlap the other eclipse. This is a bounded alias check, not a blind exhaustive search. Two separated sectors are distinct observing occasions on the same instrument.

Fresh raw TESScut pixel identity agrees with Gaia DR3 1952546902186887808 to 0.00000arcsec by saved WCS; all source bytes are hashed. In sector56, 2 separately recomputed event deficits average0.122px from the target. Event-scatter vector is[0.02533583839128054, 0.0035793617927881165]; this is descriptive sampling scatter, not calibrated positional confidence or pixel-response systematics. Lead visually inspected the historical full-field and freshly recomputed core images. Every capable neighbor in the saved60arcsec Gaia list: None within60arcsec under approximate G-band flux budget. Intrinsic source loss requirements and diluted fractional pixel losses are different quantities and are never compared as a veto. The G-band flux screen is approximate and does not exclude unknown unresolved companions.

Alternative extraction: background-subtracted raw TESScut1x1/3x3/5x5 median event depths are257.75/250.05/237.27ppt; selected QLP raw median fit depth293.08ppt. Details, windows, individual centroids, count and depths are in [pixel-evidence.json](../../campaign/batch02/260765760/pixel-evidence.json). This separately extracted reduction shares the same TESS photons as QLP and is not an independent instrument or independent observing occasion. Aperture dilution, cadence and event-core averaging explain differing apparent depths; no intrinsic binary depth is inferred.

Gaia orbit and physical plausibility: source-specific NSS P=17.0211399438d, e=0.23654, omega=43.7504deg, periastron BTJD382.53148. Closest edge-on conjunction offset at the measured epoch=-0.05966d (-0.00351phase); descriptive linear full-SB1-covariance timing error=0.45671d. The covariance uses source-specific P/e/omega/Tp correlations, not only diagonal errors. Mass function=0.19571solar; assumed primary mass=1.380solar gives minimum companion mass=1.049solar. Approximate central duration=10.48h versus observed7.65h. TIC radius/main-sequence companion assumptions and edge-on conjunction are approximations, not a fitted stellar model or arbitrary sigma admission rule. Orbit/geometry are consistent at this descriptive precision and do not establish the identity of an unresolved eclipse source.

Deciding interpretation: Deep selected eclipse and shallower second kind atphase-0.4677 recur with unequal depths. Generic exact-half-phase baseline windows partly overlap the secondary; their negative depth estimates are not clean eclipse depths. Fresh pixel aperture deficits remain deep and target-centered; no capable Gaia neighbor under the flux budget.

Next check: Optional resolved photometry and precision binary characterization.

Seven scoped catalogue groups were checked centrally for this identity; see [../../shared-catalogues/coverage-matrix.csv](../../campaign/shared-catalogues/coverage-matrix.csv) and verification receipts. A nearby catalogue source is not an exact target match, and the scoped result does not assert exhaustive publication priority.

|Sector|Photometric cycle|Measured midpoint BTJD|Input timing allowance d|Fitted depth ppt|
|---|---:|---:|---:|---:|
|15|0|1728.5025163|0.010417|293.08|
|56|65|2834.5025963|0.001157|298.93|
|56|66|2851.5167175|0.001157|300.31|
|83|108|3566.1589146|0.001157|292.20|
|83|109|3583.1732303|0.001157|291.21|

Evidence and provenance: [measurements.json](../../campaign/batch02/260765760/measurements.json), [raw-windows.csv](../../campaign/batch02/260765760/raw-windows.csv), [raw-events.png](../../campaign/batch02/260765760/raw-events.png), [raw-sector-fold.png](../../campaign/batch02/260765760/raw-sector-fold.png), [alias-coverage.json](../../campaign/batch02/260765760/alias-coverage.json), [pixel-evidence.json](../../campaign/batch02/260765760/pixel-evidence.json), [pixel-recomputed.png](../../campaign/batch02/260765760/pixel-recomputed.png), historical/diff_s*.json/png, [historical/gaia.json](../../campaign/batch02/260765760/historical/gaia.json); batch [../gaia-geometry.json](../../campaign/batch02/gaia-geometry.json), [../alias-audit.json](../../campaign/batch02/alias-audit.json), [../secondary-audit.json](../../campaign/batch02/secondary-audit.json), [../measurement-source-receipts.json](../../campaign/batch02/measurement-source-receipts.json), [../download-receipts.json](../../campaign/batch02/download-receipts.json), [../source-hashes.json](../../campaign/batch02/source-hashes.json), [../LEAD-AUDIT.md](../../campaign/batch02/LEAD-AUDIT.md) and [../helper-audit.md](../../campaign/batch02/helper-audit.md). SHA256SUMS.json covers reports, scripts, raw FITS and original cutouts. Current availability receipt for246857844 is in shared-catalogues and copied locally with its hash. No canonical/public files were edited by this batch.


Stable review key: R559.

Deciding evidence and numeric artifacts:
- [alias-coverage.json](../../campaign/batch02/260765760/alias-coverage.json)
- [historical/diff_s56.json](../../campaign/batch02/260765760/historical/diff_s56.json)
- [historical/diff_s56.png](../../campaign/batch02/260765760/historical/diff_s56.png)
- [historical/gaia.json](../../campaign/batch02/260765760/historical/gaia.json)
- [measurements.json](../../campaign/batch02/260765760/measurements.json)
- [pixel-evidence.json](../../campaign/batch02/260765760/pixel-evidence.json)
- [pixel-recomputed.png](../../campaign/batch02/260765760/pixel-recomputed.png)
- [raw-events.png](../../campaign/batch02/260765760/raw-events.png)
- [raw-sector-fold.png](../../campaign/batch02/260765760/raw-sector-fold.png)
- [raw-windows.csv](../../campaign/batch02/260765760/raw-windows.csv)
- [secondary-timing.json](../../campaign/batch02/260765760/secondary-timing.json)

[Batch audits and scripts](../../campaign/batch02/INDEX.md). [Depth correction provenance](../../campaign/depth-audit/README.md).

# TIC 382423586: CONFIRMED

**Published first as an eclipsing binary by Chopard-Vilhem 2026, September; measured here independently and no longer counted (since January 1, 2027).** The measurements below are kept as first published. [List and credits](../../../../2027-01-01-published-first/README.md)

Repeated deep eclipses localized to the target, a period measured from raw flux and independent photometric extraction support a target eclipsing binary. Review completed under `../../../BRIEF.md`; characterization limitations below do not erase this evidence.

Raw QLP SAP_FLUX, QUALITY=0, representative local quadratic-plus-trapezoid fits: 3 accepted events in sectors [2, 30, 97]; depths 65.42 to 77.23 ppt, durations 6.12 to 6.16 h. Eclipse-derived period 13.25691311 d, epoch 1367.594964 BTJD; timing residual RMS 0.33 min. No precision period error inferred. Lead inspected the first/last raw event panels; repeat eclipse structure survives local baselines. Underlying individual times, depths, fit edges and method: `../../raw-evidence/raw-events.json`; full20-event panel: plot ../../raw-evidence/raw-event-panels.png (excluded from this export).

Independent TESS-SPOC sector 30 raw SAP_FLUX reproduces depths 73.47 ppt at the QLP event times. FITS TIC/sector and product URI were checked; QUALITY=0 where supplied. Product `mast:HLSP/tess-spoc/s0030/target/0000/0003/8242/3586/hlsp_tess-spoc_tess_phot_0000000382423586-s0030_tess_v1_lc.fits`, SHA256 `d94342da1017d5c445ea5f022d880f5592d05cf683eaea36d138df32623c8f45`. Fixed QLP shape; reported product errors are uninflated formal errors, with aperture/dilution differences retained. Same TESS photons, independent reduction.

Difference imaging: cached sector97, 4 events, deficit-target distance4.15arcsec and peak[8, 8] versus target pixel[8, 8]. Lead visually inspected target and neighbour maps. No Gaia neighbour within the tested60arcsec cone can supply the eclipse at its catalogue G flux under a total-eclipse upper bound. See `../../source-review.json` and original pixel receipts in `../../raw-evidence/382423586/`; PSF residual0.060 is descriptive and includes field contamination.

Exact Gaia DR3 source4726633469417138688: SB1 P=13.25607783 +/- 0.00116476d, e=0.2905, omega=172.09deg. Closest conjunctionA at first fitted epoch: observed-minus-Gaia+0.0990d, linear full-covariance error0.0979d. The eclipse period projected back near BTJD389 gives offset+0.0372d. Conditional duration feasibility: observed median6.13h is below the central crossing estimate10.51h using TIC R1=2.44413Rsun, M1=1.02Msun and minimum companion mass0.653Msun with a main-sequence radius approximation. Shorter grazing chords are feasible. This is a consistency check, not a unique geometry fit. See `../../gaia-geometry.json` for covariance assumptions and alternatives.

No target prior EB established in the seven scoped checks; coverage limited to recorded services, identifiers and catalogue versions. SIMBAD primary is SB*, Gaia DR3 EB has no exact row; VSX exact rows: `[]`; ASAS-SN exact rows: `[]`. Prsa, IJspeert and vetted Kostov tables3/4 have recorded original five-arcsec negative checks; Kostov table2 candidates do not establish prior EB. Nearby catalogue variables are separate sources.  Provenance and limits: `../../../shared-catalogues/coverage-matrix.csv` and README.

Representative events use the original search cycle counts, native cadence without integration, and local quadratic baselines. Depths/durations are conditional measurements, not precision stellar parameters. Two-event ephemerides have no empirical residual uncertainty. Colour, aperture throughput, unresolved companions and untested faint/distant sources limit localization; no calibrated centroid error is claimed.

Next check: joint RV/eclipse analysis with improved stellar dimensions; revisit Gaia orbit drift where noted.


Public evidence: [Raw event measurements](../../raw-evidence/raw-events.json); [QLP provenance](../../raw-evidence/qlp-manifest.json); [Source review](../../source-review.json); [Gaia geometry](../../gaia-geometry.json); [Shared catalogue coverage](../../../shared-catalogues/README.md); [Export manifest](../../EXPORT-MANIFEST.json).

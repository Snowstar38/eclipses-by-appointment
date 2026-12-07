# Gaia DR4 orbits at G 8–9: fifty eclipse attributions reviewed

Eleven eclipsing binaries enter the catalogue from this review, **R1868–R1878** (seven confirmed, four probable). Eight had no earlier eclipse candidate in the sources checked. Three validate earlier machine detections: TESS threshold-crossing events, a community planet candidate filed at half the true period, and a bare Gaia DR4 "eclipsing" classifier label. Another 32 stars are real eclipsing binaries on their Gaia DR4 orbits that earlier catalogues had already identified. They are recorded as recoveries and are not counted. Five candidates were not eclipses. The review also gives 29 catalogue corrections. [Added systems and ephemerides](host-stars.csv) · [Recoveries](recoveries.csv) · [Corrections](catalogue-corrections.csv) · [Not eclipses](non-eclipse.csv)

## Selection

The candidates come from a fold of Gaia DR4 spectroscopic orbits (P < 20 d) against TESS QLP light curves, run in brightness chunks. In chunk 2 (G 8–9, 2,920 orbits), 122 stars had a box-shaped dip that landed on one of the orbit's two predicted conjunctions. A Monte Carlo over the full DR4 element covariance left 103 consistent with the conjunction. This review takes the **50 with the narrowest chance windows**. The other 53, and the 19 that failed the Monte Carlo, have not been reviewed.

## Method

The review had two rounds. Round 1 screened each star: it re-detected the dip in QLP, tied it to the DR4 conjunction, searched catalogues, and ran a rough pixel test. It removed five candidates as not eclipses. Round 2 held each of the remaining stars that was not already in this catalogue to the standard of the November 23 review:
- photometry independent of QLP (TESScut aperture photometry, or SPOC or TESS-SPOC light curves);
- a period from individual eclipse times, with doubled-period and secondary tests;
- difference images in at least two sectors, fitted with the star's own out-of-eclipse image as the point-spread function and compared with every Gaia DR3 source within 60″ able to produce the dip;
- a second look in a second TESS reduction, ASAS-SN (V3 service), K2, or resolved Gaia DR4 epoch photometry.

The catalogue check covered VSX, SIMBAD, Gaia DR3 `vari_eclipsing_binary`, Prša et al. (2022), IJspeert et al. (2024), Kostov et al. (2025) tables 3 and 4, ASAS-SN variables, TOI/CTOI, Schanche et al. (2019), K2 eclipsing-binary and candidate lists where covered, and this catalogue within 5″. The IJspeert et al. (2024) and Prša et al. (2022) matches were rerun centrally against full local copies of both tables. A Kostov et al. (2025) table 2 entry alone is not counted as a prior identification, under the catalogue rule in the paper.

Each star's folder has a report, the round-2 measurements (`row.json`) and its difference images and folds. [Per-star records](stars/)

## Added systems

| ID | TIC | Star | Tier | P (d) | Primary (ppt) | Note |
|---|---|---|---|---|---|---|
| R1868 | 5370235 | HIP 34711 | confirmed | 5.868576 | 68.7 | B star; the eclipse sits inside a heartbeat at periastron (e 0.47). ASAS-SN recovers it at 13.7σ. |
| R1869 | 59488906 | HD 55823 | confirmed | 13.9374215 | 55.4 | e 0.26, no secondary |
| R1870 | 117378334 | | confirmed | 17.701427 | 12.7 | CTOI filed at P/2 as a planet; a 0.45 ppt secondary at the orbit's predicted phase 0.68 |
| R1871 | 376809564 | HD 89009A | confirmed | 5.922886 | 29.0 (51 in A) | Bound pair 6.8″ apart. Resolved Gaia DR4 photometry shows A fading 41–62 mmag in eclipse while B stays flat. |
| R1872 | 456954031 | HD 116677 | confirmed | 17.0322096 | 15.7 | δ Scuti star (VSX DSCT) |
| R1873 | 242412119 | V0998 Cen | confirmed | 17.48467 | 55 | Total, ~27 h eclipses on a spotted RS CVn giant. ASAS-SN detects them at 38σ over 12 years. The November 23 review held this star at P 17.470907 d, which is wrong. |
| R1874 | 4581909 | | confirmed | 7.0972296 | 49.0 | Unpromoted SPOC and TESS-SPOC events. A 2018 K2 eclipse falls 0.3 min from the ephemeris. |
| R1875 | 282792989 | HIP 279 | probable | 3.2567685 | 2.24 | A discrete eclipse on 12 ppt ellipsoidal light. No secondary, despite a companion of at least ~1.5 M☉. |
| R1876 | 54772170 | HD 142145 | probable | 4.951143 | 110.4 | Near-twin eclipses, SB2; one TESS sector. Gaia DR4 classifies it ECL, with no period. |
| R1877 | 19321805 | HD 167306 | probable | 4.56854 | 7.6 | One TESS sector |
| R1878 | 122464835 | HD 183388 | probable | 2.71183 | 23.0 | One TESS sector |

## Recoveries and corrections

The 32 recoveries are listed in IJspeert et al. (2024), Prša et al. (2022), the Gaia DR3 eclipsing-binary table, or as TOIs that TFOP already called eclipsing binaries. For most, this review ties the eclipses to a Gaia DR4 orbit and gives a measured period for the first time. Among them:
- **TOI-1145.01 is filed on the wrong star.** The difference images and resolved Gaia photometry put it on HD 183363A (TIC 350995806), not B.
- **Wrong periods.** Sixteen stars have a wrong or alias period in at least one catalogue. Prša et al. (2022) gives wrong periods for TIC 443174527 and TOI-911, and the spot wave for GZ Leo. VSX and Gaia DR3 carry wrong periods for HD 43756 and BD+40 433, and IJspeert et al. (2024) gives doubled or halved periods for four stars.
- **Gaia DR3 orbit.** Its SB2 period for HD 200187 (27.06 d, which this catalogue's Gaia columns carry) should be 18.405 d.
- **Mis-typed stars.** Eleven stars typed ACV, SPB or δ Scuti in VSX or Gaia DR3 are eclipsing binaries.
- **Planet candidates that are binaries.** Two ExoFOP planet candidates (CTOI 143924219.01 and 295440174.01) are stellar eclipsing binaries.

TIC 273026743 (R1109) and TIC 380958403 (R1137), already in this catalogue, were confirmed again on their DR4 orbits.

## Not eclipses

Five candidates that passed the conjunction test are orbit-locked variability rather than eclipses: three ellipsoidal, one heartbeat, and one smooth modulation. The fold's eclipse-shape gate passes minima of this kind when they fall near a conjunction, so a tenth of these top-ranked candidates were not eclipses.

## Limitations

CDS (VizieR and SIMBAD) and the Gaia archive were unavailable for much of the review. Catalogue queries used the vizier.idia.ac.za and simbad.cfa.harvard.edu mirrors and VizieR's copy of Gaia DR3. Gaia DR3 epoch photometry could not be retrieved. ZTF saturates at these magnitudes, and ASAS-SN often does too, so most second looks are a second TESS reduction. Several systems show eclipse-timing variations suggesting third bodies: TIC 32951822, 184354125, 22641005 and 387235001. These are noted in their records but not modelled.

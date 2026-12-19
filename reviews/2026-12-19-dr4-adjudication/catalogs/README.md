# Prior eclipse evidence · 19 December 2026

This screen covers the 876 proposed additions and 44 ground-survey leads in Duet’s December 19 fold review. It distinguishes an earlier eclipse identification from a candidate or pipeline flag. The physical tiers and TESS validation and TOI checks are recorded separately. A blank in both evidence fields supports only a bounded non-match. Discovery priority remains open.

## Reading the evidence

[screen.csv](screen.csv) has one row per target. Run `python replay.py` here with Python 3 to rebuild it from the four reduced tables. The script replays the decisions offline. It does not fetch fresh catalogues.

- [coverage.csv](coverage.csv) records the input positions and trial periods, successful survey checks, Gaia identifier checks and available SIMBAD results. Periods are in days and angular separations in arcseconds. Identifier columns must be read as strings.
- [matches.csv](matches.csv) contains exact identifier or 30 arcsec positional matches to the frozen comparison tables. A different TIC in the same aperture can have a machine flag of its own. We require an exact TIC for the Kostov table 2 flag.
- [variables.csv](variables.csv) lists VSX matches within 60 arcsec plus wider period coincidences from the supplementary search. The phase column uses the published epoch and the original measured eclipse clock, with the BTJD offset of 2,457,000 days removed and the difference wrapped to ±0.5 cycles. It is a check on the identity of the signal. It has no barycentric or time-standard correction for the legacy epoch.
- [survey.csv](survey.csv) holds positional matches to ATLAS, ZTF and Kepler. The listed periods are catalogue values, including aliases. The ATLAS value is the Fourier fit period. For ZTF, g and r periods are kept separately. Table 3 lists suspected variables without an eclipse class. A single matching non-eclipse period or a general variable class does not establish a prior EB identification.

## Six earlier eclipse identifications or signals

| TIC | Earlier record | Basis |
|---|---|---|
| 138050817 | [HAT-213-0004043](https://vsx.aavso.org/index.php?view=detail.top&oid=285111) | 32.31 arcsec offset. Published minimum at phase +0.00419. |
| 193944675 | [KELT KC10C23170](https://vsx.aavso.org/index.php?view=detail.top&oid=2213080) | 47.62 arcsec offset. Phase −0.00029. |
| 168995190 | [KELT KC11C038535](https://vsx.aavso.org/index.php?view=detail.top&oid=2212958) | 55.08 arcsec offset. Half-period entry with phase −0.00451. |
| 161042558 | APOGEE 2M14533088+4905137 | 1.001 arcsec. [Kounkel et al. (2021), table 1](https://doi.org/10.3847/1538-3881/ac1798) reports detached eclipses and 18.667 d. |
| 230814141 | ATLAS J312.5080+35.0092 | 0.03 arcsec. DBH score 0.988, 11.093164 d. |
| 198163502 | ATLAS J254.5092−20.0353 | 0.10 arcsec. DBH score 0.984, 1.372064 d, near one sixth of the new period. |

The three offset VSX records have eclipse periods within 0.2% of the measured period or its half or double, and published minima within 0.02 cycles of primary eclipse. These are prior detections of a signal. The offset positions do not independently establish the host. In [Heinze et al. (2018)](https://doi.org/10.3847/1538-3881/aae47f), DBH is a detached eclipsing binary classification. We count close ATLAS EB classifications as earlier identifications even when the listed period needs revision.

Two other cases illustrate the limits. TIC 24318948 has an IJspeert EB neighbour, TIC 24318935, 24.62 arcsec away, consistent with an off-target dip. TIC 302970997 had a failed Gaia query in November. The repeated Gaia checks find no eclipse-list entry, and Kostov table 2 supplies an earlier candidate flag.

## Search scope

- We queried the [ESA Gaia Archive](https://gea.esac.esa.int/archive/) for the 920 identifiers in each of DR3 and DR4. All resolve within 0.87 arcsec in both releases. Neither release returns a target in `vari_eclipsing_binary`. The DR4 check also recovered both positive controls, 271808654594819456 and 6708198201452832896. We checked DR3 `vari_classifier_result` and DR4 `vari_planetary_transit` separately. Four transit records count as target-level pipeline flags. Their periods need not describe the measured eclipses.
- Frozen [VizieR](https://vizier.cds.unistra.fr/) tables were searched by position and available TIC or Gaia identifier. We normalized leading zeroes. The tables were J/ApJS/258/16/tess-ebs (Prša), J/A+A/652/A120/eb-cat and J/A+A/691/A242/obaf-eb1 (IJspeert), J/ApJS/279/50 tables 2, 3, 4 (Kostov), J/MNRAS/488/4905/table2 (Schanche), J/AJ/162/184/table1 (Kounkel) and II/366/catv2021 (ASAS-SN). Of the 755 exact Kostov table 2 matches, 711 are orbit-fold leads and 44 are ground leads.
- We also checked the MAST TESS-EB v1.0 table, Chopard-Vilhem survey v1.2 and v2 table 2 plus the v2 unconfirmed list, and the 2,192 accepted systems immediately before this review. No positional or identifier overlap was found.
- Additional VizieR queries used 30 arcsec cones for J/AJ/156/241 (ATLAS), J/ApJS/249/18 (ZTF) and J/AJ/151/68 (Kepler). All three were checked for every field. ZTF and Kepler coverage is recorded in `ztf_kepler`. The location and eclipse class determine the catalogue match, with a 5 arcsec radius for automatic identifications.
- All 920 fields were checked against [VSX on VizieR](https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=B/vsx/vsx), version 2026-10-18, within 60 arcsec. An additional 150 arcsec search retained period coincidences with ratios 1/4, 1/3, 1/2, 1, 2, 3 or 4, to within 0.2%. `vsx_vizier_as` records the outer radius reached. The [direct VSX service](https://vsx.aavso.org/) returned usable 60 arcsec searches for 252 fields. Other targets retain an explicit direct-service gap.
- [SIMBAD](https://simbad.cfa.harvard.edu/simbad/) was unavailable during the review. We retained 28 November coordinate matches from the ground-survey review. The other 892 are marked as gaps. A failed request never counts as a match or a successful non-match.

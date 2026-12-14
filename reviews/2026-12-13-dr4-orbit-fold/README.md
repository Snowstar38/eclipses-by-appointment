# Gaia DR4 orbits at G < 10: the remaining 239 eclipse rows reviewed

Fifty-one eclipsing binaries enter the catalogue from this review, **R1879–R1929** (41 confirmed, 10 probable). Thirteen had no earlier eclipse candidate in the sources checked. The other 38 validate earlier detections: TESS threshold-crossing events that were never promoted, TOIs and CTOIs filed as planet candidates, and one IJspeert et al. (2021) listing that belongs to a neighbour. Another 171 stars are eclipsing binaries on their Gaia DR4 orbits that earlier catalogues had already identified. They are recorded as recoveries and are not counted. Seventeen candidates were not accepted, fifteen of them because their dips are tidal variability at periastron rather than eclipses. The review gives catalogue corrections for 181 stars. [Added systems and ephemerides](host-stars.csv) · [Recoveries](recoveries.csv) · [Corrections](catalogue-corrections.csv) · [Not accepted](non-eclipse.csv)

## Selection

The candidates come from the same fold of Gaia DR4 spectroscopic orbits (P < 20 d) against TESS QLP light curves as the [December 6 review](../2026-12-06-dr4-orbit-fold/README.md), over all three brightness chunks (G < 8, 8–9 and 9–10). An eye-read of the folds marked 286 dips on a predicted conjunction as discrete eclipses. Fifteen of those stars were already in this catalogue and 43 were among the 50 reviewed on December 6. That leaves **239**: 64 consistent with the conjunction within a chance window of 0.03 or less, 134 with wider windows, 33 inconsistent with the conjunction Monte Carlo and 8 untiered. All 239 were reviewed: 36 at G < 8, 44 at G 8–9 and 159 at G 9–10.

## Method

Thirty batches of about eight stars, one Opus 5.5 subagent per batch, held each star to the standard of the November 23 review, as on December 6:
- photometry independent of QLP (TESScut aperture photometry, or SPOC or TESS-SPOC light curves);
- a period from individual eclipse times, with doubled-period and secondary tests;
- on eccentric orbits, a tidal (heartbeat) model on Gaia's e and ω, so that a periastron trough is not read as an eclipse;
- difference images in at least two sectors, compared with every Gaia DR3 source within 60″ able to produce the dip;
- a second look in a second TESS reduction, ASAS-SN, K2 or resolved Gaia DR4 epoch photometry;
- the Gaia DR4 conjunction tie, with a Monte Carlo over the full element covariance.

A star that an earlier catalogue lists as an eclipsing binary, at any period, was treated as a recovery. Its eclipse was checked on the orbit in a QLP or TESS-SPOC fold, and any wrong period was recorded.

The catalogue check covered VSX, SIMBAD, Gaia DR3 `vari_eclipsing_binary`, Prša et al. (2022), IJspeert et al. (2021, eclipsing-binary table) and (2024), Kostov et al. (2025) tables 3 and 4, ASAS-SN variables, TOI/CTOI with TFOP dispositions, Schanche et al. (2019), SB9, and this catalogue within 5″. Before release, three checks ran centrally: the full IJspeert et al. (2021) table against every star; TESS data-validation products for every counted star the batches called new; and this catalogue for duplicates, by TIC and by position.

**Claim basis.** A Kostov et al. (2025) table 2 entry alone leaves "no earlier eclipse candidate in the sources checked", as on December 6. So does a variability label that does not identify eclipses: a Gaia classifier DSCT, SPB, ACV, SOLARLIKE or RS label, or a VSX or ASAS-SN VAR, ROT or MISC type. A threshold-crossing event, a TOI or CTOI, an eclipse-type machine listing, or automated vetting of a threshold-crossing event counts as an earlier machine or pipeline detection.

**Pixels.** A system is probable when a capable source is excluded at 3σ or more in fewer than two sectors and resolved Gaia DR4 photometry does not settle it.

**Epochs.** In the first batches, eclipse times were measured against a template centred on the search epoch, so the fitted epoch kept that epoch's error. The counted epochs were re-measured with a symmetric trapezoid on the folded light curve. Twelve clean fits moved by more than their errors, by 1.4–16.6 min; the given epochs are the re-measured ones, and each of those reports says so. The Gaia conjunction phases in the reports were computed on the original epochs. For the twelve, the difference is at most 0.003 in phase.

Each star's folder has a report, the measurements (`row.json`) and its plots. Recoveries keep their folds only. [Per-star records](stars/)

## Added systems

"new": no earlier eclipse candidate in the sources checked. "earlier detection": an earlier machine or TESS pipeline detection.

| ID | TIC | Star | Tier | P (d) | Primary (ppt) | Claim basis | Note |
|---|---|---|---|---|---|---|---|
| R1879 | 240660823 | HD 3264 | confirmed | 13.504328 | 80.0 | earlier detection | B2V, e 0.58, the SB9 orbit. This catalogue's November 24 search had set it aside as insufficiently recurrent. |
| R1880 | 15532935 | BD+23 137 | confirmed | 17.531203 | 12.3 | earlier detection |  |
| R1881 | 402041440 | HD 6856 | confirmed | 1.506443 | 16.2 | new |  |
| R1882 | 422779439 | BD+64 166 | confirmed | 2.8652024 | 2.9 | earlier detection |  |
| R1883 | 10697190 | HD 11632 | confirmed | 5.4229232 | 46.9 | earlier detection | CTOI 10697190.01, filed as a planet candidate, is this eclipse. |
| R1884 | 395691736 | BD+71 121 | confirmed | 17.3936748 | 16.8 | earlier detection |  |
| R1885 | 250773560 | TYC 3686-1279-1 | confirmed | 8.783973 | 9.3 | earlier detection |  |
| R1886 | 245502040 | HD 16040 | confirmed | 3.9627116 | 28.0 | earlier detection |  |
| R1887 | 316840393 | BD+56 817 | confirmed | 3.3038417 | 51.7 | earlier detection |  |
| R1888 | 454149038 | BD+05 633 | confirmed | 14.783247 | 8.5 | new |  |
| R1889 | 117982075 | BD-13 975 | confirmed | 13.650075 | 148.0 | new |  |
| R1890 | 252451201 | TYC 3743-265-1 | confirmed | 3.1973831 | 52.5 | earlier detection |  |
| R1891 | 72829188 | HD 294335 | confirmed | 7.7623651 | 66.0 | new |  |
| R1892 | 118964353 | TYC 1316-1762-1 | confirmed | 1.83483 | 18.9 | earlier detection |  |
| R1893 | 438203699 | HD 44983 | confirmed | 4.2836074 | 44.1 | earlier detection |  |
| R1894 | 43319633 | HD 291740 | confirmed | 16.114697 | 17.8 | new |  |
| R1895 | 301392036 | HD 262073 | confirmed | 15.4858 | 78.0 | new |  |
| R1896 | 237462797 | HD 289151 | confirmed | 4.6410915 | 49.1 | new |  |
| R1897 | 268455475 | HD 292977 | confirmed | 5.208398 | 30.0 | new |  |
| R1898 | 88461177 | HD 51416 | confirmed | 2.7178292 | 0.52 | earlier detection |  |
| R1899 | 5191034 | HD 296397 | confirmed | 9.5809642 | 46.5 | new |  |
| R1900 | 412839776 | BD-20 1916 | confirmed | 11.973347 | 28.4 | new |  |
| R1901 | 110225670 | CD-29 4636 | confirmed | 6.7549946 | 43.7 | earlier detection |  |
| R1902 | 288911072 | BD-12 2075 | confirmed | 4.7759654 | 41.0 | earlier detection |  |
| R1903 | 54228807 | HD 64395 | confirmed | 4.031986 | 12.5 | earlier detection |  |
| R1904 | 372513745 | HD 87991 | confirmed | 13.585106 | 88.8 | earlier detection |  |
| R1905 | 241196395 | BD+29 2016 | confirmed | 2.093542 | 2.5 | earlier detection | TOI-1784.01 (TFOP ambiguous planet candidate) is a grazing eclipse by a ~0.26 M☉ companion. |
| R1906 | 447054892 | HD 90643 | confirmed | 4.006055 | 1.9 | earlier detection | A grazing eclipse at the bottom of a tidal dip, fading from about 2.2 to 1.7 ppt over 2019–2025. |
| R1907 | 381629237 | CD-60 4027 | confirmed | 6.717067 | 9.2 | new |  |
| R1908 | 343798001 | HD 143756 | confirmed | 1.9950001 | 3.1 | earlier detection |  |
| R1909 | 364361425 | HD 146219 | confirmed | 2.726678 | 28.3 | earlier detection | Alternating 28.3 and 19.3 ppt eclipses. The pipelines and this catalogue's November 22 review folded it at half the period. |
| R1910 | 311357432 | BD+24 3022 | confirmed | 11.307037 | 1.98 | earlier detection | CTOI 311357432.01, filed as a 6.4 R⊕ planet, is this grazing eclipse; secondary at phase 0.488. |
| R1911 | 79605791 | HD 322010 | confirmed | 9.3305802 | 5.4 | earlier detection | TOI-4416.01 (TFOP planet candidate) is a stellar eclipse; companion ~0.09 M☉. |
| R1912 | 212760769 | HD 154110 | confirmed | 5.2058978 | 6.8 | earlier detection |  |
| R1913 | 211184114 | HD 163493 | confirmed | 4.639396 | 74.8 | new |  |
| R1914 | 317372424 | AG+27 1808 | confirmed | 7.4303201 | 14.2 | earlier detection | IJspeert et al. (2021) list this TIC at 1.945 d: those are the eclipses of HD 173053, 9.7″ away. This star's own are at 7.43 d. |
| R1915 | 193395724 | BD+41 3716 | confirmed | 6.3200701 | 5.9 | earlier detection |  |
| R1916 | 415708801 | HD 210985 | confirmed | 6.6783929 | 112.1 | earlier detection | The pipelines folded it at twice the period. Epoch moved 16.6 min; the secondary then falls where Gaia predicts. |
| R1917 | 206690179 | CD-30 19371 | confirmed | 7.2556222 | 136.5 | earlier detection |  |
| R1918 | 56245597 | BD+28 4631 | confirmed | 7.2774062 | 68.3 | earlier detection |  |
| R1919 | 65179451 | BD+58 2664 | confirmed | 13.9076949 | 16.4 | earlier detection |  |
| R1920 | 280053651 | CD-76 121 | probable | 15.336134 | 26.0 | earlier detection | A bound companion 2.1″ away could make the dip and cannot be separated in TESS pixels. |
| R1921 | 101446434 | TYC 1884-962-1 | probable | 7.9291 | 0.77 | earlier detection | A 0.77 ppt grazing core on a 1.2 ppt heartbeat dip, separated by model fitting. |
| R1922 | 119170373 | HD 48017 | probable | 3.233447 | 1.56 | earlier detection | A G 15.2 star 2.7″ away is not excluded by the difference images. |
| R1923 | 169961455 | HD 66393A | probable | 1.72097 | 10.7 | earlier detection | Eclipses appearing: none in Gaia photometry 2014–2017, 1.7 → 10.7 ppt over 2019–2025. The bound companion 9.4″ away is excluded only at ~2σ per sector. |
| R1924 | 165819618 | HD 67502 | probable | 1.9015904 | 0.56 | earlier detection | The bound companion 16.2″ away is excluded at 3σ or more in only one of six sectors. |
| R1925 | 36722395 | HD 89310 | probable | 3.7985384 | 0.73 | earlier detection | The bound companion 4.4″ away is not excluded; the eclipse is 0.7 ppt. |
| R1926 | 144383510 | BD+32 2155 | probable | 3.011003 | 1.4 | earlier detection | Found at the Gaia period; a blind search does not single the period out. |
| R1927 | 392996393 | TYC 9006-161-1 | probable | 11.2571443 | 3.2 | new | No second look yet. |
| R1928 | 173571596 | BD-00 3562 | probable | 10.754894 | 112.0 | earlier detection | One TESS sector, which caught the deep primary only in ingress; the period rests on ASAS-SN. |
| R1929 | 117789567 | HD 190257 | probable | 2.3201675 | 5.4 | earlier detection | TOI-1149.01. Deepening, 2.0 → 6.9 ppt over 2019–2024; the eclipse falls 3.2σ from the predicted conjunction. |

## Recoveries and corrections

Most of the 171 recoveries are in IJspeert et al. (2024). Others are in Prša et al. (2022), IJspeert et al. (2021), the Gaia DR3 eclipsing-binary table or VSX, or are TOIs that TFOP had already called eclipsing binaries. For most, this review ties the eclipses to a Gaia DR4 orbit. The corrections include:
- **Planet candidates that are eclipsing binaries.** TOI-334.01, TOI-583.01, TOI-585.01, TOI-1149.01, TOI-1327.01, TOI-1784.01 and TOI-4416.01, and CTOIs 6121688.01 (the known eclipsing binary EBLM J1420-07), 10697190.01, 50380257.01, 297701617.01, 311357432.01 and 404927661.01/.02.
- **Eclipses on the wrong star.**
  - STF 1350 B (TIC 147563142) is the eclipsing star, not A.
  - HD 63602 B (TIC 770329061) carries the eclipses listed under the blended AB entry.
  - HD 76635B (TIC 348759511) carries the eclipses also listed under A.
  - ADS 8699 B (TIC 5969276) carries the eclipses listed under TIC 5969274, which those catalogues give at half the period.
  - The IJspeert entries for TIC 199172175 and TIC 312083269 are neighbours' eclipses blended in.
  - IJspeert et al. (2021)'s entry for TIC 317372424 belongs to HD 173053.
- **This catalogue's own screens.**
  - The November 24 expanded search set TIC 240660823 aside as insufficiently recurrent; TESS shows five eclipses at its SB9 period.
  - The November 22 review withheld TIC 364361425 at half its period.
- **Wrong periods.** Most of the remaining corrections are wrong or alias periods in Prša et al. (2022), IJspeert et al. (2021, 2024), VSX, Gaia DR3 or the TESS pipelines. For example, Prša et al. (2022) list HD 67007A (TIC 99135781) at its 3.234-d starspot period; its eclipses repeat at 3.2702036 d.
- **Mis-typed stars.** Stars typed ACV, SPB, δ Scuti, ROT or VAR in VSX or Gaia DR3 that are eclipsing binaries.

## Not accepted

Seventeen candidates were not accepted:
- **Fifteen are tidal variability at periastron**: fourteen heartbeat stars and one red giant with an eccentric-ellipsoidal light curve. On an eccentric orbit, the periastron trough can fall near a predicted conjunction, so the fold's eclipse-shape and conjunction gates pass it.
- **TIC 252763321** shows a single 0.5 ppt dip that does not repeat.
- **TIC 144462118** shows an orbit-locked dip at periastron that is not shown to be an eclipse, and a bound companion 1.1″ away is unresolved.

## Limitations

- **Catalogue access.** CDS (VizieR, SIMBAD and the XMatch service) was unavailable. Catalogue queries used the vizier.idia.ac.za and simbad.cfa.harvard.edu mirrors, one cone per star, rather than bulk cross-matches.
- **Recoveries got a lighter check**, with no difference images. TIC 318221111's eclipse is not verified: IJspeert et al. (2024) score it 1 and the fold is weak. It is listed as a recovery with that caveat.
- **Second looks.** ZTF saturates at these magnitudes, and ASAS-SN often does too, so most second looks are a second TESS reduction.
- **Not modelled.** The appearing and fading eclipses, and the timing variations in some systems, are noted in their records.
- **Claim-basis rule.** The batches were briefed to count any catalogued variability label as an earlier detection. The release applies the paper's rule above instead, which returns TIC 301392036 and 381629237 to "no earlier eclipse candidate". The central check of data-validation products found earlier pipeline detections for four stars the batches had marked new: TIC 144383510, 173571596, 240660823 and 438203699.

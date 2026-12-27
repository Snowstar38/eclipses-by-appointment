# Catalogue screen of the 38 stars of spherex/uncounted-judged.csv

2026-12-27. Table: `uncounted38_screen.csv` (the eleven two-eclipse stars first). Scripts: `fetch.py`, `build.py`; answers in `raw/`.
Cones of 60"; a row is on the star within 5". `-` asked, nothing there; `?` not answered.

## Counts

| verdict | requested catalogues (`verdict`) | with Gaia DR4 classifier and AF50w list (`verdict_wide`) |
|---|---:|---:|
| new | 30 | 26 |
| known-EB-same-P | 0 | 0 |
| known-EB-other-P | 0 | 0 |
| known-EB-no-P | 0 | 3 |
| known-variable-other-type | 3 | 4 |
| neighbour-only | 5 | 5 |

No catalogue gives any of the 38 an eclipse period. `known-EB-no-P` is an added verdict: an eclipsing label with no period.
"New" rests on incomplete SIMBAD coverage (below).

## The eleven that rest on two eclipses

All eleven are `new` in both columns. None is in VSX, ASAS-SN, ZTF, IJspeert 2024, Prsa 2022, the Kostov 2025 EB tables, or the DR3 variability and orbit tables queried.
Weaker flags, none with a period near run 61's:

| TIC | P (d) | flag |
|---|---:|---|
| 399503406 | 31.1684 | Gaia DR4 classifier row with no class assigned; prob_ea_eb 0.73, prob_ecl 0.38. SIMBAD not answered |
| 152142446 | 33.2697 | none. SIMBAD not answered |
| 380196876 | 37.1975 | Planodia machine list (Zenodo 23680851): same TESS eclipse, folded at 13.466 d |
| 459829588 | 38.0137 | Kostov 2025 table 2; Planodia (23680656): same TESS eclipse, folded at 8.894 d |
| 267688954 | 45.9208 | none |
| 165373275 | 70.447 | Planodia (23680656): 6.238 d, a different dip (epoch does not reach the eclipse) |
| 10153707 | 85.8373 | Kostov 2025 table 2 |
| 440009745 | 85.9017 | none |
| 128824759 | 185.83 | none |
| 10801347 | 233.701 | none |
| 284295269 | 843.05 | Kostov 2025 table 2. SIMBAD not answered |

## Stars with an earlier label

| TIC | P (d) | label |
|---|---:|---|
| 462580814 | 12.9666 | VSX VAR, 0.0243527 d; Gaia DR4 class ECL 0.98, no period |
| 306012617 | 205.475 | Gaia DR4 class ECL 0.60, no period; Gaia DR3 astrometric orbit 205.553 +- 0.771 d (same period, not an eclipse claim) |
| 243449455 | 48.9250 | AF50w new-variable list (Zenodo 19057921 and 25313322): `ChemPec*_EA`, no period. Not among the December review's flags |
| 345653122 | 34.6761 | VSX and Gaia DR3 class DSCT/GDOR/SXPHE |
| 177620360 | 115.3246 | VSX GDS_J0705285-024129 VAR; ASAS-SN `ROT:`; no period in either |
| 237769187 | 72.60411 | Gaia DR4 class SOLARLIKE 0.96 (wide verdict only) |
| 427818512 | 158.598 | AF50w ROT/ELL; Gaia DR4 class SOLARLIKE 0.86 (wide verdict only) |

## Period disagreement to look at

TIC 364125814: Gaia DR3 has an SB1 orbit of 1.93325 d (e 0.31), against run 61's 71.884 d and the 71.82 d Gaia period run 61 used. SIMBAD type SB*.

## Neighbour-only (nearest catalogued variable)

783243 (RRC, 23.5"), 386316994 (RRAB, 38.0"; 36.1" in ASAS-SN), 175971480 (E, 0.3455 d, 43.9", G 16.9), 405541872 (BY, 56.3"), 138724760 (ROT, 51.5").
All are at least 3.9 mag fainter than the star except the one by 138724760 (12.98 against 14.3; type ROT, no period).

## Lists that are not claims

- Kostov 2025 table 2 (about 900,000 unvetted targets, no periods): 16 of the 38. None is in its EB tables 3 or 4.
- IJspeert 2024: 3 (783243, 345653122, 427818512) are in the search sample, none in the EB list.
- ATLAS class `dubious` on the star: 364125814, 237769187, 177620360. This is the December review's "ATLAS or ZTF" flag.
- Planodia candidates also cover 457199746 (13.037 d) and 405541872 (6.434 d): the same TESS eclipses at wrong folds.
- TIC 26270033 is a single unexamined dip in Zenodo 25637048.

## Failures and limits

- SIMBAD did not answer: the Harvard mirror times out, Strasbourg returns 404. 29 stars use the 2026-12-25 local cache (4" radius).
  Nine are `?`: 399503406, 152142446, 284295269, 130628409, 43919815, 386316994, 115580503, 358458121, 138724760.
- VSX is VizieR's copy, not the live index. Prsa 2022 covers TESS sectors 1-26 only.
- gaiadr4.dr3_neighbourhood gave 503. All 38 DR4 ids exist in DR3 within 0.2" and 0.06 mag, so they are used as the DR3 ids.
- AF50w was matched for all 38. Planodia and the other Zenodo and GitHub lists were read through the December text-scan cache,
  which does not hold 130628409, 43919815, 399503406 or 152142446.
- On the Harvard VizieR mirror, `-out.add=_r` in a cone returns an empty answer with no error.

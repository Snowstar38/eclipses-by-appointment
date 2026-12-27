# 35 new close eclipsing giants against the published catalogues
2026-12-27. Rows of close-giants-eclipsers.csv with an empty `earlier`. The ids are Gaia DR4's; 2 have another DR3 id (`dr3_source_id`), used for every DR3 table. P is the list's eclipse period. A claim is the target's if it carries its Gaia id or lies within 1.5"; 20" cones otherwise.

| Verdict | Rows | Solid | Tentative |
|---|---|---|---|
| new | 9 | 6 | 3 |
| known-EB-same-P | 16 | 16 | 0 |
| known-EB-other-P | 3 | 3 | 0 |
| known-EB-no-P | 2 | 2 | 0 |
| known-variable-other-type | 5 | 5 | 0 |
| neighbour-only | 0 | 0 | 0 |

- **SIMBAD: 35 of 35 rows untested.** The Harvard mirror gave no answer in 30 s, so those cells are `?` and `new` means new to the other catalogues only. When it answers, in this folder: `python simbad_cones.py 20 && sh run_final.sh`.
- Asked for all 35, no errors left: VSX (VizieR copy), ASAS-SN, ZTF (Chen 2020), IJspeert 2024, Prsa 2022, Kostov 2025 (its unvetted target list is not counted), Gaia DR3 and DR4 classes, eclipsing tables and orbit solutions. The `new` rows were asked again at VSX, ASAS-SN and ZTF on a second mirror: nothing there either.
- Grades: the list has none; its README calls all solid but TIC 270441920, 119555300 and 82567619 (three eclipses each), tentative here.
- TIC: no fills needed, all 35 came with one. Each was checked in TIC v8.2 and carries the target's Gaia id.
- `known-EB-other-P` holds one near miss: 1943151236028837120, ZTF period 1.4% above P, just outside the 1% rule; probably the same signal.
- `known-EB-no-P`: Gaia DR4 class ECL and no published eclipsing period.
- ZTF's automatic types include EW at 11 to 125 d; they are counted as eclipsing claims, as in the 401-giant screen.
- 2175993439058578560: the ASAS-SN row 3.0" away carries another Gaia DR3 id but the target's brightness and WISE match, and counts as the target's. The verdict does not depend on it.

## Known eclipsers, period agrees within 1% of P, P/2 or 2P
"(no)" marks a published period that does not agree.

| source_id | P (d) | Catalogue | Name | Its P (d) | Its P is | Other EB periods |
|---|---|---|---|---|---|---|
| 215783146978791552 | 11.01986 | VSX EB | NSV 2712 | 11.0166 | P | ZTF 11.0166; Gaia DR4 11.0204; Gaia DR3 11.0205; Gaia DR3 orbit 11.0205 |
| 2031285511195174656 | 15.08076 | VSX EB | V0955 Cyg | 15.0836 | P | ASAS-SN 15.081; ZTF 15.0824; Gaia DR4 15.0816; Gaia DR3 15.0807 |
| 416021772228497536 | 15.59314 | VSX EB | ZTF J004105.09+512325.5 | 15.6028 | P | ZTF 15.6028 |
| 6240721454006782720 | 15.95327 | Gaia DR3 EB | same id | 15.9528 | P |  |
| 4323334975199680384 | 20.17936 | VSX EB: | ZTF J192933.82+182842.6 | 20.1893 | P | ZTF 20.1893 |
| 4255717140416904832 | 24.78468 | VSX EB: | ZTF J185204.02-033231.8 | 24.7806 | P | ZTF 24.7806 |
| 2175993439058578560 | 30.59675 | ZTF EW | ZTFJ212919.92+542431.2 | 30.5973 | P |  |
| 584098063149181824 | 30.72194 | VSX EA | CSS_J090436.0+065901 | 30.7404 | P | ZTF 30.7239; Gaia DR3 30.721 |
| 1829189570235590272 | 35.05132 | ZTF EW | ZTFJ202249.00+214533.0 | 35.0226 | P |  |
| 2058356037176483840 | 38.86942 | VSX EB: | ZTF J200800.33+343434.7 | 38.8802 | P | ZTF 38.8802; Gaia DR3 38.8644 |
| 4518642909257242624 | 44.65832 | VSX EB: | ZTF J184704.77+194430.3 | 44.636 | P | ZTF 44.636 |
| 4286743984139384832 | 49.19783 | VSX EA | CoRoT 105231468 | 49.1996 | P | ASAS-SN 49.221; ZTF 49.3026 |
| 2927605152414826112 | 49.95401 | VSX EA | ASASSN-V J070925.59-230421.1 | 24.948 | P/2 | ASAS-SN 24.948 |
| 511047820571510272 | 50.20597 | VSX EA | ZTF J012332.82+623103.2 | 50.2643 | P | ZTF 50.2643; Gaia DR4 75.3056 (no) |
| 1796406772051028224 | 73.60763 | VSX EA | ASASSN-V J215612.40+251047.9 | 73.63 | P | ASAS-SN 73.632 |
| 345415808411232000 | 159.52964 | Gaia DR4 EB | same id | 159.584 | P |  |

## Known eclipsers, other period
| source_id | P (d) | Catalogue | Name | Its P (d) | Its P is | Other EB periods |
|---|---|---|---|---|---|---|
| 5615738940035824384 | 119.36029 | Gaia DR4 EB | same id | 537.55 | 4.504 P |  |
| 1943151236028837120 | 123.73063 | ZTF EW | ZTFJ232325.09+500735.5 | 125.441 | 1.014 P |  |
| 2932425965446164608 | 547.28613 | VSX E | same id | 39.36 | 0.072 P | Gaia DR3 39.3558 (no) |

## Known eclipsers, no period
| source_id | P (d) | Grade | Claims |
|---|---|---|---|
| 183791928455467392 | 69.55882 | solid | Gaia DR4 class 183791928455467392 [ECL] no period |
| 3344853601653681536 | 157.15976 | solid | Gaia DR4 class 3344853601653681536 [ECL] no period |

## Known variables of another type
| source_id | P (d) | Grade | Claims |
|---|---|---|---|
| 4173209409887939072 | 17.55959 | solid | ASAS-SN ASASSN-V J181728.86-051553.4 [ROT] P 17.558 = P; ZTF ZTFJ181728.88-051553.3 [suspected] P 8.72154 = P/2 |
| 175149045506689792 | 51.75681 | solid | VSX ZTF J043944.58+360745.4 [SR] P 52.7826 (1.020 P); ASAS-SN ASASSN-V J043944.51+360749.3 [ROT] P 52.532 (1.015 P); ZTF ZTFJ043944.58+360745.4 [SR] P 52.7826 (1.020 P); Gaia DR4 class 175149045506689792 [LPV] no period |
| 258204779480941440 | 137.92453 | solid | VSX V0417 Per [SR] P 69.0944 = P/2; ZTF ZTFJ041829.20+481235.9 [SR] P 69.0944 = P/2; Gaia DR4 class 258204779480941440 [LPV] no period |
| 4155761805302172928 | 251.84808 | solid | VSX ASASSN-V J182938.28-100225.5 [SR] P 245 (0.973 P); Gaia DR4 class 4155761805302172928 [LPV] no period |
| 430640638318900096 | 512.79937 | solid | VSX ZTF J002111.27+625845.8 [SR] P 245.079 (0.478 P); ZTF ZTFJ002111.27+625845.8 [SR] P 245.079 (0.478 P); Gaia DR3 class 430640638318900096 [LPV] no period; Gaia DR4 class 430640638318900096 [LPV] no period |

## New
| source_id | P (d) | Grade | Claims |
|---|---|---|---|
| 3354112348553664896 | 48.52379 | solid | in DR4 variability summary, no class |
| 2835559643866117888 | 93.14936 | solid |  |
| 487813696766232576 | 187.94971 | tentative | in DR4 variability summary, no class |
| 3402280784732463872 | 290.23027 | solid | in DR4 variability summary, no class |
| 2062247002658709376 | 308.47138 | solid | in DR4 variability summary, no class |
| 462268330803666432 | 389.96266 | solid |  |
| 3100255832623721728 | 405.01286 | tentative | in DR4 variability summary, no class |
| 400404652659143424 | 482.66207 | solid | in DR4 variability summary, no class |
| 2016929050368855808 | 1048.39859 | tentative | in DR4 variability summary, no class |

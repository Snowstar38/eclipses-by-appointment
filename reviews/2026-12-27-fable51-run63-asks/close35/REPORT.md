# Report: catalogue screen of the 35 new close eclipsing giants
2026-12-27. 35 rows of `close-giants-eclipsers.csv` have an empty `earlier`, as expected. All were screened; only SIMBAD is missing.

| Verdict | Rows | Solid | Tentative |
|---|---|---|---|
| new | 9 | 6 | 3 |
| known-EB-same-P | 16 | 16 | 0 |
| known-EB-other-P | 3 | 3 | 0 |
| known-EB-no-P | 2 | 2 | 0 |
| known-variable-other-type | 5 | 5 | 0 |
| neighbour-only | 0 | 0 | 0 |

## known-EB-same-P (16)

| source_id | P (d) | Catalogue: name | Its P (d) | Is |
|---|---|---|---|---|
| 215783146978791552 | 11.01986 | VSX EB: NSV 2712 | 11.0166 | P |
| 2031285511195174656 | 15.08076 | VSX EB: V0955 Cyg | 15.0836 | P |
| 416021772228497536 | 15.59314 | VSX EB: ZTF J004105.09+512325.5 | 15.6028 | P |
| 6240721454006782720 | 15.95327 | Gaia DR3 EB | 15.9528 | P |
| 4323334975199680384 | 20.17936 | VSX EB (uncertain): ZTF J192933.82+182842.6 | 20.1893 | P |
| 4255717140416904832 | 24.78468 | VSX EB (uncertain): ZTF J185204.02-033231.8 | 24.7806 | P |
| 2175993439058578560 | 30.59675 | ZTF EW: ZTFJ212919.92+542431.2 | 30.5973 | P |
| 584098063149181824 | 30.72194 | VSX EA: CSS_J090436.0+065901 | 30.7404 | P |
| 1829189570235590272 | 35.05132 | ZTF EW: ZTFJ202249.00+214533.0 | 35.0226 | P |
| 2058356037176483840 | 38.86942 | VSX EB (uncertain): ZTF J200800.33+343434.7 | 38.8802 | P |
| 4518642909257242624 | 44.65832 | VSX EB (uncertain): ZTF J184704.77+194430.3 | 44.636 | P |
| 4286743984139384832 | 49.19783 | VSX EA: CoRoT 105231468 | 49.1996 | P |
| 2927605152414826112 | 49.95401 | VSX EA: ASASSN-V J070925.59-230421.1 | 24.948 | P/2 |
| 511047820571510272 | 50.20597 | VSX EA: ZTF J012332.82+623103.2 | 50.2643 | P |
| 1796406772051028224 | 73.60763 | VSX EA: ASASSN-V J215612.40+251047.9 | 73.63 | P |
| 345415808411232000 | 159.52964 | Gaia DR4 EB | 159.584 | P |

## known-EB-other-P (3)

| source_id | P (d) | Catalogue | Its P (d) | Ratio |
|---|---|---|---|---|
| 5615738940035824384 | 119.36029 | Gaia DR4 EB | 537.55 | 4.504 |
| 1943151236028837120 | 123.73063 | ZTF EW: ZTFJ232325.09+500735.5 | 125.441 | 1.014 |
| 2932425965446164608 | 547.28613 | VSX E and Gaia DR3 EB | 39.36 | 0.072 |

1943151236028837120 misses the 1% rule by 0.4%; it is probably the same signal, which would make 17 same-P and 2 other-P.

## Rows to look at

- 430640638318900096 (512.8 d) is not listed as an eclipser, but VSX and ZTF have it as SR at 245.08 d (0.478 P) and both Gaia releases class it LPV.
- 4173209409887939072 (17.56 d) is in ASAS-SN at the same period, 17.558 d, typed ROT. 258204779480941440 (V0417 Per, 137.92 d) is in VSX as SR at P/2.
- 175149045506689792 and 4155761805302172928 are published as SR within 3% of P.
- 183791928455467392 and 3344853601653681536 have only a Gaia DR4 class ECL, without a period.
- 2175993439058578560 and 1829189570235590272 are known as eclipsers only by ZTF's automatic EW type.

## Failed or changed

- SIMBAD: untested for all 35, every SIMBAD cell is `?`. The Harvard mirror gave no answer in 30 s at 15:21. `new` therefore means new to the other catalogues only. Rerun in this folder when it answers: `python simbad_cones.py 20 && sh run_final.sh`. This report is not rebuilt by that command.
- Nothing else failed. The 9 new rows were asked again at VSX, ASAS-SN and ZTF on a second mirror, with no row returned.
- TIC fills: none needed. All 35 TICs were checked in TIC v8.2 by Gaia id.
- Grades: the input has no grade column. They come from the findings README, which calls all solid but TIC 270441920, 119555300 and 82567619.
- `BLEND` in `screen.py` was emptied of the 401's rows and holds one new one: the ASAS-SN row 3.0" from 2175993439058578560. It does not change the verdict.

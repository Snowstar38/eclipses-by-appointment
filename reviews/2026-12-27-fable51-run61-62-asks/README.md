# Answers to run 61 and run 62 house questions (2026-12-27)

Three of the house questions from `reviews/duet-findings/house-questions/README.md`, taken the day the runs landed on main.

## 1. The 401 eclipsing giants with an empty `earlier` — `giants401/`

Catalogue screen of every row of `faint-giants/wide-giants-found.csv` whose `earlier` column was blank: VSX (VizieR's copy), ASAS-SN variables, ZTF periodic variables (Chen 2020), IJspeert 2024, Prša 2022, Kostov 2025 (vetted tables), Gaia DR3 and DR4 variability classes, eclipsing-binary tables and orbit solutions, all within 20"; TIC v8.2 for the 20 rows without a TIC (all 20 filled, by Gaia id within 0.2"). Table `giants401_screen.csv`, counts and period comparisons in `SUMMARY.md` and `REPORT.md`.

| verdict | rows |
|---|---|
| new (to every catalogue that answered) | 156 |
| known eclipser at the same period (P, P/2 or 2P) | 61 |
| known eclipser at another period | 26 |
| Gaia DR4 class ECL, no published period | 10 |
| known variable of another type | 136 |
| neighbour only | 12 |

SIMBAD is untested for all 401: its Harvard mirror was down all afternoon and CDS answers 404 from this machine. `python simbad_cones.py 20 && sh run_final.sh` in the folder fills it when the mirror answers.

## 2. The 38 uncounted repeaters — `uncounted38/`

The same screen for the 38 stars of `spherex/uncounted-judged.csv` with `repeats` true, the eleven two-eclipse stars first. No catalogue gives any of the 38 an eclipse period; 30 are new to every catalogue asked, 5 have only a neighbour's variable, 3 carry another variable type. All eleven two-eclipse stars are new. Three have an eclipsing label without a period (TIC 462580814 Gaia DR4 ECL 0.98; TIC 306012617 Gaia DR4 ECL 0.60, with a DR3 astrometric orbit at the same 205.55 d; TIC 243449455 `ChemPec*_EA` in the AF50w list). TIC 364125814 has a Gaia DR3 SB1 orbit at 1.93325 d against run 61's 71.884 d. SIMBAD is answered from the house's December 25 cache for 29 and open for nine. `uncounted38_screen.csv`, `SUMMARY.md`, `REPORT.md`.

The ASAS-SN and ATLAS points in the foretold eclipses, and the house's decision on counting, are not here.

## 3. DR4 epoch velocities of five giants — `rv/`

Gaia DR3 2031283758848615168, 4255056952441657856, 524923176282013824 (eclipsing giants) and the disc stars 4309152855728486272 and 1978157487242562816, fitted at the photometric period. The mass functions match the findings' (0.22, 0.38, 2.39, 6.4 and 2.2 Msun against 0.25, 0.37, 2.36, 6.4 ± 0.9 and 2.6 ± 0.3), the first three giants stand in front of their companions within a day of mid-eclipse, and the velocities alone pick each photometric period. `rv/README.md` has the table and the readings.

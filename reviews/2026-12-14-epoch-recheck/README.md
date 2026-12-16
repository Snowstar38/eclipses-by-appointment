# Epoch recheck of the DR4 orbit-fold additions (R1868–R1929)

Eclipse times in the 2026-12-06 review and in the early batches of the 2026-12-13 review were measured
against a folded template built in the frame of the search epoch and not re-centred. Each event's
fitted time was therefore relative to the template's own centre. That centre carried the search
epoch's error, so the fitted epoch did too. Periods are affected only where that error drifts across
the baseline. The 2026-12-13 release corrected twelve epochs found by a trapezoid check. This recheck
covers every row of both reviews with three measures:

- `scripts/recheck.py`: the published ephemeris folded on independent pipeline light curves (SPOC,
  TESS-SPOC or QLP), with a free-centre trapezoid;
- `scripts/tesscut_recheck.py`: the vetting light curve's template symmetry centre and a free trapezoid;
- `scripts/template_refit.py`: the event timing repeated on the vetting light curve with the template
  uncentred and centred.

The twelve epochs corrected on 2026-12-13 come back within 0.7 min. `recheck-all-rows.csv` lists every row.

## Corrected (`epoch-corrections.csv`)

| Row | TIC | Shift | Corrected ephemeris |
|---|---|---|---|
| R1873 | 242412119 | −38.9 min | T0 BTJD 4141.2439 ± 0.0040, P 17.48458 ± 0.00006 d |
| R1897 | 268455475 | +5.9 ± 2.8 min | T0 BTJD 3007.9557 ± 0.0019, P 5.208395 ± 0.000009 d |
| R1921 | 101446434 | +16.6 ± 3.1 min | T0 BTJD 3070.9795 ± 0.0022, P 7.92909 ± 0.00008 d |

R1873's eclipse lasts 30 h, longer than the search's longest box (12 h), so the search epoch could not
be centred on it. On the vetting cutouts, the folded eclipse's mirror-symmetry centre lies −38.8 min from
the published epoch, for detrend windows of 3–6 d. A free trapezoid gives −46 min. With a centred
template, the O-C scatter falls from 17 to 9.4 min. The rows' host-stars.csv, row.json and REPORT.md
carry the corrected ephemerides, with a sentence added to the evidence. `catalogue/systems-table.csv`
and `.pdf` are rebuilt from them. `paper.html` and `paper.pdf` still quote the released periods, which
differ from these by at most 0.00009 d.

## Checked and not corrected

- **R1903 (TIC 54228807).** With the vetting heartbeat model divided out, the eclipse sits +4 to +8 min
  after the published epoch (free trapezoid +5.6 ± 1.7 min). The row's eclipses show sector-to-sector
  timing variations of up to 15 min, so its linear epoch depends on how sectors are weighted. It is left
  as published.
- **R1926 (TIC 144383510)** moves +1.5 ± 0.5 min, inside the ~1 min agreement between methods.
- **Long eclipses: R1888, R1900, R1927.** Their 19–26 h eclipses are not timed better than
  ±8–40 min by any of the three measures.
- **R1882 (TIC 422779439).** A 2.9 ppt eclipse on strong out-of-eclipse variation; these measures cannot
  separate the two.

The other rows are within about ±2.5 min.

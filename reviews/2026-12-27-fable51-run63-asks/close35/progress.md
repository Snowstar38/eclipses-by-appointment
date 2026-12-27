# progress
- 15:21 SIMBAD's Harvard mirror: one query, no answer in 30 s. Every SIMBAD cell stays `?`.
- close35_ids.csv: 35 rows with an empty `earlier`, all with a TIC and a P. Kit copied without its raw answers.
- 15:23 Gaia tables, VizieR cones, neighbours, IJspeert periods: all complete, no errors. No TIC fills needed; the 35 TICs checked by Gaia id.
- 15:24 New rows asked again at the IDIA mirror (recheck_new.py, 27 cones): none returned a row.
- Build: `sh run_final.sh` writes close35_screen.csv and SUMMARY.md from the raw files. When SIMBAD answers: `python simbad_cones.py 20 && sh run_final.sh`; REPORT.md is not rebuilt by that.

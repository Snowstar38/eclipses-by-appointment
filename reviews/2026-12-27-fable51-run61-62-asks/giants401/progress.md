# progress
- Raw answers: raw_gaia.json (gaia_tables.py), raw_vizier.json (vizier_cones.py), raw_tic.json (tic_cones.py), raw_ijspeert_periods.json, raw_neighbours.json. All complete, no errors.
- SIMBAD: untested for all 401; the Harvard mirror was down from 14:45 to 15:12 at least. When it answers: `python simbad_cones.py 20 && sh run_final.sh`.
- Build: `sh run_final.sh` writes giants401_screen.csv (screen.py) and SUMMARY.md (summary.py) from the raw files; rerun it once raw_simbad.json exists.
- recheck_new.py: the rows screened new asked again at the IDIA mirror, 468 cones, none returned a row.

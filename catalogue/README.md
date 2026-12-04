# Every accepted system in one table

- [`systems-table.pdf`](systems-table.pdf): all 2,039 accepted eclipsing systems (1,494 confirmed, 545 probable) in one landscape table, with a first page explaining the columns, the discovery-method categories and the prior-flag columns.
- [`systems-table.csv`](systems-table.csv): the same rows with more columns, for parsing. One row per system, keyed by `row_id` (the review ID used everywhere in this repository).
- [`make_systems_table.py`](make_systems_table.py): regenerates both from the repository (`python3 catalogue/make_systems_table.py`; the PDF needs `reportlab`).

Every value is copied from a file already in the repository; nothing is queried online or imputed, and empty cells mean the repository holds no value. `period_source` and `gaia_orbit_source` name the file each period and Gaia orbit came from, and `evidence` points to the system's review record. A Gaia DR3 source id comes from the host and cross-match tables, or failing those from the Gaia orbit saved with the system's own review evidence; the Gaia orbit shown is the one that review used where it saved one, and otherwise a DR3 orbit row for the same source (DR4 rows are left out). 45 rows still have no source id in the repository.

Where a later re-analysis replaced a row's period or duration, the correction is in [`../reviews/duet-findings/host-table/period-corrections.csv`](../reviews/duet-findings/host-table/period-corrections.csv) and the table carries the new value, the `F` flag in the PDF's Note column, and a note naming the superseded value and the file that establishes the new one. The dated review sheets keep their original values. A correction names the value it replaces, so if a row stops resolving to that value the generator stops rather than apply it silently.

CSV columns: `row_id, confidence, tic, gaia_dr3_source_id, other_name, ra_deg, dec_deg, tess_mag, gaia_g_mag, eclipse_period_d, primary_depth_ppt, secondary_depth_ppt, primary_duration_h, gaia_orbit_type, gaia_orbit_period_d, gaia_eccentricity, gaia_K1_kms, method_category, method_detail, added, prior_ml_flag, prior_flag_detail, in_chopard_vilhem, notes, evidence, period_source, gaia_orbit_source`.

This is a snapshot of work in progress and changes as the catalogue does.

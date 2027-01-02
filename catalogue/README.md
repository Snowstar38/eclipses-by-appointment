# Every accepted system in one table

- [`systems-table.pdf`](systems-table.pdf): all 10,458 accepted eclipsing systems (8,018 confirmed, 2,440 probable) in one landscape table, with a first page explaining the columns, the discovery-method categories and the prior-flag columns.
- [`systems-table.csv`](systems-table.csv): the same rows with more columns, for parsing. One row per system, keyed by `row_id` (the review ID used everywhere in this repository).
- [`make_systems_table.py`](make_systems_table.py): regenerates both from the repository (`python3 catalogue/make_systems_table.py`; the PDF needs `reportlab`).

Every value is copied from a file already in the repository; nothing is queried online or imputed, and empty cells mean the repository holds no value. `period_source` and `gaia_orbit_source` name the file each period and Gaia orbit came from, and `evidence` points to the system's review record. A Gaia DR3 source id comes from the host and cross-match tables, or failing those from the Gaia orbit saved with the system's own review evidence, and for the 45 rows none of these identify, from [`tic-gaia-dr3-crossmatch.csv`](tic-gaia-dr3-crossmatch.csv) (TIC 8.2's DR2 id carried to DR3 through `gaiadr3.dr2_neighbourhood`, all at under 0.005″ and |Δmag| < 0.04; R1659 and R1793, which have no DR2 id in TIC, by a cone at the TIC position, nearest source at 0.06″ and 0.17″). Every row now has a source id. Those 45 ids pick up a DR3 SB1 orbit already in the repository for 37 rows, and all 37 orbit periods match the eclipse period to 0.13% or better (median 0.01%), so the cross-match finds the right stars; C02, C11 and C12, found by folding on a Gaia orbit, take their DR3 SB1 rows from [`dr3-nss-fold-rows.csv`](../reviews/duet-findings/gaia-errors/dr3-nss-fold-rows.csv) (the archive's `gaiadr3.nss_two_body_orbit`, exported by the house); their periods sit 0.058%, 0.0028% and 0.0045% from the eclipse periods, a weaker test than the other 37 because the folds used the Gaia period. C02's RUWE is 12.6 (a G+4 neighbour 2.8″ away), so its Gaia parallax and the host size from it are unsafe. The Gaia orbit shown is the one the system's review used where it saved one, and otherwise a DR3 orbit row for the same source (DR4 rows are left out).

Where a later re-analysis replaced a row's period or duration, the correction is in [`../reviews/duet-findings/host-table/period-corrections.csv`](../reviews/duet-findings/host-table/period-corrections.csv) and the table carries the new value, the `F` flag in the PDF's Note column, and a note naming the superseded value and the file that establishes the new one. The dated review sheets keep their original values. A correction names the value it replaces, so if a row stops resolving to that value the generator stops rather than apply it silently.

CSV columns: `row_id, confidence, tic, gaia_dr3_source_id, other_name, ra_deg, dec_deg, tess_mag, gaia_g_mag, eclipse_period_d, primary_depth_ppt, secondary_depth_ppt, primary_duration_h, gaia_orbit_type, gaia_orbit_period_d, gaia_eccentricity, gaia_K1_kms, method_category, method_detail, added, prior_ml_flag, prior_flag_detail, in_chopard_vilhem, notes, evidence, period_source, gaia_orbit_source`.

`prior_ml_flag` is `no` for the 1,463 systems that are on none of the lists in the [January 1 check](../reviews/2027-01-01-earlier-listings/README.md), and `yes` where an earlier public list names the star; `prior_flag_detail` names the lists. Systems that others had published as eclipsing binaries first are not in this table; their rows are in [`systems.csv`](../reviews/2027-01-01-published-first/systems.csv) of that review.

This is a snapshot of work in progress and changes as the catalogue does.

For the [400-field second look](../reviews/2026-12-20-second-look-screen/README.md), the prior column includes public candidate flags and pipeline signals. Read the detailed evidence for each host. Negative matches are limited by the recorded coverage.

For the [long-orbit review](../reviews/2026-12-23-long-appointments/README.md), depth, duration and epoch describe the reference eclipse, which is not always the deeper one. The prior column includes public candidate flags and pipeline signals.

For the [stacked review](../reviews/2026-12-24-stacked-appointments/README.md), depth, duration and epoch describe the reference eclipse, which is not always the deeper one. The prior column includes public candidate flags and pipeline signals.

For the [edge-on orbit review](../reviews/2026-12-25-edge-on-appointments/README.md), the Gaia orbit is astrometric, so it has no K1. Where `eclipse_period_is_gaia_period` in its host table says no, the eclipses belong to another orbit than Gaia's.

For the [loosely dated edge-on orbit review](../reviews/2026-12-26-wide-appointments/README.md), the Gaia orbit is astrometric, so it has no K1. Where `eclipse_period_is_gaia_period` in its host table says no, the eclipses belong to another orbit than Gaia's.

For the [hidden-pair review](../reviews/2026-12-28-hidden-pairs/README.md), the Gaia orbit is usually the wide orbit around the eclipsing pair, not the pair's own. `clock` in its host table says `own orbit` where the two are the same.

In the [second hidden-pair review](../reviews/2026-12-28-more-hidden-pairs/README.md), stars with a curved path have no Gaia orbit at all, and `clock` says `inner orbit` where the eclipses repeat on the shorter of two Gaia orbits.

In the [review of fainter stars](../reviews/2026-12-29-fainter-pairs/README.md), `light_curves` says whether the numbers come from QLP or from TGLC light curves.

For the [December 31 review](../reviews/2026-12-31-loose-appointments/README.md), depth, duration and epoch describe the reference eclipse, which is not always the deeper one.

For the [January 1 review](../reviews/2027-01-01-waiting-room/README.md), depth, duration and epoch describe the reference eclipse, which is not always the deeper one.

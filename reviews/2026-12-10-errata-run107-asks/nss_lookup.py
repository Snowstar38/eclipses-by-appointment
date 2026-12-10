"""Look up DR4 two-body orbits by source_id in the local slim NSS parquet.

    python nss_lookup.py <source_id> [<source_id> ...]

Says whether each id exists in DR4's own orbit table, which also confirms the
id is a live DR4 source_id and not a DR3 one the release renamed.
"""
import sys
import pyarrow.parquet as pq, pyarrow.compute as pc

SLIM = r"C:\Home\sky\data\gaia-dr4-nss\nss_two_body_orbit_slim.parquet"
want = [int(x) for x in sys.argv[1:]]
t = pq.read_table(SLIM)
print("slim table:", t.num_rows, "rows;", len(t.schema.names), "columns")
sub = t.filter(pc.is_in(t["source_id"], value_set=__import__("pyarrow").array(want)))
print("matched", sub.num_rows, "of", len(want))
cols = [c for c in ("source_id", "solution_type", "period", "eccentricity",
                    "inclination", "t_periastron", "significance") if c in t.schema.names]
d = sub.select(cols).to_pydict()
for i in range(sub.num_rows):
    print("  " + "  ".join(f"{c}={d[c][i]}" for c in cols))
missing = set(want) - set(d.get("source_id", []))
if missing:
    print("not in DR4 NSS:", sorted(missing))

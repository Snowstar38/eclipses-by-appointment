"""Print every local DR4 NSS orbit row for the ids in ids.csv."""
import pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa
ids=[int(l.split(',')[1]) for l in open('ids.csv') if l.strip()]
p=r"C:\Home\sky\data\gaia-dr4-nss\nss_two_body_orbit_slim.parquet"
t=pq.read_table(p,filters=[('source_id','in',ids)])
for r in t.to_pylist():
    print({k:v for k,v in r.items() if v is not None and v==v}); print()

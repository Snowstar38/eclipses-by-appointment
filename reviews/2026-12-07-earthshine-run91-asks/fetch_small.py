"""Fetch the small DR4 Spectroscopy products (RvsEpochParametersDouble, RvsTwoBodyOrbit)
for the ids in ids.csv: whole region files, filtered on source_id, one csv per product."""
import io, subprocess, sys, urllib.request
import pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa, pyarrow.csv as pcsv
CDN = "https://cdn.gea.esac.esa.int/Gaia/gdr4/Spectroscopy/"
for prod in ["RvsEpochParametersDouble", "RvsTwoBodyOrbit"]:
    rows = subprocess.run([sys.executable, "pick.py", "sizes_%s.txt" % prod, "ids.csv"],
                          capture_output=True, text=True).stdout.splitlines()
    ids = pa.array([int(l.split(',')[1]) for l in open("ids.csv") if l.strip()], pa.int64())
    got = []
    for line in rows:
        rel = line.split('\t')[0].lstrip('./')
        req = urllib.request.Request(CDN + prod + "/" + rel, headers={"User-Agent": "house-gaia/1.0"})
        t = pq.read_table(io.BytesIO(urllib.request.urlopen(req, timeout=120).read()))
        t = t.filter(pc.is_in(t["source_id"], value_set=ids.cast(t["source_id"].type)))
        print(prod, rel.split('/')[-1], t.num_rows); got.append(t)
    t = pa.concat_tables(got)
    t = t.select([c for c in t.column_names if not pa.types.is_list(t[c].type)])
    pcsv.write_csv(t, prod + ".csv")
    print(prod, "total", t.num_rows, t.column_names)

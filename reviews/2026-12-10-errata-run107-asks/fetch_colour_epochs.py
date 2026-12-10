r"""Fetch Gaia DR4 per-transit G, BP and RP photometry for a few source_ids from
ESA's bulk CDN parquet.

    python fetch_colour_epochs.py <source_id> [<source_id> ...] [--out DIR]

The DataLink data-server is the usual route and carries all three bands, but it
answers 500 ("Unable to create connection to database") while its auxiliary
schema is unreachable. The CDN holds the same rows as parquet partitioned by
HEALPix region, so only the files whose region can hold a wanted id are opened,
and within a file only the row groups whose source_id range brackets one. The
house's G-only fetcher reads six columns; this reads every per-transit column of
all three bands, which is what a colour depth ratio needs.

Writes <out>/<source_id>.csv, and prints a per-source count by band.
"""
import bisect, os, sys

import fsspec
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

CDN = "https://cdn.gea.esac.esa.int/Gaia/gdr4/Photometry/EpochPhotometry/"
LS = r"C:\Home\sky\data\gaia-dr4-cdn-listings\ls_EpochPhotometry.txt"
BANDS = ("g", "bp", "rp")
COLS = ["source_id", "transit_id"] + [
    f"{b}_{f}" for b in BANDS
    for f in ("obs_time", "flux", "flux_error", "flux_over_error", "mag")
] + ["g_n_obs", "transit_acq_flags", "transit_proc_flags"]

a = sys.argv[1:]
OUT = a[a.index("--out") + 1] if "--out" in a else "."
want = sorted({int(x) for x in a if x.isdigit()})
os.makedirs(OUT, exist_ok=True)


def code(sid):
    """12-level HEALPix code of a source_id: base pixel char then one base-4 digit per level."""
    p = sid >> 35
    digits = []
    for _ in range(12):
        digits.append(p & 3)
        p >>= 2
    return "0123456789AB"[p] + "".join(str(d) for d in reversed(digits))


codes = [code(s) for s in want]
files = []
for line in open(LS):
    if not line.strip():
        continue
    rel = line.split("\t")[0]
    reg = rel.split("/")[2].split("=")[1]
    lo = bisect.bisect_left(codes, reg)
    if lo < len(codes) and codes[lo].startswith(reg):
        files.append(rel)
print(f"{len(want)} ids, codes {codes}")
print(f"{len(files)} candidate files of {sum(1 for _ in open(LS))} in the listing", flush=True)

fs = fsspec.filesystem("http", headers={"User-Agent": "house-gaia/1.0"})
got = {}
for rel in files:
    url = CDN + rel.lstrip("./")
    f = pq.ParquetFile(fs.open(url, block_size=8 * 2**20))
    md = f.metadata
    idx = md.schema.names.index("source_id")
    for i in range(md.num_row_groups):
        st = md.row_group(i).column(idx).statistics
        hit = want[bisect.bisect_left(want, st.min):bisect.bisect_right(want, st.max)]
        if not hit:
            continue
        print(f"  reading {rel} row group {i} for {hit}", flush=True)
        t = f.read_row_group(i, columns=COLS)
        sub = t.filter(pc.is_in(t["source_id"], value_set=pa.array(hit)))
        for s in hit:
            part = sub.filter(pc.equal(sub["source_id"], s))
            if part.num_rows:
                got[s] = pa.concat_tables([got[s], part]) if s in got else part

for s in want:
    if s not in got:
        print(f"{s}: no rows in any covering file")
        continue
    t = got[s].sort_by("g_obs_time")
    path = os.path.join(OUT, f"{s}.csv")
    from pyarrow import csv as pacsv
    pacsv.write_csv(t, path)
    counts = {b: sum(1 for v in t[f"{b}_mag"].to_pylist() if v is not None and v == v)
              for b in BANDS}
    print(f"{s}: {t.num_rows} transits -> {path}   " +
          "  ".join(f"{b.upper()} {counts[b]}" for b in BANDS))

"""Gaia DR3 rows by source_id from the HATS catalogue on MAST's public bucket (byte-range parquet reads).
source_id >> 35 is the source's HEALPix level-12 nested pixel, which picks the partition and the row groups.
Usage: python3 gaia_dr3_by_id.py ids.txt out.csv  (or import fetch)."""
import io, csv, sys, urllib.request, numpy as np, pandas as pd, fsspec, pyarrow.parquet as pq
BASE = 'https://stpubdata.s3.amazonaws.com/gaia/gaia_dr3/public/hats/gaia/'
COLS = ['source_id', 'ra', 'dec', 'parallax', 'parallax_error', 'pmra', 'pmdec', 'ruwe', 'phot_g_mean_mag']
def fetch(ids, cols=COLS):
    parts = {(int(r['Norder']), int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(BASE + 'partition_info.csv').read().decode()))}
    fs = fsspec.filesystem('https'); out = []
    groups = {}
    for sid in ids:
        p12 = int(sid) >> 35
        for o in range(13):
            pix = p12 >> (2*(12 - o))
            if (o, pix) in parts: groups.setdefault((o, pix), []).append(int(sid)); break
    for (o, pix), sids in groups.items():
        url = BASE + 'dataset/Norder=%d/Dir=%d/Npix=%d.parquet' % (o, (pix//10000)*10000, pix)
        pf = pq.ParquetFile(fs.open(url, block_size=2**20)); md = pf.metadata
        k = [i for i in range(md.num_columns) if md.schema.column(i).name == 'source_id'][0]
        rgs = sorted({g for g in range(md.num_row_groups) for s in sids
                      if md.row_group(g).column(k).statistics.min <= s <= md.row_group(g).column(k).statistics.max})
        t = pf.read_row_groups(rgs, columns=cols).to_pandas(); t['source_id'] = t.source_id.astype('int64')
        out.append(t[t.source_id.isin(sids)])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols)
if __name__ == '__main__':
    ids = [int(x) for x in open(sys.argv[1]).read().split()]
    fetch(ids).to_csv(sys.argv[2], index=False)

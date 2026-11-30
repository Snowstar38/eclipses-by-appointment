"""Gaia DR3 stars within 10" of the four faint-band evolved eclipsers, and the deepest dip each could put
in the target's light if it were itself eclipsed totally (flux ratio in G_RP, the Gaia band nearest TESS's).
A neighbour whose total eclipse cannot reach the measured depth is excluded as the source.
Reads the Gaia DR3 HATS catalogue on the MAST public bucket by byte range, only the parquet row groups whose
source_id range covers the cone. Run from the repository root (network; numpy, healpy, fsspec, pyarrow, pandas)."""
import io, csv, urllib.request, numpy as np, healpy as hp, fsspec, pyarrow.parquet as pq
BASE = 'https://stpubdata.s3.amazonaws.com/gaia/gaia_dr3/public/hats/gaia/'
# (ra, dec, smallest measured dip in ppt)
STARS = {195525295: (314.022969869, 41.3135200096, 2.07), 398571726: (15.3228826863, -1.96811253037, 4.1),
         409052032: (79.7780077147, 36.8557741106, 5.5), 273812442: (189.040967781, -55.055455709, 2.12)}
RAD = 10.0
parts = {(int(r['Norder']), int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(BASE + 'partition_info.csv').read().decode()))}
fs = fsspec.filesystem('https')
COLS = ['source_id', 'ra', 'dec', 'parallax', 'parallax_error', 'phot_g_mean_mag', 'phot_rp_mean_mag', 'bp_rp', 'ipd_frac_multi_peak']

def cone(ra, dec, rad):
    for o in range(10):
        pix = hp.ang2pix(2 ** o, ra, dec, nest=True, lonlat=True)
        if (o, pix) in parts: break
    url = BASE + 'dataset/Norder=%d/Dir=%d/Npix=%d.parquet' % (o, (pix // 10000) * 10000, pix)
    p12 = hp.query_disc(4096, hp.ang2vec(ra, dec, lonlat=True), np.radians(rad / 3600) * 1.5 + np.radians(60 / 3600), nest=True, inclusive=True)
    lo, hi = p12.min() << 35, (p12.max() + 1) << 35
    pf = pq.ParquetFile(fs.open(url, block_size=2 ** 20)); md = pf.metadata
    sid = [i for i in range(md.num_columns) if md.schema.column(i).name == 'source_id'][0]
    rgs = [g for g in range(md.num_row_groups) if not (md.row_group(g).column(sid).statistics.max < lo or md.row_group(g).column(sid).statistics.min >= hi)]
    t = pf.read_row_groups(rgs, columns=COLS).to_pandas(); t["source_id"] = t.source_id.astype("int64")
    s = np.degrees(np.arccos(np.clip(np.sin(np.radians(dec)) * np.sin(np.radians(t.dec)) + np.cos(np.radians(dec)) * np.cos(np.radians(t.dec)) * np.cos(np.radians(t.ra - ra)), -1, 1))) * 3600
    t['sep'] = s
    return t[s < rad].sort_values('sep')

for tic, (ra, dec, dip) in STARS.items():
    t = list(cone(ra, dec, RAD).itertuples()); tg, nb = t[0], t[1:]
    print(f'TIC {tic}: Gaia DR3 {int(tg.source_id)} G {tg.phot_g_mean_mag:.2f} RP {tg.phot_rp_mean_mag:.2f}; smallest dip {dip} ppt; {len(nb)} other star(s) within {RAD:.0f}"')
    for r in nb:
        rp = r.phot_rp_mean_mag if np.isfinite(r.phot_rp_mean_mag) else r.phot_g_mean_mag
        f = 10 ** (-0.4 * (rp - tg.phot_rp_mean_mag)); mx = 1e3 * f / (1 + f)
        need = dip / mx
        print(f'   {int(r.source_id)} sep {r.sep:.2f}" G {r.phot_g_mean_mag:.2f} RP {rp:.2f} plx {r.parallax:.2f}+-{r.parallax_error:.2f}: '
              f'total eclipse gives at most {mx:.2f} ppt -> ' + ('excluded' if need > 1 else f'needs {100 * need:.0f}% of its own light eclipsed'))

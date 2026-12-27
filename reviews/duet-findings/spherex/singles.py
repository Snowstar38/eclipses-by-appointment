"""Nearby single stars to set beside the hidden ones: Gaia DR3 sources over 12.5 mas in 30 partitions of the public copy spread over the high-latitude sky (random, seed 4), clean astrometry, no neighbour within 25 arcsec worth 1% of the light.
Run from the repository root:  python3 reviews/duet-findings/spherex/singles.py   (writes singles.csv, ~2 min; then `singles.py light` reads 700 red dwarfs and 200 warmer stars of them, 240 images each, from SPHEREx into ~/.cache/duet-spherex/singles.parquet)"""
import os, sys, io, csv, urllib.request, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D, D + '/../long-orbits']
C = ['source_id', 'ra', 'dec', 'pmra', 'pmdec', 'parallax', 'parallax_error', 'ruwe', 'phot_g_mean_mag', 'phot_bp_mean_mag', 'phot_rp_mean_mag', 'non_single_star', 'b']


def part(a):
    import gaia_rows as GR, pyarrow.parquet as pq
    o, p = a; f = GR.F(GR.G.BASE + 'dataset/Norder=%d/Dir=%d/Npix=%d.parquet' % (o, p // 10000 * 10000, p)); x = max(0, f.n - 2 ** 21); f.c.append((x, f.n, f.get(x, f.n))); pf = pq.ParquetFile(f); m = pf.metadata; N = [m.schema.column(i).name for i in range(m.num_columns)]; O = []
    for g in range(m.num_row_groups):
        for c in C: q = m.row_group(g).column(N.index(c)); b = min([z for z in (q.dictionary_page_offset, q.data_page_offset) if z]); f.c.append((b, b + q.total_compressed_size, f.get(b, b + q.total_compressed_size)))
        t = pf.read_row_group(g, columns=C, use_threads=False).to_pandas(); f.c = f.c[:1]; O.append(t)
    t = pd.concat(O).reset_index(drop=True); s = t[(t.parallax > 12.5) & (t.parallax / t.parallax_error > 50) & (t.phot_g_mean_mag.between(8, 15.5)) & (t.ruwe < 1.25) & (t.non_single_star == 0) & t.phot_bp_mean_mag.notna()].copy(); k = []
    for r in s.itertuples():
        d = np.hypot((t.ra.values - r.ra) * np.cos(np.radians(r.dec)), t.dec.values - r.dec) * 3600; n = (d < 25) & (d > .01); k.append((10 ** (-.4 * (t.phot_rp_mean_mag.fillna(t.phot_g_mean_mag).values[n] - r.phot_rp_mean_mag))).sum())
    s['near'] = k; return s


if __name__ == '__main__' and len(sys.argv) == 1:
    import gaia_rows as GR; R = [r for r in csv.DictReader(io.StringIO(urllib.request.urlopen(GR.G.BASE + 'partition_info.csv').read().decode()))]; print(R[0], len(R)); P = [(int(r['Norder']), int(r['Npix'])) for r in R]; import healpy
    b = [healpy.Rotator(coord=['C', 'G'])(*healpy.pix2ang(2 ** o, p, nest=True, lonlat=True), lonlat=True)[1] for o, p in P]; o = pd.DataFrame(P, columns=['o', 'p']); o['b'] = b; o = o[(o.b.abs() > 25)]; o = o.sample(30, random_state=4)
    with ProcessPoolExecutor(8) as ex: s = pd.concat(ex.map(part, zip(o.o, o.p)))
    s = s[s.near < .01]; s['MG'] = s.phot_g_mean_mag + 5 * np.log10(s.parallax / 100); s['bp_rp'] = s.phot_bp_mean_mag - s.phot_rp_mean_mag; s.drop(columns='non_single_star').round(6).to_csv(D + '/singles.csv', index=False); print(len(s)); print(np.histogram(s.bp_rp, np.arange(.2, 5, .3)))
elif __name__ == '__main__':
    import spherex as S; s = pd.read_csv(D + '/singles.csv'); c = s.bp_rp > 1.8; s = pd.concat([s[c].sample(700, random_state=1), s[~c].sample(200, random_state=1)]); O = []
    for r in s.itertuples():
        e = S.exposures(r.ra + r.pmra / 3.6e6 * 10 / np.cos(np.radians(r.dec)), r.dec + r.pmdec / 3.6e6 * 10); e['row_id'] = r.source_id; e['ra'] = r.ra + r.pmra / 3.6e6 * 10 / np.cos(np.radians(r.dec)); e['dec'] = r.dec + r.pmdec / 3.6e6 * 10; O.append(e.sample(min(len(e), 240), random_state=1))
    e = S.measure(pd.concat(O)); e.drop(columns=['key', 'ra', 'dec', 'x', 'y', 'mjd']).to_parquet(S.CACHE + 'singles.parquet'); print(len(e))

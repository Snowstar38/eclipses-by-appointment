r"""The catalogue's DR4 edge-on excess against the astrometric control matched in period, Gaia G and
orbit significance.

The catalogue's astrometric rows (one per source, the period nearest the eclipse period, then the most
significant; 10-100 d) are 1.5 mag brighter than the control's (median G 11.5 against 13.0) and of
higher significance (median 12.8 against 9.5). G and BP-RP come from the Gaia DR3 HATS catalogue on
MAST's public bucket by byte range (DR3 source_id for the catalogue, the control's DR4 source_id read
as a DR3 one; 4 control sources renamed in DR4 are not found) and are kept in
dr4-inclination-g.csv; --fetch rebuilds that file (network; fsspec, pyarrow).
Cells: period 10-20-40-100 d, G < 11.5, 11.5-12.5, 12.5-13.5, > 13.5, significance < 8, 8-15, 15-30,
> 30; a cell needs 5 control orbits, and an empty control rate counts as 0.5 orbits.

    python reviews/duet-findings/gaia-geometry/dr4_inclination_gmatched.py [--fetch]
"""
import os, sys, io, csv, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', '..', '2026-12-08-errata-run98-asks')
GFILE = os.path.join(HERE, 'dr4-inclination-g.csv')
ASTRO = {'Orbital', 'OrbitalAlternative', 'OrbitalPoorlyConstrained', 'AstroSpectroSB1', 'AstroSpectroSB2'}

cat = pd.read_csv(os.path.join(D, 'dr4-orbits.csv'))
ctl = pd.read_csv(os.path.join(D, 'dr4-inclination-control.csv'))
for d in (cat, ctl):
    d['i'] = np.minimum(d.inclination, 180 - d.inclination)
cat = cat[cat.i.notna() & cat.nss_solution_type.isin(ASTRO)].copy()
cat['lr'] = np.abs(np.log(cat.period / cat.eclipse_period_d))
cat = cat.sort_values(['row_id', 'lr', 'significance'], ascending=[True, True, False]).drop_duplicates('row_id')
ctl = ctl[ctl.i.notna() & ctl.nss_solution_type.isin(ASTRO)].drop_duplicates('source_id').copy()

if '--fetch' in sys.argv:
    import fsspec, pyarrow.parquet as pq
    from concurrent.futures import ThreadPoolExecutor
    BASE = 'https://stpubdata.s3.amazonaws.com/gaia/gaia_dr3/public/hats/gaia/'
    pset = {(int(r['Norder']), int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(BASE + 'partition_info.csv').read().decode()))}
    def part(sid):
        for o in range(13):
            if (o, (sid >> 35) >> (2 * (12 - o))) in pset: return (o, (sid >> 35) >> (2 * (12 - o)))
    def fetch(kv):
        (o, pix), sids = kv
        pf = pq.ParquetFile(fsspec.filesystem('https').open(BASE + 'dataset/Norder=%d/Dir=%d/Npix=%d.parquet' % (o, pix // 10000 * 10000, pix), block_size=2**20))
        md = pf.metadata; ci = [i for i in range(md.num_columns) if md.schema.column(i).name == 'source_id'][0]
        rgs = [g for g in range(md.num_row_groups) if any(md.row_group(g).column(ci).statistics.min <= s <= md.row_group(g).column(ci).statistics.max for s in sids)]
        t = pf.read_row_groups(rgs, columns=['source_id', 'phot_g_mean_mag', 'bp_rp']).to_pandas()
        t['source_id'] = t.source_id.astype('int64')
        return t[t.source_id.isin(sids)]
    groups = {}
    for s in set(cat.dr3_source_id.astype('int64')) | set(ctl.source_id.astype('int64')):
        k = part(int(s))
        if k: groups.setdefault(k, []).append(int(s))
    with ThreadPoolExecutor(24) as ex:
        pd.concat(list(ex.map(fetch, groups.items()))).drop_duplicates('source_id').sort_values('source_id').to_csv(GFILE, index=False)

g = pd.read_csv(GFILE).set_index('source_id')
cat['G'] = cat.dr3_source_id.map(g.phot_g_mean_mag)
ctl['G'] = ctl.source_id.map(g.phot_g_mean_mag)
ca = cat[(cat.period >= 10) & (cat.period < 100)]
cn = ctl[(ctl.period >= 10) & (ctl.period < 100) & ctl.G.notna()]
print('10-100 d, astrometric, one row per source: catalogue %d, control %d (G found for %d of %d)'
      % (len(ca), len(cn), ctl.G.notna().sum(), len(ctl)))
for nm, d in (('catalogue', ca), ('control', cn)):
    print('  %-9s G 10/50/90%%: %s   significance 10/50/90%%: %s' % (
        nm, ' / '.join('%.2f' % v for v in np.percentile(d.G, [10, 50, 90])),
        ' / '.join('%.1f' % v for v in np.percentile(d.significance, [10, 50, 90]))))
GB, SB = [11.5, 12.5, 13.5], [8, 15, 30]
print('\ni >= 85 deg by G and by significance:')
print('  bin            catalogue          control')
for lab, col, edges in (('G', 'G', GB), ('significance', 'significance', SB)):
    e = [-np.inf] + edges + [np.inf]
    for lo, hi in zip(e[:-1], e[1:]):
        a = ca[(ca[col] >= lo) & (ca[col] < hi)]; b = cn[(cn[col] >= lo) & (cn[col] < hi)]
        print('  %-12s %5s-%-5s %3d/%-4d %4.0f%%     %3d/%-4d %4.1f%%' % (lab, ('%g' % lo).replace('-inf', ''), ('%g' % hi).replace('inf', ''),
              (a.i >= 85).sum(), len(a), 100 * (a.i >= 85).mean() if len(a) else np.nan,
              (b.i >= 85).sum(), len(b), 100 * (b.i >= 85).mean() if len(b) else np.nan))


def matched(keys):
    a, b = ca.copy(), cn.copy()
    for d in (a, b):
        d['pb'] = np.digitize(d.period, [20, 40]); d['gb'] = np.digitize(d.G, GB); d['sb'] = np.digitize(d.significance, SB)
    obs = exp = var = n = drop = 0
    for kk, sa in a.groupby(keys):
        sb = b
        for k, v in zip(keys, kk): sb = sb[sb[k] == v]
        if len(sb) < 5:
            drop += len(sa); continue
        r = max((sb.i >= 85).mean(), 0.5 / len(sb))
        obs += (sa.i >= 85).sum(); exp += len(sa) * r; n += len(sa)
        var += len(sa) * r * (1 - r) + len(sa)**2 * r * (1 - r) / len(sb)
    print('  %-28s %3d of %3d (%2.0f%%) against %5.1f +- %4.1f (%4.1f%%), ratio %4.1f; %3d catalogue rows in cells with < 5 control orbits'
          % (' + '.join({'pb': 'period', 'gb': 'G', 'sb': 'significance'}[k] for k in keys), obs, n, 100 * obs / n, exp, var**0.5, 100 * exp / n, obs / exp, drop))


print('\nmatched expectation of i >= 85 deg:')
for keys in (['pb'], ['gb'], ['sb'], ['pb', 'gb'], ['pb', 'sb'], ['gb', 'sb'], ['pb', 'gb', 'sb']):
    matched(keys)

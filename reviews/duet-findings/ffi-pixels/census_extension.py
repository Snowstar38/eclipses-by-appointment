"""The full-frame-image pixel test for the probable systems that no outside check has placed on the target.

novelty/probable_checks.py lists the probable rows that neither the FFI census, ZTF, Gaia DR4's eclipsing-binary table
nor the house's ASAS-SN folds reach; most were never tested because their review sheet has a period but no primary
epoch. Here the epoch comes from TESS itself: QLP light curves (MAST's public bucket, every sector to 98 that tess-point
lists; quality 0, SAP flux over its sector median, a running 2-d median removed with the eclipse phases left in, so
that eclipses longer than a day are shallowed but not removed) are folded on the table's period (catalogue/
systems-table.csv; Gaia's orbit period where the sheet has none), and a box of the tabled duration (missing: 1.5-24 h tried) is slid over phase in steps of a tenth
of the box (boxes longer than 0.2 P are not tried); the epoch is the deepest box's centre on the cycle nearest the data's middle,
z its depth over the spread of the box at every phase more than one box away. Each QLP sector is then timed on its own
(box centre within +-D/2 of the fold's ephemeris, stacked over the sector's eclipses) and a line through those times
gives the P and t0 used below, where its fold is deeper than the single fold's. Rows with z >= 7 then go through neighour_census.one() unchanged
(21 x 21 cutouts, local baselines, difference-image peak anywhere in the cutout) in every 2026 sector (99-110) with a
predicted primary and every sector of 1-98 with one (sectors from tess-point, positions from ffi_wcs.py); the duration given to it is the fitted box.

Run from the repository root:
  python3 reviews/duet-findings/ffi-pixels/census_extension.py epochs [workers]
  python3 reviews/duet-findings/ffi-pixels/census_extension.py census [workers]
  python3 reviews/duet-findings/ffi-pixels/census_extension.py summary
Needs numpy, pandas, tess-point (network). Writes census-extension-epochs.csv, census-extension.csv,
census-extension-stars.csv and census-extension-output.txt here; work files in $TMPDIR/nb-census-ext."""
import os, sys, glob, warnings
import numpy as np, pandas as pd
from multiprocessing import Pool
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import neighbour_census as NC, ffi_wcs as W, qlp_lc as Q
from tess_stars2px import tess_stars2px_function_entry as s2p
WORK = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'nb-census-ext'); NC.WORK = WORK
OUT = []
# Rows whose QLP fold at the sheet's period latches on to something other than the reviewed eclipse: the review's own
# clock (REPORT.md / host table: period, epoch BTJD, duration h) is used instead.
REPORT = {'R735': (49.716, 4163.932, 2.9),          # reviews/2026-11-05-period-free/.../467963921 (s66, s94, s103 dips)
          'R827': (48.3651364, 1462.1843491, 11.5),  # reviews/2026-11-05-final-night/reserve500/batch01/37951551
          'R858': (59.30301522, 2441.79377, np.nan),  # reviews/2026-11-22-eclipse-review/host-stars.csv
          # tested by the census on the table's clock, which misses their eclipses: the corrected clocks (period_fixes.py)
          'R1627': (29.0973448, 1468.96655, 4.0), 'R1032': (19.41952, 1830.4729, 2.25)}
def P_(s=''): print(s, flush=True); OUT.append(s)


def targets():
    c = pd.read_csv(os.path.join(HERE, '..', 'novelty', 'probable-checks.csv'))
    c = c[((c.n_on_base == 0) & c.tested_base.isna() & ~c.off_target) | c.review_id.isin(list(REPORT))]
    t = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))
    for k in ('eclipse_period_d', 'gaia_orbit_period_d', 'primary_depth_ppt', 'primary_duration_h', 'tess_mag'): t[k] = pd.to_numeric(t[k], errors='coerce')
    return c.merge(t[['row_id', 'ra_deg', 'dec_deg', 'tess_mag', 'eclipse_period_d', 'gaia_orbit_period_d', 'primary_depth_ppt', 'primary_duration_h']],
                   left_on='review_id', right_on='row_id')


def qlp(tic, ra, dec):
    o = s2p(tic, ra, dec); ss = sorted(set(int(s) for s in o[3] if s <= 98))
    t, y = [], []
    for s in ss:
        p = Q.fetch(s, tic)
        if not p: continue
        d = Q.read(p); ok = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX']) & np.isfinite(d['TIME']) & (d['SAP_FLUX'] > 0)
        if ok.sum() < 100: continue
        tt, f = d['TIME'][ok], d['SAP_FLUX'][ok]; f = f/np.median(f)
        tr = np.array([np.median(f[np.abs(tt - x) < 1.0]) for x in tt])   # running 2-d median
        t.append(tt); y.append(f/tr - 1)
    if not t: return None, None, []
    return np.concatenate(t), np.concatenate(y), ss


def refine(t, y, P, t0, D):
    """Per QLP sector (gaps > 5 d split the data), the box centre that maximises the depth stacked over the sector's
    predicted eclipses, searched within +-0.5 D of the fold's ephemeris; a weighted line through the sector times gives
    P and t0 (returned unchanged with fewer than two timed sectors)."""
    cut = np.where(np.diff(t) > 5)[0] + 1; n_, tc = [], []
    for seg in np.split(np.arange(len(t)), cut):
        ts, ys = t[seg], y[seg]
        ns = np.arange(np.ceil((ts.min() - t0)/P), np.floor((ts.max() - t0)/P) + 1)
        if not len(ns): continue
        best = None
        for off in np.arange(-0.5*D, 0.5*D + 1e-9, D/20):
            m = np.zeros(len(ts), bool)
            for n in ns: m |= np.abs(ts - (t0 + n*P + off)) < D/2
            if m.sum() < 5: continue
            dep = -ys[m].mean()
            if best is None or dep > best[0]: best = (dep, off)
        if best is None: continue
        nm = ns[len(ns)//2]; n_.append(nm); tc.append(t0 + nm*P + best[1])
    if len(n_) < 2 or np.ptp(n_) == 0: return P, t0, len(n_)
    A = np.vstack([np.ones(len(n_)), n_]).T; a, b = np.linalg.lstsq(A, np.array(tc), rcond=None)[0]
    tm = 0.5*(t.min() + t.max()); nn = np.round((tm - a)/b)
    return b, a + nn*b, len(n_)


def epoch(x):
    p = os.path.join(WORK, f'ep-{x.review_id}.csv')
    if os.path.exists(p): return
    Pt = x.eclipse_period_d if np.isfinite(x.eclipse_period_d) else x.gaia_orbit_period_d   # no sheet period: Gaia's orbit period
    row = dict(review_id=x.review_id, tic=x.tic, P=Pt, P_src='sheet' if np.isfinite(x.eclipse_period_d) else 'Gaia orbit',
               table_ppt=x.primary_depth_ppt, table_D_h=x.primary_duration_h)
    try:
        t, y, ss = qlp(int(x.tic), x.ra_deg, x.dec_deg); row['qlp_sectors'] = ' '.join(map(str, ss))
        if t is not None and np.isfinite(Pt):
            P = Pt; best = None
            Ds = [x.primary_duration_h] if np.isfinite(x.primary_duration_h) else [h for h in (1.5, 3, 6, 12, 24) if h == 1.5 or h <= 4.8*P]
            for Dh in Ds:
                D = Dh/24; step = D/10; ph = ((t - t[0]) % P)
                cs = np.arange(0, P, step); dep = np.full(len(cs), np.nan); n = np.zeros(len(cs), int)
                order = np.argsort(ph); phs, ys = ph[order], y[order]
                ext = np.concatenate([phs - P, phs, phs + P]); ye = np.concatenate([ys, ys, ys]); cum = np.concatenate([[0], np.cumsum(ye)])
                lo = np.searchsorted(ext, cs - D/2); hi = np.searchsorted(ext, cs + D/2); n = hi - lo
                ok = n >= 5; dep[ok] = -(cum[hi[ok]] - cum[lo[ok]])/n[ok]
                if ok.sum() < 20: continue
                k = np.nanargmax(dep); far = np.abs(((cs - cs[k])/P + 0.5) % 1 - 0.5)*P > D
                sd = 1.4826*np.nanmedian(np.abs(dep[far & ok] - np.nanmedian(dep[far & ok])))
                z = (dep[k] - np.nanmedian(dep[far & ok]))/sd if sd > 0 else np.nan
                if best is None or z > best[0]: best = (z, Dh, dep[k], cs[k], int(n[k]))
            if best:
                z, Dh, d, c, nk = best; tm = 0.5*(t.min() + t.max()); t0 = t[0] + c; t0 += np.round((tm - t0)/P)*P
                row.update(z=z, D_h=Dh, depth_ppt=1e3*d, t0=t0, n_in=nk, P_fold=P, t0_fold=t0)
                P2, t02, nsec = refine(t, y, P, t0, Dh/24)
                def fdep(PP, tt):
                    x_ = ((t - tt)/PP + 0.5) % 1 - 0.5; m = np.abs(x_*PP) < Dh/48; return -y[m].mean() if m.sum() >= 5 else -np.inf
                if nsec >= 2 and fdep(P2, t02) > fdep(P, t0): row.update(P=P2, t0=t02)
                row['n_timed_sectors'] = nsec
    except Exception as ex:
        row['error'] = str(ex)[:80]
    pd.DataFrame([row]).to_csv(p, index=False, float_format='%.6f')


def epochs(nw):
    os.makedirs(WORK, exist_ok=True); x = targets()
    with Pool(nw) as pool: list(pool.imap_unordered(epoch, [r for _, r in x.iterrows()]))
    e = pd.concat([pd.read_csv(f) for f in glob.glob(f'{WORK}/ep-*.csv')]); e = e[e.review_id.isin(set(x.review_id))].sort_values('review_id')
    e['src'] = 'QLP fold'
    for rid, (P, t0, Dh) in REPORT.items():
        i = e.review_id == rid; e.loc[i, ['P', 't0', 'D_h', 'src']] = [P, t0, Dh, 'review clock']
    e.to_csv(os.path.join(HERE, 'census-extension-epochs.csv'), index=False, float_format='%.6f')
    print(e.to_string())


def placements(args):
    r, x0 = args; rows = []
    o = s2p(int(x0.tic), x0.ra_deg, x0.dec_deg)
    for s, cam, ccd in sorted(set((int(a), int(b), int(c)) for a, b, c in zip(o[3], o[4], o[5]) if a <= 110)):
        try:
            m = W.cube_meta(s, cam, ccd)
            if not m or 'CRVAL1' not in m['wcs']: continue
            q = W.sky2pix(m['wcs'], x0.ra_deg, x0.dec_deg)
            if q is None or not np.all(np.isfinite(q)): continue
            col, row = q
            if not (52 <= col <= 2083 and 8 <= row <= 2039): continue
            t0, t1 = W.span(s, cam, ccd)
        except Exception:
            continue
        n0 = np.ceil((t0 + 0.5 - r.t0)/r.P); n1 = np.floor((t1 - 0.5 - r.t0)/r.P); k = int(max(0, n1 - n0 + 1))
        if k: rows.append(dict(sample='2026' if s > 98 else 'arch', review_id=r.review_id, tier='probable', sector=s,
                               cam=cam, ccd=ccd, col=float(col), row=float(row), n_pred=k))
    return rows


def census(nw):
    e = pd.read_csv(os.path.join(HERE, 'census-extension-epochs.csv')); e = e[e.z >= 7]
    tg = targets().set_index('review_id'); jobs = []
    with Pool(nw) as pool: pl = pool.map(placements, [(r, tg.loc[r.review_id]) for _, r in e.iterrows()])
    for (_, r), rows in zip(e.iterrows(), pl):
        x0 = tg.loc[r.review_id]
        z = pd.Series(dict(P=r.P, t0=r.t0, primary_duration_h=r.D_h if np.isfinite(r.D_h) else np.nan, primary_depth_ppt=r.table_ppt, tess_mag=x0.tess_mag))
        p = pd.DataFrame(rows)
        if not len(p): continue
        p = pd.concat([p[p['sample'] == '2026'], p[p['sample'] == 'arch']])
        jobs += [(pd.Series(q), z) for q in p.to_dict('records')]
    print('star-sectors', len(jobs), flush=True)
    os.makedirs(WORK, exist_ok=True)
    with Pool(nw) as pool:
        for k, _ in enumerate(pool.imap_unordered(NC.one, jobs, chunksize=1)):
            if k % 10 == 0: print(k, len(jobs), flush=True)


def summary():
    e = pd.read_csv(os.path.join(HERE, 'census-extension-epochs.csv'))
    fs = [f for f in glob.glob(f'{WORK}/*.csv') if not os.path.basename(f).startswith('ep-') and os.path.basename(f).rsplit('-', 1)[0] in set(e.review_id)]
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True).sort_values(['review_id', 'sector'])
    d.to_csv(os.path.join(HERE, 'census-extension.csv'), index=False, float_format='%.5f')
    P_(f'rows {len(e)} (probable rows no outside check had tested, and the corrected clocks of R1627 and R1032); with a period {e.P.notna().sum()}; QLP epoch at z >= 7: {(e.z >= 7).sum()}')
    P_(f'  no sheet period, folded on Gaia\'s orbit period: ' + ' '.join(e[e.P_src == "Gaia orbit"].review_id))
    P_(f'  no period: ' + ' '.join(e[e.P.isna()].review_id))
    P_(f'  no QLP sector: ' + ' '.join(e[e.P.notna() & e.z.isna()].review_id))
    P_(f'  QLP fold below z 7: ' + ' '.join(f'{r.review_id}({r.z:.1f})' for r in e[e.z < 7].itertuples()))
    d['zt'] = d.tgt_ppt/d.tgt_err; d['zp'] = d.peak_ppt/d.peak_err
    d['off'] = (d.peak_dist >= 1.5) & (d.peak_over_tgt >= 3) & (d.zp >= 5) & (d.peak_ppt >= 3*d.tgt_ppt)
    P_(f'star-sectors {len(d)}; with an eclipse window covered {int((d.n_ecl > 0).sum())}')
    on, off, no = [], [], []; verdict = []
    for rid, g in d.groupby('review_id'):
        g = g[g.n_ecl > 0]; er = e.set_index('review_id').loc[rid]
        seen = g[g.zp >= 5]
        line = (f'  {rid} P {er.P:.5f} QLP z {er.z:.1f} {er.depth_ppt:.1f} ppt (table {er.table_ppt}) D {er.D_h} h; ' +
                '; '.join(f's{int(x.sector)} tgt {x.tgt_ppt:.1f}+-{x.tgt_err:.1f} peak {x.peak_dist:.1f}px x{x.peak_over_tgt:.1f}' for x in g.itertuples()))
        if (g.zt >= 5).any() and not (len(seen) and seen.off.all()): on.append(line); v = 'on target'
        elif len(seen) and seen.off.all(): off.append(line); v = 'off target'
        else: no.append(line); v = 'not seen'
        verdict.append(dict(review_id=rid, verdict=v, src=er.src, P=er.P, t0=er.t0, D_h=er.D_h, qlp_z=er.z,
                            n_sectors=int((g.n_ecl > 0).sum()), max_target_z=g.zt.max()))
    pd.DataFrame(verdict).to_csv(os.path.join(HERE, 'census-extension-stars.csv'), index=False, float_format='%.6f')
    for name, L in (('on target (target aperture z >= 5, not off target)', on), ('off target in every sector with the eclipse seen', off),
                    ('not seen in the cubes', no)):
        P_(f'{name}: {len(L)}'); [P_(l) for l in L]
    open(os.path.join(HERE, 'census-extension-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    a = sys.argv
    {'epochs': lambda: epochs(int(a[2]) if len(a) > 2 else 8), 'census': lambda: census(int(a[2]) if len(a) > 2 else 8),
     'summary': summary}[a[1]]()

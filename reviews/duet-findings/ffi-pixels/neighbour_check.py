"""Which star eclipses, for the systems the FFI-cube test left unresolved and for the R systems whose Gaia orbit
cannot be the eclipsing pair's.

Systems: the cube test's misses that are not clock faults (R289, R394, R447, R459, R475, R485, R731, R778, R1531,
R1539, R1724) and the 13 R systems of gaia-geometry/gaia-mismatch-stability.csv; R1728 for its source position.
Ephemeris: the review ephemeris of ffi_ephemeris_test.py where there is one, otherwise the eclipse period of the
mismatch table with the epoch that maximises the QLP depth (phase grid 0.002).
Light, per sector: QLP SAP (qlp_lc.py, sectors to 98) and a 21 x 21 FFI-cube cutout (no 30-min sectors, which put
fewer than three frames in an eclipse window). In window: |t - T| < 0.02 d (0.08 d for R1724's 6-h eclipse); out:
0.07-0.34 d either side (0.07-0.4 for R1724); a linear baseline per eclipse (neighbour_census.depth). Reported: the
target's 1.6-px aperture depth, the difference image's brightest pixel and its 1-px aperture depth, the
difference-image centroid's offset from the target (positive difference within 4 px).
Source position: the 3 x 3 difference-weighted centroid round the brightest difference pixel, turned into sky offsets
with each cube's WCS (ffi_wcs.sky2pix's local Jacobian), and the nearest stars in the reviews' own Gaia neighbour
lists.

Run from the repository root: python3 reviews/duet-findings/ffi-pixels/neighbour_check.py   (network; numpy, pandas)
Writes neighbour-check.csv and neighbour-check-output.txt."""
import os, sys, glob, warnings
import numpy as np, pandas as pd
from multiprocessing import Pool
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import ffi_ephemeris_test as T, ffi_wcs as W, tess_cube as TC, qlp_lc as Q, neighbour_census as N
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)
MISSES = ['R289', 'R394', 'R447', 'R459', 'R475', 'R485', 'R731', 'R778', 'R1531', 'R1539', 'R1724']
H = 10; SZ = 2 * H + 1
NB = {'R778': 'reviews/2026-11-05-final-night/fresh18/batch01/65684549/gaia-neighbors.csv',
      'R731': 'reviews/2026-11-05-period-free/binary-next40-2026-11-05/shared-catalogues/gaia-neighbors.csv'}


def qlp(tic):
    out = []
    for s, p in Q.sectors(tic):
        d = Q.read(p); ok = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX']) & np.isfinite(d['TIME'])
        if ok.sum() > 100: out.append((s, d['TIME'][ok], d['SAP_FLUX'][ok] / np.nanmedian(d['SAP_FLUX'][ok])))
    return out


def cube(s, ra, dec):
    L_ = W.locate(s, ra, dec)
    if not L_: return None
    cam, ccd, c, r = L_[0]; r0, c0 = int(round(r)) - H, int(round(c)) - H
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url); tm = TC.times(url, L)
    t = (tm['TSTART'] + tm['TSTOP']) / 2
    if np.median(np.diff(t)) > 0.01: return None
    fl, _ = TC.cutout(url, L, r0, c0, SZ); q = tm.get('DQUALITY', tm.get('QUALITY')); f = fl.astype(float)
    ok = (q == 0) & np.isfinite(f).all(axis=(0, 1)); f, t = f[:, :, ok], t[ok]
    if len(t) < 100 or np.median(np.diff(t)) > 0.01: return None
    return t, f - np.nanpercentile(f, 10, axis=(0, 1)), (r - r0, c - c0), W.cube_meta(s, cam, ccd)['wcs'], (r0, c0)


def sky(wcs, ra, dec, prc):
    e = 1 / 3600; p0 = np.array(W.sky2pix(wcs, ra, dec))
    J = np.vstack([np.array(W.sky2pix(wcs, ra + e / np.cos(np.radians(dec)), dec)) - p0,
                   np.array(W.sky2pix(wcs, ra, dec + e)) - p0]).T
    dE, dN = np.linalg.solve(J, np.array([prc[1], prc[0]]) - p0)
    return dE, dN, ra + dE / 3600 / np.cos(np.radians(dec)), dec + dN / 3600


def main():
    E = T.ephemerides(); S = pd.read_csv(os.path.join(ROOT, 'overview/systems.csv')).set_index('review_id')
    M = pd.read_csv(os.path.join(HERE, '..', 'gaia-geometry', 'gaia-mismatch-stability.csv')).set_index('review_id')
    ids = MISSES + [r for r in M.index if r.startswith('R') and r not in MISSES] + ['R1728']
    with Pool(8) as pool: res = pool.map(system, ids)
    rows = [r for _, rr in res for r in rr]
    for lines, _ in res:
        for l in lines: P_(l)
    finish(rows, S)


def system(rid):
    E = T.ephemerides(); S = pd.read_csv(os.path.join(ROOT, 'overview/systems.csv')).set_index('review_id')
    M = pd.read_csv(os.path.join(HERE, '..', 'gaia-geometry', 'gaia-mismatch-stability.csv')).set_index('review_id')
    rows = []; lines = []; P_ = lines.append
    if True:
        x = S.loc[rid]; tic = int(x.tic); L = qlp(tic)
        w, Wo = (0.08, 0.4) if rid == 'R1724' else (0.02, 0.34); Dn = 2 * (Wo - 0.3)
        if rid in E.index: P, t0, src = E.loc[rid, 'P'], E.loc[rid, 't0'], 'review'
        else:
            P = M.loc[rid, 'eclipse_period_days']; tt = np.concatenate([l[1] for l in L]); yy = np.concatenate([l[2] for l in L])
            best = max(((N.depth(tt, yy, P, tt[0] + ph * P, w, Dn)[0], tt[0] + ph * P) for ph in np.arange(0, 1, 0.002)),
                       key=lambda v: v[0] if np.isfinite(v[0]) else -1)
            t0, src = best[1], 'QLP-fitted epoch'
        P_(f'{rid} (TIC {tic}, {x.tier}): P {P:.6f} d, T0 {t0:.5f} ({src})')
        sectors = sorted(set([l[0] for l in L]) | ({int(s) for s in T.pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv'))
                                                     .query('review_id == @rid').sector}))
        for s in sectors:
            row = dict(review_id=rid, tic=tic, tier=x.tier, P=P, t0=t0, sector=s)
            ql = [l for l in L if l[0] == s]
            if ql: row['qlp_ppt'], row['qlp_err'], _ = N.depth(ql[0][1], ql[0][2], P, t0, w, Dn)
            try: C = cube(s, x.ra_deg, x.dec_deg)
            except Exception: C = None
            if C:
                t, f, rc, wcs, r0c0 = C; acc = 0; oo = 0; n = 0
                for c, i, o in N.epochs(t, P, t0, w, Dn):
                    m = f[:, :, o].mean(axis=2); acc = acc + m - f[:, :, i].mean(axis=2); oo = oo + m; n += 1
                if n:
                    dd, oo = acc / n, oo / n; j = np.unravel_index(np.argmax(dd), dd.shape)
                    yy_, xx_ = np.mgrid[:SZ, :SZ]; near = np.clip(dd, 0, None) * (np.hypot(yy_ - rc[0], xx_ - rc[1]) < 4)
                    cen = ((near * yy_).sum() / near.sum(), (near * xx_).sum() / near.sum()) if near.sum() > 0 else (np.nan, np.nan)
                    sl = (slice(max(j[0] - 1, 0), j[0] + 2), slice(max(j[1] - 1, 0), j[1] + 2)); wt = np.clip(dd[sl], 0, None)
                    pr = (wt * yy_[sl]).sum() / wt.sum(); pc = (wt * xx_[sl]).sum() / wt.sum()
                    dE, dN, ra, de = sky(wcs, x.ra_deg, x.dec_deg, (pr + r0c0[0], pc + r0c0[1]))
                    td, te, _ = N.depth(t, N.ap(f, rc, 1.6), P, t0, w, Dn); pd_, pe, _ = N.depth(t, N.ap(f, j, 1.0), P, t0, w, Dn)
                    row.update(n_ecl=n, tgt_ppt=td, tgt_err=te, peak_dist_px=float(np.hypot(j[0] - rc[0], j[1] - rc[1])),
                               peak_ppt=pd_, peak_err=pe, peak_frac_ppt=1e3 * dd[j] / max(oo[j], 1),
                               cen_off_px=float(np.hypot(cen[0] - rc[0], cen[1] - rc[1])), src_dE=dE, src_dN=dN, src_ra=ra, src_dec=de)
            rows.append(row)
            if 'n_ecl' in row or 'qlp_ppt' in row:
                g = lambda k, f='%.2f': (f % row[k]) if k in row and np.isfinite(row[k]) else '-'
                P_(f'  s{s}: QLP {g("qlp_ppt")} +- {g("qlp_err")} ppt | cube target {g("tgt_ppt")} +- {g("tgt_err")} ppt; '
                   f'difference peak {g("peak_dist_px", "%.1f")} px, {g("peak_ppt", "%.1f")} +- {g("peak_err", "%.1f")} ppt in 1 px; '
                   f'centroid {g("cen_off_px")} px' + (f'; source {row["src_dE"]:+.0f}" E {row["src_dN"]:+.0f}" N' if 'src_dE' in row and row['peak_dist_px'] >= 1.5 and row['peak_ppt'] >= 5 * row['peak_err'] else ''))
    return lines, rows


def finish(rows, S):
    d = pd.DataFrame(rows); d.to_csv(os.path.join(HERE, 'neighbour-check.csv'), index=False, float_format='%.5f')
    P_('\nEclipse sources off the target (difference peak >= 1.5 px in every cube sector with the eclipse at z >= 5):')
    for rid, g in d[d.peak_ppt / d.peak_err >= 5].groupby('review_id'):
        if (g.peak_dist_px >= 1.5).all():
            ra, de = g.src_ra.mean(), g.src_dec.mean(); x = S.loc[rid]
            sep = np.hypot((ra - x.ra_deg) * np.cos(np.radians(de)), de - x.dec_deg) * 3600
            msg = f'  {rid}: source at RA {ra:.4f}, Dec {de:+.4f} ({sep:.0f}" from the target; sectors {", ".join(str(int(s)) for s in g.sector)}; spread {g.src_ra.std() * 3600 * np.cos(np.radians(de)):.1f}", {g.src_dec.std() * 3600:.1f}"); target aperture {g.tgt_ppt.min():.2f}-{g.tgt_ppt.max():.2f} ppt, the source\'s pixel {g.peak_frac_ppt.min():.0f}-{g.peak_frac_ppt.max():.0f} ppt'
            if rid in NB:
                nb = pd.read_csv(os.path.join(ROOT, NB[rid]), dtype={'source_id': str})
                s_ = np.hypot((nb.ra - ra) * np.cos(np.radians(de)), nb.dec - de) * 3600; nb = nb.assign(sep=s_).sort_values('sep').head(3)
                tg = pd.read_csv(os.path.join(ROOT, NB[rid]), dtype={'source_id': str})
                st = np.hypot((tg.ra - x.ra_deg) * np.cos(np.radians(x.dec_deg)), tg.dec - x.dec_deg) * 3600; tg = tg.loc[st.idxmin()]
                msg += f'; target Gaia DR3 {tg.source_id} G {tg.phot_g_mean_mag:.2f}; nearest Gaia stars to the source: ' + \
                       '; '.join(f'DR3 {r.source_id} G {r.phot_g_mean_mag:.2f} at {r.sep:.1f}"' for r in nb.itertuples())
            P_(msg)
    open(os.path.join(HERE, 'neighbour-check-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()

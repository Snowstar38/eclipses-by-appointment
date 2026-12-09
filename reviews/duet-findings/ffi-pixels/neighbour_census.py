"""Which star dims? A wider, local-baseline pixel test of every star-sector in ffi-coverage.csv.

For each star-sector of ffi_ephemeris_test.py's two samples (2026 and arch): a 21 x 21-pixel cutout of the TESS FFI
cube (novelty/tess_cube.py), position from ffi_wcs.py, quality 0 (less ffi_ephemeris_test.BAD's frames), background each frame's 10th-percentile pixel.
At every predicted primary (the review ephemerides of ffi_ephemeris_test.py) the in-eclipse frames are those within
w of the predicted time, w = 0.3 D for a tabled duration D (at least 0.015 d) and 0.02 d where none is tabled (all the
accepted systems' eclipses last longer than an hour); the out-of-eclipse frames lie D/2 + 0.03 to D/2 + 0.3 d away on
both sides (where no D is tabled, D = 0.15 P clipped to 0.15-1 d, so that the baseline clears eclipses of up to a day
on long periods). Per eclipse a linear baseline through the out frames.
  target depth: aperture r <= 1.6 px on the target, mean of the per-eclipse depths (inverse-variance), its error the
                larger of the formal error and the scatter between eclipses;
  difference image: mean over eclipses of (mean out frame - mean in frame), and the mean out frame;
  peak: the difference image's brightest pixel anywhere in the cutout, its distance from the target, its depth in a
        1-px aperture, and its difference relative to the target pixel's.
A star-sector is off target when the peak lies >= 1.5 px from the target, its difference is >= 3 times the target
pixel's, its own aperture shows the eclipse at z >= 5, and its pixel dims by >= 3 times the target aperture's depth
(a source dims more, as a fraction of its own light, than the star it leaks into; a bright star's pointing jitter
does not). A star is off target when every sector with z >= 5 at the
peak says so.

Testable (the tabled depth would give z >= 10 at the target's error) stars with no target-aperture eclipse at z >= 5:
`scan` slides the in-eclipse window over -0.6..+0.6 d in 0.005-d steps in each of their sectors and reports the best
offset and its z.

Run from the repository root:  python3 reviews/duet-findings/ffi-pixels/neighbour_census.py run [workers]
                               python3 reviews/duet-findings/ffi-pixels/neighbour_census.py summary
                               python3 reviews/duet-findings/ffi-pixels/neighbour_census.py scan
Needs numpy and pandas (network). Writes neighbour-census.csv, neighbour-census-output.txt and
neighbour-census-scan.txt here."""
import os, sys, glob, warnings
import numpy as np, pandas as pd
from multiprocessing import Pool
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import ffi_ephemeris_test as T, tess_cube as TC
WORK = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'nb-census'); H = 10; SZ = 2 * H + 1
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)


def cube(x):
    r0, c0 = int(round(x.row)) - H, int(round(x.col)) - H
    url = f'{TC.B}tess-s{int(x.sector):04d}-{int(x.cam)}-{int(x.ccd)}-cube.fits'; L = TC.layout(url)
    fl, _ = TC.cutout(url, L, r0, c0, SZ); d = dict(flux=fl, **TC.times(url, L))   # not cached: 21 x 21 cutouts fill a disk
    t = (d['TSTART'] + d['TSTOP']) / 2; q = d.get('DQUALITY', d.get('QUALITY')); f = d['flux'].astype(float)
    ok = (q == 0) & np.isfinite(f).all(axis=(0, 1))
    for a, b in T.BAD.get(int(x.sector), []): ok &= ~((t >= a) & (t <= b))
    f, t = f[:, :, ok], t[ok]
    return t, f - np.nanpercentile(f, 10, axis=(0, 1)), (x.row - r0, x.col - c0)


def ap(f, rc, rad):
    yy, xx = np.mgrid[:SZ, :SZ]; return f[np.hypot(yy - rc[0], xx - rc[1]) <= rad].sum(axis=0)


def epochs(t, P, t0, w, D):
    for n in range(int(np.ceil((t.min() - t0) / P)), int((t.max() - t0) / P) + 1):
        c = t0 + n * P; a = t - c; i = np.abs(a) < w; o = (np.abs(a) > D / 2 + 0.03) & (np.abs(a) < D / 2 + 0.3)
        if i.sum() >= 3 and (o & (a < 0)).sum() >= 5 and (o & (a > 0)).sum() >= 5: yield c, i, o


def depth(t, y, P, t0, w, D):
    ds, vs = [], []
    for c, i, o in epochs(t, P, t0, w, D):
        p = np.polyfit(t[o] - c, y[o], 1); b = np.polyval(p, t[i] - c); r = y[o] - np.polyval(p, t[o] - c)
        if np.mean(b) <= 0: continue
        ds.append(1 - np.mean(y[i] / b)); vs.append((np.std(r) / np.mean(b)) ** 2 / i.sum())
    if not ds: return np.nan, np.nan, 0
    ds, wt = np.array(ds), 1 / (np.array(vs) + 1e-12); m = np.sum(wt * ds) / wt.sum()
    e = max(np.sqrt(1 / wt.sum()), np.std(ds) / np.sqrt(len(ds)) if len(ds) > 2 else 0)
    return 1e3 * m, 1e3 * e, len(ds)


def one(args):
    x, z = args
    p = f'{WORK}/{x.review_id}-{x.sector}.csv'
    if os.path.exists(p): return
    D0 = z.primary_duration_h / 24 if np.isfinite(z.primary_duration_h) and z.primary_duration_h > 0 else np.nan
    w = max(0.015, 0.3 * D0) if np.isfinite(D0) else 0.02; D = D0 if np.isfinite(D0) else float(np.clip(0.15 * z.P, 0.15, 1.0))
    row = dict(sample=x['sample'], review_id=x.review_id, tier=x.tier, sector=x.sector, P=z.P, w=w, D=D,
               table_ppt=z.primary_depth_ppt, tmag=z.tess_mag)
    try:
        t, f, rc = cube(x)
        acc = np.zeros((SZ, SZ)); oo = np.zeros((SZ, SZ)); n = 0
        for c, i, o in epochs(t, z.P, z.t0, w, D):
            m = f[:, :, o].mean(axis=2); acc += m - f[:, :, i].mean(axis=2); oo += m; n += 1
        if n:
            d, oo = acc / n, oo / n; tp = (int(round(rc[0])), int(round(rc[1])))
            j = np.unravel_index(np.argmax(d), d.shape)
            td, te, ne = depth(t, ap(f, rc, 1.6), z.P, z.t0, w, D); pd_, pe, _ = depth(t, ap(f, j, 1.0), z.P, z.t0, w, D)
            row.update(n_ecl=ne, tgt_ppt=td, tgt_err=te, peak_r=j[0] - rc[0], peak_c=j[1] - rc[1],
                       peak_dist=float(np.hypot(j[0] - rc[0], j[1] - rc[1])), peak_ppt=pd_, peak_err=pe,
                       peak_over_tgt=d[j] / d[tp] if d[tp] > 0 else np.inf, peak_frac_ppt=1e3 * d[j] / max(oo[j], 1),
                       peak_img_over_tgt=oo[j] / max(oo[tp], 1))
    except Exception as ex:
        row['error'] = str(ex)[:80]
    pd.DataFrame([row]).to_csv(p, index=False, float_format='%.5f')


def run(nw):
    os.makedirs(WORK, exist_ok=True)
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv')); e = T.ephemerides()
    jobs = [(x, e.loc[x.review_id]) for _, x in cov.iterrows()]
    with Pool(nw) as pool:
        for k, _ in enumerate(pool.imap_unordered(one, jobs, chunksize=1)):
            if k % 50 == 0: print(k, len(jobs), flush=True)


def summary():
    d = pd.concat([pd.read_csv(f) for f in glob.glob(f'{WORK}/*.csv')], ignore_index=True)
    d = d.sort_values(['sample', 'tier', 'review_id', 'sector'])
    d.to_csv(os.path.join(HERE, 'neighbour-census.csv'), index=False, float_format='%.4f')
    ok = d.n_ecl.fillna(0) > 0
    d['tgt_z'] = d.tgt_ppt / d.tgt_err; d['peak_z'] = d.peak_ppt / d.peak_err
    d['off'] = (d.peak_dist >= 1.5) & (d.peak_over_tgt >= 3) & (d.peak_z >= 5) & (d.peak_frac_ppt >= 3 * d.tgt_ppt.clip(lower=0))
    P_(f'star-sectors {len(d)}, with an eclipse window covered {ok.sum()}, errors {d.error.notna().sum() if "error" in d else 0}')
    for (s, tier), g in d[ok].groupby(['sample', 'tier']):
        st = g.groupby('review_id').agg(tz=('tgt_z', 'max'), anyz=('peak_z', 'max'))
        sig = g[g.peak_z >= 5]; offs = sig.groupby('review_id').off.all()
        P_(f'{s} {tier}: stars {g.review_id.nunique()}; target aperture z >= 5 in some sector {int((st.tz >= 5).sum())}; '
           f'eclipse seen somewhere in the cutout (peak z >= 5) {len(offs)}; off target in every such sector {int(offs.sum())}')
    P_('\nOff-target stars (every sector with the eclipse seen):')
    sig = d[ok & (d.peak_z >= 5)]; offs = sig.groupby('review_id').off.all(); offs = offs[offs].index
    for rid in offs:
        for _, x in d[(d.review_id == rid) & ok].iterrows():
            P_(f'  {rid} {x.tier} s{int(x.sector)}: target {x.tgt_ppt:.2f} +- {x.tgt_err:.2f} ppt; peak {x.peak_dist:.1f} px '
               f'(dr {x.peak_r:+.1f}, dc {x.peak_c:+.1f}) {x.peak_ppt:.1f} +- {x.peak_err:.1f} ppt in 1 px, '
               f'{x.peak_frac_ppt:.0f} ppt of that pixel, its out-of-eclipse flux {x.peak_img_over_tgt:.2f}x the target pixel; '
               f'diff {x.peak_over_tgt:.1f}x target pixel; table {x.table_ppt:.1f} ppt')
    d['ez'] = d.table_ppt / d.tgt_err
    g = d[ok].groupby(['sample', 'review_id']).agg(tier=('tier', 'first'), tz=('tgt_z', 'max'), ez=('ez', 'max'),
                                                   r=('tgt_ppt', 'median'), tab=('table_ppt', 'first'))
    P_('\nTarget aperture, testable stars (tabled depth would give z >= 10): detected at z >= 5 in some sector')
    for (s_, tier), x in g.groupby(['sample', 'tier']):
        te = x[x.ez >= 10]; det = te[te.tz >= 5]; q = (det.r / det.tab).quantile([.5, .16, .84])
        P_(f'  {s_} {tier}: {len(det)} of {len(te)}; target/table depth median {q.iloc[0]:.2f} (16-84% {q.iloc[1]:.2f}-{q.iloc[2]:.2f}); '
           f'not detected: {", ".join(r for _, r in te[te.tz < 5].index)}')
    nt = ok & (d.peak_z < 5)
    P_(f'\nStar-sectors with no eclipse anywhere in the cutout (peak z < 5): {nt.sum()} '
       f'({d[nt].review_id.nunique()} stars; tiers {d[nt].groupby("tier").review_id.nunique().to_dict()})')
    open(os.path.join(HERE, 'neighbour-census-output.txt'), 'w').write('\n'.join(OUT) + '\n')


def scan():
    d = pd.read_csv(os.path.join(HERE, 'neighbour-census.csv')); d = d[d.n_ecl > 0]
    g = d.assign(tz=d.tgt_ppt / d.tgt_err, ez=d.table_ppt / d.tgt_err).groupby('review_id').agg(tz=('tz', 'max'), ez=('ez', 'max'))
    miss = g[(g.ez >= 10) & (g.tz < 5)].index
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv')); e = T.ephemerides(); out = []
    for rid in sorted(miss):
        z = e.loc[rid]; D0 = z.primary_duration_h / 24 if np.isfinite(z.primary_duration_h) and z.primary_duration_h > 0 else np.nan
        w = max(0.015, 0.3 * D0) if np.isfinite(D0) else 0.02; D = D0 if np.isfinite(D0) else float(np.clip(0.15 * z.P, 0.15, 1.0))
        for _, x in cov[cov.review_id == rid].iterrows():
            try: t, f, rc = cube(x)
            except Exception: continue
            y = ap(f, rc, 1.6); offs = np.arange(-0.6, 0.6001, 0.005)
            r = [depth(t, y, z.P, z.t0 + o, w, D) for o in offs]; zz = np.array([a / b if b > 0 else 0 for a, b, _ in r]); k = int(np.argmax(zz))
            n = round((np.median(t) - z.t0) / z.P)
            out.append(f'{rid} ({z.tier}, P {z.P:.6f}, sigma_P {z.Perr:.6f}, {z.src}) s{int(x.sector)}: best offset {1440 * offs[k]:+.0f} min, '
                       f'{r[k][0]:.1f} +- {r[k][1]:.1f} ppt (z {zz[k]:.1f}); at 0: z {zz[len(offs) // 2]:.1f}; {n} cycles from T0')
            print(out[-1], flush=True)
    open(os.path.join(HERE, 'neighbour-census-scan.txt'), 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    {'run': lambda: run(int(sys.argv[2]) if len(sys.argv) > 2 else 12), 'summary': summary, 'scan': scan}[sys.argv[1]]()

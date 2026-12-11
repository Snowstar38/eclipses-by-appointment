"""Are the faint giants' eclipses 1.3 times deeper in TESS than the ZTF fits predict because of QLP, or are they really?
The same events that giant_tess.py fitted on QLP (giant-tess-events.csv) are fitted again on aperture photometry of
the full-frame-image cubes (novelty/tess_cube.py, positions from ffi-pixels/ffi_wcs.py), with giant_tess.py's model,
window and free scale/shift/line unchanged, and the same predicted shape (scale 1 = the ZTF fit's depth in TESS).

Per star, the two sectors with the most clean QLP events seen at > 3 sigma; 21 x 21 px cutouts; quality 0 frames.
Photometry: circular apertures r = 1.5, 2.0, 2.5 and 3.0 px about the star's pixel position; backgrounds
  ann   median of the pixels 6-10 px from the star (an annulus, as aperture photometry usually does),
  low   the 20th percentile of the same pixels (faint stars in the annulus pull a median up; a low quantile is not
        pulled up, so if the median over-subtracts this one subtracts less),
  none  no background subtraction at all: the per-pixel sky is then carried in the aperture, so depths are diluted
        by sky + neighbours and give a lower bound on the scale.
With the right background the measured fractional depth can only fall as the aperture grows (more neighbour light);
if it rises with the aperture, the background is over-subtracted (each extra pixel removes more flux than it holds).
The scale with the aperture that holds the star's light (r 2.0, ann) is compared event by event with QLP's.

Run from the repository root (numpy, pandas, scipy, network):
  python3 reviews/duet-findings/faint-giants/giant_ffi_depths.py [workers]
Writes giant-ffi-depths.csv (one row per event, aperture and background) and giant-ffi-depths-output.txt here;
cutouts cached in ~/.cache/eba-tess/cubes."""
import os, sys, importlib.util, warnings
import numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.optimize import least_squares
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/faint-giants/'
sys.path.insert(0, 'reviews/duet-findings/ffi-pixels'); sys.path.insert(0, 'reviews/duet-findings/novelty')
import ffi_wcs as W, tess_cube as TC


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m


GT = _load('gt', HERE + 'giant_tess.py'); gf = GT.gf
APS = (1.5, 2.0, 2.5, 3.0); BKG = ('ann', 'low', 'none'); SIZE = 21; HALF = SIZE // 2
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))


def fit_event(tt, ff, fr, Jt, kind, tc, e, w, dur, smax):
    """giant_tess.py's per-event fit: scale, shift, straight-line baseline."""
    def mod(p):
        sc, sh, c0, c1 = p
        return c0 + c1 * (tt - tc) + sc * GT.one_event(fr.aR, fr.b0, fr.k, Jt, kind, tc + sh, tt, fr.P, e, w)
    sig = 1.4826 * np.median(np.abs(np.diff(ff))) / np.sqrt(2)
    best = None
    for sh0 in (-smax / 2, 0.0, smax / 2):
        res = least_squares(lambda p: (ff - 1 - mod(p)) / sig, [1.0, sh0, 0.0, 0.0], bounds=([-5, -smax, -1, -1], [5, smax, 1, 1]))
        if best is None or res.cost < best.cost: best = res
    rr = (ff - 1 - mod(best.x)) / sig; s2 = max(np.mean(rr ** 2), 1.0)
    try: er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac) * s2))
    except Exception: er = [np.nan] * 4
    return best.x[0], er[0], best.x[1]


def star(args):
    sid, rows = args
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id').loc[sid]
    fr = pd.read_csv(HERE + 'giant-eclipse-fits.csv').set_index('source_id').loc[sid]
    e = fr.e; w = T.arg_periastron if np.isfinite(T.arg_periastron) else 90.0
    fit = pd.Series(dict(aR=fr.aR, b0=fr.b0, k=fr.k, e=e, w=w, P=fr.P))
    T2 = np.sqrt(fr.T2_g * fr.T2_r) if np.isfinite(fr.T2_g * fr.T2_r) else 6000.0
    Jt = gf.bb(800e-9, T2) / gf.bb(800e-9, fr.T1)
    dur = GT.t14(fit); hw = 2.5 * dur; smax = max(0.3, 0.3 * dur)
    res = []
    for s, ev in rows.groupby('sector'):
        try:
            loc = W.locate(int(s), T.ra, T.dec)
            if not loc: continue
            cam, ccd, col, row = loc[0]
            r0, c0 = int(round(row)) - HALF, int(round(col)) - HALF
            d = TC.cached_cutout(int(s), cam, ccd, r0, c0, SIZE, f'fg{sid}')
        except Exception as x:
            res.append(dict(source_id=sid, sector=s, error=str(x)[:80])); continue
        t = 0.5 * (d['TSTART'] + d['TSTOP']); q = d.get('DQUALITY', d.get('QUALITY')).astype(int)
        F = d['flux'].astype(float)                       # (rows, cols, N)
        yy, xx = np.mgrid[0:SIZE, 0:SIZE]
        rr = np.hypot(yy - (row - r0), xx - (col - c0))
        good = (q == 0) & np.isfinite(t) & np.all(np.isfinite(F[HALF - 3:HALF + 4, HALF - 3:HALF + 4]), axis=(0, 1))
        t = t[good]; F = F[:, :, good]
        ann = (rr >= 6) & (rr <= 10)
        bpix = F[ann]                                     # (npix, N)
        bk = {'ann': np.nanmedian(bpix, 0), 'low': np.nanpercentile(bpix, 20, axis=0), 'none': np.zeros(len(t))}
        img = np.nanmedian(F, 2)
        for ap in APS:
            m = rr <= ap; npx = m.sum(); raw = F[m].sum(0)
            for bn in BKG:
                fl = raw - npx * bk[bn]; md = np.nanmedian(fl)
                if not md > 0: continue
                f = fl / md
                for r in ev.itertuples():
                    win = np.abs(t - r.t_pred) < hw
                    if win.sum() < 20: continue
                    sc, se, sh = fit_event(t[win], f[win], fr, Jt, r.kind, r.t_pred, e, w, dur, smax)
                    res.append(dict(source_id=sid, sector=s, kind=r.kind, cycle=r.cycle, ap=ap, bkg=bn, scale=sc, scale_err=se,
                                    shift_d=sh, qlp_scale=r.scale, qlp_scale_err=r.scale_err,
                                    bkg_frac=float(npx * np.nanmedian(bk['ann']) / np.nanmedian(raw)),
                                    low_vs_ann=float(np.nanmedian(bk['low']) / np.nanmedian(bk['ann']))))
    return res


def main():
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    EV = pd.read_csv(HERE + 'giant-tess-events.csv')
    EV = EV[EV.clean & (EV.scale > 3 * EV.scale_err)]
    jobs = []
    for sid, g in EV.groupby('source_id'):
        top = g.sector.value_counts().sort_index(ascending=False).sort_values(ascending=False, kind='stable').index[:2]
        jobs.append((sid, g[g.sector.isin(top)]))
    P_(f'stars {len(jobs)}; events {sum(len(j[1]) for j in jobs)} in {sum(j[1].sector.nunique() for j in jobs)} sectors')
    with Pool(nw) as p: R = [x for lst in p.map(star, jobs) for x in lst]
    D = pd.DataFrame(R)
    D.to_csv(HERE + 'giant-ffi-depths.csv', index=False, float_format='%.6g')
    if 'error' in D: P_(f'sectors without a cutout: {D.error.notna().sum()}'); D = D[D.error.isna()]
    ok = D[(D.scale_err > 0) & (D.qlp_scale_err > 0)]
    P_(); P_('median scale over events (weighted mean per star, then median over stars), by aperture and background:')
    for bn in BKG:
        line = []
        for ap in APS:
            h = ok[(ok.ap == ap) & (ok.bkg == bn)]
            per = h.groupby('source_id').apply(lambda g: np.average(g.scale, weights=g.scale_err ** -2))
            line.append(f'r {ap}: {per.median():.2f} ({len(per)})')
        P_(f'  {bn:5s} ' + '; '.join(line))
    h = ok[(ok.ap == 2.0) & (ok.bkg == 'ann')]
    perq = h.groupby('source_id').apply(lambda g: np.average(g.qlp_scale, weights=g.qlp_scale_err ** -2))
    P_(f'  QLP on the same events: {perq.median():.2f} ({len(perq)})')
    rat = (h.scale / h.qlp_scale)
    P_(f'FFI (r 2.0, ann) / QLP per event: median {rat.median():.3f} (16-84% {rat.quantile(.16):.3f}-{rat.quantile(.84):.3f}); events {len(h)}')
    for k in 'AB':
        hk = h[h.kind == k]; P_(f'  {k}: FFI {hk.scale.median():.2f}, QLP {hk.qlp_scale.median():.2f}, ratio {(hk.scale / hk.qlp_scale).median():.3f} ({len(hk)} events)')
    P_(f'sky in the r 2.0 aperture (annulus median x pixels) / aperture total: median {h.bkg_frac.median():.2f}; '
       f'20th percentile / median of the annulus: {h.low_vs_ann.median():.3f}')
    open(HERE + 'giant-ffi-depths-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()

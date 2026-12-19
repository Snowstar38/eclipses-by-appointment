"""Do the primary and the secondary eclipse move together? For stars whose 2026 primaries leave their QLP clock
(timing/fold-review-2026-offsets.csv), time both eclipses per sector and compare their separation before and after.
A third body's light travel moves both eclipses by the same amount; apsidal motion moves them in opposite directions,
so for a small eccentricity the separation changes by about -2 times the primary's shift.

Light curves: QLP SAP flux from the public S3 mirror (ffi-pixels/qlp_lc.py) for the sectors the December 19 fold
review timed, and a 3 x 3 aperture on the full-frame cubes (novelty/tess_cube.py, ffi-pixels/ffi_wcs.py) for its
2026 sectors, background from the faintest third of an 11 x 11 cutout, frames cleaned with the review's ffi_clean,
cube mid-times moved from the CCD's reference direction to the star's (the review's eclib.bary_delay). Each point is
divided by the median of points within 0.4 d outside both eclipses. Per sector, the review's trapezoid (its P, T0,
T14 and flat fraction; the secondary at the review's phase with the same shape) is slid in 0.0005-d steps over
+-0.04 d (primary) and +-0.06 d (secondary), depth free; the time error is half the range within delta chi2 < 1 of
the best (scaled to reduced chi2 1), floored at 1 min. The 2026 primary departure is the cube sectors' weighted mean
offset from a line through the QLP sectors' offsets; separations are weighted means with the sector scatter as a
floor. Coarse: the steps are 0.72 min, and the departures differ from the review's event-by-event ones by up to 5
min, so only separation changes of several minutes are read.
Needs the review's scripts/eclib.py and network. Run from the repository root:
python3 reviews/duet-findings/timing/fold_review_secondaries.py [TIC ...]   (default: the nine below)
Writes timing/fold-review-secondaries-output.txt."""
import sys, os, json, csv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DF = os.path.join(HERE, '..')
REV = os.path.join(DF, '..', '2026-12-19-dr4-fold-review')
sys.path[:0] = [os.path.join(DF, 'ffi-pixels'), os.path.join(DF, 'novelty'), os.path.join(REV, 'scripts')]
import ffi_wcs as FW, tess_cube as TC, qlp_lc as Q, eclib as E
TICS = sys.argv[1:] or ['210250484', '80139688', '206550313', '454615847', '92908423', '261421096', '372170356', '123794145', '149136812']
H = {r['tic']: r for r in csv.DictReader(open(os.path.join(REV, 'host-stars.csv')))}
OUT = []
def say(s=''): print(s, flush=True); OUT.append(s)


def curves(tic, ra, dec, qs, fs):
    out = []
    for s in qs:
        p = Q.fetch(s, int(tic))
        if not p: continue
        d = Q.read(p); t = np.asarray(d['TIME'], float); f = np.asarray(d['SAP_FLUX'], float); q = np.asarray(d['QUALITY'])
        ok = np.isfinite(t) & np.isfinite(f) & (q == 0); out.append((s, 'qlp', t[ok], f[ok] / np.nanmedian(f[ok])))
    for s in fs:
        L = FW.locate(s, ra, dec)
        if not L: continue
        cam, ccd, col, row = L[0]; url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; Lay = TC.layout(url)
        c0, r0 = int(round(col)) - 5, int(round(row)) - 5
        fl, _ = TC.cutout(url, Lay, r0, c0, 11)
        tt = TC.times(url, Lay); t = 0.5 * (tt['TSTART'] + tt['TSTOP']); q = tt.get('QUALITY', tt.get('DQUALITY'))
        w = FW.cube_meta(s, cam, ccd)['wcs']
        t = t + (E.bary_delay(t, ra, dec) - E.bary_delay(t, w['CRVAL1'], w['CRVAL2']))
        ok = (q == 0) & np.isfinite(fl).all(axis=(0, 1)) & np.isfinite(t)
        med = np.nanmedian(fl[:, :, ok], axis=2); bk = np.median(fl[med <= np.percentile(med, 33)], axis=0)
        ax, ay = int(round(col - c0)), int(round(row - r0))
        ap = (fl - bk[None, None, :])[ay - 1:ay + 2, ax - 1:ax + 2].sum(axis=(0, 1)).astype(float)
        ok = E.ffi_clean(t, ap, bk, ok); out.append((s, 'ffi', t[ok], ap[ok] / np.median(ap[ok])))
    return out


def fit(dt, y, T, fin, rng, step=0.0005):
    sel = np.isfinite(y) & (np.abs(dt) < 1.5 * T + rng); x, b = dt[sel], y[sel]; R = []
    for s in np.arange(-rng, rng, step):
        A = E.trap(x - s, T, fin); a = (A * b).sum() / (A * A).sum(); R.append((((b - a * A) ** 2).sum(), s, a))
    R = np.array(R); i = np.argmin(R[:, 0]); chi = (R[:, 0] - R[i, 0]) / (R[i, 0] / max(sel.sum() - 2, 1))
    w = R[chi < 1, 1]; return R[i, 1] * 1440, max((w.max() - w.min()) / 2 * 1440, 1.0), R[i, 2] * 1e3


def wmean(v, e):
    v, e = np.asarray(v), np.asarray(e); w = 1 / e ** 2; m = (w * v).sum() / w.sum(); er = np.sqrt(1 / w.sum())
    return m, (max(er, np.std(v, ddof=1) / np.sqrt(len(v))) if len(v) > 1 else er)


for tic in TICS:
    d = json.load(open(os.path.join(REV, 'stars', tic, 'phot.json')))
    P, T0, T14, fin, ph2 = d['P'], d['T0'], d['T14_h'] / 24, d['fin'], d['secondary']['phase']
    qs = sorted({e[4] for e in d['events'] if e[6] == 'qlp'}); fs = sorted({e[4] for e in d['events'] if e[6] == 'ffi'})
    rows = []
    for s, k, t, f in curves(tic, float(H[tic]['ra_deg']), float(H[tic]['dec_deg']), qs, fs):
        ph = ((t - T0) / P) % 1; m = (np.minimum(ph, 1 - ph) * P < T14) | (np.abs(ph - ph2) * P < T14)
        y = np.array([f[i] / np.median(f[(np.abs(t - t[i]) < 0.4) & ~m]) - 1 if ((np.abs(t - t[i]) < 0.4) & ~m).sum() > 10 else np.nan for i in range(len(t))])
        n1 = np.round((t - T0) / P); p = fit(t - (T0 + n1 * P), y, T14, fin, 0.04)
        n2 = np.round((t - T0) / P - ph2); q = fit(t - (T0 + (n2 + ph2) * P), y, T14, fin, 0.06)
        rows.append((s, k, np.median(t)) + p + q)
    say(f'TIC {tic}: P {P:.6f} d, secondary at phase {ph2:.4f} ({d["secondary"]["depth_ppt"]:.1f} ppt in QLP)')
    for r in rows: say(f'  s{r[0]} {r[1]}: primary {r[3]:+.1f} +- {r[4]:.1f} min ({r[5]:.1f} ppt), secondary {r[6]:+.1f} +- {r[7]:.1f} min ({r[8]:.1f} ppt)')
    Qr = [r for r in rows if r[1] == 'qlp']; Fr = [r for r in rows if r[1] == 'ffi']
    if len(Qr) < 2 or not Fr: say('  too few sectors'); continue
    c = np.polyfit([r[2] for r in Qr], [r[3] for r in Qr], 1, w=[1 / r[4] for r in Qr])
    dep = wmean([r[3] - np.polyval(c, r[2]) for r in Fr], [r[4] for r in Fr])
    sq = wmean([r[6] - r[3] for r in Qr], [np.hypot(r[4], r[7]) for r in Qr]); sf = wmean([r[6] - r[3] for r in Fr], [np.hypot(r[4], r[7]) for r in Fr])
    say(f'  2026 primary departure from the QLP line {dep[0]:+.1f} +- {dep[1]:.1f} min; secondary minus primary {sq[0]:+.1f} +- {sq[1]:.1f} (QLP) '
        f'and {sf[0]:+.1f} +- {sf[1]:.1f} (2026): change {sf[0] - sq[0]:+.1f} +- {np.hypot(sq[1], sf[1]):.1f} min; apsidal motion alone would give {-2 * dep[0]:+.1f}')
open(os.path.join(HERE, 'fold-review-secondaries-output.txt'), 'w').write('\n'.join(OUT) + '\n')

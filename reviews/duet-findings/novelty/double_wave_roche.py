"""R678, R1863 and R1875 (probable rows whose TESS light is an ellipsoidal double wave with narrow dips at both
conjunctions; Novelty): can a tidally distorted star alone, with gravity darkening, make those dips, or do they need
an eclipse?
Light: QLP SAP_FLUX of every sector 1-98 on MAST's public bucket (quality 0, each sector over its median, 30-min bins),
times a quadratic per sector solved linearly at every step; period and epoch (the deeper dip) from
novelty/gaia-epoch-unplaced.csv. Noise per point from the best fit's residuals (MAD), errors in chi2 scaled to it.
Models (ellc; circular orbit at the TESS period):
  no eclipse - star 1 a Roche-distorted star (volume radius r1 = R1/a up to its lobe, quadratic limb darkening 0.45,
    0.20, gravity-darkening exponent y free in 0.05-1.0, generous for any temperature), star 2 dark and point-like
    (r2 = 0.001, no light), its light as third light l3 free; free r1, q = M2/M1 (0.1-5), i, y, l3. Only star 1's tide
    and gravity darkening shape the curve, and nothing is eclipsed.
  eclipse - the same with star 2 a sphere of free radius r2 and surface-brightness ratio sb (its light then in the
    model, so the conjunction dips can be eclipses), l3 free.
  no eclipse, filling - the first with r1 held at 0.98 of star 1's lobe, where gravity darkening makes the sharpest
    minimum (at the conjunction where star 1's L1 point faces us); free q, i, y, l3.
Each from 12 starts (least squares). The data's systematics leave a reduced chi2 above 1, so the chi2 differences are
also given over the eclipse fit's reduced chi2. Printed: chi2 of both, the difference, and the 1.5-h dips at the two conjunctions
left in the residuals of each (a dip below the model is positive; core of 1.5 h against 1.5-4.5 h).
Run from the repository root: python3 reviews/duet-findings/novelty/double_wave_roche.py [ROW ...]
Needs numpy, pandas, scipy, astropy, ellc; network. Writes double-wave-roche-output.txt (all three rows)."""
import os, sys, urllib.request, concurrent.futures as cf, warnings
import numpy as np, pandas as pd, ellc
from astropy.io import fits
from scipy.optimize import least_squares
warnings.filterwarnings('ignore')
D = 'reviews/duet-findings/novelty/'
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-dw'); os.makedirs(LCD, exist_ok=True)
G = pd.read_csv(D + 'gaia-epoch-unplaced.csv').set_index('row_id')
TIC = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').tic
OUT = []
def p_(s=''): print(s, flush=True); OUT.append(s)

def url(tic, s):
    t = f'{int(tic):016d}'
    return (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
            f'hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits')

def load(tic):
    def get(s):
        p = f'{LCD}/{tic}_s{s}.fits'
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(url(tic, s), p)
            except Exception: return None
        return s
    with cf.ThreadPoolExecutor(32) as ex: secs = [s for s in ex.map(get, range(1, 99)) if s]
    T, F, S = [], [], []
    for s in secs:
        d = fits.open(f'{LCD}/{tic}_s{s}.fits')[1].data; t = np.asarray(d['TIME'], float); f = np.asarray(d['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (d['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
        if len(t) < 50: continue
        b = np.floor((t - t[0]) / (30 / 1440)).astype(int); n = np.bincount(b); k = n > 0
        tb = np.bincount(b, t)[k] / n[k]; fb = np.bincount(b, f)[k] / n[k]
        T.append(tb); F.append(fb / np.median(fb)); S.append(np.full(len(tb), s))
    return np.concatenate(T), np.concatenate(F), np.concatenate(S), secs

PH = np.linspace(0, 1, 721)[:-1]
def curve(x, ecl):
    if ecl == 'fill': (q, inc, y, l3), r2, sb = x, 0.001, 0.0; r1 = 0.98 * lobe(q)
    elif ecl: r1, q, inc, y, l3, r2, sb = x
    else: (r1, q, inc, y, l3), r2, sb = x, 0.001, 0.0
    try:
        f = ellc.lc(PH, radius_1=r1, radius_2=r2, sbratio=sb, incl=inc, t_zero=0.0, period=1.0, q=q, shape_1='roche',
                    shape_2='sphere', ld_1='quad', ldc_1=[0.45, 0.20], ld_2='quad', ldc_2=[0.45, 0.20], gdc_1=y,
                    grid_1='default', grid_2='default', light_3=l3 / (1 - l3) * (1 + sb * (r2 / r1) ** 2))
    except Exception:
        return None
    if f is None or not np.all(np.isfinite(f)): return None
    return f / np.median(f)

def resid(x, t, f, sec, P, t0, ecl, sig=1.0, full=False):
    c = curve(x, ecl)
    if c is None: return np.full(len(t), 1e3)
    m = np.interp(((t - t0) / P) % 1, PH, c, period=1.0); r = np.empty_like(f)
    for s in np.unique(sec):
        k = sec == s; tc = (t[k] - t[k].mean()) / max(np.ptp(t[k]), 1e-3)
        A = np.column_stack([m[k], m[k] * tc, m[k] * tc ** 2]); r[k] = A @ np.linalg.lstsq(A, f[k], rcond=None)[0] - f[k]
    return (r, m) if full else r / sig

def lobe(q):  # star 1's Roche lobe (Eggleton), q = M2/M1
    x = 1 / q; return 0.49 * x ** (2 / 3) / (0.6 * x ** (2 / 3) + np.log(1 + x ** (1 / 3)))

def dips(t, r, P, t0):
    ph = ((t - t0) / P) % 1; out = []
    for c0 in (0, 0.5):
        dd = np.abs(((ph - c0 + 0.5) % 1) - 0.5); k = dd < 0.75 / 24 / P; o = (dd > 0.75 / 24 / P) & (dd < 2.25 / 24 / P)
        out.append(((r[k].mean() - r[o].mean()) * 1e3, 1.4826 * np.median(np.abs(r - np.median(r))) / np.sqrt(k.sum()) * 1e3))
    return out

def run(row):
    g = G.loc[row]; P, t0 = float(g.P_tess), float(g.t0_btjd)
    t, f, sec, secs = load(TIC[row])
    p_(f'{row} (TIC {TIC[row]}): P {P} d, t0 {t0}; {len(secs)} QLP sectors, {len(t)} 30-min bins')
    rng = np.random.default_rng(3); res = {}
    for ecl in (False, 'fill', True):
        best = None
        for k in range(12):
            q = rng.uniform(0.2, 3); r1 = rng.uniform(0.3, 0.95) * lobe(q); inc = rng.uniform(40, 89); y = rng.uniform(0.1, 0.8)
            x0 = [r1, q, inc, y, rng.uniform(0, 0.5)] + ([rng.uniform(0.03, 0.3), rng.uniform(0.1, 1.5)] if ecl is True else [])
            lo = [0.02, 0.1, 10, 0.05, 0.0] + ([0.005, 0.0] if ecl is True else []); hi = [0.8, 5, 90, 1.0, 0.95] + ([0.5, 5] if ecl is True else [])
            if ecl == 'fill': x0, lo, hi = x0[1:], lo[1:], hi[1:]
            try:
                fr = least_squares(resid, x0, bounds=(lo, hi), args=(t, f, sec, P, t0, ecl, 1e-3), x_scale='jac', max_nfev=300)
            except Exception:
                continue
            if ecl != 'fill' and fr.x[0] > lobe(fr.x[1]) * 1.001: continue
            if best is None or fr.cost < best.cost: best = fr
        r, m = resid(best.x, t, f, sec, P, t0, ecl, full=True)
        res[ecl] = (best.x, r)
    sig = 1.4826 * np.median(np.abs(res[True][1] - np.median(res[True][1])))
    lab = {False: 'no eclipse         ', 'fill': 'no eclipse, filling', True: 'eclipse            '}
    for ecl in (False, 'fill', True):
        x, r = res[ecl]; chi = np.sum((r / sig) ** 2); (d0, e0), (d5, e5) = dips(t, r, P, t0)
        nm = (['q', 'i', 'y', 'l3'] if ecl == 'fill' else ['r1', 'q', 'i', 'y', 'l3']) + (['r2', 'sb'] if ecl is True else [])
        qq = x[0] if ecl == 'fill' else x[1]
        p_(f'  {lab[ecl]}: chi2 {chi:9.1f} for {len(t)} (noise {sig * 1e3:.2f} ppt); ' +
           ', '.join(f'{a} {b:.3f}' for a, b in zip(nm, x)) + f' (lobe {lobe(qq):.3f}); '
           f'1.5-h dips left: {d0:.2f} +- {e0:.2f} ppt at the deeper conjunction, {d5:.2f} +- {e5:.2f} at the other')
        res[ecl] = res[ecl] + (chi,)
    nu = res[True][2] / (len(t) - 7 - 3 * len(np.unique(sec)))
    p_(f'  chi2(no eclipse) - chi2(eclipse) = {res[False][2] - res[True][2]:.1f} (filling: {res["fill"][2] - res[True][2]:.1f}); '
       f'over the eclipse fit' + "'" + f's reduced chi2 {nu:.2f}: {(res[False][2] - res[True][2]) / nu:.0f} and {(res["fill"][2] - res[True][2]) / nu:.0f}')
    np.savetxt(f'{LCD}/{row}-fold.txt', np.c_[((t - t0) / P) % 1, f, f + res[False][1], f + res[True][1]], fmt='%.6f')

if __name__ == '__main__':
    for row in (sys.argv[1:] or ['R678', 'R1863', 'R1875']): run(row)
    if not sys.argv[1:]: open(D + 'double-wave-roche-output.txt', 'w').write('\n'.join(OUT) + '\n')

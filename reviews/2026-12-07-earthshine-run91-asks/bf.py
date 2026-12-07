"""Broadening function v sin i for TIC 313323494 (APOGEE 2M14183634+4849565) against slow-rotating APOGEE giants.

Spectra: apStar combined row (rest frame, log10-lambda grid, 6e-6 dex = 4.14 km/s per pixel). Each of the three
detector chips is continuum-normalised by an iterative upper-envelope polynomial, masked pixels and telluric-heavy
edges dropped. The BF is Rucinski's linear deconvolution: target = shifted-template design matrix x BF, solved by SVD
over +-40 pixels with the singular values truncated, then smoothed by a 1.5-pixel Gaussian. Because the template comes
from the same spectrograph, instrumental profile and macroturbulence common to both cancel; the BF is then fitted by a
rotation kernel (linear limb darkening u) convolved with the same 1.5-pixel Gaussian, free in v sin i, centre,
amplitude and baseline. Templates have small v sin i of their own, so the fitted value is slightly below the true one."""
import glob, os, sys, numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
DATA = sys.argv[1] if len(sys.argv) > 1 else r'C:/Home/sky/data/opus55-apogee-313323494'
TARGET = '2M14183634+4849565'
C = 299792.458; DV = C*np.log(10)*6e-6
CHIPS = [(15150, 15800), (15870, 16420), (16490, 16940)]
def load(path):
    h = fits.open(path); f = h[1].data[0].astype(float); e = h[2].data[0].astype(float); m = h[3].data[0]
    w = 10**(h[1].header['CRVAL1'] + h[1].header['CDELT1']*np.arange(f.size))
    bad = (f <= 0) | ~np.isfinite(f) | (e <= 0) | (m & (1 | 2 | 4 | 8 | 16 | 32 | 4096 | 8192)).astype(bool)
    return w, f, e, bad
def norm(w, f, bad, lo, hi):
    s = (w > lo) & (w < hi); x = (w[s] - w[s].mean())/(hi - lo); y = f[s]; ok = ~bad[s] & np.isfinite(y)
    for _ in range(12):
        c = np.polyfit(x[ok], y[ok], 5); r = y - np.polyval(c, x); sig = np.std(r[ok])
        ok = ok & (r > -0.5*sig)
    return s, y/np.polyval(c, x)
def bf_chip(t, tm, m=40, keep=None):
    n = len(t); A = np.zeros((n - 2*m, 2*m + 1))
    for j in range(2*m + 1): A[:, j] = 1 - tm[j:n - 2*m + j]
    b = 1 - t[m:n - m]
    return A, b
def solve(As, bs, k):
    A = np.vstack(As); b = np.concatenate(bs)
    U, S, Vt = np.linalg.svd(A, full_matrices=False)
    x = Vt[:k].T @ ((U[:, :k].T @ b)/S[:k])
    return x[::-1]
def rotk(v, vsini, u):
    x = v/vsini; k = np.where(np.abs(x) < 1, 2*(1 - u)*np.sqrt(np.clip(1 - x**2, 0, None)) + 0.5*np.pi*u*(1 - x**2), 0)
    return k
def fit_bf(vel, bf, u, smooth):
    fine = np.arange(-200, 200.01, 0.25)
    def model(p):
        a, v0, vs, c0 = p; k = rotk(fine - v0, vs, u); k = k/max(k.sum()*0.25, 1e-9)
        kk = gaussian_filter1d(k, smooth*DV/0.25)
        return a*np.interp(vel, fine, kk) + c0
    sel = np.abs(vel) < 90
    r = least_squares(lambda p: (model(p) - bf)[sel], [bf.max()*40, 0, 20, 0], bounds=([0, -30, 3, -1], [np.inf, 30, 80, 1]))
    return r.x, model(r.x)
def design(w0, f0, b0, w1, f1, b1):
    As, bs = [], []
    for lo, hi in CHIPS:
        s, t = norm(w0, f0, b0, lo, hi); s1, tm = norm(w1, f1, b1, lo, hi)
        badc = b0[s] | b1[s1]; t = np.where(badc, 1, t); tm = np.where(badc, 1, tm)
        A, b = bf_chip(t, tm); good = ~badc[40:-40]
        As.append(A[good]); bs.append(b[good])
    return As, bs
if __name__ != '__main__': raise SystemExit
w0, f0, e0, b0 = load(os.path.join(DATA, 'apStar-dr17-%s.fits' % TARGET))
temps = sorted(p for p in glob.glob(os.path.join(DATA, 'apStar-dr17-2M*.fits')) if TARGET not in p)
out = []
for tp in temps:
    try:
        w1, f1, e1, b1 = load(tp)
    except Exception as ex:
        print('skip', os.path.basename(tp), ex); continue
    As, bs = [], []
    for lo, hi in CHIPS:
        s, t = norm(w0, f0, b0, lo, hi); s1, tm = norm(w1, f1, b1, lo, hi)
        badc = b0[s] | b1[s1]; t = np.where(badc, 1, t); tm = np.where(badc, 1, tm)
        A, b = bf_chip(t, tm); good = ~badc[40:-40]
        As.append(A[good]); bs.append(b[good])
    vel = (np.arange(81) - 40)*DV
    res = {}
    for k in (25, 40, 60):
        bf = gaussian_filter1d(solve(As, bs, k), 1.5)
        for u in (0.3, 0.45, 0.6):
            p, mod = fit_bf(vel, bf, u, 1.5); res[(k, u)] = p
    name = os.path.basename(tp)[12:-5]
    vs = np.array([p[2] for p in res.values()])
    print(f'{name}: v sin i {res[(40, 0.45)][2]:.1f} km/s (u 0.45, 40 singular values), range over k and u {vs.min():.1f}-{vs.max():.1f}; centre {res[(40, 0.45)][1]:+.1f} km/s')
    out.append((name, res[(40, 0.45)][2], vs.min(), vs.max()))
    bf40 = gaussian_filter1d(solve(As, bs, 40), 1.5)
    np.savetxt(f'bf-{name}.csv', np.c_[vel, bf40, fit_bf(vel, bf40, 0.45, 1.5)[1]], delimiter=',', fmt='%.5f', header='v_kms,bf,rot_fit', comments='')
v = np.array([o[1] for o in out])
print(f'\nacross {len(v)} templates: v sin i {np.median(v):.1f} km/s (median), spread {v.min():.1f}-{v.max():.1f}; all knobs {min(o[2] for o in out):.1f}-{max(o[3] for o in out):.1f}')
print('Roche model synchronous prediction (run 90): 19.9 km/s at q 4.66; CCF-width estimate (run 91): 23-24 km/s')

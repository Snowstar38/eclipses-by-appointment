"""Injection-recovery for bf.py: broaden one template giant by a known v sin i (rotation kernel, u 0.45), add
Gaussian noise at the target's per-pixel error, and recover v sin i with every other template, as bf.py does."""
import glob, os, sys, numpy as np
from scipy.ndimage import gaussian_filter1d
sys.argv = sys.argv[:1]
import importlib.util
spec = importlib.util.spec_from_file_location('bfm', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bf.py'))
bfm = importlib.util.module_from_spec(spec)
try: spec.loader.exec_module(bfm)
except SystemExit: pass
DATA = bfm.DATA; DV = bfm.DV
w0, f0, e0, b0 = bfm.load(os.path.join(DATA, 'apStar-dr17-%s.fits' % bfm.TARGET))
snr_t = np.nanmedian(f0[~b0]/e0[~b0])
def broaden(f, vsini, u=0.45, up=8):
    n = f.size; x = np.arange(n*up)/up; fu = np.interp(x, np.arange(n), f)
    v = (np.arange(-int(vsini/DV*up) - 2, int(vsini/DV*up) + 3))*DV/up
    k = bfm.rotk(v, vsini, u); k /= k.sum()
    return np.convolve(fu, k, mode='same')[::up]
temps = []
for p in sorted(glob.glob(os.path.join(DATA, 'apStar-dr17-2M*.fits'))):
    if bfm.TARGET in p: continue
    try: temps.append((os.path.basename(p)[12:-5], bfm.load(p)))
    except Exception: pass
rng = np.random.default_rng(1)
print(f'target median S/N per pixel {snr_t:.0f}; {len(temps)} templates')
for inj in (15.0, 20.0, 24.0):
    rec = []
    for i, (ni, (wi, fi, ei, bi)) in enumerate(temps):
        fb = broaden(np.where(bi, np.nanmedian(fi[~bi]), fi), inj)
        fb = fb + rng.normal(0, 1, fb.size)*fb/snr_t
        for j, (nj, (wj, fj, ej, bj)) in enumerate(temps):
            if i == j: continue
            As, bs = bfm.design(wi, fb, bi, wj, fj, bj)
            bf = gaussian_filter1d(bfm.solve(As, bs, 40), 1.5)
            p, _ = bfm.fit_bf((np.arange(81) - 40)*DV, bf, 0.45, 1.5); rec.append(p[2])
    rec = np.array(rec)
    print(f'injected {inj:.1f} km/s: recovered median {np.median(rec):.2f}, range {rec.min():.2f}-{rec.max():.2f} over {rec.size} template pairs')

"""A108 (TIC 239649487): the delta Scuti pulsation, which star it belongs to, how much of the light that star gives,
the out-of-eclipse double wave, and the pulsation's orbital time delay.
Light curves: TESS-SPOC s56 and QLP s56/s83 FFI light curves from MAST's public AWS bucket (stpubdata, no MAST API
needed), cached in ~/.cache/eba-tess. Writes masses/a108-cleaned-binned.csv (pulsation removed, 300 phase bins) for
a108_roche.py. Needs numpy, scipy, astropy. Run from the repository root."""
import os, urllib.request, numpy as np
from astropy.io import fits
from astropy.timeseries import LombScargle
from scipy.optimize import least_squares, minimize_scalar

P, T0, C = 6.4161826, 3233.51625, 86400.0          # host-table ephemeris (BTJD); seconds per day
S3 = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/'
LC = {'s56 TESS-SPOC': 'tess-spoc/s0056/target/0000/0002/3964/9487/hlsp_tess-spoc_tess_phot_0000000239649487-s0056_tess_v1_lc.fits',
      's56 QLP': 'qlp/s0056/0000/0002/3964/9487/hlsp_qlp_tess_ffi_s0056-0000000239649487_tess_v01_llc.fits',
      's83 QLP': 'qlp/s0083/0000/0002/3964/9487/hlsp_qlp_tess_ffi_s0083-0000000239649487_tess_v01_llc.fits'}
CACHE = os.path.expanduser('~/.cache/eba-tess')
NB = 200


def load(key):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, key.split('/')[-1])
    if not os.path.exists(f):
        urllib.request.urlretrieve(S3 + key, f)
    d = fits.open(f)[1].data
    col = 'SAP_FLUX' if 'qlp' in key else 'PDCSAP_FLUX'   # QLP SAP keeps the orbital signal; KSPSAP is detrended
    t, fl = d['TIME'], d[col]
    m = np.isfinite(t) & np.isfinite(fl) & (d['QUALITY'] == 0)
    t, fl = t[m], np.array(fl[m], float)
    seg = np.cumsum(np.r_[0, np.diff(t) > 1.0])           # one segment per TESS orbit
    for s in np.unique(seg):
        fl[seg == s] /= np.median(fl[seg == s])
    return t, fl, seg


def phase(t):
    return ((t - T0) / P) % 1


def template(t, y):
    """Orbital light curve as a median in NB phase bins, interpolated back to each point."""
    ph = phase(t); b = np.floor(ph * NB).astype(int)
    tm = np.array([np.median(y[b == i]) if (b == i).any() else np.nan for i in range(NB)])
    x = (np.arange(NB) + 0.5) / NB; ok = np.isfinite(tm)
    return np.interp(ph, np.r_[x[ok] - 1, x[ok], x[ok] + 1], np.tile(tm[ok], 3))


def sines(t, fr, seg, shift=0.0):
    tt = t - shift - 3500.0
    cols = [g(2 * np.pi * f * tt) for f in fr for g in (np.cos, np.sin)] + [(seg == s).astype(float) for s in np.unique(seg)]
    return np.vstack(cols).T


def linfit(t, r, fr, seg):
    A = sines(t, fr, seg); c, *_ = np.linalg.lstsq(A, r, rcond=None)
    return c, r - A @ c


def pulsation(t, c, fr, shift=0.0):
    tt = t - shift - 3500.0
    return sum(c[2 * i] * np.cos(2 * np.pi * f * tt) + c[2 * i + 1] * np.sin(2 * np.pi * f * tt) for i, f in enumerate(fr))


def prewhiten(t, fl, seg, nf=8):
    """Alternate an orbital template and a sum of nf sinusoids (frequencies found one at a time)."""
    puls = np.zeros_like(fl)
    for _ in range(5):
        r = fl - template(t, fl - puls); fr = []; rr = r.copy()
        for _k in range(nf):
            f, pw = LombScargle(t, rr).autopower(minimum_frequency=0.5, maximum_frequency=40, samples_per_peak=20)
            fr.append(f[np.argmax(pw)]); c, rr = linfit(t, r, fr, seg)
        puls = pulsation(t, c, fr)
    fr = least_squares(lambda f: linfit(t, r, f, seg)[1], fr, diff_step=1e-8).x
    c, rr = linfit(t, r, fr, seg)
    return fr, c, r, rr


def delays(t, y, c, fr, sig, ph, edges):
    """Best common time shift of the pulsation model inside each group of points."""
    out = []
    for lo, hi in edges:
        m = (ph >= lo) & (ph < hi) if hi <= 1 else (t >= lo) & (t < hi)
        if m.sum() < 60:
            continue
        g = lambda d: np.sum((y[m] - pulsation(t[m], c, fr, d / C)) ** 2)
        grid = np.linspace(-150, 150, 301); d0 = grid[np.argmin([g(v) for v in grid])]
        d = minimize_scalar(g, bracket=(d0 - 2, d0, d0 + 2)).x
        e = np.sqrt(2 * sig ** 2 / ((g(d + 1) - 2 * g(d) + g(d - 1))))
        out.append((t[m].mean(), ph[m].mean(), d, e))
    return np.array(out)


def orbit_delay(rows):
    x, d, e = rows[:, 1], rows[:, 2], rows[:, 3]
    A = np.vstack([np.ones_like(x), rows[:, 0] - rows[:, 0].mean(), np.cos(2 * np.pi * x), np.sin(2 * np.pi * x)]).T
    W = A / e[:, None]; cc, *_ = np.linalg.lstsq(W, d / e, rcond=None)
    chi = np.sum((d / e - W @ cc) ** 2) / (len(d) - 4); cov = np.linalg.inv(W.T @ W) * max(chi, 1)
    return cc[2], np.sqrt(cov[2, 2]), cc[3], np.sqrt(cov[3, 3]), chi


def analyse(name, key, inject=0.0):
    t, fl, seg = load(key); ph = phase(t); phc = (ph + 0.25) % 1 - 0.25
    oot = (ph > 0.07) & (ph < 0.93) & (np.abs(ph - 0.5) > 0.07)
    fr0, c0, r0, _ = prewhiten(t, fl, seg)
    if inject:   # replace the pulsation by a copy delayed by inject x cos(2 pi phase) seconds
        fl = fl - pulsation(t, c0[:2 * len(fr0)], fr0) + pulsation(t, c0[:2 * len(fr0)], fr0, inject * np.cos(2 * np.pi * ph) / C)
    r = fl - template(t, fl - pulsation(t, c0[:2 * len(fr0)], fr0))
    fr = least_squares(lambda f: linfit(t[oot], r[oot], f, seg[oot])[1], fr0, diff_step=1e-8).x
    c, res = linfit(t[oot], r[oot], fr, seg[oot]); nf = len(fr); pc = c[:2 * nf]; sig = res.std()
    off = dict(zip(np.unique(seg[oot]), c[2 * nf:]))
    y = r - np.array([off.get(s, 0.0) for s in seg])
    edges = [(a, a + 0.5) for a in np.arange(t.min(), t.max(), 0.5)]
    dl = orbit_delay(delays(t[oot], y[oot], pc, fr, sig, ph[oot], [(a + 1e6, b + 1e6) for a, b in []] or edges))
    if inject:
        return dl
    pm = pulsation(t, pc, fr); clean = fl - pm
    w = 2 * np.pi * ph
    H = lambda w: np.vstack([np.ones_like(w)] + [g(k * w) for k in (1, 2, 3, 4) for g in (np.cos, np.sin)]).T
    hc, *_ = np.linalg.lstsq(H(w[oot]), clean[oot], rcond=None); base = H(w) @ hc
    amp = [np.hypot(pc[2 * i], pc[2 * i + 1]) for i in range(nf)]
    print(f'== {name}: {len(t)} points, residual rms {1e3 * sig:.2f} ppt')
    print('   frequencies (c/d) and semi-amplitudes (ppt): ' + ', '.join(f'{f:.4f}/{1e3 * a:.1f}' for f, a in sorted(zip(fr, amp), key=lambda z: -z[1])))
    print(f'   out-of-eclipse orbital harmonics, pulsation removed (ppt): cos 2phi {1e3 * hc[3]:+.1f}, sin 2phi {1e3 * hc[4]:+.1f}, '
          f'cos phi {1e3 * hc[1]:+.1f}, sin phi {1e3 * hc[2]:+.1f}; quadrature {H(np.array([np.pi / 2]))[0] @ hc:.4f}, conjunction {H(np.array([0.0]))[0] @ hc:.4f}')
    print('   pulsation amplitude (absolute flux) relative to out of eclipse, and the pulsator flux it implies:')
    for lab, m in [('primary |phase| < 0.015', np.abs(phc) < 0.015), ('primary 0.015-0.03', (np.abs(phc) >= 0.015) & (np.abs(phc) < 0.03)),
                   ('secondary |phase - 0.5| < 0.03', np.abs(phc - 0.5) < 0.03)]:
        A = np.vstack([pm[m], np.ones(m.sum())]).T; cc, *_ = np.linalg.lstsq(A, r[m], rcond=None)
        e = (r[m] - A @ cc).std() / np.sqrt(np.sum((pm[m] - pm[m].mean()) ** 2)); blk = 1 - cc[0]; loss = np.mean(base[m] - clean[m])
        tail = f'; flux lost {loss:.3f} -> pulsator flux {loss / blk:.2f} +- {loss / blk * e / blk:.2f} of the median' if blk > 0.05 else ''
        print(f'     {lab:31s} x {cc[0]:.3f} +- {e:.3f}{tail}')
    q4 = [(0.07, 0.18), (0.18, 0.32), (0.32, 0.43), (0.57, 0.68), (0.68, 0.82), (0.82, 0.93)]
    sc = []
    for lo, hi in q4:
        m = oot & (ph >= lo) & (ph < hi); A = np.vstack([pm[m], np.ones(m.sum())]).T; cc, *_ = np.linalg.lstsq(A, r[m], rcond=None); sc.append(cc[0])
    print('   pulsation amplitude by orbital phase, out of eclipse (0.07-0.18, 0.18-0.32, 0.32-0.43, 0.57-0.68, 0.68-0.82, 0.82-0.93): ' + ' '.join(f'{s:.3f}' for s in sc))
    print(f'   pulsation time delay from 0.5-d chunks: {dl[0]:+.1f} +- {dl[1]:.1f} s x cos(2 pi phase), {dl[2]:+.1f} +- {dl[3]:.1f} s x sin (chi2/dof {dl[4]:.1f}, errors scaled)')
    return clean, t, dl


if __name__ == '__main__':
    a = 18.0 * 6.957e8 / 2.998e8
    print(f"Gaia SB2: K = 30.9 and 111.3 km/s, so the light-travel delay of a star eclipsed at phase 0 is +{a * 30.9 / 142.2:.1f} s (K = 30.9) or +{a * 111.3 / 142.2:.1f} s (K = 111.3) x cos(2 pi phase), divided by sin i")
    keep = {}
    for name, key in LC.items():
        keep[name] = analyse(name, key)
    for amp in (9.1, 32.7):
        dl = analyse('s56 TESS-SPOC', LC['s56 TESS-SPOC'], inject=amp)
        print(f'injection, s56 TESS-SPOC: +{amp} s x cos added to the pulsation; measured {dl[0]:+.1f} +- {dl[1]:.1f} s x cos')
    w = [keep['s56 TESS-SPOC'][2], keep['s83 QLP'][2]]
    m = (w[0][0] / w[0][1] ** 2 + w[1][0] / w[1][1] ** 2) / (1 / w[0][1] ** 2 + 1 / w[1][1] ** 2); e = (1 / w[0][1] ** 2 + 1 / w[1][1] ** 2) ** -0.5
    print(f's56 TESS-SPOC and s83 QLP together: {m:+.1f} +- {e:.1f} s x cos')
    rows = []
    for name in ('s56 TESS-SPOC', 's83 QLP'):
        clean, t, _ = keep[name]; ph = phase(t); b = np.floor(ph * 300).astype(int)
        for i in range(300):
            s = clean[b == i]; rows.append((name, (i + 0.5) / 300, s.mean(), s.std() / np.sqrt(len(s)), len(s)))
    import pandas as pd
    pd.DataFrame(rows, columns=['light_curve', 'phase', 'flux', 'flux_err', 'n']).to_csv('reviews/duet-findings/masses/a108-cleaned-binned.csv', index=False, float_format='%.6f')

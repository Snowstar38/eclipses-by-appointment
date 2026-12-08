"""T097 (TIC 29510249): eclipse times on QLP light curves, one ephemeris for both eclipses, a test of Gaia DR4's
eclipsing-binary period, and a grazing two-star model.

Light: QLP SAP flux (quality 0) from the public bucket, sectors 8, 9, 35, 36, 89 (QLP ends at sector 98; the sector 110
deep eclipse comes from plausible_ffi_events.py, BTJD 4363.920 +- 0.010). Each event: a symmetric trapezoid on a linear
baseline (sector 36's shallow eclipse is cut by the sector's end, so it is fitted with sector 89's shape held and only its
time and a linear baseline free). Ephemeris: weighted least squares for T0, P and the shallow eclipse's offset.
Gaia DR4 vari_eclipsing_binary (house query, solution 375733909536726933): frequency 0.026122427571 /d, reference time
2739.0891831500476 (BJD - 2455197.5), primary at phase 0.87682104 (depth 1.43 mag, Gaussian sigma 0.000489 in phase),
secondary at 0.7532846 (0.0172 mag); its predicted eclipses are read where QLP covers them.
Model (`model`): eclipses of two limb-darkened discs on a circular orbit at the ephemeris's period, the smaller-or-larger
companion free (a/R1, k = R2/R1, b, surface-brightness ratio J, one time shift), least squares on the four QLP events.

Run from the repository root: python3 reviews/duet-findings/yield/t097_events.py [model]
Needs numpy, scipy, astropy, tess-point. Writes t097-events-output.txt (and t097-model-output.txt)."""
import os, sys, urllib.request, numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = 'reviews/duet-findings/yield/'
TIC, RA, DEC = 29510249, 133.15746250710362, -44.56611433950859
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-t097'); os.makedirs(LCD, exist_ok=True)
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def light():
    o = s2p(TIC, RA, DEC); T, Y, S = [], [], []
    for s in sorted(set(int(x) for x in o[3])):
        if s > 98: continue
        t = f'{TIC:016d}'; f = f'{LCD}/{TIC}_s{s}.fits'
        u = f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
        if not os.path.exists(f):
            try: urllib.request.urlretrieve(u, f)
            except Exception: continue
        d = fits.open(f)[1].data
        m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['SAP_FLUX'] > 0) & (d['QUALITY'] == 0)
        T.append(d['TIME'][m]); Y.append(d['SAP_FLUX'][m]/np.nanmedian(d['SAP_FLUX'][m])); S.append(np.full(m.sum(), s))
    return np.concatenate(T).astype(float), np.concatenate(Y).astype(float), np.concatenate(S)


def trap(x, tc, d, T14, Ti):
    a = np.abs(x - tc); f = np.zeros_like(x); f[a <= T14/2 - Ti] = d
    g = (a > T14/2 - Ti) & (a < T14/2); f[g] = d*(T14/2 - a[g])/Ti
    return 1 - f


def fit(fun, p0, n):
    r = least_squares(fun, p0); s2 = np.sum(r.fun**2)/(n - len(p0))
    return r.x, np.sqrt(np.diag(np.linalg.inv(r.jac.T @ r.jac)*s2)), np.std(r.fun)


def events(t, y, s):
    ev = {}
    for sec, c in ((9, 1559.42), (35, 2275.46), (89, 3737.37)):
        m = (s == sec) & (np.abs(t - c) < 4.5); tt, yy = t[m], y[m]; oot = np.abs(tt - c) > 1.0
        yy = yy/np.polyval(np.polyfit(tt[oot] - c, yy[oot], 1), tt - c)
        p, e, rms = fit(lambda p: trap(tt, *p) - yy, [c, 0.1, 1.5, 0.6], len(tt))
        kind = 'shallow' if sec == 89 else 'deep'
        ev[sec] = (kind, p, e)
        P_(f'sector {sec} {kind}: t {p[0]:.4f} +- {e[0]:.4f}, depth {1e3*p[1]:.1f} ppt, T14 {24*p[2]:.1f} h, ingress {24*p[3]:.1f} h, rms {1e3*rms:.2f} ppt')
    sh = ev[89][1]
    m = (s == 36) & (t > 2301.5); tt, yy = t[m], y[m]
    p, e, rms = fit(lambda p: trap(tt, p[0], sh[1], sh[2], sh[3])*(p[1] + p[2]*(tt - 2303)) - yy, [2305.5, 1, 0], len(tt))
    ev[36] = ('shallow', p, e)
    P_(f'sector 36 shallow (ingress only, sector-89 shape held): t {p[0]:.4f} +- {e[0]:.4f}, rms {1e3*rms:.2f} ppt; '
       f'data end at {tt.max():.3f}, last 30-min bin {1e3*(np.median(yy[tt > tt.max() - 0.0625]) - 1):.1f} ppt')
    p2, e2, _ = fit(lambda p: trap(tt, p[0], p[3], sh[2], sh[3])*(p[1] + p[2]*(tt - 2303)) - yy, [2305.5, 1, 0, 0.06], len(tt))
    P_(f'  with its depth free: t {p2[0]:.4f} +- {e2[0]:.4f}, depth {1e3*p2[3]:.1f} +- {1e3*e2[3]:.1f} ppt (sector 89: {1e3*sh[1]:.1f})')
    return ev


def ephemeris(ev):
    D = [(ev[9][1][0], ev[9][2][0], 0), (ev[35][1][0], ev[35][2][0], 0), (4363.920, 0.010, 0),
         (ev[36][1][0], ev[36][2][0], 1), (ev[89][1][0], ev[89][2][0], 1)]
    T0, P0 = 2275.4557, 59.67031
    A, b = [], []
    for t_, e_, k in D:
        n = round((t_ - T0 - k*P0/2)/P0); A.append(np.array([1, n, k])/e_); b.append(t_/e_)
    A, b = np.array(A, float), np.array(b)
    x, *_ = np.linalg.lstsq(A, b, rcond=None); r = b - A @ x; chi2 = float(r @ r); dof = len(D) - 3
    sc = max(1., np.sqrt(chi2/dof)); C = np.linalg.inv(A.T @ A)*sc**2
    P_(f'ephemeris (3 deep, 2 shallow): T0 = BTJD {x[0]:.4f} +- {np.sqrt(C[0,0]):.4f} + {x[1]:.5f} +- {np.sqrt(C[1,1]):.5f} E; '
       f'shallow eclipse {x[2]:.4f} +- {np.sqrt(C[2,2]):.4f} d after (phase {x[2]/x[1]:.5f} +- {np.sqrt(C[2,2])/x[1]:.5f}); '
       f'chi2 {chi2:.1f} for {dof} dof, errors scaled by {sc:.2f}')
    P_(f'  e cos w = {np.pi/2*(x[2]/x[1] - 0.5):+.5f} +- {np.pi/2*np.sqrt(C[2,2])/x[1]:.5f}; residuals (sigma): {" ".join(f"{z:+.1f}" for z in r)}')
    P_(f'  shallow pair alone, 24 cycles: {(ev[89][1][0] - ev[36][1][0])/24:.5f} +- {np.hypot(ev[89][2][0], ev[36][2][0])/24:.5f} d; '
       f'Gaia DR3 SB1 59.6703 +- 0.0102, DR4 SB1 59.6755 +- 0.0043 d')
    return x


def gaia_eb(t, y, s):
    f = 0.026122427571414496; P = 1/f; Pe = 5.386616e-7/f**2; ref = 2739.0891831500476 + 2455197.5 - 2457000
    P_(f'Gaia DR4 eclipsing-binary solution: P {P:.5f} +- {Pe:.5f} d (frequency_rv_consistency_flag 0)')
    for name, ph in (('primary (1.43 mag)', 0.87682104), ('secondary (0.017 mag)', 0.7532846)):
        t0 = ref + ph*P
        for k in range(int((t.min() - t0)/P) - 1, int((t.max() - t0)/P) + 2):
            c = t0 + k*P; w = max(0.3, 3*abs(k)*Pe); m = np.abs(t - c) < w
            if m.sum() == 0: continue
            oot = (np.abs(t - c) > 1) & (np.abs(t - c) < 3)
            P_(f'  {name} predicted BTJD {c:.3f} +- {abs(k)*Pe:.3f} (sector {s[m][0]}): {m.sum()} points within +-{w:.2f} d, '
               f'median {1e3*(np.median(y[m]) - 1):+.1f} ppt, lowest {1e3*(y[m].min() - 1):+.1f} ppt; nearby median {1e3*(np.median(y[oot]) - 1):+.1f}, '
               f'sd {1e3*np.std(y[oot]):.1f} ppt' + ('; at the sector end, on the ingress of the TESS shallow eclipse' if s[m][0] == 36 else ''))


# --- grazing model ---
NR = 300; RR = (np.arange(NR) + 0.5)/NR
def W(u1, u2):
    mu = np.sqrt(1 - RR**2); w = (1 - u1*(1 - mu) - u2*(1 - mu)**2)*2*np.pi*RR/NR; return w/w.sum()
W1, W2 = W(0.45, 0.20), W(0.40, 0.22)
def blocked(d, r, w):
    d = np.atleast_1d(d)[:, None]; x = RR[None, :]
    with np.errstate(invalid='ignore', divide='ignore'): c = (x**2 + d**2 - r**2)/(2*x*d)
    fr = np.where(c <= -1, 1., np.where(c >= 1, 0., np.arccos(np.clip(c, -1, 1))/np.pi))
    return (fr*w[None, :]).sum(1)
def flux(tt, p, P, T0, ph0):
    aR, k, b, J, dt = p
    ph = ((tt - T0 - dt)/P - ph0 + 0.5) % 1 - 0.5
    d = np.hypot(aR*np.sin(2*np.pi*ph), b); L2 = k**2*J
    f = 1 - blocked(d, k, W1) + L2 if ph0 == 0 else 1 + L2*(1 - blocked(d/k, 1/k, W2))
    return f/(1 + L2)


def model(t, y, s, x):
    T0, P, off = x; ph2 = off/P; ev = []
    for sec, c, ph0 in ((35, T0, 0), (9, T0 - 12*P, 0), (89, T0 + 24*P + off, ph2), (36, T0 + off, ph2)):
        m = (s == sec) & (np.abs(t - c) < 3); tt, yy = t[m], y[m]; oot = np.abs(tt - c) > 0.95
        yy = yy/np.polyval(np.polyfit(tt[oot] - c, yy[oot], 1 if oot.sum() > 30 else 0), tt - c)
        ev.append((tt, yy, ph0, 1/np.std(yy[oot])))
    res = lambda p: np.concatenate([(flux(tt, p, P, T0, ph0) - yy)*wt for tt, yy, ph0, wt in ev])
    out = []
    for k0 in (0.5, 0.8, 1.0, 1.3):
        for b0 in (0.3, 0.7, 1.0):
            r = least_squares(res, [12, k0, b0, 0.3, 0.], bounds=([3, 0.1, 0, 0.01, -0.05], [40, 3, 2.5, 3, 0.05]),
                              x_scale=[1, .1, .1, .1, .01], diff_step=1e-4)
            out.append((2*r.cost, r.x))
            P_(f'start k {k0} b {b0}: a/R1 {r.x[0]:.2f}, k {r.x[1]:.3f}, b {r.x[2]:.3f}, J {r.x[3]:.4f}, chi2 {2*r.cost:.1f}')
    n = sum(len(e[0]) for e in ev); out.sort(key=lambda z: z[0])
    P_(f'best chi2 {out[0][0]:.1f} for {n} points; minima within chi2 + 1000 of it: J {min(z[1][3] for z in out if z[0] < out[0][0] + 1000):.3f}-'
       f'{max(z[1][3] for z in out if z[0] < out[0][0] + 1000):.3f}, k {min(z[1][1] for z in out if z[0] < out[0][0] + 1000):.2f}-'
       f'{max(z[1][1] for z in out if z[0] < out[0][0] + 1000):.2f}, b {min(z[1][2] for z in out if z[0] < out[0][0] + 1000):.2f}-'
       f'{max(z[1][2] for z in out if z[0] < out[0][0] + 1000):.2f} (in units of the deep-eclipsed star)')


if __name__ == '__main__':
    t, y, s = light()
    ev = events(t, y, s); x = ephemeris(ev); gaia_eb(t, y, s)
    if sys.argv[1:] == ['model']:
        OUT.clear(); model(t, y, s, x); open(HERE + 't097-model-output.txt', 'w').write('\n'.join(OUT) + '\n')
    else:
        open(HERE + 't097-events-output.txt', 'w').write('\n'.join(OUT) + '\n')

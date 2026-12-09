"""Two of the orbit-coherent sweep's leads, TIC 209577030 and TIC 412108761, eclipse at both of Gaia's conjunctions.

Light: FFI-cube aperture photometry with the cube's systematics regressed out (ffi_decorrelated.lc: five principal
components of the cutout's pixels 5 px or more from the star, fitted per sector with a quadratic and harmonics 1-2 of
Gaia's period), every eclipse masked (+-(T14/2 + 0.4 d)) in that fit. Each event: a symmetric trapezoid on a linear
baseline over +-3 d of the eye-read centre (EV below). Events cut by a gap or a sector edge are fitted with T14 and
ingress fixed at the mean of that kind's full events. Pixels: as q080_ffi.pixels (depth map over the flat bottom
against the scaled out-of-eclipse image; depth-map centroid against the star's, 21"/px). Ephemeris: one period for
both kinds, the second kind's offset free, errors scaled to chi2/dof when above 1.

Run from the repository root: python3 reviews/duet-findings/yield/coherent_two_eclipsers.py [TIC]
Needs numpy, scipy, pandas, astropy, tess-point; network (FFI cube byte ranges). Writes
coherent-two-eclipsers-output.txt (and coherent-two-eclipsers-TIC.png in $TMPDIR)."""
import os, importlib.util, sys, warnings, datetime
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    a = sys.argv; sys.argv = a[:1]; spec.loader.exec_module(m); sys.argv = a; return m


fd = _mod('fd', HERE + 'ffi_decorrelated.py'); q8 = _mod('q8', HERE + 'q080_ffi.py')
# eye-read centres from lead_ffi_look.py: (sector, kind, centre, 'full' or 'cut')
EV = {209577030: [(14, 'B', 1702.86, 'cut'), (41, 'A', 2428.07, 'full'), (41, 'B', 2446.60, 'cut'), (54, 'B', 2781.29, 'full')],
      412108761: [(38, 'A', 2340.15, 'full'), (65, 'B', 3085.98, 'full'), (99, 'A', 4071.38, 'full'), (101, 'B', 4100.85, 'cut'),
                  (102, 'A', 4130.95, 'full')]}
# weaker dips read by eye in the other leads (lead_ffi_look.py), fitted the same way as a check
CHECK = {460403144: [(36, 'B', 2293.9, 'full'), (64, 'B', 3054.6, 'full'), (90, 'B', 3753.95, 'full'), (90, 'A', 3767.6, 'full')],
         46999546: [(62, 'B', 2991.4, 'full'), (89, 'B', 3731.9, 'full')],
         388931770: [(23, 'A', 1934.5, 'full'), (91, 'B', 3789.0, 'full')]}
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)


def btjd_utc(t): return (datetime.datetime(2000, 1, 1, 12) + datetime.timedelta(days=t + 2457000 - 2451545.0)).strftime('%Y-%m-%d %H:%M')


def fit_event(t, R, c, fix=None):
    k = np.abs(t - c) < 3; tt, yy = t[k], R[k]
    if fix is None:
        fun = lambda p: q8.trap(tt, *p[:4]) + p[4] + p[5]*(tt - c) - yy
        p0 = [c, 0.01, 2.0, 0.2, 0, 0]; lo = [c - 1, 0, 0.8, 0.02, -.05, -.05]; hi = [c + 1, .1, 3.5, 1.0, .05, .05]
    else:
        T14, Ti = fix
        fun = lambda p: q8.trap(tt, p[0], p[1], T14, Ti) + p[2] + p[3]*(tt - c) - yy
        p0 = [c, 0.01, 0, 0]; lo = [c - 1, 0, -.05, -.05]; hi = [c + 1, .1, .05, .05]
    sol = least_squares(fun, p0, bounds=(lo, hi))
    s2 = np.sum(sol.fun**2)/(len(tt) - len(p0)); C = np.linalg.pinv(sol.jac.T @ sol.jac)*s2; e = np.sqrt(np.diag(C))
    rms = np.sqrt(s2)
    if fix is None: return dict(tc=sol.x[0], etc=e[0], d=sol.x[1], ed=e[1], T14=sol.x[2], eT=e[2], Ti=sol.x[3], rms=rms, n=len(tt))
    return dict(tc=sol.x[0], etc=e[0], d=sol.x[1], ed=e[1], T14=fix[0], eT=np.nan, Ti=fix[1], rms=rms, n=len(tt))


def star(tic):
    g = pd.read_csv(fd.slt.ROWS).set_index('tic').loc[tic]
    if isinstance(g, pd.DataFrame): g = g.iloc[0]
    P = float(g.period); cen = fd.slt.centres(g)
    P_(f'TIC {tic} (Gaia DR3 {int(g.source_id)}; SB1, P {P:.4f} +- {g.period_error:.4f} d, e {g.eccentricity:.3f} +- {g.eccentricity_error:.3f}, '
       f'omega {g.arg_periastron:.1f}, K1 {g.semi_amplitude_primary:.2f} km/s, significance {g.significance:.0f}; G {g.phot_g_mean_mag:.2f}, BP-RP {g.bp_rp:.2f})')
    P_(f'  Gaia conjunctions (main-search convention): A {cen["A"]:.3f}, B {cen["B"]:.3f} + n P')
    o = s2p(tic, g.ra, g.dec); geo = {int(s): (int(cam), int(ccd), float(col), float(row)) for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7])}
    evs = {**EV, **CHECK}[tic]; light = {}
    for s in sorted(set(e[0] for e in evs)):
        z = fd.lc(tic, s, *geo[s], None)
        t, y, pcs = z; ph = 2*np.pi*t/P; m = np.ones(len(t), bool)
        for e in evs: m &= np.abs(t - e[2]) > 1.5
        for kc in ('A', 'B'):    # also keep other covered conjunctions out of the fit
            n = np.round((t - cen[kc])/P)
            for nn in np.unique(n): m &= np.abs(t - (cen[kc] + nn*P)) > 2.5
        H = np.vstack([np.ones_like(t), t - t.mean(), (t - t.mean())**2] + [f(j*ph) for j in (1, 2) for f in (np.cos, np.sin)] + list(pcs)).T
        cf, *_ = np.linalg.lstsq(H[m], y[m], rcond=None); light[s] = (t, y - H @ cf, pcs, np.std((y - H @ cf)[m]))
        P_(f'  sector {s}: out-of-eclipse rms {1e3*light[s][3]:.2f} ppt per 30 min')
    fits = {}
    for s, k, c, mode in evs:
        if mode == 'full':
            t, R, pcs, _ = light[s]; fits[(s, k, c)] = fit_event(t, R, c)
    shape = {}
    for k in ('A', 'B'):
        f_ = [v for (s, kk, c), v in fits.items() if kk == k]
        if f_: shape[k] = (np.mean([v['T14'] for v in f_]), np.mean([v['Ti'] for v in f_]))
    for s, k, c, mode in evs:
        if mode == 'cut':
            t, R, pcs, _ = light[s]; fits[(s, k, c)] = fit_event(t, R, c, fix=shape[k])
    rows = []
    for s, k, c, mode in evs:
        v = fits[(s, k, c)]; t, R, pcs, _ = light[s]
        try: pix = q8.pixels(tic, s, *geo[s], t, pcs, v['tc'], v['T14'], v['Ti'])
        except Exception as ex: pix = f'pixels: failed ({ex.__class__.__name__})'
        nC = np.round((v['tc'] - cen[k])/P); off = v['tc'] - (cen[k] + nC*P)
        P_(f'  s{s} {k} ({mode}): centre {v["tc"]:.3f} +- {v["etc"]:.3f}, {off:+.2f} d from Gaia; depth {1e3*v["d"]:.1f} +- {1e3*v["ed"]:.1f} ppt, '
           f'T14 {24*v["T14"]:.1f} h, ingress {24*v["Ti"]:.1f} h{" (fixed)" if mode == "cut" else ""}; {pix}')
        rows.append((s, k, v['tc'], max(v['etc'], 0.003), v['d'], mode))
    # ephemeris
    if len(set(r[1] for r in rows)) < 2 or len(rows) < 3:
        P_('  (too few events of both kinds for a joint ephemeris)'); plot(tic, light, fits, evs); return
    T = np.array([r[2] for r in rows]); E = np.array([r[3] for r in rows]); K = np.array([1 if r[1] == 'B' else 0 for r in rows])
    deep = 'B' if np.mean([r[4] for r in rows if r[1] == 'B']) > np.mean([r[4] for r in rows if r[1] == 'A']) else 'A'
    t0 = T[K == (1 if deep == 'B' else 0)][0]; Kd = (K == (1 if deep == 'B' else 0)).astype(int); Ko = 1 - Kd
    N = np.round((T - t0 - Ko*P/2)/P)
    A = np.vstack([np.ones_like(T), N, Ko]).T/E[:, None]; b = T/E
    x, *_ = np.linalg.lstsq(A, b, rcond=None); res = b - A @ x; chi2 = res @ res; dof = len(T) - 3
    C = np.linalg.inv(A.T @ A)*max(1, chi2/max(dof, 1))
    P_(f'  ephemeris: deeper kind ({deep}) T0 {x[0]:.4f} +- {np.sqrt(C[0,0]):.4f} + {x[1]:.5f} +- {np.sqrt(C[1,1]):.5f} E '
       f'({(x[1] - P)/g.period_error:+.1f} sigma from Gaia); the other kind at phase {x[2]/x[1]:.4f} +- {np.sqrt(C[2,2])/x[1]:.4f}; '
       f'chi2 {chi2:.1f} on {dof} dof; residuals (d) {" ".join(f"{z:+.3f}" for z in res*E)}; cycles {" ".join(str(int(n)) for n in N)}')
    for kk, off in ((deep, 0), ('A' if deep == 'B' else 'B', x[2])):
        nxt = [x[0] + off + n*x[1] for n in range(0, 200) if x[0] + off + n*x[1] > 4390][:2]
        P_(f'  next {kk}: ' + ', '.join(f'BTJD {z:.2f} = {btjd_utc(z)} UTC' for z in nxt))
    plot(tic, light, fits, evs)
    return


def plot(tic, light, fits, evs):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, len(evs), figsize=(3.6*len(evs), 3), squeeze=False)
    for a, (s, k, c, mode) in zip(ax[0], evs):
        t, R, _, _ = light[s]; v = fits[(s, k, c)]; w = np.abs(t - v['tc']) < 3
        a.plot(t[w] - v['tc'], R[w]*1e3, '.', ms=2, color='k')
        xx = np.linspace(-3, 3, 600); a.plot(xx, q8.trap(xx, 0, v['d'], v['T14'], v['Ti'])*1e3, 'r-', lw=1)
        a.set_title(f's{s} {k} {v["tc"]:.2f}: {1e3*v["d"]:.1f} ppt', fontsize=8); a.tick_params(labelsize=6)
    fig.suptitle(f'TIC {tic}: FFI decorrelated light, days from fitted centre (ppt)', fontsize=9); fig.tight_layout()
    fig.savefig(os.path.join(os.environ.get('TMPDIR', '/tmp'), f'coherent-two-eclipsers-{tic}.png'), dpi=80)


if __name__ == '__main__':
    for tic in ([int(sys.argv[1])] if len(sys.argv) > 1 else list(EV) + list(CHECK)): star(tic)
    if len(sys.argv) == 1: open(HERE + 'coherent-two-eclipsers-output.txt', 'w').write('\n'.join(OUT) + '\n')

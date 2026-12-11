"""Direct eclipse spacing of the faint giants in TESS: each eclipse timed by its own symmetry, not by the ZTF model.

giant_tess.py times each TESS event by sliding the ZTF model's shape within +-max(0.3 d, 0.3 T14) of the ZTF
prediction; where the ZTF model put conjunction A at the wrong phase the slide stops at that bound, and
giant_tess_ecosw.py's e cos w then inherits the ZTF phase. Here every star in giant-tess-ecosw.csv is timed afresh
from QLP SAP light curves (the same sectors as giant-tess-events.csv; 30-min bins):
  1. B events (the conjunction giant_tess.py calls B, from its first B event's fitted time): the duration is the
     trapezoid width (0.5, 1, 1.5 or 2 d) that best fits the events; each event is then timed by a symmetric model,
     a cubic B-spline in |t - tc| (6 or 10 knots over a half-window of 0.8, 1.0 or 1.3 durations) plus an odd
     linear term (the beaming, spot and baseline slope), tc scanned and refined; its time is the median of the six
     fits and its error half their 16-84% spread (at least 3 min). A line through the B times gives T0 and P.
  2. A: a box of the B duration on a local quadratic is stepped over phases 0.15-0.85 in all cycles; the phase of
     the largest summed depth significance is A's, unless that peak is under twice the best value within
     0.45-0.55, when the latter is taken (spots and ramps make small peaks anywhere). Each A event is timed as in
     step 1 (with odd terms of order 1 and 3; twelve fits) and the phase of A is the median over events, error the
     scatter over events / sqrt(n) (or the median spread / sqrt(n) if larger).
  An event is kept when every quarter of the widest window holds at least 5 points.
  e cos w = (pi/2)(phase of B after A - 0.5) to first order, in giant_tess_ecosw.py's convention.
Run from the repository root: python3 reviews/duet-findings/faint-giants/giant_tess_spacing.py
Needs numpy, scipy, pandas, astropy. Writes giant-tess-spacing.csv and giant-tess-spacing-output.txt here.
"""
import os, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.interpolate import BSpline
from scipy.optimize import least_squares, minimize_scalar

HERE = 'reviews/duet-findings/faint-giants/'
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))


def load(tic, s):
    cache = os.path.expanduser(f'~/.cache/eba-tess/tic{tic}'); os.makedirs(cache, exist_ok=True)
    t = f'{tic:016d}'
    k = f'{BUCKET}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    f = os.path.join(cache, k.split('/')[-1])
    if not os.path.exists(f): urllib.request.urlretrieve(k, f)
    d = fits.open(f)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
    t, y = (np.array(d[c][m], float) for c in ('TIME', 'SAP_FLUX'))
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    t, y = (np.bincount(b, v)[ok] / nb[ok] for v in (t, y))
    return t, y / np.median(y) - 1


def design(x, W, nk, odd):
    ax = np.abs(x) / W
    kn = np.r_[[0] * 3, np.linspace(0, 1, nk), [1] * 3]; nb = len(kn) - 4
    cols = [np.nan_to_num(BSpline(kn, np.eye(nb)[i], 3, extrapolate=False)(ax)) for i in range(nb)]
    cols += [(x / W) ** k for k in range(1, odd + 1, 2)]
    return np.array(cols).T


def chi2(tc, t, y, W, nk, odd):
    x = t - tc; m = np.abs(x) < W
    A = design(x[m], W, nk, odd); c, *_ = np.linalg.lstsq(A, y[m], rcond=None)
    r = y[m] - A @ c; return r @ r


def sym_time(t, y, t0, W, nk, odd, search):
    g = np.arange(t0 - search, t0 + search, 0.005)
    i = int(np.argmin([chi2(tc, t, y, W, nk, odd) for tc in g]))
    r = minimize_scalar(lambda tc: chi2(tc, t, y, W, nk, odd), bounds=(g[max(i - 1, 0)], g[min(i + 1, len(g) - 1)]),
                        method='bounded', options=dict(xatol=1e-5))
    x = t - r.x
    cover = min(np.sum((x > a) & (x < b)) for a, b in ((-W, -W / 2), (-W / 2, 0), (0, W / 2), (W / 2, W)))
    return r.x, cover


def timed(t, y, t0, Tw, odds, search):
    res = [sym_time(t, y, t0, W, nk, o, search) for W in (max(0.75 * Tw, 0.4), max(0.9 * Tw, 0.5), max(1.1 * Tw, 0.6)) for nk in (6, 10) for o in odds]
    if min(c for _, c in res) < 5: return None
    tc = np.array([x for x, _ in res]); q16, q50, q84 = np.percentile(tc, [16, 50, 84])
    return q50, (q84 - q16) / 2


def trap(x, tc, d, T, tau):
    ax = np.abs(x - tc); y = np.zeros_like(x); y[ax <= T / 2 - tau] = -d
    g = (ax > T / 2 - tau) & (ax < T / 2); y[g] = -d * (T / 2 - ax[g]) / tau; return y


def trap_fit(t, y, t0, Tg, win):
    """Free trapezoid (centre within win of t0, depth, T14, ingress as a fraction of T14/2) on a quadratic over +-(T14/2 + 1 d)."""
    sel = np.abs(t - t0) < 1.3 * Tg / 2 + win + 1.0; tt, yy = t[sel], y[sel]
    if len(tt) < 40: return None
    best = None
    for tc0 in t0 + np.linspace(-win, win, 7):
        for T in (0.7 * Tg, Tg, 1.3 * Tg):
            r = least_squares(lambda p: yy - np.polyval(p[4:], tt - t0) - trap(tt, p[0], p[1], p[2], p[3] * p[2] / 2),
                              [tc0, 0.02, min(T, 5.9), 0.4, 0, 0, 0],
                              bounds=([t0 - win - 0.05, 0, 0.1, 0.02, -5, -5, -5], [t0 + win + 0.05, 0.5, 6.0, 1.0, 5, 5, 5]))
            if best is None or r.cost < best.cost: best = r
    if best is None: return None
    tc, d, T, f = best.x[:4]; tau = f * T / 2
    full = all(np.any(np.abs(tt - c) < 0.1) for c in (tc - T / 2 - 0.2, tc - T / 2 + tau, tc + T / 2 - tau, tc + T / 2 + 0.2))
    return tc, d, T, full


def cycles(t, T0, P, ph):
    return [k for k in range(int(np.floor((t[0] - T0) / P)) - 1, int(np.ceil((t[-1] - T0) / P)) + 1) if t[0] < T0 + (k + ph) * P < t[-1]]


def scan(L, T0, P, T, phases):
    out = []
    for ph in phases:
        z, n = 0.0, 0
        for t, y in L:
            for k in cycles(t, T0, P, ph):
                tc = T0 + (k + ph) * P
                inn = np.abs(t - tc) < 0.35 * T; o = (np.abs(t - tc) > 0.55 * T) & (np.abs(t - tc) < 0.55 * T + 1.0)
                if inn.sum() < 8 or (t[o] < tc).sum() < 8 or (t[o] > tc).sum() < 8: continue
                p = np.polyfit(t[o] - tc, y[o], 2); res = y[o] - np.polyval(p, t[o] - tc)
                z += np.mean(np.polyval(p, t[inn] - tc) - y[inn]) / (np.std(res) / np.sqrt(inn.sum()) * 3); n += 1
        out.append(z / np.sqrt(n) if n else 0.0)
    return np.array(out)


def main():
    C = pd.read_csv(HERE + 'giant-tess-ecosw.csv'); TIC = pd.read_csv(HERE + 'giant-tess-tic.csv').set_index('source_id')
    EV = pd.read_csv(HERE + 'giant-tess-events.csv')
    rows = []
    only = [int(x) for x in os.environ.get('EBA_TICS', '').split(',') if x]
    for r in C.itertuples():
        if only and int(TIC.loc[r.source_id, 'tic']) not in only: continue
        tic = int(TIC.loc[r.source_id, 'tic']); g = EV[EV.source_id == r.source_id]
        b = g[g.kind == 'B'].iloc[0]; TB = b.t_pred + b.shift_d; P = r.P
        L = [load(tic, int(s)) for s in sorted(set(g.sector))]
        Tg = 0.15 * P ** (1 / 3) * 4
        fitsB = [(k, f) for t, y in L for k in cycles(t, TB, P, 0) for f in [trap_fit(t, y, TB + k * P, Tg, 0.15 * Tg)] if f]
        full = [f[2] for k, f in fitsB if f[3] and f[1] > 0]
        if not full: full = [f[2] for k, f in fitsB if f[1] > 0]   # no event with all four contacts: every fitted one
        if not full: P_(f'TIC {tic}: no B event fitted'); continue
        Tw = float(np.median(full))
        B = []
        for t, y in L:
            for k, f in fitsB:
                if not (t[0] < f[0] < t[-1]): continue
                x = timed(t, y, f[0], Tw, (1,), 0.15 * Tw)
                if x: B.append((k, x[0], max(x[1], 0.002)))
        if not B: P_(f'TIC {tic}: no B event timed'); continue
        k, tb, eb = np.array(B).T
        if len(set(k)) >= 2:
            X = np.c_[np.ones(len(k)), k]; w = 1 / eb ** 2; T0, Pf = np.linalg.solve(X.T @ (X * w[:, None]), X.T @ (w * tb))
            chiB = float(np.sum(w * (tb - T0 - Pf * k) ** 2))
        else: T0, Pf, chiB = tb[0] - k[0] * P, P, np.nan
        phases = np.arange(0.15, 0.8501, 0.002); s = scan(L, T0, Pf, Tw, phases)
        near = (phases > 0.45) & (phases < 0.55)
        phA = phases[np.argmax(s)] if s.max() >= 2 * s[near].max() else phases[near][np.argmax(s[near])]
        A = []
        for t, y in L:
            for kk in cycles(t, T0, Pf, phA):
                f = trap_fit(t, y, T0 + (kk + phA) * Pf, Tw, 0.03 * Pf)
                if not f or f[1] <= 0: continue
                x = timed(t, y, f[0], f[2], (1, 3), 0.15 * f[2])
                if x: A.append(((x[0] - T0) / Pf - kk, x[1] / Pf))
        A = np.array(A)
        if len(A):
            ph = np.median(A[:, 0]); eph = max(np.std(A[:, 0]) / np.sqrt(len(A)) if len(A) > 1 else 0, np.median(A[:, 1]) / np.sqrt(len(A)))
        else: ph = eph = np.nan
        ec = np.pi / 2 * ((1 - ph) % 1 - 0.5); eec = np.pi / 2 * eph
        rows.append(dict(source_id=r.source_id, tic=tic, P_tess=Pf, T0_B=T0, n_B=len(B), chi2_B=chiB, T14_d=Tw, n_A=len(A),
                         phase_A=ph, phase_A_err=eph, ecosw=ec, ecosw_err=eec, ecosw_giant_tess=r.ecosw_tess, ecosw_dr4=r.ecosw_dr4,
                         ecosw_dr4_err=np.pi / 2 * r.phase_B_dr4_err, e_dr4=r.e_dr4, e_dr4_err=r.e_dr4_err))
        P_(f'TIC {tic}: B {len(B)} (T14 {Tw:.2f} d, chi2 {chiB:.1f}), A {len(A)}; phase of A {ph:.4f} +- {eph:.4f}; e cos w {ec:+.4f} +- {eec:.4f} '
           f'(giant_tess_ecosw {r.ecosw_tess:+.4f}; DR4 {r.ecosw_dr4:+.4f})')
    d = pd.DataFrame(rows)
    if only: print(d.to_string()); return
    d['clean'] = np.isfinite(d.ecosw) & ~((d.n_B > 2) & (d.chi2_B / (d.n_B - 2).clip(lower=1) > 50))
    d['pull'] = (d.ecosw - d.ecosw_dr4) / np.hypot(d.ecosw_dr4_err, d.ecosw_err)
    d.to_csv(HERE + 'giant-tess-spacing.csv', index=False)
    ok = d[d.clean]
    P_(); P_(f'clean (A timed, B line chi2/dof under 50): {len(ok)} of {len(d)}; not: ' + ', '.join(f'TIC {t}' for t in d[~d.clean].tic))
    P_(f'median e cos w error {ok.ecosw_err.median():.4f}; against DR4: rms pull {np.sqrt(np.mean(ok.pull ** 2)):.2f}, '
       f'{int((ok.pull.abs() > 2).sum())} beyond 2 sigma ({0.0455 * len(ok):.1f} expected), {int((ok.pull.abs() > 3).sum())} beyond 3')
    ci = ok[ok.ecosw.abs() < 0.01]
    P_(f'|e cos w| < 0.01: {len(ci)} of {len(ok)}; DR4 e for them median {ci.e_dr4.median():.3f} (16-84% {np.percentile(ci.e_dr4, 16):.3f}-'
       f'{np.percentile(ci.e_dr4, 84):.3f}) at a median {np.median(ci.e_dr4 / ci.e_dr4_err):.1f} sigma')
    for r in ok[ok.ecosw.abs() >= 0.01].itertuples(): P_(f'   eccentric: TIC {r.tic} {r.ecosw:+.4f} +- {r.ecosw_err:.4f} (DR4 {r.ecosw_dr4:+.4f})')
    diff = (d.ecosw - d.ecosw_giant_tess).abs()
    P_(); P_(f'{len(d)} stars; e cos w moves by more than 0.01 from giant_tess_ecosw.py in {int((diff > 0.01).sum())}:')
    for r in d[diff > 0.01].itertuples(): P_(f'   TIC {r.tic}: {r.ecosw_giant_tess:+.4f} -> {r.ecosw:+.4f} +- {r.ecosw_err:.4f} (DR4 {r.ecosw_dr4:+.4f})')
    open(HERE + 'giant-tess-spacing-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()

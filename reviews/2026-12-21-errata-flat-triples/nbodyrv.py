"""Test three-body solutions fitted to eclipse timing against Gaia DR4 epoch radial velocities.

    python nbodyrv.py R2347      (Duet's six refined solutions, r2347-nbody-refined.json)
    python nbodyrv.py R2502      (the six best distinct starts of r2502-nbody-fits.json)
    python nbodyrv.py R2347 fit237.json    (any other solution file -> nbodyrv-R2347-fit237.json)

Each solution is integrated with its own rebound model (r2347_nbody.build, observer on +z) from the
model epoch BTJD 2800 back through the DR4 epochs (BTJD about -100 to 1960). Radial velocity is
-v_z. The integration gives u0 and u1, each star's velocity about the pair's centre of mass, and w,
the centre of mass's own velocity.

The RVS spectrum blends the pair's stars and possibly the third star, so amplitudes are fitted:

  full    v = gamma + k1 * u0 + k3 * w      every period and phase from the eclipse times
  hybrid  v = gamma + Keplerian(P, K, e, w, T) + k3 * w
          the inner orbit free, as DR4's SB1, so an error in the inner phase extrapolated
          2,900 days back can't pass for a missing outer orbit

k3 = 1 is the solution's own outer reflex with a dark third star. Third-star light f3 moves it to
1 - (1 + m12/m3) f3. k1 is signed: negative means the measured star is star 1, not star 0.

Likelihood: Student t (nu = 4) with a fitted jitter added in quadrature, because DR4 epoch
velocities carry a few-percent tail beyond 4 sigma. Reported per solution: -2 ln L for k3 = 0,
k3 free and k3 = 1; the k3 interval where -2 ln L rises by 1; and the outer phase slide, where the
w curve is shifted through one full outer period with the inner term untouched.

Writes nbodyrv-<star>.json and prints the table.
"""
import csv, json, math, os, sys
import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.interpolate import CubicSpline

HERE = os.path.dirname(os.path.abspath(__file__))
# Duet's model modules and fit files live beside their findings; an env var overrides for a checkout
# laid out differently
TRIPLES = os.environ.get('DUET_TRIPLES', os.path.join(HERE, '..', 'duet-findings', 'triples'))
sys.path.insert(0, HERE); sys.path.insert(0, TRIPLES)


def data(name):
    """a data file beside this script, else beside Duet's findings, else as given"""
    for p in (os.path.join(HERE, name), os.path.join(TRIPLES, name), name):
        if os.path.exists(p): return p
    return os.path.join(HERE, name)
STAR = sys.argv[1] if len(sys.argv) > 1 else 'R2347'
import r2347_nbody as N  # noqa: E402
if STAR in ('R3241', 'R3244'):
    # Duet's own model module for the star sets N's globals (pair masses, times, |cos i| epochs)
    __import__(STAR.lower() + '_nbody')
    SOL = json.load(open(data(STAR.lower() + '-nbody-refined.json')))
elif STAR == 'R2502':
    import r2502_nbody  # noqa: E402,F401  (sets N's globals to R2502's pair)
    fits = json.load(open(data('r2502-nbody-fits.json')))
    seen, SOL = [], []
    for f in fits:
        x = f['x']
        if all(abs(x[5] - s) > 15 or abs(abs(x[10] - 90) - abs(s2 - 90)) > 5 for s, s2 in seen):
            seen.append((x[5], x[10])); SOL.append(dict(x=x, chi2=f['chi2']))
        if len(SOL) == 6: break
else:
    SOL = json.load(open(data('r2347-nbody-refined.json')))
TAG = ''
if len(sys.argv) > 2:
    # another solution file: a list of {x, chi2}, or a dict whose 'refined' holds one
    alt = json.load(open(data(sys.argv[2])))
    SOL = alt['refined'] if isinstance(alt, dict) else alt
    TAG = '-' + os.path.splitext(os.path.basename(sys.argv[2]))[0]

AUD = 1731.456837  # km/s per au/day
NU = 4.0
R = [r for r in csv.DictReader(open(data(STAR + '.csv'))) if r['rv_validity_flag'] == 'true']
t = np.array([float(r['obs_time_rv']) for r in R]) - 1802.5    # BTJD
v = np.array([float(r['radial_velocity']) for r in R])
e = np.array([float(r['radial_velocity_error']) for r in R])
order = np.argsort(t); t, v, e = t[order], v[order], e[order]


def curves(x, t0, t1, step=0.1):
    """u0, u1, w (km/s, radial) on a grid t0..t1 (< EP), integrating backward from EP."""
    grid = np.arange(t1, t0 - step, -step)
    sim = N.build(x); sim.dt = -0.01
    out = np.empty((len(grid), 3))
    for i, tt in enumerate(grid):
        sim.integrate(tt, exact_finish_time=1)
        a, b = sim.particles[0], sim.particles[1]
        vc = (N.M1 * a.vz + N.M2 * b.vz) / (N.M1 + N.M2)
        out[i] = (-(a.vz - vc) * AUD, -(b.vz - vc) * AUD, -vc * AUD)
    g = grid[::-1]; o = out[::-1]
    return [CubicSpline(g, o[:, k]) for k in range(3)]


def nll_resid(r, lnj):
    s = np.sqrt(e ** 2 + np.exp(2 * lnj)); z = r / s
    return -np.sum(gammaln((NU + 1) / 2) - gammaln(NU / 2) - 0.5 * np.log(NU * np.pi) - np.log(s)
                   - (NU + 1) / 2 * np.log1p(z * z / NU))


def kep(tt, P, K, c, s, T0):
    ecc = min(np.hypot(c, s), 0.95); w = np.arctan2(s, c)
    M = 2 * np.pi * (tt - T0) / P; E = M.copy()
    for _ in range(40):
        E = E - (E - ecc * np.sin(E) - M) / (1 - ecc * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + ecc) * np.sin(E / 2), np.sqrt(1 - ecc) * np.cos(E / 2))
    return K * (np.cos(nu + w) + ecc * np.cos(w))


def nm(f, p0, n=3):
    best = None
    for _ in range(n):
        r = minimize(f, p0 if best is None else best.x, method='Nelder-Mead',
                     options=dict(maxiter=40000, maxfev=40000, xatol=1e-8, fatol=1e-8))
        if best is None or r.fun < best.fun - 1e-9: best = r
    return best


def fit_full(u, w, k3=None):
    """gamma, k1 (, k3), ln jitter; k3 fixed if given. Returns (-2lnL, params)."""
    if k3 is None:
        f = lambda p: nll_resid(v - p[0] - p[1] * u - p[2] * w, p[3])
        X = np.c_[np.ones_like(u), u, w]
    else:
        f = lambda p: nll_resid(v - p[0] - p[1] * u - k3 * w, p[2])
        X = np.c_[np.ones_like(u), u]
    y = v - (0 if k3 is None else k3 * w)
    lin = np.linalg.lstsq(X / e[:, None], y / e, rcond=None)[0]
    r = nm(f, list(lin) + [math.log(3.0)])
    return 2 * r.fun, r.x


INNER0 = None


def fit_hybrid(w, k3=None, warm=None):
    """Keplerian inner (P, K, c, s, T0), gamma, (k3), ln jitter. warm: a hybrid parameter vector to
    start from alone (one start instead of four); when k3 is free, its k3 and jitter are used too,
    so a warm start that already holds an outer term is not thrown back to k3 = 0."""
    starts = [INNER0[:6]] + [list(INNER0[:4]) + [INNER0[4] + d, INNER0[5]] for d in (3.3, 6.6, 9.9)]
    k3_0, lnj0 = 0.0, INNER0[-1]
    if warm is not None:
        starts = [list(warm[:6])]
        if len(warm) >= 8: k3_0, lnj0 = float(warm[6]), float(warm[7])
        elif len(warm) >= 7: lnj0 = float(warm[6])
    best = None
    for st in starts:
        if k3 is None:
            f = lambda p: nll_resid(v - p[5] - kep(t, *p[:5]) - p[6] * w, p[7]); p0 = list(st) + [k3_0, lnj0]
        else:
            f = lambda p: nll_resid(v - p[5] - kep(t, *p[:5]) - k3 * w, p[6]); p0 = list(st) + [lnj0]
        r = nm(f, p0, 2)
        if best is None or r.fun < best.fun: best = r
    return 2 * best.fun, best.x


def fit_hybrid_free(w):
    """The k3-free hybrid fit, guaranteed no worse than the k3 = 1 fit.

    The free fit starts every chain at k3 = 0 and has eight parameters, so Nelder-Mead can stop
    short of an outer term the fixed-k3 fit reaches easily; the free fit then scores worse than a
    constrained one, which cannot be right. Restarting it from the k3 = 1 solution removes that.
    Returns (-2lnL free, params free, -2lnL at k3 = 1)."""
    hf, ph = fit_hybrid(w)
    h1, p1 = fit_hybrid(w, 1.0)
    if h1 < hf:
        hf, ph = fit_hybrid(w, warm=list(p1[:6]) + [1.0, p1[6]])
    return hf, ph, h1


def interval(fn, kbest, mbest, lo=-3, hi=4, n=141):
    ks = np.linspace(lo, hi, n); m = np.array([fn(k) for k in ks])
    ok = ks[m <= mbest + 1.0]
    return (float(ok.min()), float(ok.max())) if ok.size else (float('nan'), float('nan')), ks, m


def inner_alone():
    """Pure inner Keplerian, no outer term: the reference every fit is measured against.
    Sets INNER0 (the hybrid fits' start) and returns (-2lnL, params)."""
    global INNER0
    P0 = N.P0
    K0 = float(np.ptp(v)) / 2          # start from the data's own half-range, not R2347's K
    grid = np.linspace(0, P0, 200)
    T0 = grid[np.argmin([np.sum(((v - np.median(v) - kep(t, P0, K0, 0.1, 0.0, x)) / e) ** 2) for x in grid])]
    fA = lambda p: nll_resid(v - p[5] - kep(t, *p[:5]), p[6])
    best = None
    for c0, s0 in ((0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1)):
        for dT in (0, 3.3, 6.6, 9.9):
            r = nm(fA, [P0, K0, c0, s0, T0 + dT, float(np.median(v)), math.log(3.0)], 2)
            if best is None or r.fun < best.fun: best = r
    INNER0 = list(best.x)
    return 2 * best.fun, best.x


if __name__ == '__main__':
    mA, pA = inner_alone()
    print(f'{STAR}: {len(t)} DR4 epochs, BTJD {t.min():.0f} to {t.max():.0f}')
    print(f'inner Keplerian alone: -2lnL {mA:.2f}  P {pA[0]:.5f}  K {pA[1]:.1f}  e {np.hypot(pA[2], pA[3]):.3f}  '
          f'jitter {math.exp(pA[6]):.2f} km/s')
    res = []
    for j, s in enumerate(SOL):
        x = s['x']; P2 = x[5]; m3 = 10 ** x[9]; e2 = x[6] ** 2 + x[7] ** 2
        U0, U1, W = curves(x, t.min() - P2 - 5, min(t.max() + P2 + 5, N.EP - 1))
        u0, w = U0(t), W(t)
        amp = float(np.ptp(W(np.linspace(t.min(), t.min() + P2, 400))) / 2)
        m0, p0 = fit_full(u0, w, 0.0)
        mf, pf = fit_full(u0, w)
        m1, p1 = fit_full(u0, w, 1.0)
        ci_full, _, _ = interval(lambda k: fit_full(u0, w, k)[0], pf[2], mf, n=71)
        hf, ph, h1 = fit_hybrid_free(w)
        ci_h, _, _ = interval(lambda k: fit_hybrid(w, k, ph)[0], ph[6], hf, -2, 3, 51)
        # outer phase slide: hybrid fit with k3 free, w shifted by a fraction of P2
        fr = np.linspace(0, 1, 49)[:-1]
        slide = []
        for f_ in fr:
            mm, pp = fit_hybrid(W(t + f_ * P2), warm=ph)
            slide.append((float(f_), float(mm), float(pp[6])))
        sl = np.array(slide)
        jb = int(np.argmin(sl[:, 1]))
        row = dict(P2=P2, e2=e2, m3=m3, i2=x[10], timing_chi2=s['chi2'], w_semi_amp=amp,
                   full=dict(k3_0=m0, k3_free=mf, k3_1=m1, k1=float(pf[1]), k3=float(pf[2]), k3_ci=ci_full,
                             k1_at_k3_1=float(p1[1]), gamma=float(pf[0]), jitter=math.exp(pf[3])),
                   hybrid=dict(k3_free=hf, k3_1=h1, k3=float(ph[6]), k3_ci=ci_h, K=float(ph[1]), P=float(ph[0])),
                   slide=slide, slide_best=dict(frac=float(sl[jb, 0]), m2lnL=float(sl[jb, 1]), k3=float(sl[jb, 2])))
        res.append(row)
        print(f'\nsolution {j + 1}: P2 {P2:.1f} d  e2 {e2:.2f}  m3 {m3:.2f}  i2 {x[10]:.1f}  timing chi2 {s["chi2"] if s["chi2"] is not None else float("nan"):.1f}  '
              f'centre-of-mass swing +-{amp:.1f} km/s')
        print(f'  full    (gamma, k1, k3): k3=0 {m0:7.2f}  k3 free {mf:7.2f} (k1 {pf[1]:+.3f}, k3 {pf[2]:+.2f}, '
              f'1-sigma {ci_full[0]:+.2f}..{ci_full[1]:+.2f})  k3=1 {m1:7.2f}')
        print(f'  hybrid  (Keplerian + k3): k3=0 {mA:7.2f}  k3 free {hf:7.2f} (k3 {ph[6]:+.2f}, '
              f'1-sigma {ci_h[0]:+.2f}..{ci_h[1]:+.2f})  k3=1 {h1:7.2f}')
        print(f'  outer phase slide (hybrid, k3 free): at 0 {sl[0, 1]:.2f}; best at {sl[jb, 0]:.2f} P2 = '
              f'{sl[jb, 0] * P2:.0f} d, {sl[jb, 1]:.2f}, k3 {sl[jb, 2]:+.2f}')
    json.dump(dict(star=STAR, n=len(t), inner_alone=dict(m2lnL=mA, p=list(map(float, pA))), solutions=res),
              open(os.path.join(HERE, f'nbodyrv-{STAR}{TAG}.json'), 'w'), indent=1)

"""TIC 233530521: the conjunction-A eclipse measured against a physical Roche model of the giant's tide.

The whole-sector harmonic tides (tic233530521_tide_model.py) interpolate across a masked window with errors of up to
+-30 ppt, so they leave the eclipse's absolute depth open. Here the out-of-eclipse light of all 40 sectors (QLP SAP and
TESS-SPOC SAP, 30-min bins, from tic233530521_eclipses.py) is fitted with one ellc model of a Roche-distorted giant
(star 1) and a dark point-like companion (radius 0.01 a, surface brightness 0, so the model holds no eclipse) on the
eclipse ephemeris, quadratic limb darkening 0.55, 0.18. Free: q = M2/M1 (0.1-5), the giant's size as a fraction of its
Roche lobe (Eggleton; 0.5-0.995), the inclination, the gravity-darkening coefficient, sqrt(e) cos w and sqrt(e) sin w,
and one or two harmonics of the orbit shared by all sectors (reflection, beaming, spots). Each sector gets its own scale
(dilution) and a quadratic in time. A window of half-width w (0.07 or 0.10 in phase) about conjunction A is masked.
The eclipse is the residual inside |phase| < 0.035, cycle by cycle, in units of the giant's light (divided by the
sector scale). Controls: the whole fit is redone with a second window of the same width masked at B, at the
quadratures and at 0.375 / 0.875, and the residual there is measured the same way.
Run from the repository root: python3 -W ignore reviews/duet-findings/yield/tic233530521_roche.py 2>/dev/null
(about 3 min on 4 cores; writes tic233530521-roche-output.txt and tic233530521-roche-cycles.csv)."""
import importlib.util, os, numpy as np, ellc
from scipy.optimize import least_squares
HERE = 'reviews/duet-findings/yield'
spec = importlib.util.spec_from_file_location('ecl', os.path.join(HERE, 'tic233530521_eclipses.py'))
ecl = importlib.util.module_from_spec(spec); spec.loader.exec_module(ecl)
T, F, S = ecl.T, ecl.F, ecl.S
T0, P = 2774.9101, 20.51692
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
ph = ((T - T0)/P) % 1
def xof(c): return ((T - T0)/P - c + 0.5) % 1 - 0.5
ty = 2019.0 + (T - 1468.27)/365.25
ERAS = {'2019-20': ty < 2021, '2021-22': (ty >= 2021) & (ty < 2023), '2023-24': ty >= 2023}
secs = np.unique(S)
GRID = np.linspace(0, 1, 721)

def rlobe(q):
    x = (1/q)**(1/3.); return 0.49*x*x/(0.6*x*x + np.log(1 + x))

def roche(q, fill, inc, gd, fc=0.0, fs=0.0):
    r1 = fill*rlobe(q)
    try:
        f = ellc.lc(GRID*P, radius_1=r1, radius_2=0.01, sbratio=0.0, incl=inc, t_zero=0., period=P, q=q,
                    shape_1='roche', shape_2='sphere', ld_1='quad', ldc_1=[0.55, 0.18], gdc_1=gd,
                    f_c=fc, f_s=fs)
    except Exception: return None
    if not np.all(np.isfinite(f)): return None
    return f/np.mean(f)

def design(p, nh):
    q, fill, inc, gd, fc, fs = p[:6]; m = roche(q, fill, inc, gd, fc, fs)
    if m is None: return None
    M = np.interp(ph, GRID, m) - 1
    for k in range(1, nh + 1): M = M + p[6 + 2*(k - 1)]*np.cos(2*np.pi*k*ph) + p[7 + 2*(k - 1)]*np.sin(2*np.pi*k*ph)
    return M

def solve(p, nh, mask):
    """per-sector linear solve: F = s*(1 + M) + b1 tau + b2 tau^2 (s absorbs the mean); returns model and scales"""
    M = design(p, nh)
    if M is None: return None, None
    mod = np.zeros(len(T)); sc = {}
    for s in secs:
        k = S == s; tau = (T[k] - T[k].mean())/10
        A = np.vstack([1 + M[k], tau, tau**2]).T
        c = np.linalg.lstsq(A[mask[k]], F[k][mask[k]], rcond=None)[0]; mod[k] = A @ c; sc[s] = c[0]
    return mod, sc

QFIX = None
def fit(nh, mask, p0):
    def res(p):
        mod, _ = solve(p, nh, mask)
        return np.full(mask.sum(), 1.0) if mod is None else (F - mod)[mask]*1e3
    lo = [0.1, 0.5, 30, 0.0, -0.4, -0.4] + [-0.2]*(2*nh); hi = [5.0, 0.995, 90, 1.0, 0.4, 0.4] + [0.2]*(2*nh)
    if QFIX is not None: lo[0], hi[0] = QFIX - 1e-4, QFIX + 1e-4
    p0 = np.clip(p0, np.array(lo) + 1e-6, np.array(hi) - 1e-6)
    r = least_squares(res, p0, bounds=(lo, hi), x_scale=[0.05, 0.01, 2, 0.05, 0.02, 0.02] + [0.002]*(2*nh), diff_step=1e-3, max_nfev=400)
    return r

def cycles(R, c, win=0.035, wm=0.07):
    x = xof(c); n = np.round((T - T0)/P - c).astype(int); out = []
    for k in np.unique(n):
        mm = n == k; i = mm & (np.abs(x) < win); o = mm & (np.abs(x) > wm) & (np.abs(x) < 0.15)
        if i.sum() < 0.6*2*win*P*48 or (o & (x < 0)).sum() < 30 or (o & (x > 0)).sum() < 30: continue
        if len(np.unique(S[mm & (np.abs(x) < 0.15)])) > 1: continue
        out.append((k, T[i].mean(), S[i][0], 1e3*np.mean(R[i]), 1e3*np.std(R[o])/np.sqrt(i.sum()/4)))
    return np.array(out)

def trend(o):
    t = (o[:, 1] - 2700)/365.25; w = 1/o[:, 4]**2
    X = np.vstack([np.ones(len(t)), t]).T; A = (X*w[:, None]).T @ X; c = np.linalg.solve(A, (X*w[:, None]).T @ o[:, 3])
    chi = np.sum((o[:, 3] - X @ c)**2*w)/(len(t) - 2)
    return c[1], np.sqrt(np.linalg.inv(A)[1, 1]*max(1, chi))

def era_of(t):
    y = 2019.0 + (t - 1468.27)/365.25
    return np.where(y < 2021, '2019-20', np.where(y < 2023, '2021-22', '2023-24'))

if __name__ == '__main__':
    P_(f'{len(T)} points, {len(secs)} sectors')
    start = None
    for q in (0.5, 1.0, 2.0, 3.0):
        for fill in (0.85, 0.97):
            for inc in (55., 80.):
                r = fit(1, np.abs(xof(0.0)) > 0.10, [q, fill, inc, 0.3, 0.0, 0.0, 0.0, 0.0])
                if start is None or r.cost < start.cost: start = r
    P_('fits: eclipse window half-width w masked at A; q = M2/M1, Roche filling, i, gravity darkening, sqrt(e) cos/sin w, '
       'shared harmonics (ppt); out-of-window rms; eclipse at A (|phase| < 0.035) and controls with the same window, median ppt')
    keep = {}
    for w in (0.07, 0.10):
        for nh in (1, 2):
            base = np.abs(xof(0.0)) > w
            p0 = list(start.x) + ([0.0, 0.0] if nh == 2 else [])
            r = fit(nh, base, p0); p = r.x
            mod, sc = solve(p, nh, base); R = (F - mod)/np.array([sc[s] for s in S])
            o = cycles(R, 0.0, wm=w); s_, e_ = trend(o); e2 = p[4]**2 + p[5]**2
            eras = era_of(o[:, 1]); em = {e: np.median(o[eras == e, 3]) for e in ('2019-20', '2021-22', '2023-24')}
            ctl = []
            for c in (0.5, 0.25, 0.75, 0.375, 0.875):
                mk = base & (np.abs(xof(c)) > w); rc = fit(nh, mk, p)
                modc, scc = solve(rc.x, nh, mk); Rc = (F - modc)/np.array([scc[s] for s in S]); oc = cycles(Rc, c, wm=w)
                ctl.append(f'{c}: {np.median(oc[:, 3]):+.1f}')
            P_(f'  w {w:.2f}, {nh} harmonic(s): q {p[0]:.2f}, filling {p[1]:.3f}, i {p[2]:.1f}, gd {p[3]:.2f}, e {e2:.3f}, '
               f'harmonics ' + ', '.join(f'{v*1e3:+.1f}' for v in p[6:]) + f'; rms {1e3*np.std((F - mod)[base]):.2f}')
            P_(f'      eclipse {np.median(o[:, 3]):+.1f} ppt (sd {np.std(o[:, 3]):.1f}, {len(o)} cycles; '
               + ', '.join(f'{k} {v:+.1f}' for k, v in em.items()) + f'; trend {s_:+.2f} +- {e_:.2f} ppt/yr) | controls ' + ' '.join(ctl))
            keep[(w, nh)] = (p, o)
    p, o = keep[(0.10, 1)]
    np.savetxt(os.path.join(HERE, 'tic233530521-roche-cycles.csv'), o, delimiter=',',
               fmt=['%d', '%.4f', '%d', '%.2f', '%.2f'], header='cycle,t_btjd,sector,depth_ppt,err_ppt', comments='')
    # mass function: M1 for the best q and i
    fM = 0.153
    for (w, nh), (p, o) in keep.items():
        q, inc = p[0], np.radians(p[2]); M1 = fM*(1 + q)**2/(q**3*np.sin(inc)**3)
        P_(f'  w {w:.2f}, {nh}h: with f(M) {fM} M1 = {M1:.2f}, M2 = {q*M1:.2f} Msun; a = {4.2084*((1 + q)*M1*P**2)**(1/3):.1f} Rsun, '
           f'R1 = {p[1]*rlobe(q)*4.2084*((1 + q)*M1*P**2)**(1/3):.1f} Rsun')
    P_('q held fixed (w 0.10, 1 harmonic): rms; eclipse median ppt (eras); trend; M1 from f(M) at the fitted i; R1')
    for qf in (0.5, 1.0, 2.0, 3.0):
        QFIX = qf; base = np.abs(xof(0.0)) > 0.10; p0 = keep[(0.10, 1)][0].copy(); p0[0] = qf
        r = fit(1, base, p0); p = r.x; mod, sc = solve(p, 1, base); R = (F - mod)/np.array([sc[s] for s in S])
        o = cycles(R, 0.0, wm=0.10); s_, e_ = trend(o); eras = era_of(o[:, 1])
        M1 = fM*(1 + qf)**2/(qf**3*np.sin(np.radians(p[2]))**3); a_ = 4.2084*((1 + qf)*M1*P**2)**(1/3)
        P_(f'  q {qf}: filling {p[1]:.3f}, i {p[2]:.1f}, gd {p[3]:.2f}, e {p[4]**2 + p[5]**2:.3f}; rms {1e3*np.std((F - mod)[base]):.2f}; '
           f'eclipse {np.median(o[:, 3]):+.1f} (' + ', '.join(f'{np.median(o[eras == e, 3]):+.1f}' for e in ('2019-20', '2021-22', '2023-24'))
           + f'); {s_:+.2f} +- {e_:.2f} ppt/yr; M1 {M1:.2f}, M2 {qf*M1:.2f} Msun, R1 {p[1]*rlobe(qf)*a_:.1f} Rsun')
    QFIX = None
    nb = 50; b = (ph*nb).astype(int); p, o = keep[(0.10, 1)]; mod, sc = solve(p, 1, np.abs(xof(0.0)) > 0.10)
    P_('phase-binned median residual of the w 0.10, 1-harmonic fit (ppt, phase 0 = conjunction A):')
    P_('  ' + ' '.join(f'{1e3*np.median((F - mod)[b == j]):+.0f}' for j in range(nb)))
    open(os.path.join(HERE, 'tic233530521-roche-output.txt'), 'w').write('\n'.join(OUT) + '\n')

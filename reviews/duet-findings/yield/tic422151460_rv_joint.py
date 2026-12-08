"""TIC 422151460: Gaia DR4 epoch radial velocities fitted alone and jointly with the TESS eclipse times.

RVs: Gaia DR4 RvsEpochParametersSingle for source 4190077876737661952 (tic422151460-rv.csv; obs_time_rv in TCB days
from J2010.0, BTJD = obs_time_rv - 1802.5; rows with outlier_status != 0 dropped). Model: Keplerian SB1 (P, T_p, e, omega,
K1, gamma) with a jitter term added in quadrature, fitted by maximum likelihood. Conjunction A (the companion in front,
true anomaly pi/2 - omega) is the transit, B the occultation. Event times come from tic422151460_times.py
(tic422151460-times.csv; events with at least 30 bins within 0.5 d; median over tide order and baseline width, error the
formal error and half the range in quadrature). Fits: velocities alone (errors from the Hessian, and a bootstrap of the
conjunction time); with the joint transit time of tic422151460_model.py (3524.87 +- 0.03); with both transit times; with
both transits and the occultation. Each joint fit's Delta chi2 against the velocities alone, its event residuals and its
predicted transits and occultation.

Run from the repository root: python3 reviews/duet-findings/yield/tic422151460_rv_joint.py [rvcsv [output]]
Needs numpy, scipy, pandas. Writes tic422151460-rv-joint-output.txt."""
import sys, numpy as np, pandas as pd
from scipy.optimize import minimize, least_squares

HERE = 'reviews/duet-findings/yield/'
RV = sys.argv[1] if len(sys.argv) > 1 else HERE + 'tic422151460-rv.csv'
OUTF = sys.argv[2] if len(sys.argv) > 2 else HERE + 'tic422151460-rv-joint-output.txt'
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
import warnings; warnings.filterwarnings('ignore')

d = pd.read_csv(RV)
d = d[(d.rv_validity_flag.astype(str) == 'True') & (d.outlier_status == 0)]
t = d.obs_time_rv.values - 1802.5; v = d.radial_velocity.values; s = d.radial_velocity_error.values
P_(f'{len(t)} good epochs, BTJD {t.min():.1f} to {t.max():.1f}')
TA_OBS, TA_ERR = 3524.87, 0.03          # transit time from the eclipse model (both tide orders)
TB54 = 2784.95                          # sector-54 occultation, near DR3/DR4 conjunction B
tm = pd.read_csv(HERE + 'tic422151460-times.csv'); tm = tm[tm.cover >= 30]
EV = []                                  # per-event times: median over tide order and baseline width, error = formal (+) half-range
for (k, sec), g_ in tm.groupby(['kind', 'sector']):
    EV.append((k, int(sec), g_.t_event.median(), float(np.hypot(g_.err.median(), 0.5*(g_.t_event.max() - g_.t_event.min())))))
P_('event times used: ' + '; '.join(f'{k} s{sec} {tt_:.3f} +- {ee:.3f}' for k, sec, tt_, ee in EV))

def kepE(M, e):
    E = M.copy()
    for _ in range(50): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return E
def rvmod(p, tt):
    P, Tp, sq_ec, sq_es, K, g = p[:6]
    e = sq_ec**2 + sq_es**2; w = np.arctan2(sq_es, sq_ec)
    M = 2*np.pi*(tt - Tp)/P; E = kepE(np.mod(M, 2*np.pi), e)
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return g + K*(np.cos(nu + w) + e*np.cos(w))
def tconj(p, nu_fn, near):
    P, Tp, sq_ec, sq_es = p[:4]; e = sq_ec**2 + sq_es**2; w = np.arctan2(sq_es, sq_ec)
    nu = nu_fn(w); E = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2))
    t0 = Tp + (E - e*np.sin(E))/(2*np.pi)*P
    return t0 + P*np.round((near - t0)/P)
tA = lambda p, near: tconj(p, lambda w: np.pi/2 - w, near)
tB = lambda p, near: tconj(p, lambda w: 3*np.pi/2 - w, near)

def nll(p, joint, jit=True):
    if p[2]**2 + p[3]**2 >= 0.9 or not 30 < p[0] < 50: return 1e10
    sj = min(np.exp(p[6]), 50.0) if jit else 0.0
    var = s**2 + sj**2; r = v - rvmod(p, t)
    L = 0.5*np.sum(r**2/var + np.log(2*np.pi*var))
    if joint == 'A': L += 0.5*((tA(p, TA_OBS) - TA_OBS)/TA_ERR)**2
    elif joint in ('events', 'transits'):
        for k, sec, tt_, ee in EV:
            if joint == 'transits' and k == 'B': continue
            L += 0.5*(((tA if k == 'A' else tB)(p, tt_) - tt_)/ee)**2
    return L

# DR4 start: P 41.93768, Tp -4.4002 from J2017.5 (BTJD +936.875), e 0.2498, w 179.987, K 22.545, gamma -16.787
e0, w0 = 0.2498, np.radians(179.987)
p0 = np.array([41.93768, 936.875 - 4.4002, np.sqrt(e0)*np.cos(w0), np.sqrt(e0)*np.sin(w0) + 1e-3, 22.545, -16.787, np.log(0.5)])
def fit(joint, start=p0):
    best = None
    for dTp in (-1, 0, 1):
        q = start.copy(); q[1] += dTp
        r = minimize(nll, q, args=(joint,), method='Nelder-Mead', options=dict(maxiter=40000, maxfev=40000, xatol=1e-7, fatol=1e-8))
        r = minimize(nll, r.x, args=(joint,), method='BFGS')
        if best is None or r.fun < best.fun: best = r
    return best
def hess(f, x, h):
    n = len(x); H = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            xpp = x.copy(); xpp[i] += h[i]; xpp[j] += h[j]
            xpm = x.copy(); xpm[i] += h[i]; xpm[j] -= h[j]
            xmp = x.copy(); xmp[i] -= h[i]; xmp[j] += h[j]
            xmm = x.copy(); xmm[i] -= h[i]; xmm[j] -= h[j]
            H[i, j] = (f(xpp) - f(xpm) - f(xmp) + f(xmm))/(4*h[i]*h[j])
    return H
def describe(p, label, joint):
    joint = joint
    e = p[2]**2 + p[3]**2; w = np.degrees(np.arctan2(p[3], p[2])) % 360
    H = hess(lambda x: nll(x, joint), p, np.array([1e-4, 1e-2, 1e-3, 1e-3, 1e-2, 1e-2, 1e-2]))
    C = np.linalg.pinv(H)
    def err(fn):
        g = np.array([(fn(p + dp) - fn(p - dp))/(2*dp[i]) for i, dp in enumerate(np.diag([1e-5, 1e-3, 1e-4, 1e-4, 1e-3, 1e-3, 1e-3]))])
        return np.sqrt(g @ C @ g)
    ef = lambda x: x[2]**2 + x[3]**2; wf = lambda x: np.degrees(np.arctan2(x[3], x[2]))
    P_(f'{label}: P {p[0]:.5f} +- {np.sqrt(C[0,0]):.5f} d, e {e:.4f} +- {err(ef):.4f}, omega {w:.2f} +- {err(wf):.2f} deg, '
       f'K1 {p[4]:.3f} +- {np.sqrt(C[4,4]):.3f}, gamma {p[5]:.3f}, jitter {np.exp(p[6]):.2f} km/s, -lnL {nll(p, joint):.3f}')
    for nm, fn, near in (('conj A s81', tA, 3483.4), ('conj A s92', tA, 3777.0), ('conj B s54', tB, TB54),
                         ('conj A ref', tA, TA_OBS), ('conj A next', tA, 4531.9), ('conj A prev', tA, 4489.9)):
        P_(f'   {nm}: BTJD {fn(p, near):.3f} +- {err(lambda x: fn(x, near)):.3f}')
    return C

ro = fit(False); Co = describe(ro.x, 'RV only', False)
off = tA(ro.x, TA_OBS) - TA_OBS
P_(f'transit time minus RV-only conjunction A: {-off:+.3f} d')
# bootstrap of RV-only conjunction time
rng = np.random.default_rng(1); tt, vv, ss = t.copy(), v.copy(), s.copy(); bs = []
for i in range(300):
    k = rng.integers(0, len(tt), len(tt)); t, v, s = tt[k], vv[k], ss[k]
    r = minimize(nll, ro.x, args=(False,), method='Nelder-Mead', options=dict(maxiter=20000, maxfev=20000, xatol=1e-7, fatol=1e-8))
    bs.append(tA(r.x, TA_OBS))
t, v, s = tt, vv, ss
bs = np.array(bs)
P_(f'bootstrap (300) conj A at the transit epoch: median {np.median(bs):.3f}, 16-84% {np.percentile(bs,16):.3f} to {np.percentile(bs,84):.3f}; '
   f'fraction at or before the transit time {np.mean(bs <= TA_OBS):.3f}')
P_('RV-only residuals at the events: ' + '; '.join(f'{k} s{sec} {tt_ - (tA if k == "A" else tB)(ro.x, tt_):+.3f} d' for k, sec, tt_, ee in EV))
chi = lambda p: np.sum(((v - rvmod(p, t))/s)**2)
for J, lab, nc in (('A', 'RV + joint transit time', 1), ('transits', 'RV + both transit times', 2), ('events', 'RV + transits + occultation', 3)):
    rj = fit(J, ro.x); describe(rj.x, lab, J)
    rvo = nll(rj.x, False) - nll(ro.x, False)
    tot = nll(rj.x, J) - nll(ro.x, False)
    P_(f'   RV chi2 (formal errors) {chi(rj.x):.2f} against {chi(ro.x):.2f} RV-only; RV -lnL rises by {rvo:.3f}, total by {tot:.3f} '
       f'(Delta chi2 {2*tot:.2f} for {nc} added constraint(s))')
    if J != 'A':
        P_('   event residuals: ' + '; '.join(f'{k} s{sec} {tt_ - (tA if k == "A" else tB)(rj.x, tt_):+.3f} d ({(tt_ - (tA if k == "A" else tB)(rj.x, tt_))/ee:+.1f} sigma)' for k, sec, tt_, ee in EV))
    if J == 'events':
        e_ = rj.x[2]**2 + rj.x[3]**2; w_ = np.arctan2(rj.x[3], rj.x[2])
        eo = ro.x[2]**2 + ro.x[3]**2; wo = np.arctan2(ro.x[3], ro.x[2])
        P_(f'   e cos omega {e_*np.cos(w_):+.4f} (RV only {eo*np.cos(wo):+.4f}), e sin omega {e_*np.sin(w_):+.4f} (RV only {eo*np.sin(wo):+.4f})')
open(OUTF, 'w').write('\n'.join(OUT) + '\n')

# How much the joint fit can absorb: the same fit with the events moved off their measured times. The A pair moves by one
# common offset (as an error in Gaia's ephemeris would move them), B by an independent one, both uniform over +-1.5 d
# (Gaia's 2-sigma timing width at these epochs); the fraction of trials whose Delta chi2 is at or below the measured one.
if len(sys.argv) > 3 and sys.argv[3] == 'null':
    dmeas = 2*(nll(fit('events', ro.x).x, 'events') - nll(ro.x, False))
    EV0 = list(EV); rngn = np.random.default_rng(11); out = []
    for i in range(int(sys.argv[4]) if len(sys.argv) > 4 else 100):
        dA, dB = rngn.uniform(-1.5, 1.5, 2)
        EV[:] = [(k, sec, tt_ + (dA if k == 'A' else dB), ee) for k, sec, tt_, ee in EV0]
        rn = fit('events', ro.x); out.append(2*(nll(rn.x, 'events') - nll(ro.x, False)))
    EV[:] = EV0; out = np.array(out)
    P_(f'null: {len(out)} trials with A and B moved by independent offsets in +-1.5 d: Delta chi2 median {np.median(out):.1f}, '
       f'16-84% {np.percentile(out, 16):.1f}-{np.percentile(out, 84):.1f}; fraction at or below the measured {dmeas:.2f}: {np.mean(out <= dmeas):.3f}')
    open(OUTF.replace('.txt', '-null.txt'), 'w').write('\n'.join(OUT[-1:]) + '\n')

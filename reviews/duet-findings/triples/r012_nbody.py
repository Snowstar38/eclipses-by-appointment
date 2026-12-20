"""R012 (TIC 339787086, 3.779 d): three-body fit of its 48 TESS eclipse times (timing/r012-events.csv; sectors 14, 40,
54, 81) with Gaia DR4's spectroscopic tertiary orbit as the outer orbit. DR4 (NssMultipleOrbits, SB2SB1; house pull
of December 20, copied in triples/dr4-sb-tertiary-orbits.csv) gives the inner pair K1 91.47 +- 1.11, K2 101.13 +- 1.13 km/s
at 3.7794 d (M sin^3 i = 2.80 Msun: m1 1.469, m2 1.329 at i = 90 deg) and the pair's centre of mass on a P2 274.886 +-
0.123 d, e2 0.422 +- 0.104, omega2 329.4 +- 9.2 deg, K 13.67 +- 1.17 km/s orbit, periastron at BTJD 1056.6 +- 8.2 (mass
function 0.054 Msun, m3 0.91 Msun if edge-on). Light travel across that orbit is only 2.6 min (a sin i / c), against
O - C swings of 17 min between sectors and drifts inside sectors of up to 51 km/s (timing/r012-insector-output.txt).

Newtonian integration (rebound IAS15), inner masses held at the SB2 values, observer on +z, light travel of the pair's
centre of mass included. Free: inner P1, sqrt(e1) cos/sin w1, mean longitude; outer P2, sqrt(e2) cos/sin w2, periastron
time; m3; for the inclined fits, the outer inclination and node. DR4's outer P2, e2, w2, T_p and K enter as Gaussian
priors (the model's own K of the pair's centre of mass is compared with DR4's). Errors: each time's fit error with a
0.3-min floor. Reported: Keplerian two-body reference, the light-travel-only prediction from DR4 (no fit), coplanar
three-body fit, and fits with the outer orbit tilted from the pair's (mutual inclination), plus the pair's inclination
change the tilted solutions imply over 2019-2026 (eclipse durations test it).
pip install rebound numpy scipy pandas.  Run from the repository root:
  python3 reviews/duet-findings/triples/r012_nbody.py > reviews/duet-findings/triples/r012-nbody-output.txt"""
import math, json, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 2600.0
ev = pd.read_csv('reviews/duet-findings/timing/r012-events.csv')
cyc = ev.cycle.values.astype(float); oc = ev.oc_min.values; KIND = np.where(ev.kind == 'pri', 'P', 'S')
# r012-events.csv keeps BTJD to 0.001 d; rebuild exact times from its own ephemeris (cycle, O - C exact)
base = ev.btjd.values - oc/1440; isS = (KIND == 'S')*1.0
(Pr, Tr, dS), *_ = np.linalg.lstsq(np.column_stack([cyc, np.ones_like(cyc), isS]), base, rcond=None)
TOB = Tr + Pr*cyc + dS*isS + oc/1440
ERR = np.hypot(ev.err_min.values, 0.3)/1440
SEC = ev.sector.values; WIN = [(TOB[SEC == s].min() - 2.5, TOB[SEC == s].max() + 2.5) for s in sorted(set(SEC))]
o = pd.read_csv('reviews/duet-findings/triples/dr4-sb-tertiary-orbits.csv').set_index('row_id').loc['R012']
K1, K2i = 91.47254889469376, 101.13185927652378
Msin3 = 1.0361e-7*(K1+K2i)**3*o.period*(1-o.eccentricity**2)**1.5
M1, M2 = Msin3*K2i/(K1+K2i), Msin3*K1/(K1+K2i)
DR4 = dict(P=o.period2, eP=o.period2_error, e=o.eccentricity2, ee=o.eccentricity2_error, w=math.radians(o.arg_periastron2),
           ew=math.radians(o.arg_periastron2_error), T=o.t_periastron2 + 936.875, eT=o.t_periastron2_error,
           K=o.semi_amplitude_primary2, eK=o.semi_amplitude_primary2_error)
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

class Model:
    """p = [P1, a1, b1, l1, P2, a2, b2, T2, lm3] (+ [inc2_deg, node2_deg] when tilted). Inner orbit edge-on, node 0.
    Pair centre of mass velocity along the line of sight: v_r = -vz (observer on +z)."""
    def __init__(self, tilt=False): self.tilt = tilt
    def build(self, p):
        P1, a1, b1, l1, P2, a2, b2, T2, lm3 = p[:9]
        inc2, om2 = (math.radians(p[9]), math.radians(p[10])) if self.tilt else (math.pi/2, 0.0)
        e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
        if e1 >= 0.5 or e2 >= 0.9: return None
        sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = EP
        sim.add(m=M1); sim.add(m=M2, P=P1, e=e1, omega=math.atan2(b1, a1), l=l1, inc=math.pi/2, Omega=0.0)
        # outer: star 3 about the pair; omega of star 3 = omega of the pair + 180 deg, observer on +z flips z: the two
        # flips cancel, so w2 below is DR4's arg_periastron2 of the pair (checked against the velocity curve, rv_check)
        sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), T=T2, inc=inc2, Omega=om2)
        sim.move_to_com(); return sim
    def com(self, sim):
        p1, p2 = sim.particles[0], sim.particles[1]
        return (M1*p1.z + M2*p2.z)/(M1+M2), (M1*p1.vz + M2*p2.vz)/(M1+M2)
    def conj(self, sim, a, b, dt=0.2):
        out = []; sim.integrate(a, exact_finish_time=1); t = a
        def st():
            p1, p2 = sim.particles[0], sim.particles[1]
            return (p2.x - p1.x, p2.vx - p1.vx, p2.z - p1.z, self.com(sim)[0], p2.y - p1.y)
        s0 = st()
        while t < b:
            sim.integrate(t + dt, exact_finish_time=1); s1 = st()
            if np.sign(s0[0]) != np.sign(s1[0]):
                x0, v0, x1, v1 = s0[0], s0[1], s1[0], s1[1]; u = x0/(x0 - x1)
                for _ in range(6):
                    H = (2*u**3-3*u**2+1)*x0+(u**3-2*u**2+u)*dt*v0+(-2*u**3+3*u**2)*x1+(u**3-u**2)*dt*v1
                    dH = (6*u**2-6*u)*x0+(3*u**2-4*u+1)*dt*v0+(-6*u**2+6*u)*x1+(3*u**2-2*u)*dt*v1
                    u -= H/dH
                f = lambda k: s0[k] + u*(s1[k] - s0[k])
                out.append((t + u*dt - f(3)/C, 'P' if f(2) > 0 else 'S', f(4)))
            t += dt; s0 = s1
        return out
    def times(self, p):
        sim = self.build(p)
        if sim is None: return None
        res = []
        for a, b in WIN:
            s = self.build(p); s.integrate(a - 0.5, exact_finish_time=1) if a < EP else None
            res += self.conj(s, a, b)
        return res
    def resid(self, p):
        m = self.times(p)
        if m is None: return np.full(len(TOB), 1.0)
        r = np.empty(len(TOB))
        for k in 'PS':
            mk = np.sort([x[0] for x in m if x[1] == k]); sel = KIND == k
            if len(mk) < 2: return np.full(len(TOB), 1.0)
            i = np.clip(np.searchsorted(mk, TOB[sel]), 1, len(mk) - 1)
            near = np.where(np.abs(mk[i] - TOB[sel]) < np.abs(mk[i-1] - TOB[sel]), mk[i], mk[i-1])
            r[sel] = TOB[sel] - near
        return r
    def K_outer(self, p):
        """semi-amplitude of the pair's centre-of-mass line-of-sight velocity over one outer period, km/s"""
        sim = self.build(p); v = []
        for t in np.linspace(EP, EP + p[4], 120):
            sim.integrate(t, exact_finish_time=1); v.append(-self.com(sim)[1])
        v = np.array(v)*1731.456837; return (v.max() - v.min())/2
    def prior(self, p):
        e2 = p[5]**2 + p[6]**2; w2 = math.atan2(p[6], p[5])
        dw = (w2 - DR4['w'] + math.pi) % (2*math.pi) - math.pi
        return np.array([(p[4]-DR4['P'])/DR4['eP'], (e2-DR4['e'])/DR4['ee'], dw/DR4['ew'], (p[7]-DR4['T'])/DR4['eT'],
                         (self.K_outer(p)-DR4['K'])/DR4['eK']])
    def F(self, p): return np.concatenate([self.resid(p)/ERR, self.prior(p)])

def rv_check():
    """Sign check of the outer orbit: the model pair's velocity against DR4's Keplerian velocity curve (no fit)."""
    p = [Pr, 0.05, 0.05, 0.0, DR4['P'], math.sqrt(DR4['e'])*math.cos(DR4['w']), math.sqrt(DR4['e'])*math.sin(DR4['w']), DR4['T'], math.log10(0.9)]
    M = Model(); sim = M.build(p); ts = np.linspace(EP, EP + DR4['P'], 60); vm = []
    for t in ts:
        sim.integrate(t, exact_finish_time=1); vm.append(-M.com(sim)[1]*1731.456837)
    Mn = 2*np.pi*(ts - DR4['T'])/DR4['P']; E = Mn.copy()
    for _ in range(60): E = E - (E - DR4['e']*np.sin(E) - Mn)/(1 - DR4['e']*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1+DR4['e'])*np.sin(E/2), np.sqrt(1-DR4['e'])*np.cos(E/2))
    vd = DR4['K']*(np.cos(nu + DR4['w']) + DR4['e']*np.cos(DR4['w']))
    vm = np.array(vm); return float(np.corrcoef(vm, vd)[0, 1]), float((vm.max()-vm.min())/2)

LO = [3.775, -0.3, -0.3, -50, 250, -0.95, -0.95, 900, -1.5]; HI = [3.784, 0.3, 0.3, 50, 300, 0.95, 0.95, 1250, 0.7]
XS = [1e-5, 0.01, 0.01, 0.01, 0.2, 0.02, 0.02, 2.0, 0.03]
def fit(p0, tilt=False, nfev=300, fixed=None):
    M = Model(tilt or fixed is not None)
    lo, hi, xs = list(LO), list(HI), list(XS)
    if tilt: lo += [20, -90]; hi += [160, 90]; xs += [1.0, 1.0]
    if fixed is not None:   # hold inc2, node2
        f = lambda q: M.F(list(q) + list(fixed))
        r = least_squares(f, np.clip(p0[:9], np.array(LO)+1e-9, np.array(HI)-1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=nfev)
        return r, M
    r = least_squares(M.F, np.clip(p0, np.array(lo)+1e-9, np.array(hi)-1e-9), bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    return r, M

def incl_rate(M, p):
    out = []
    for t in (1690.0, 3530.0):
        s = M.build(p); s.integrate(t, exact_finish_time=1); out.append(math.degrees(s.particles[1].orbit(primary=s.particles[0]).inc))
    return (out[1] - out[0])/((3530.0 - 1690.0)/365.25)

def tilt_job(args):
    inc2, node2, p0 = args
    r, M = fit(p0, fixed=(inc2, node2), nfev=80)
    return inc2, node2, float(np.sum(r.fun**2)), float(np.sum(r.fun[:len(TOB)]**2)), list(map(float, r.x)), incl_rate(M, list(r.x) + [inc2, node2])

def summarize(tag, p, r, M):
    nt = len(TOB); chi_t = float(np.sum(r.fun[:nt]**2)); pr = M.prior(p)
    e2 = p[5]**2 + p[6]**2; w2 = math.degrees(math.atan2(p[6], p[5])) % 360
    say(f'{tag}: chi2 times {chi_t:.1f} for {nt} times; priors chi2 {float(np.sum(pr**2)):.1f} (P2, e2, w2, T2, K pulls '
        + ', '.join(f'{x:+.1f}' for x in pr) + ')')
    say(f'   P2 {p[4]:.2f} d, e2 {e2:.3f}, w2 {w2:.1f} deg, T2 {p[7]:.1f}, m3 {10**p[8]:.3f} Msun, model K {M.K_outer(p):.2f} km/s; '
        f'inner P1 {p[0]:.6f}, e1 {p[1]**2+p[2]**2:.4f}' + (f'; outer inc {p[9]:.1f} deg, node {p[10]:+.1f} deg' if len(p) > 9 else ''))
    res = M.resid(p)*1440
    say('   residuals by sector (mean, rms; min): ' + '; '.join(f's{s} {res[SEC==s].mean():+.2f}, {np.sqrt(np.mean(res[SEC==s]**2)):.2f}' for s in sorted(set(SEC))))

if __name__ == '__main__':
    say(f'R012 / TIC 339787086: {len(TOB)} eclipse times ({(KIND=="P").sum()} P, {(KIND=="S").sum()} S), sectors {sorted(set(int(s) for s in SEC))}; '
        f'inner masses from DR4 SB2 (i = 90): m1 {M1:.3f}, m2 {M2:.3f} Msun')
    cc, kk = rv_check(); say(f'Outer-orbit sign check: model pair velocity vs DR4 Keplerian curve, correlation {cc:+.3f} (m3 0.9 Msun gives K {kk:.1f} km/s)')
    # two-body reference and DR4 light travel alone
    M0 = Model()
    tb = least_squares(lambda q: M0.resid(list(q) + [DR4['P'], 0.1, 0.1, DR4['T'], -6])/ERR, [Pr, 0.02, 0.02, -3.043],
                       bounds=([3.775, -0.3, -0.3, -50], [3.784, 0.3, 0.3, 50]), x_scale=[1e-5, 0.01, 0.01, 0.01], max_nfev=200)
    say(f'Two bodies (Keplerian pair): chi2 {np.sum(tb.fun**2):.0f} for {len(TOB)} times')
    # light travel only, DR4 outer orbit as published: point-mass tertiary far enough that dynamics vanish is not
    # possible at 275 d, so the DR4 light-travel delay is subtracted analytically from the times instead
    Mn = 2*np.pi*(TOB - DR4['T'])/DR4['P']; E = Mn.copy()
    for _ in range(60): E = E - (E - DR4['e']*np.sin(E) - Mn)/(1 - DR4['e']*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1+DR4['e'])*np.sin(E/2), np.sqrt(1-DR4['e'])*np.cos(E/2))
    aKm = DR4['K']*DR4['P']*86400*math.sqrt(1-DR4['e']**2)/(2*math.pi)
    ltt = aKm*(1-DR4['e']**2)*np.sin(nu + DR4['w'])/(1 + DR4['e']*np.cos(nu))/299792.458/86400
    X = np.column_stack([np.ones_like(cyc), cyc, (KIND == 'S')*1.0]); Wt = 1/ERR**2
    for lab, yy in (('line', TOB), ('line + DR4 light travel', TOB - ltt)):
        c, *_ = np.linalg.lstsq(X*np.sqrt(Wt)[:, None], yy*np.sqrt(Wt), rcond=None); rr = yy - X@c
        say(f'{lab}: chi2 {np.sum(Wt*rr*rr):.0f} for {len(TOB)-3}')
    # coplanar three-body, started from DR4's outer orbit, m3 0.9
    starts = []
    for l1 in np.linspace(-math.pi, math.pi, 8, endpoint=False):
        starts.append([tb.x[0], tb.x[1], tb.x[2], tb.x[3], DR4['P'], math.sqrt(DR4['e'])*math.cos(DR4['w']), math.sqrt(DR4['e'])*math.sin(DR4['w']), DR4['T'], math.log10(0.9)])
        break
    r, M = fit(starts[0], nfev=400); p = r.x
    summarize('Coplanar, edge-on three-body fit', list(p), r, M)
    best_cop = (float(np.sum(r.fun**2)), list(map(float, p)))
    # mutual inclination grid (outer inc 30-150 deg, node -60..60 deg), each fitted with the rest free
    grid = [(i2, n2, list(p)) for i2, n2 in ((90, 5), (90, 10), (90, 20), (90, 40), (85, 0), (80, 0), (70, 0), (77, 0), (77, 15), (77, -15), (103, 0), (60, 0))]
    with mp.Pool(4) as pool: tg = pool.map(tilt_job, grid)
    say('Tilted outer orbits (outer inclination, node on the sky relative to the pair\'s; rest refitted): chi2 total / times')
    for i2, n2, ct, cti, x, di in sorted(tg, key=lambda z: z[2]):
        jm = math.degrees(math.acos(math.sin(math.radians(i2))*math.cos(math.radians(n2))))
        say(f'  inc2 {i2:5.1f}  node {n2:+5.1f}  mutual {jm:5.1f} deg: {ct:7.1f} / {cti:7.1f}   m3 {10**x[8]:.2f}  e2 {x[5]**2+x[6]**2:.3f}  pair di/dt {di:+.3f} deg/yr')
    ib = min(tg, key=lambda z: z[2])
    r2, M2t = fit(ib[4] + [ib[0], ib[1]], tilt=True, nfev=150)
    summarize('Best tilted fit, all free', list(r2.x), r2, M2t)
    # the pair's inclination change that solution implies (durations would show it)
    pp = list(r2.x); out = []
    for t in (1690.0, 2410.0, 2790.0, 3530.0, 4400.0):
        s = M2t.build(pp); s.integrate(t, exact_finish_time=1); orb = s.particles[1].orbit(primary=s.particles[0])
        out.append(f'BTJD {t:.0f}: i1 {math.degrees(orb.inc):.2f} deg')
    say('   pair inclination in the best tilted fit: ' + '; '.join(out))
    # what the constant eclipse durations allow: T14 = (P/pi) sqrt(S^2 - b^2)/a for a circular orbit, b = a cos i;
    # S = R1 + R2 for two main-sequence stars of the SB2 masses (R ~ M^0.8), T14 3.87 h (triples/duration-drift.csv)
    a_rs = 4.2084*(M1+M2)**(1/3)*o.period**(2/3); S = M1**0.8 + M2**0.8; T14 = 3.87/24
    b = math.sqrt(max(S*S - (T14*math.pi*a_rs/o.period)**2, 0)); dlnT = -b/(S*S - b*b)*a_rs*math.pi/180
    say(f'Durations: a {a_rs:.2f} Rsun, R1 + R2 ~ {S:.2f} Rsun, impact parameter ~ {b:.2f} Rsun ({b/S:.2f} of R1 + R2); '
        f'd ln T14 / di ~ {dlnT*100:.1f} % per degree, so 0.08 +- 0.10 %/yr allows |di/dt| < {0.28/abs(dlnT*100):.3f} deg/yr (2 sigma)')
    # forecast: model primary times against the mean ephemeris rebuilt above (Pr, Tr), 2027-2028 (TESS returns in sectors 119, 132)
    sim = M.build(list(p)); fc = [x for x in M.conj(sim, 4400.0, 5130.0, dt=0.2) if x[1] == 'P']
    oc_f = [(t, ((t - Tr) - Pr*round((t - Tr)/Pr))*1440) for t, k, y in fc]
    say('Forecast, coplanar model, primary O-C against the mean ephemeris (P ' + f'{Pr:.7f}, T0 {Tr:.5f}), every 60 d: '
        + '; '.join(f'BTJD {t:.0f} {o_:+.1f}' for t, o_ in oc_f[::16]))
    say(f'   range BTJD 4400-5130: {min(o_ for t, o_ in oc_f):+.1f} to {max(o_ for t, o_ in oc_f):+.1f} min; steepest change '
        f'{max(abs(oc_f[i+1][1]-oc_f[i][1]) for i in range(len(oc_f)-1)):.2f} min per cycle')
    # convention check: the same coplanar fit with DR4's outer omega turned 180 deg (prior and start)
    w0 = DR4['w']; DR4['w'] = w0 + math.pi
    sf = [p[0], p[1], p[2], p[3], DR4['P'], math.sqrt(DR4['e'])*math.cos(DR4['w']), math.sqrt(DR4['e'])*math.sin(DR4['w']), DR4['T'], math.log10(0.9)]
    rf, Mf = fit(sf, nfev=400); summarize('Convention check, outer omega + 180 deg (prior and start)', list(rf.x), rf, Mf)
    DR4['w'] = w0
    json.dump(dict(coplanar=best_cop, tilted=list(map(float, r2.x)), chi2_tilted=float(np.sum(r2.fun**2))),
              open('reviews/duet-findings/triples/r012-nbody-best.json', 'w'), indent=1)

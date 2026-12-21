"""R692 (TIC 184398115, 21.076 d): three-body fit of its nine TESS eclipse times and durations (triples/r692-events.csv,
best product per eclipse; sectors 3, 30, 97, 106) with Gaia DR4's spectroscopic tertiary as the outer orbit.
DR4 (NssMultipleOrbits SB2SB1; triples/dr4-sb-tertiary-orbits.csv and the house's full row) gives the inner pair K1 42.65,
K2 41.97 +- 0.92 km/s at 21.0731 d, e 0.177 (M sin^3 i = 1.26 Msun), and the pair's centre of mass on P2 486.86 +- 0.73 d,
e2 0.323 +- 0.066, omega2 89.1 +- 20.5 deg, K 8.97 +- 0.80 km/s, periastron BTJD 897.3 +- 21.3 (mass function 0.031 Msun).
The secondary eclipse trails the primary by 12.336 d (2018) to 12.85 d (2025-26) while the primary shortens from 6.46 to
5.86 h and the secondary lengthens from 5.15 to 5.58 h: the pair's periastron is turning. Read off each sector with the
low-e approximations (t2 - t1 - P/2 = (2P/pi) e cos w; T2/T1 = (1 + e sin w)/(1 - e sin w)), e stays at 0.17-0.18 and w
moves by about 30 deg in eight years.

Newtonian integration (rebound IAS15), observer on +z, light travel of the pair's centre of mass included. Inner masses
from DR4's SB2 amplitudes at the fitted inner inclination. Free: inner P1, sqrt(e1) cos/sin w1, time of the conjunction
nearest BTJD 2800, inner inclination i1; outer P2, sqrt(e2) cos/sin w2, periastron time, m3; R1 + R2 (sets the
durations); for the tilted fits the outer inclination and node. DR4's outer P2, e2, w2, T_p (taken modulo P2) and K are Gaussian
priors.
Data: the nine mid-times (fit error with a 0.2-min floor) and nine T14 (fit error with a 0.02-h floor), T14 taken as first
to last contact, where the sky separation of the two stars equals R1 + R2.
pip install rebound numpy scipy pandas.  Run from the repository root:
  python3 reviews/duet-findings/triples/r692_nbody.py > reviews/duet-findings/triples/r692-nbody-output.txt"""
import math, json, os, sys, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 2800.0; RSUN = 0.00465047; HW = 0.45; SWIN = 3.0   # contact and conjunction search half-windows, d
D = 'reviews/duet-findings/triples/'
ev = pd.read_csv(D + 'r692-events.csv')
ev = ev.sort_values('t_err').groupby(['kind', 'cycle']).head(1).sort_values('t_mid').reset_index(drop=True)
TOB = ev.t_mid.values; KIND = np.where(ev.kind == 'pri', 'P', 'S'); SEC = ev.sector.values
ERR = np.hypot(ev.t_err.values, 0.2/1440); T14 = ev.T14_h.values/24; ET14 = np.hypot(ev.T14_err_h.values, 0.02)/24
o = pd.read_csv(D + 'dr4-sb-tertiary-orbits.csv').set_index('row_id').loc['R692']
K1, K2i, E1DR4 = 42.64879850911414, 41.96675839332661, 0.1771831095468249
MSIN3 = 1.0361e-7*(K1+K2i)**3*o.period*(1-E1DR4**2)**1.5
DR4 = dict(P=o.period2, eP=o.period2_error, e=o.eccentricity2, ee=o.eccentricity2_error, w=math.radians(o.arg_periastron2),
           ew=math.radians(o.arg_periastron2_error), T=o.t_periastron2 + 936.875, eT=o.t_periastron2_error,
           K=o.semi_amplitude_primary2, eK=o.semi_amplitude_primary2_error)
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def kepler_M(nu, e):
    E = 2*math.atan2(math.sqrt(1-e)*math.sin(nu/2), math.sqrt(1+e)*math.cos(nu/2)); return E - e*math.sin(E)

NP = 11   # P1, a1, b1, Tc, i1, P2, a2, b2, T2, lm3, S
class Model:
    dur_map = None   # optional (chord T14, b/(R1+R2)) -> T14 as the data measure it (r952_trap.py)
    def __init__(self, tilt=False): self.tilt = tilt
    def masses(self, i1):
        M = MSIN3/math.sin(math.radians(i1))**3; return M*K2i/(K1+K2i), M*K1/(K1+K2i)
    def build(self, p):
        P1, a1, b1, Tc, i1, P2, a2, b2, T2, lm3 = p[:10]
        inc2, om2 = (math.radians(p[11]), math.radians(p[12])) if self.tilt else (math.radians(i1), 0.0)
        e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
        if e1 >= 0.6 or e2 >= 0.9: return None
        w1 = math.atan2(b1, a1); m1, m2 = self.masses(i1)
        # conjunction with star 2 in front (z > 0, toward the observer): true anomaly 90 deg - w1
        Mc = kepler_M(math.pi/2 - w1, e1); M0 = Mc + 2*math.pi*(EP - Tc)/P1
        sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = EP
        sim.add(m=m1); sim.add(m=m2, P=P1, e=e1, omega=w1, M=M0, inc=math.radians(i1), Omega=0.0)
        # w2 is DR4's arg_periastron2 of the pair (same convention as r012_nbody.py, checked by rv_check)
        sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), T=T2, inc=inc2, Omega=om2)
        sim.move_to_com(); self.m12 = (m1, m2); return sim
    def com(self, sim):
        (m1, m2), p1, p2 = self.m12, sim.particles[0], sim.particles[1]
        return (m1*p1.z + m2*p2.z)/(m1+m2), (m1*p1.vz + m2*p2.vz)/(m1+m2)
    def rel(self, sim):
        p1, p2 = sim.particles[0], sim.particles[1]
        return p2.x - p1.x, p2.y - p1.y, p2.z - p1.z
    def events(self, p):
        """model mid-time (light-time corrected) and T14 for each observed eclipse, in time order"""
        sim = self.build(p)
        if sim is None: return None
        S = p[10]*RSUN; out = []
        order = np.argsort(TOB)
        for j in order:
            t0 = TOB[j]; want = 1 if KIND[j] == 'P' else -1
            if t0 < sim.t: sim = self.build(p)
            sim.integrate(t0 - SWIN, exact_finish_time=1)
            # step to the conjunction of the right kind: x changes sign with z of the wanted sign
            dt = 0.05; t = sim.t; x0 = self.rel(sim); found = None
            while t < t0 + SWIN:
                sim.integrate(t + dt, exact_finish_time=1); x1 = self.rel(sim)
                if np.sign(x0[0]) != np.sign(x1[0]) and np.sign(x1[2]) == want:
                    u = x0[0]/(x0[0]-x1[0]); found = t + u*dt; break
                t += dt; x0 = x1
            if found is None: return None
            # contacts: sky separation = S, searched outward from the conjunction
            s2 = self.build(p) if found < sim.t - 0.5 else sim
            s2.integrate(found - HW, exact_finish_time=1)
            ts = np.arange(found - HW, found + HW, 0.005); rho = []
            for tt in ts:
                s2.integrate(tt, exact_finish_time=1); r = self.rel(s2); rho.append(math.hypot(r[0], r[1]))
            rho = np.array(rho); k = int(np.argmin(rho)); inn = rho < S
            if not inn[k]: dur = 0.0
            else:
                a = k
                while a > 0 and inn[a-1]: a -= 1
                b = k
                while b < len(ts)-1 and inn[b+1]: b += 1
                f = lambda i0, i1_: ts[i0] + (S - rho[i0])/(rho[i1_] - rho[i0])*(ts[i1_] - ts[i0]) if i0 >= 0 and i1_ < len(ts) else ts[max(min(i0, len(ts)-1), 0)]
                dur = f(b, b+1) - f(a-1, a) if a > 0 and b < len(ts)-1 else np.nan
                if self.dur_map is not None and np.isfinite(dur): dur = self.dur_map(dur, rho[k]/S)
            zc = self.com(s2)[0]   # pair centre of mass toward +z: light arrives earlier
            sim = s2
            out.append((j, found - zc/C, dur))
        res_t = np.empty(len(TOB)); res_d = np.empty(len(TOB))
        for j, tm, du in out: res_t[j] = tm; res_d[j] = du
        return res_t, res_d
    def K_outer(self, p):
        sim = self.build(p); v = []
        for t in np.linspace(EP, EP + p[5], 120):
            sim.integrate(t, exact_finish_time=1); v.append(-self.com(sim)[1])
        v = np.array(v)*1731.456837; return (v.max() - v.min())/2
    def prior(self, p):
        e2 = p[6]**2 + p[7]**2; w2 = math.atan2(p[7], p[6])
        dw = (w2 - DR4['w'] + math.pi) % (2*math.pi) - math.pi
        return np.array([(p[5]-DR4['P'])/DR4['eP'], (e2-DR4['e'])/DR4['ee'], dw/DR4['ew'], ((p[8]-DR4['T'] + p[5]/2) % p[5] - p[5]/2)/DR4['eT'],
                         (self.K_outer(p)-DR4['K'])/DR4['eK']])
    def F(self, p, use_dur=True):
        m = self.events(p)
        if m is None or not np.all(np.isfinite(m[1])): return np.full(2*len(TOB) + 5, 1e4)
        rt = (TOB - m[0])/ERR; rd = (T14 - m[1])/ET14 if use_dur else np.zeros(len(TOB))
        return np.concatenate([rt, rd, self.prior(p)])

LO = [20.9, -0.8, -0.8, 2795, 85.0, 470, -0.95, -0.95, 700, -1.3, 0.8]
HI = [21.2, 0.8, 0.8, 2825, 90.0, 505, 0.95, 0.95, 1100, 0.5, 3.0]
XS = [1e-4, 0.01, 0.01, 0.002, 0.05, 0.3, 0.02, 0.02, 3.0, 0.02, 0.01]
def fit(p0, tilt=False, nfev=300, fixed=None, use_dur=True):
    M = Model(tilt or fixed is not None); lo, hi, xs = list(LO), list(HI), list(XS)
    if fixed is not None:
        f = lambda q: M.F(list(q) + list(fixed), use_dur)
        r = least_squares(f, np.clip(p0[:NP], np.array(LO)+1e-9, np.array(HI)-1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=nfev)
        return r, M
    if tilt: lo += [20, -90]; hi += [160, 90]; xs += [1.0, 1.0]
    r = least_squares(lambda q: M.F(list(q), use_dur), np.clip(p0, np.array(lo)+1e-9, np.array(hi)-1e-9), bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    return r, M

def elements(M, p, t):
    s = M.build(p); s.integrate(t, exact_finish_time=1); orb = s.particles[1].orbit(primary=s.particles[0])
    return orb.e, math.degrees(orb.omega) % 360, math.degrees(orb.inc), orb.P

def summarize(tag, p, r, M):
    n = len(TOB); chi_t = float(np.sum(r.fun[:n]**2)); chi_d = float(np.sum(r.fun[n:2*n]**2)); pr = M.prior(p)
    e2 = p[6]**2 + p[7]**2; w2 = math.degrees(math.atan2(p[7], p[6])) % 360
    say(f'{tag}: chi2 times {chi_t:.1f}, durations {chi_d:.1f} (9 + 9); priors chi2 {float(np.sum(pr**2)):.1f} (P2, e2, w2, T2, K pulls '
        + ', '.join(f'{x:+.1f}' for x in pr) + ')')
    m1, m2 = M.masses(p[4])
    say(f'   inner P1 {p[0]:.5f}, e1 {p[1]**2+p[2]**2:.4f}, w1 {math.degrees(math.atan2(p[2], p[1]))%360:.1f} deg (at BTJD {EP:.0f}), i1 {p[4]:.2f} deg, '
        f'm1 {m1:.3f} m2 {m2:.3f}, R1 + R2 {p[10]:.3f} Rsun; outer P2 {p[5]:.2f} d, e2 {e2:.3f}, w2 {w2:.1f} deg, T2 {p[8]:.1f}, '
        f'm3 {10**p[9]:.3f} Msun, model K {M.K_outer(p):.2f} km/s' + (f'; outer inc {p[11]:.1f}, node {p[12]:+.1f} deg' if len(p) > NP else ''))
    mt, md = M.events(p)
    for j in range(n):
        say(f'     {KIND[j]} s{SEC[j]:3d} BTJD {TOB[j]:.4f}: O - model {(TOB[j]-mt[j])*1440:+6.2f} +- {ERR[j]*1440:.2f} min; '
            f'T14 {T14[j]*24:.3f} obs, {md[j]*24:.3f} model h')

def grid_job(args):
    k, p = args; T2 = DR4['T'] + k*DR4['P']/8
    q = list(p); q[5] = DR4['P']; q[6] = math.sqrt(DR4['e'])*math.cos(DR4['w']); q[7] = math.sqrt(DR4['e'])*math.sin(DR4['w']); q[8] = T2; q[9] = math.log10(0.45)
    lo = list(LO); hi = list(HI); lo[8] = T2 - 250; hi[8] = T2 + 250; M = Model(); best = None
    for P1 in (21.00, 21.03, 21.06):
        q[0] = P1
        r = least_squares(M.F, np.clip(q, np.array(lo)+1e-9, np.array(hi)-1e-9), bounds=(lo, hi), x_scale=XS, max_nfev=150)
        c = float(np.sum(r.fun**2))
        if best is None or c < best[0]: best = (c, list(map(float, r.x)), r.fun)
    c, x, fun = best
    return k, c, float(np.sum(fun[:9]**2)), float(np.sum(fun[9:18]**2)), [float(v) for v in fun[18:]], x

def forecast(M, p, t0, t1):
    """model primaries and secondaries between t0 and t1: (time, kind, T14 h)"""
    sim = M.build(p); S = p[10]*RSUN; out = []
    sim.integrate(t0, exact_finish_time=1); t = t0; x0 = M.rel(sim); dt = 0.05
    while t < t1:
        sim.integrate(t + dt, exact_finish_time=1); x1 = M.rel(sim)
        if np.sign(x0[0]) != np.sign(x1[0]):
            tc = t + x0[0]/(x0[0]-x1[0])*dt; kind = 'P' if x1[2] > 0 else 'S'
            s2 = M.build(p); s2.integrate(tc - 0.45, exact_finish_time=1); ts = np.arange(tc - 0.45, tc + 0.45, 0.005); rho = []
            for tt in ts:
                s2.integrate(tt, exact_finish_time=1); r = M.rel(s2); rho.append(math.hypot(r[0], r[1]))
            inn = np.array(rho) < S; du = inn.sum()*0.005*24
            if M.dur_map is not None and du > 0: du = M.dur_map(du, min(rho)/S)
            out.append((tc, kind, du))
        t += dt; x0 = x1
    return out

def tilt_job(args):
    inc2, node2, p0 = args
    r, M = fit(p0, fixed=(inc2, node2), nfev=60)
    x = list(map(float, r.x)) + [inc2, node2]
    di = (elements(M, x, 4250.0)[2] - elements(M, x, 1385.0)[2])/((4250.0-1385.0)/365.25)
    return inc2, node2, float(np.sum(r.fun**2)), float(np.sum(r.fun[:len(TOB)]**2)), float(np.sum(r.fun[len(TOB):2*len(TOB)]**2)), x, di

if __name__ == '__main__':
    say(f'R692 / TIC 184398115: {len(TOB)} eclipses ({(KIND=="P").sum()} P, {(KIND=="S").sum()} S), sectors {sorted(set(int(s) for s in SEC))}; '
        f'M sin^3 i of the pair {MSIN3:.3f} Msun (DR4 SB2)')
    # start: inner orbit from the sector-by-sector e cos w / e sin w (w ~ 330 deg at BTJD 2800 in the eclipse convention)
    best = None
    for w0 in np.radians(np.arange(0, 360, 30)):
        for i1 in (88.5,):
            # osculating P1 at BTJD 2800 sits ~0.35% below the mean eclipse period when m3 ~ 0.45 Msun
            p0 = [21.002, math.sqrt(0.175)*math.cos(w0), math.sqrt(0.175)*math.sin(w0), 2800.0 + ((1385.2626 - 2800.0) % 21.0755),
                  i1, DR4['P'], math.sqrt(DR4['e'])*math.cos(DR4['w']), math.sqrt(DR4['e'])*math.sin(DR4['w']), DR4['T'], math.log10(0.45), 1.8]
            Mx = Model(); f0 = Mx.F(p0)[:2*len(TOB)]
            c = float(np.sum(f0**2))
            if best is None or c < best[0]: best = (c, p0)
    say(f'start chi2 {best[0]:.0f}')
    r, M = fit(best[1], nfev=400)
    summarize('Coplanar three-body fit (times + durations + DR4 priors)', list(r.x), r, M)
    p = list(map(float, r.x))
    say('   inner orbit in the fit: ' + '; '.join(f'BTJD {t:.0f}: e {elements(M, p, t)[0]:.4f}, w {elements(M, p, t)[1]:.1f} deg, i {elements(M, p, t)[2]:.3f} deg'
                                                     for t in (1385.0, 2123.0, 3960.0, 4250.0)))
    json.dump(dict(coplanar=p), open(D + 'r692-nbody-best.json', 'w'), indent=1)
    w_a, w_b = elements(M, p, 1385.0)[1], elements(M, p, 4250.0)[1]
    say(f'   apsidal advance in the fit: {((w_b - w_a + 180) % 360 - 180)/((4250-1385)/365.25):+.2f} deg/yr')
    # outer-orbit phase: restart with DR4's P2, e2, w2 and the periastron moved by k/8 of the period (all priors on)
    say('Outer-orbit restarts (DR4 P2, e2, w2, m3 0.45; periastron at DR4 + k/8 P2; all free, all priors): total / times / durations; pulls P2 e2 w2 T2 K')
    with mp.Pool(4) as pool: gr = pool.map(grid_job, [(k, p) for k in range(8)])
    for k, c, ct, cd, pr, x in sorted(gr):
        e2 = x[6]**2+x[7]**2; w2 = math.degrees(math.atan2(x[7], x[6])) % 360
        say(f'  k {k}: {c:9.1f} / {ct:9.1f} / {cd:7.1f}; pulls ' + ' '.join(f'{v:+.1f}' for v in pr)
            + f'; P2 {x[5]:.2f} e2 {e2:.3f} w2 {w2:.1f} T2 {x[8]:.1f} (mod P2 {(x[8]-700) % x[5] + 700:.1f}) m3 {10**x[9]:.3f}')
    # the same with m3 pinned small: no tertiary pull, to show the apsidal turn needs it
    q = list(p); q[9] = math.log10(0.02)
    rq = least_squares(lambda z: Model().F(list(z[:9]) + [q[9]] + [z[9]])[:2*len(TOB)],
                       np.array(p[:9] + [p[10]]), bounds=(LO[:9] + [LO[10]], HI[:9] + [HI[10]]), x_scale=XS[:9] + [XS[10]], max_nfev=200)
    say(f'Tertiary of 0.02 Msun (no DR4 priors): chi2 times {np.sum(rq.fun[:len(TOB)]**2):.0f}, durations {np.sum(rq.fun[len(TOB):]**2):.0f}')
    # m3 scan with the rest free: the apsidal turn measures the tertiary's pull
    say('m3 scan (rest refitted, DR4 priors on P2, e2, w2, T2 only, K not used): m3, chi2 times + durations')
    for m3 in (0.25, 0.35, 0.45, 0.55, 0.7, 0.9):
        Mm = Model()
        def Fm(z):
            x = list(z[:9]) + [math.log10(m3)] + [z[9]]
            v = Mm.F(x); return v[:-1]
        rr = least_squares(Fm, np.array(p[:9] + [p[10]]), bounds=(LO[:9] + [LO[10]], HI[:9] + [HI[10]]), x_scale=XS[:9] + [XS[10]], max_nfev=120)
        x = list(rr.x[:9]) + [math.log10(m3)] + [rr.x[9]]
        say(f'   m3 {m3:.2f}: times {np.sum(rr.fun[:9]**2):7.1f}, durations {np.sum(rr.fun[9:18]**2):7.1f}, P2 e2 w2 T2 pulls '
            + ' '.join(f'{v:+.1f}' for v in rr.fun[18:22]) + f'; model K {Mm.K_outer(x):.2f} (DR4 {DR4["K"]:.2f} +- {DR4["eK"]:.2f})')
    # mutual inclination grid
    grid = [(i2, n2, p) for i2, n2 in ((p[4], 10), (p[4], 20), (p[4], 35), (p[4] - 10, 0), (p[4] - 20, 0), (p[4] + 15, 0), (p[4] - 30, 0), (p[4], -20))]
    with mp.Pool(4) as pool: tg = pool.map(tilt_job, grid)
    say('Tilted outer orbits (outer inclination, node relative to the pair; rest refitted): chi2 total / times / durations')
    for i2, n2, ct, cti, ctd, x, di in sorted(tg, key=lambda z: z[2]):
        jm = math.degrees(math.acos(math.cos(math.radians(x[4]))*math.cos(math.radians(i2)) + math.sin(math.radians(x[4]))*math.sin(math.radians(i2))*math.cos(math.radians(n2))))
        say(f'  inc2 {i2:6.1f} node {n2:+5.1f} mutual {jm:5.1f}: {ct:7.1f} / {cti:6.1f} / {ctd:6.1f}   m3 {10**x[9]:.2f}  pair di/dt {di:+.3f} deg/yr')
    # forecast: next eclipses 2027-2028 from the coplanar fit
    say('Forecast, coplanar fit: secondary minus primary and both durations (contacts on a 7.2-min grid), one pair a year')
    for t in (4600.0, 4965.0, 5330.0, 5695.0, 6060.0):
        fc = forecast(M, p, t, t + 22.0); pr_ = [x for x in fc if x[1] == 'P'][0]; se = [x for x in fc if x[1] == 'S' and x[0] > pr_[0]][:1]
        if not se: se = [x for x in forecast(M, p, pr_[0], pr_[0] + 22.0) if x[1] == 'S'][:1]
        e1, w1, i1, P1 = elements(M, p, pr_[0])
        say(f'   primary BTJD {pr_[0]:.3f}: secondary +{se[0][0]-pr_[0]:.3f} d; T14 primary {pr_[2]:.2f} h, secondary {se[0][2]:.2f} h; e {e1:.4f}, w {w1:.1f} deg')


"""R2164 (TIC 97712001): three-body fit of the 45+ TESS eclipse times (r2164-events.csv, from r2164_events.py) and
the extra dip at BTJD 2483.8409.  Newtonian integration (rebound IAS15), both orbits edge-on and coplanar (sky plane
x-y, observer at +z), light travel of the pair's centre of mass included.  Primary eclipse = star 2 in front.
Free: the pair's osculating P1, sqrt(e1)cos/sin w1, mean longitude, and the tertiary's P2, sqrt(e2)cos/sin w2, mean
longitude, log m3, at BTJD 2500.  Errors: each eclipse's fit error with a 1-min floor in quadrature.  The dip enters
as one residual: sky distance of star 3 from the nearer inner star at 2483.8409, sigma 0.005 au.
Timing fixes mass ratios, not the scale (dynamics are scale-free; light travel is small), so the total inner mass is
held at 2.0 Msun and q = m2/m1 scanned.  Also: the same fit with the outer node turned 6 deg on the sky (mutual
inclination 6 deg) and the pair's sky offset at conjunction it implies; where star 3 crosses an inner star inside
the observed sectors; forecast eclipse times and passages of star 3 in front, 2026 December to 2028 December
(r2164-forecast.csv).
pip install rebound numpy scipy.   python3 r2164_nbody.py  (about 15 min on 4 cores)"""
import os, csv, json, math, multiprocessing as mp
import numpy as np, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 2500.0; TT = 2483.8409
P_REL = 5.989396019; T0_REL = 2602.2703546; PH2_REL = 0.52211
EV = [r for r in csv.DictReader(open(os.path.join(HERE, 'r2164-events.csv')))]
TOB = np.array([float(r['t_mid']) for r in EV]); KIND = np.array([r['kind'] for r in EV])
ERR = np.hypot(np.array([float(r['err_min']) for r in EV]), 1.0) / 1440
SEC = np.array([int(r['sector']) for r in EV])
WIN = [(TOB[SEC == s].min() - 3.5, TOB[SEC == s].max() + 3.5) for s in sorted(set(SEC))]
# start: from a guided grid over P2 45-260 d, e2, w2 with the dip's outer conjunction imposed, then free polishing
P_START = [5.971603, 0.199531, 0.126198, 1.008234, 82.853539, 0.295072, 0.490150, 2.507650, -0.149552]
LO = [5.95, -0.7, -0.7, -40, 20, -0.95, -0.95, -40, -1.5]; HI = [6.03, 0.7, 0.7, 40, 1500, 0.95, 0.95, 40, 0.8]
XS = [1e-5, 0.02, 0.02, 0.01, 0.5, 0.02, 0.02, 0.01, 0.05]
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

class Model:
    def __init__(self, m1, m2, om2=0.0): self.m1, self.m2, self.om2 = m1, m2, om2
    def build(self, p):
        P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
        e1 = a1 * a1 + b1 * b1; e2 = a2 * a2 + b2 * b2
        if e1 >= 0.9 or e2 >= 0.95: return None
        sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'
        sim.add(m=self.m1); sim.add(m=self.m2, P=P1, e=e1, omega=math.atan2(b1, a1), l=l1, inc=math.pi / 2, Omega=0.0)
        sim.add(m=10 ** lm3, P=P2, e=e2, omega=math.atan2(b2, a2), l=l2, inc=math.pi / 2, Omega=self.om2)
        sim.move_to_com(); sim.t = EP; return sim
    def state(self, sim):
        p1, p2 = sim.particles[0], sim.particles[1]
        return (p2.x - p1.x, p2.vx - p1.vx, p2.z - p1.z, (self.m1 * p1.z + self.m2 * p2.z) / (self.m1 + self.m2), p2.y - p1.y)
    def conj(self, sim, a, b, dt=0.2):
        """pair conjunctions between a and b: (observer time, kind, sky offset perpendicular to the orbit, au)"""
        out = []; sim.integrate(a, exact_finish_time=1); t = a; s0 = self.state(sim)
        while t < b:
            sim.integrate(t + dt, exact_finish_time=1); s1 = self.state(sim)
            if np.sign(s0[0]) != np.sign(s1[0]):
                x0, v0, x1, v1 = s0[0], s0[1], s1[0], s1[1]; u = x0 / (x0 - x1)
                for _ in range(6):
                    H = (2*u**3-3*u**2+1)*x0+(u**3-2*u**2+u)*dt*v0+(-2*u**3+3*u**2)*x1+(u**3-u**2)*dt*v1
                    dH = (6*u**2-6*u)*x0+(3*u**2-4*u+1)*dt*v0+(-6*u**2+6*u)*x1+(3*u**2-2*u)*dt*v1
                    u -= H / dH
                f = lambda k: s0[k] + u * (s1[k] - s0[k])
                out.append((t + u * dt - f(3) / C, 'P' if f(2) > 0 else 'S', f(4)))
            t += dt; s0 = s1
        return out
    def times(self, p, wins):
        res = []
        for a, b in wins:
            sim = self.build(p)
            if sim is None: return None
            if b <= EP: sim.integrate(a - 0.5, exact_finish_time=1)
            res += self.conj(sim, a, b)
        return res
    def resid(self, p, tob=TOB, kind=KIND):
        m = self.times(p, WIN)
        if m is None: return np.full(len(tob), 10.0)
        r = np.empty(len(tob))
        for k in 'PS':
            mk = np.sort([x[0] for x in m if x[1] == k]); sel = kind == k
            i = np.clip(np.searchsorted(mk, tob[sel]), 1, len(mk) - 1)
            near = np.where(np.abs(mk[i] - tob[sel]) < np.abs(mk[i - 1] - tob[sel]), mk[i], mk[i - 1])
            r[sel] = tob[sel] - near
        return r
    def dip(self, p, t=TT):
        sim = self.build(p); sim.integrate(t, exact_finish_time=1); ps = sim.particles
        zc = (self.m1 * ps[0].z + self.m2 * ps[1].z) / (self.m1 + self.m2)
        d = [abs(ps[2].x - ps[0].x), abs(ps[2].x - ps[1].x)]
        return min(d), int(np.argmin(d)) + 1, ps[2].z - zc
    def F(self, p): return np.append(self.resid(p) / ERR, self.dip(p)[0] / 0.005)
    def fit(self, p0, nfev=200):
        r = least_squares(self.F, np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=nfev)
        return r

def fit_q(q, om2=0.0):
    m1 = 2.0 / (1 + q); M = Model(m1, 2.0 - m1, math.radians(om2)); r = M.fit(P_START)
    return q, om2, float(np.sum(r.fun ** 2)), list(map(float, r.x))

if __name__ == '__main__':
    say(f'R2164 / TIC 97712001: {len(TOB)} eclipse times ({(KIND=="P").sum()} P, {(KIND=="S").sum()} S), sectors {[int(s) for s in sorted(set(SEC))]}')
    M0 = Model(2.0 / 1.66, 2.0 - 2.0 / 1.66)
    # two-body reference: tertiary of 1e-6 Msun, inner elements fitted
    tb = least_squares(lambda q: M0.resid(list(q) + [500, 0.1, 0.1, 0, -6]) / ERR, [5.98914, 0.0916, -0.2863, 1.0306],
                       bounds=([5.985, -0.5, -0.5, -20], [5.994, 0.5, 0.5, 20]), x_scale=[1e-4, 0.05, 0.05, 0.05], max_nfev=200)
    say(f'Two bodies (Keplerian pair, light travel nil): chi2 {np.sum(tb.fun**2):.0f} for {len(TOB)} times, rms {np.sqrt(np.mean((tb.fun*ERR*1440)**2)):.1f} min')
    with mp.Pool(4) as pool: scan = pool.starmap(fit_q, [(q, 0.0) for q in (0.5, 0.58, 0.62, 0.64, 0.67, 0.70, 0.72, 0.76, 0.85, 1.0)] + [(0.66, 6.0)])
    say('Coplanar three-body fits, M1 + M2 = 2.0 Msun held, q = m2/m1 scanned:')
    for q, om, c, x in scan[:-1]:
        say(f'  q {q:.2f}: chi2 {c:7.1f}  P2 {x[4]:.2f} d  e2 {x[5]**2+x[6]**2:.3f}  w2 {math.degrees(math.atan2(x[6],x[5])):.0f} deg  m3 {10**x[8]:.2f} Msun  e1 {x[1]**2+x[2]**2:.3f}')
    qq = np.array([s[0] for s in scan[1:8]]); cc = np.array([s[2] for s in scan[1:8]])
    a, b, c0 = np.polyfit(qq, cc, 2); q0 = -b / (2 * a)
    say(f'  parabola through q 0.58-0.76: q = {q0:.3f} +- {1/math.sqrt(a):.3f} (delta chi2 = 1, with the 1-min floor), chi2 min {np.polyval([a,b,c0],q0):.1f}')
    m1 = 2.0 / (1 + q0); M = Model(m1, 2.0 - m1); r = M.fit(P_START, 400); p = r.x
    J = r.jac; dof = len(r.fun) - len(p); cov = np.linalg.pinv(J.T @ J); e = np.sqrt(np.diag(cov))
    S = np.random.default_rng(1).multivariate_normal(p, cov, 500)
    e2s = S[:, 5]**2 + S[:, 6]**2; w2s = np.degrees(np.arctan2(S[:, 6], S[:, 5])); m3s = 10**S[:, 8]
    say(f'Best (q {q0:.3f}, m1 {m1:.3f}, m2 {2-m1:.3f}): chi2 {np.sum(r.fun**2):.1f} for {dof} dof; P2 {p[4]:.3f} +- {e[4]:.3f} d, '
        f'e2 {np.median(e2s):.3f} +- {np.std(e2s):.3f}, w2 {np.median(w2s):.1f} +- {np.std(w2s):.1f} deg, m3 {np.median(m3s):.3f} +- {np.std(m3s):.3f} Msun '
        f'(m3/(m1+m2) {np.median(m3s)/2:.3f}); inner at BTJD 2500: P1 osculating {p[0]:.5f}, e1 {p[1]**2+p[2]**2:.4f}, w1 {math.degrees(math.atan2(p[2],p[1])):.1f} deg')
    a2 = (G * (2.0 + 10**p[8]) * (p[4] / (2 * math.pi))**2) ** (1/3)
    a1 = (G * 2.0 * (5.9894 / (2 * math.pi))**2) ** (1/3); e2m = float(np.median(e2s)); qo = 10**p[8] / 2.0
    crit = 2.8 * (1 + qo)**0.4 * (1 + e2m)**0.4 / (1 - e2m)**1.2
    say(f'  outer a {a2:.3f} au, inner a {a1:.4f} au (both scale as (M/2 Msun)^1/3), a2/a1 {a2/a1:.2f}, P2/P1 {p[4]/5.9894:.2f}, '
        f'outer periastron {a2*(1-e2m):.3f} au; Mardling-Aarseth limit a2/a1 > {crit:.2f}')
    res = M.resid(list(p)) * 1440
    say('  residuals (min): ' + ' '.join(f'{x:+.1f}' for x in res) + f'; rms {np.sqrt(np.mean(res**2)):.2f}')
    d, which, dz = M.dip(list(p))
    say(f'  dip: star 3 is {d:.4f} au (sky) from star {which} at BTJD {TT}, {"in front" if dz > 0 else "behind"} ({dz:+.3f} au along the line of sight)')
    # apsidal motion and e1 in the model, sampled at the sectors
    sim = M.build(list(p)); ws = []
    for t in (1479, 2214, 2487, 2512, 2538, 3275, 3676, 4100):
        s2 = M.build(list(p)); s2.integrate(t, exact_finish_time=1); o = s2.particles[1].orbit(primary=s2.particles[0])
        ws.append((t, o.e, math.degrees(o.omega) % 360))
    say('  model inner orbit (osculating e, w) at BTJD: ' + '; '.join(f'{t}: {ee:.3f}, {w:.0f} deg' for t, ee, w in ws))
    # mutual inclination 6 deg
    q6, om, c6, x6 = scan[-1]; m16 = 2.0 / 1.66; M6 = Model(m16, 2.0 - m16, math.radians(6.0))
    y6 = [(t, y) for t, k, y in M6.times(x6, WIN) if k == 'P']
    say(f'Outer node turned 6 deg on the sky (q 0.66): chi2 {c6:.1f}; the pair\'s sky offset at primary conjunction moves from '
        f'{y6[0][1]:+.4f} au ({y6[0][0]:.0f}) to {y6[-1][1]:+.4f} au ({y6[-1][0]:.0f}), against R1 + R2 ~ 0.0098 au from the 5.5-h eclipses')
    # star-3 crossings in the observed windows (coplanar model)
    say('Star 3 lined up with an inner star (sky |dx| < 0.006 au) inside the observed sectors, coplanar model; '
        'distance = star 3 from the pair along the line of sight (+ toward us):')
    for a_, b_ in WIN:
        s3 = M.build(list(p)); s3.integrate(a_, exact_finish_time=1); t = a_; ev = {}
        while t < b_:
            s3.integrate(t, exact_finish_time=1); ps = s3.particles
            zc = (M.m1 * ps[0].z + M.m2 * ps[1].z) / (M.m1 + M.m2)
            for i in (0, 1):
                dx = abs(ps[2].x - ps[i].x)
                if dx < 0.006:
                    k = (i, round(t / 3)); e_ = ev.setdefault(k, [t, t, 1, 0, 0])
                    e_[1] = t
                    if dx < e_[2]: e_[2], e_[3], e_[4] = dx, t, ps[2].z - zc
            t += 0.02
        for (i, _), (t1, t2, dmin, tmin, dz) in sorted(ev.items(), key=lambda kv: kv[1][0]):
            say(f'  BTJD {tmin:.2f} ({t1:.2f}-{t2:.2f}): star 3 {"in front of" if dz > 0 else "behind"} star {i+1}, closest {dmin:.4f} au, {dz:+.3f} au')
    # forecast from 2026 December 20 (BTJD 4394.8) for two years
    from astropy.time import Time
    F0, F1 = 4394.8, 5125.0
    iso = lambda t: Time(t + 2457000, format='jd').iso[:16]
    rows = []
    sim = M.build(list(p))
    for t, k, y in M.conj(sim, F0, F1):
        n = round((t - T0_REL) / P_REL - (0 if k == 'P' else PH2_REL)); tr = T0_REL + (n + (0 if k == 'P' else PH2_REL)) * P_REL
        rows.append(dict(kind=k, btjd=round(t, 4), utc=iso(t), release_btjd=round(tr, 4), model_minus_release_min=round((t - tr) * 1440, 1)))
    with open(os.path.join(HERE, 'r2164-forecast.csv'), 'w', newline='') as f:
        W = csv.DictWriter(f, list(rows[0])); W.writeheader(); W.writerows(rows)
    for k in 'PS':
        o = [r_['model_minus_release_min'] for r_ in rows if r_['kind'] == k]
        say(f'Forecast BTJD {F0}-{F1} ({iso(F0)[:10]} to {iso(F1)[:10]}), {k}: model minus release ephemeris {min(o):+.0f} to {max(o):+.0f} min')
    say('Star 3 in front of an inner star in the same span (coplanar model, sky |dx| < 0.006 au; whether it eclipses depends on a tilt of order 1 deg):')
    s3 = M.build(list(p)); s3.integrate(F0, exact_finish_time=1); t = F0; ev = {}
    while t < F1:
        s3.integrate(t, exact_finish_time=1); ps = s3.particles
        zc = (M.m1 * ps[0].z + M.m2 * ps[1].z) / (M.m1 + M.m2)
        if ps[2].z - zc > 0:
            for i in (0, 1):
                dx = abs(ps[2].x - ps[i].x)
                if dx < 0.006:
                    e_ = ev.setdefault((i, round(t / 3)), [1, 0])
                    if dx < e_[0]: e_[0], e_[1] = dx, t
        t += 0.02
    for (i, _), (dmin, tmin) in sorted(ev.items(), key=lambda kv: kv[1][1]):
        say(f'  BTJD {tmin:.2f} ({iso(tmin)} UTC): star 3 in front of star {i+1}, closest {dmin:.4f} au')
    json.dump(dict(q=q0, p=list(map(float, p)), err=list(map(float, e))), open(os.path.join(HERE, 'r2164-nbody-best.json'), 'w'))
    open(os.path.join(HERE, 'r2164-nbody-output.txt'), 'w').write('\n'.join(OUT) + '\n')

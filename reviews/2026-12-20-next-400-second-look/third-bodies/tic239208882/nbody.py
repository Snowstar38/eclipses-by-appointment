"""TIC 239208882: three-body fits (rebound IAS15) of its ten TESS eclipse times and e sin w per sector, then a check of
every minimum against Gaia DR4 G epoch photometry (2014.9-2020.0) and Gaia's spectroscopic period.

Bodies: star 1 (1.00 Msun), star 2 (0.28 Msun) [mean density of star 1 from the eclipse model, R2/R1 and Gaia's K1 =
20.4 km/s: analytic.py], third body m3 free. Observer on +z; primary eclipse = star 2 in front; light-travel time of
the pair's centre of mass included. Jacobi elements at BTJD 2550; inner inclination 88.6 deg; outer orbit coplanar
(--tilt DEG turns the outer node by a fixed angle and adds the constancy of cos i as data; coded, not run).
Nine parameters: inner P1 and conjunction time (solved exactly inside the model so that the first primary and the s72
primary sit on the observed times: anchor()), sqrt(e1) cos/sin w1; outer P2, sqrt(e2) cos/sin w2, mean longitude, log m3.
Data: five primary and five secondary mid-times (TESS-SPOC SAP, events.csv; errors with a 0.5-min floor) and e sin w of
the three sectors (mean of the three products, epochs.csv: level +-0.04, changes between sectors +-0.02).
e cos w per sector is not fitted separately: it is the secondary-minus-primary interval, already in the times.
Search: about 3300 random outer orbits (P2 70-900 d log-uniform, e2 0-0.75 with the outer periastron beyond 2.8 inner
semi-axes, any orientation and phase, m3 0.02-2 Msun) scored with the timing errors widened to 8 min; the ten best and
the best of each P2 band are polished by least squares (8 min, then the real errors). The surface is rugged: the list
of minima is a sample, not a complete census.
Gaia check (not in the fit): model primaries and secondaries 2014.9-2020.0 against the 85 G visits (trial/visits.csv of
the next-400 staging; 75 ppt primary, 4 ppt assumed G secondary); chi2_G with 2 ppt per visit, capped at 25 per visit;
and the model's mean primary period over BTJD -120..1860 against Gaia's 17.1063 +- 0.0053 d. refine_gaia.py then looks
for a neighbour of each minimum that also passes the Gaia visits.
Run from the repository root (2 processes, about 6 min):
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/nbody.py
Writes nbody-solutions.json (distinct minima) and nbody-output.txt."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..', '..')
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 2550.0; M1, M2 = 1.00, 0.28; INC = math.radians(88.6)
ev = pd.read_csv(os.path.join(HERE, 'events.csv')); ev = ev[ev['product'] == 'tess-spoc'].sort_values('t_mid').reset_index(drop=True)
TOB = ev.t_mid.values; KIND = np.where(ev.kind == 'primary', 1, -1); ERR = np.hypot(ev.t_err_min.values, 0.5)/1440
ep = pd.read_csv(os.path.join(HERE, 'epochs.csv')); _g = ep.groupby('sector')
TEP = _g.btjd.mean().values; ESW = _g.esinw.mean().values          # mean of the three products
ESW_LEVEL_ERR, ESW_DIFF_ERR = 0.04, 0.02                             # the products differ by 0.07 in level, 0.01 in the changes
TILT = float(sys.argv[sys.argv.index('--tilt') + 1]) if '--tilt' in sys.argv else 0.0


def build(p, P2):
    P1, a1, b1, Tc, a2, b2, lam2, lm3 = p[:8]; P1 = P1 + PREF; Tc = Tc + TOB[0]   # the fit carries P1 - 17.104 and Tc - first primary
    e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
    if e1 >= 0.7 or e2 >= 0.85 or e1 < 1e-4: return None
    if (P2/(P1 + 0.0))**(2/3)*(1 - e2) < 2.6: return None          # outer periastron inside 2.6 inner semi-axes: unstable
    w1 = math.atan2(b1, a1); w2 = math.atan2(b2, a2)
    nu = math.pi/2 - w1; E = 2*math.atan2(math.sqrt(1 - e1)*math.sin(nu/2), math.sqrt(1 + e1)*math.cos(nu/2)); Mc = E - e1*math.sin(E)
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = EP
    sim.add(m=M1); sim.add(m=M2, P=P1, e=e1, omega=w1, M=Mc + 2*math.pi*(EP - Tc)/P1, inc=INC, Omega=0.0)
    if TILT == 0: sim.add(m=10**lm3, P=P2, e=e2, omega=w2, M=lam2 - w2, inc=INC, Omega=0.0)
    else: sim.add(m=10**lm3, P=P2, e=e2, omega=w2, M=lam2 - w2, inc=INC, Omega=math.radians(TILT))
    sim.move_to_com(); return sim


def conj(sim, t0, want, direction=1):
    """integrate to the conjunction of the wanted kind (1 primary, -1 secondary) nearest t0: first a jump from the
    osculating inner orbit (true anomaly 90 deg - w, or 270 deg - w), then Newton steps on the sky-projected separation"""
    sim.integrate(t0, exact_finish_time=1)
    for _ in range(2):
        o = sim.particles[1].orbit(primary=sim.particles[0]); e = o.e
        nu = (math.pi/2 if want == 1 else 3*math.pi/2) - (o.omega + (o.Omega if abs(math.sin(o.inc)) > 1e-9 else 0)*0)
        E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); dM = (E - e*math.sin(E) - o.M + math.pi) % (2*math.pi) - math.pi
        sim.integrate(sim.t + dM/o.n, exact_finish_time=1)
    for _ in range(8):
        p1, p2 = sim.particles[0], sim.particles[1]
        dx, dy, dvx, dvy = p2.x - p1.x, p2.y - p1.y, p2.vx - p1.vx, p2.vy - p1.vy
        dt = -(dx*dvx + dy*dvy)/(dvx*dvx + dvy*dvy)
        if abs(dt) < 1e-9: break
        sim.integrate(sim.t + max(-0.3, min(0.3, dt)), exact_finish_time=1)
    p1, p2 = sim.particles[0], sim.particles[1]
    ok = np.sign(p2.z - p1.z) == want
    zc = (M1*p1.z + M2*p2.z)/(M1 + M2)
    b = math.hypot(p2.x - p1.x, p2.y - p1.y)
    return sim.t - zc/C, b, ok


def model(p, P2):
    sim = build(p, P2)
    if sim is None: return None
    try:
        tm = []; es = []; k = 0; cb = []
        for j in range(len(TOB)):
            while k < len(TEP) and TEP[k] < TOB[j]:
                sim.integrate(TEP[k], exact_finish_time=1); o = sim.particles[1].orbit(primary=sim.particles[0]); es.append(o.e*math.sin(o.omega)); k += 1
                cb.append(math.cos(o.inc))
            t, b, ok = conj(sim, TOB[j], KIND[j])
            if not ok: return None
            tm.append(t)
        while k < len(TEP):
            sim.integrate(TEP[k], exact_finish_time=1); o = sim.particles[1].orbit(primary=sim.particles[0]); es.append(o.e*math.sin(o.omega)); cb.append(math.cos(o.inc)); k += 1
        return np.array(tm), np.array(es), np.array(cb)
    except Exception:
        return None


def esw_res(es):
    d = es - ESW
    return np.array([d.mean()/ESW_LEVEL_ERR, (d[1] - d[0])/ESW_DIFF_ERR, (d[2] - d[0])/ESW_DIFF_ERR])


COSI_ERR = 0.0007
PREF = 17.104
DS = np.array([1e-3, 1e-4, 1e-4, 1e-3, 1e-3, 1e-3, 1e-4, 1e-3])   # relative finite-difference steps (the default 1.5e-8 is below the integrator's noise)


def resid(p, P2, floor=0.0):
    """floor (min) is added in quadrature to the timing errors: the fits start with 60 and 8 min and end with 0"""
    m = model(p, P2)
    if m is None: return np.full(len(TOB) + len(TEP) + (2 if TILT else 0), 1e3)
    r = [(m[0] - TOB)/np.hypot(ERR, floor/1440), esw_res(m[1])]
    if TILT: r.append((m[2][1:] - m[2][0])/COSI_ERR)
    return np.concatenate(r)


IA, IB = 0, 8          # anchors: first primary (s46) and the s72 primary


def anchor(q, P2):
    """inner period and epoch that put the model's first and last primaries on the observed ones (secant steps), for the
    other six parameters q = sqrt(e1) cos w1, sqrt(e1) sin w1, sqrt(e2) cos w2, sqrt(e2) sin w2, lam2, log m3.
    This removes the two stiff directions (the perturber shifts the mean inner period) from the search."""
    x = np.array([ANCH[0], q[0], q[1], ANCH[1], q[2], q[3], q[4], q[5]]); ncyc = round((TOB[IB] - TOB[IA])/PREF)
    for _ in range(5):
        m = model(x, P2)
        if m is None: return None, None
        d0 = m[0][IA] - TOB[IA]; dP = ((m[0][IB] - m[0][IA]) - (TOB[IB] - TOB[IA]))/ncyc
        if abs(d0) < 1e-5 and abs(dP) < 2.5e-7: break
        x[3] -= d0; x[0] -= dP
    return x, m


ANCH = [0.0, 0.0]


def resid2(q, floor=0.0):
    """q[6] = P2. Residuals of the eight non-anchor times and the three e sin w (and cos i changes for tilted fits)"""
    x, m = anchor(q[:6], q[6])
    if m is None: return np.full(len(TOB) + len(TEP) + (2 if TILT else 0), 1e3)
    r = [(m[0] - TOB)/np.hypot(ERR, floor/1440), esw_res(m[1])]
    if TILT: r.append((m[2][1:] - m[2][0])/COSI_ERR)
    return np.concatenate(r)


QLO = np.array([-0.8, -0.8, -0.92, -0.92, -40, -2.5, 60.0]); QHI = np.array([0.8, 0.8, 0.92, 0.92, 40, 0.5, 1600.0])


def sample(seed):
    """random outer orbits (inner e1, w1 at the photometric values): chi2 with the timing errors widened to 8 min"""
    rng = np.random.default_rng(seed); out = []
    e1 = 0.2445; w1 = math.radians(183)
    for _ in range(NSAMP):
        P2 = math.exp(rng.uniform(math.log(P2LO), math.log(P2HI))); e2 = rng.uniform(0, 0.75); w2 = rng.uniform(0, 2*math.pi)
        if (P2/17.1)**(2/3)*(1 - e2) < 2.8: continue
        q = np.array([math.sqrt(e1)*math.cos(w1), math.sqrt(e1)*math.sin(w1), math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2), rng.uniform(0, 2*math.pi), rng.uniform(-1.7, 0.3), P2])
        out.append((float(np.sum(resid2(q, 8.0)**2)), q))
    return out


def polish(q0):
    xs = np.array([1e-2, 1e-2, 0.05, 0.05, 0.1, 0.05, q0[6]*0.01]); ds = np.array([1e-4, 1e-4, 1e-3, 1e-3, 1e-4, 1e-3, 1e-5])
    try:
        for fl, nf in ((8.0, 25), (0.0, 60)):
            r = least_squares(resid2, q0, args=(fl,), bounds=(QLO, QHI), x_scale=xs, diff_step=ds, xtol=1e-10, ftol=1e-9, max_nfev=nf); q0 = r.x
    except Exception as ex:
        print('fit failed', repr(ex)[:100], flush=True); return None
    x, m = anchor(q0[:6], q0[6])
    if x is None: return None
    return dict(chi2=float(np.sum(r.fun**2)), P2=q0[6], m3=10**x[7], e2=x[4]**2 + x[5]**2, w2=math.degrees(math.atan2(x[5], x[4])) % 360, lam2=math.degrees(x[6]) % 360,
                P1=x[0] + PREF, e1=x[1]**2 + x[2]**2, w1=math.degrees(math.atan2(x[2], x[1])) % 360, Tc=x[3] + TOB[0], p=list(map(float, x)),
                res_min=[round(float(v), 2) for v in (m[0] - TOB)*1440], esw_model=[round(float(v), 4) for v in m[1]], cosi_model=[round(float(v), 5) for v in m[2]])


NSAMP = 1300; P2LO, P2HI = 70.0, 900.0


def gaia_visits():
    V = pd.read_csv(os.path.join(ROOT, 'reviews', '2026-12-20-next-400', 'trial', 'visits.csv'), dtype={'tic': str}); v = V[V.tic == '239208882']
    t = Time(v.g_obs_time.values + 2455197.5, format='jd', scale='tcb').tdb.jd - 2457000
    f = 10**(-0.4*(v.g_mag.values - np.median(v.g_mag.values)))
    return t, (1 - f)*1e3


def all_conj(p, P2, t0, t1, step_guess=17.104):
    """every primary and secondary conjunction time between t0 and t1 (either side of the epoch), with the impact b (units AU)"""
    out = []
    for sgn in (1, -1):
        sim = build(p, P2)
        if sim is None: return None
        lastP = None; Tc0 = p[3] + TOB[0]
        # walk primaries one inner period at a time, secondaries from the osculating phase
        t = Tc0; per = p[0] + PREF
        while (t < t1 if sgn == 1 else t > t0):
            try:
                tc, b, ok = conj(sim, t, 1)
                if not ok: break
            except Exception: break
            if lastP is not None: per = abs(sim.t - lastP)
            lastP = sim.t
            if t0 <= tc <= t1 and not (sgn == -1 and abs(sim.t - Tc0) < 1): out.append((tc, 'P', b))
            o = sim.particles[1].orbit(primary=sim.particles[0]); e, w = o.e, o.omega
            Ms = []
            for nu in (math.pi/2 - w, 3*math.pi/2 - w):
                E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); Ms.append(E - e*math.sin(E))
            ph = ((Ms[1] - Ms[0]) % (2*math.pi))/(2*math.pi)
            tsg = sim.t + ph*per if sgn == 1 else sim.t - (1 - ph)*per
            tpn = sim.t
            ts, bs, oks = conj(sim, tsg, -1)
            if oks and t0 <= ts <= t1: out.append((ts, 'S', bs))
            t = tpn + sgn*per
    out.sort(); return out


def shape(dt_h, T14=4.0, depth=75.0, fin=0.45):
    """trapezoid in ppt: T14 hours, ingress = fin*T14/2 each side"""
    x = np.abs(dt_h); h = T14/2; ing = fin*h
    return depth*np.clip((h - x)/ing, 0, 1)


def gaia_check(p, P2, tg, yg):
    cj = all_conj(p, P2, -120, 1860)
    if cj is None or len(cj) < 100: return None
    tp = np.array([c[0] for c in cj if c[1] == 'P']); ts = np.array([c[0] for c in cj if c[1] == 'S'])
    m = np.zeros(len(tg))
    for i, t in enumerate(tg):
        m[i] = shape((t - tp[np.argmin(np.abs(tp - t))])*24) + shape((t - ts[np.argmin(np.abs(ts - t))])*24, 3.9, 4.0, 0.5)
    c = np.minimum(((yg - m)/2.0)**2, 25.0)
    n = np.arange(len(tp)); Pm = np.polyfit(n, tp, 1)[0]
    worst = [(round(float(tg[i]), 3), round(float(m[i]), 1), round(float(yg[i]), 1)) for i in np.argsort(-c)[:3] if c[i] > 6]
    return float(c.sum()), float(Pm), worst, tp, ts


def main():
    tag = f'-tilt{TILT:g}' if TILT else ''
    out = []
    def say(*a):
        s = ' '.join(str(x) for x in a); print(s, flush=True); out.append(s)
    ndat = len(TOB) + len(TEP) + (2 if TILT else 0)
    with mp.Pool(2) as pool: S = [x for r in pool.map(sample, range(4)) for x in r]
    S.sort(key=lambda x: x[0]); c = np.array([x[0] for x in S]); Q = np.array([x[1] for x in S])
    say(f'TIC 239208882 three-body search{" (outer node turned by %g deg)" % TILT if TILT else " (coplanar)"}: {ndat} data (two primaries are anchors), 9 parameters; m1 {M1}, m2 {M2} Msun')
    say(f'random search: {len(S)} outer orbits, P2 {P2LO:g}-{P2HI:g} d; chi2 (8-min floor) without a third body about {np.sum(resid2(np.r_[Q[0][:4], 0, -2.5, 300.0], 8.0)**2):.0f}')
    for a_, b_ in ((70, 110), (110, 160), (160, 230), (230, 330), (330, 480), (480, 700), (700, 1000), (1000, 1500)):
        w = (Q[:, 6] >= a_) & (Q[:, 6] < b_)
        if w.any(): say(f'  P2 {a_}-{b_} d: {w.sum()} samples, best chi2(8 min) {c[w].min():.1f}, m3 there {10**Q[w][np.argmin(c[w])][5]:.3f}')
    # starts for polishing: the best samples overall and the best three of each P2 band
    pick = list(range(10))
    for a_, b_ in ((70, 110), (110, 160), (160, 230), (230, 330), (330, 480), (480, 700), (700, 1000), (1000, 1500)):
        pick += [int(i) for i in np.where((Q[:, 6] >= a_) & (Q[:, 6] < b_))[0][:(2 if a_ < 480 else 1)]]
    pick = sorted(set(pick))
    R = []
    with mp.Pool(2) as pool:
        for r in pool.imap_unordered(polish, [Q[i] for i in pick]):
            if r:
                R.append(r); print(f"  polished: chi2 {r['chi2']:.1f} P2 {r['P2']:.1f} m3 {r['m3']:.3f} e2 {r['e2']:.2f}", flush=True)
    R.sort(key=lambda r: r['chi2'])
    tg, yg = gaia_visits(); c0 = float(np.minimum((yg/2.0)**2, 25).sum())
    say(f'Gaia G: {len(tg)} visits; chi2_G of "no eclipse at any visit" = {c0:.1f}')
    say('chi2    P2_d    m3_Msun  e2    w2    lam2   P1        e1     w1    | chi2_G  mean P1 2014-20 (Gaia 17.1063+-0.0053) | residuals (min) P S P P S P S S P S | worst Gaia visits (btjd, model ppt, observed ppt)')
    sols = []
    for r in R:
        if any(abs(r['P2'] - q['P2']) < 0.02*q['P2'] and abs(r['m3'] - q['m3']) < 0.15*q['m3'] and abs(r['e2'] - q['e2']) < 0.05 for q in sols): continue
        gq = gaia_check(r['p'], r['P2'], tg, yg)
        r.update(chi2_gaia=gq[0] if gq else None, P1_mean_gaia_era=gq[1] if gq else None, gaia_worst=gq[2] if gq else None); sols.append(r)
        say(f"{r['chi2']:7.2f} {r['P2']:7.2f} {r['m3']:7.3f} {r['e2']:5.2f} {r['w2']:6.1f} {r['lam2']:6.1f} {r['P1']:9.5f} {r['e1']:6.4f} {r['w1']:6.1f} | " + (f"{gq[0]:6.1f}  {gq[1]:.5f}" if gq else 'unstable back to 2014') + f" | {r['res_min']} | {r['gaia_worst']}")
    json.dump(dict(epoch=EP, m1=M1, m2=M2, inc_deg=math.degrees(INC), tilt=TILT, ndata=ndat, gaia_null_chi2=c0, solutions=sols), open(os.path.join(HERE, f'nbody-solutions{tag}.json'), 'w'), indent=0)
    open(os.path.join(HERE, f'nbody-output{tag}.txt'), 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()

"""R3244 (TIC 234331676, 8.419 d): can the third body Gaia DR4 sees astrometrically (NSS Orbital row: P 142.079 +- 0.221 d,
e 0.353 +- 0.092, i 90.41 +- 2.00 deg, periastron BTJD 945.1 +- 4.2, a0 0.2704 +- 0.0094 mas at parallax 2.6129 mas,
so the pair's own orbit a1 = 0.1035 +- 0.0036 au when the companion is dark) tilt the pair and move its eclipses?
The search of r3244_nbody.py, restarted at DR4's period: the 19 primary times and four |cos i| of r3244_model.py
(third light already 0 there), with --dr4 the branch-free astrometric elements (P2, e2, |cos i2|, periastron time, a1)
as Gaussian terms. Pair 1.2 + 0.27 Msun as in r3244_nbody.py.
Starts: P2 142 d, e2 0.35 at three periastron angles, periastron time from DR4, m3 0.28, outer inclination 86 and 94
deg, twelve outer nodes (--flat: outer inclination 84-96 deg, nodes -10, 0, +10, within about 10 deg of the pair's plane),
150 evaluations; --flat2: twelve periastron angles, outer inclination 88.5 and 91.5 deg, nodes -3, 0, +3 deg, e2 0.30;
the eight best distinct refined with 500. --t14 (with --dr4): the four epochs' eclipse durations from the osculating
inner orbit (inclination, eccentricity and periastron all moving) in place of |cos i|; six periastron angles, nodes -12..+12 deg.
--branch: which astrometric branch each fit's pair velocity follows.
Run from the repository root:
  python3 reviews/duet-findings/triples/r3244_dr4orbit.py > reviews/duet-findings/triples/r3244-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3244_dr4orbit.py --dr4 >> reviews/duet-findings/triples/r3244-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3244_dr4orbit.py --dr4 --flat >> reviews/duet-findings/triples/r3244-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3244_dr4orbit.py --dr4 --flat2 >> reviews/duet-findings/triples/r3244-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3244_dr4orbit.py --dr4 --t14 >> reviews/duet-findings/triples/r3244-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3244_dr4orbit.py --branch >> reviews/duet-findings/triples/r3244-dr4orbit-output.txt
Writes r3244-dr4orbit-fits[-dr4].json next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3244_nbody as R
N = R.N
P2D, P2E = 142.079, 0.221
E2D, E2E = 0.353, 0.092
CI2D, CI2E = math.cos(math.radians(90.41)), math.radians(2.00)
TPD, TPE = 8.21 + 936.875, 4.22
A1D, A1E = 0.2704/2.6129, math.hypot(0.0094/0.2704, 0.0070/2.6129)*0.2704/2.6129
N.LO[5], N.HI[5] = 60.0, 1500.0
NEP = len(N.EPT)


def astro_terms(p):
    P2, a2, b2, T2, lm3, inc2 = p[5], p[6], p[7], p[8], p[9], p[10]
    e2 = a2*a2 + b2*b2; m3 = 10**lm3; Mt = N.M1 + N.M2 + m3
    a = (N.G*Mt*P2**2/(4*math.pi**2))**(1/3); a1 = a*m3/Mt
    dt = ((T2 - TPD + P2/2) % P2) - P2/2
    return np.array([(P2 - P2D)/P2E, (e2 - E2D)/E2E, (abs(math.cos(math.radians(inc2))) - abs(CI2D))/CI2E, dt/TPE, (a1 - A1D)/A1E])


def branch(x, K3, P2d, ed, wd_deg, tpd):
    """as r3241_dr4orbit.branch: the model pair's systemic velocity over BTJD -100..1800 (Gaia DR4's epochs) against DR4's
    astrometric orbit as a velocity curve on the published omega and its 180-deg twin; rms differences (km/s)"""
    ts = np.linspace(-100, 1800, 200); rv = []
    for direction in (-1, 1):
        s = N.build(x)
        if direction < 0: s.dt = -0.01
        for t in (ts[ts < N.EP][::-1] if direction < 0 else ts[ts >= N.EP]):
            s.integrate(t, exact_finish_time=1); a, b = s.particles[0], s.particles[1]
            rv.append((t, -(N.M1*a.vz + N.M2*b.vz)/(N.M1 + N.M2)*1731.456837))
    rv.sort(); t = np.array([r[0] for r in rv]); v = np.array([r[1] for r in rv]); v -= v.mean()
    out = []
    for w in (wd_deg, wd_deg + 180):
        M = 2*np.pi*(t - tpd)/P2d; E = M.copy()
        for _ in range(30): E = E - (E - ed*np.sin(E) - M)/(1 - ed*np.cos(E))
        nu = 2*np.arctan2(np.sqrt(1 + ed)*np.sin(E/2), np.sqrt(1 - ed)*np.cos(E/2))
        m = K3*(np.cos(nu + math.radians(w)) + ed*math.cos(math.radians(w))); m -= m.mean()
        out.append(float(np.sqrt(np.mean((v - m)**2))))
    return out, float(np.std(v))


# --t14: fit the four epochs' eclipse durations instead of |cos i|. r3244_model.py turns each epoch's T14 into |cos i| with one
# e cos w, e sin w for all epochs; at P2/P1 = 17 the pair's eccentricity vector moves too, so here each epoch's T14 comes from the
# osculating inner orbit (i, e, w, a) of the three-body model, star 2 in front at primary as in r3244_model.py:
#   T14 = (P1/pi) asin( sqrt(rho^2 - (cos i (1 - e^2)/(1 + e sin w))^2) / sin i ) sqrt(1 - e^2)/(1 + e sin w),  rho = (r1 + r2) a_mean/a
T14OBS = None


def t14(sim):
    o = sim.particles[1].orbit(primary=sim.particles[0])
    f = (1 - o.e**2)/(1 + o.e*math.sin(o.omega)); rho = RHO*A_MEAN/o.a; c = math.cos(o.inc)*f
    if abs(c) >= rho: return 0.0
    return o.P/math.pi*math.asin(min(1.0, math.sqrt(rho**2 - c**2)/math.sin(o.inc)))*math.sqrt(1 - o.e**2)/(1 + o.e*math.sin(o.omega))*24


def use_t14():
    """model T14 of r3244_model.py at its four epochs (from r3244-model-output.txt) as data, 0.05-h errors (the free trapezoids
    of the duration sweep sit 0.0-0.24 h below them at every epoch, so the change, not the level, is what counts)"""
    global RHO, A_MEAN
    import pandas as pd
    b = json.load(open(os.path.join(HERE, 'r3244-model-best.json'))); RHO = b['r1'] + b['r2']
    A_MEAN = (N.G*(N.M1 + N.M2)*(N.P0)**2/(4*math.pi**2))**(1/3)
    obs = []
    for line in open(os.path.join(HERE, 'r3244-model-output.txt')):
        if 'T14' in line and '|cos i|' in line: obs.append(float(line.split('T14')[1].split('h')[0]))
    N.ECI = np.array(obs); N.ECE = np.full(len(obs), 0.05); N.cosi = t14
    return obs


def F(p, dr4):
    r = N.F(p)
    return np.r_[r, astro_terms(p)] if dr4 else r


def job(args):
    start, dr4 = args
    w2, inc2, om2 = start; e = 0.30 if '--flat2' in sys.argv else 0.35; tp = TPD + 13*P2D
    p0 = R.start_inner() + [P2D, math.sqrt(e)*math.cos(math.radians(w2)), math.sqrt(e)*math.sin(math.radians(w2)), tp, math.log10(0.28), inc2, om2]
    try:
        r = least_squares(F, np.clip(p0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), args=(dr4,), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=150)
    except Exception:
        return start, None, 1e12
    return start, list(r.x), float(np.sum(r.fun**2))


def refine(args):
    x, dr4 = args
    r = least_squares(F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), args=(dr4,), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=500)
    return list(r.x), float(np.sum(r.fun**2))


def summary(x, c, dr4):
    s = R.summary(x, c)
    if dr4: s += '  astrometric pulls ' + ' '.join(f'{v:+.1f}' for v in astro_terms(x)) + ' (P2 e2 |cos i2| T_peri a1)'
    return s


if __name__ == '__main__' and '--branch' not in sys.argv:
    dr4 = '--dr4' in sys.argv; tag = '-dr4' if dr4 else ''
    if '--t14' in sys.argv:
        print(f'\n--t14: durations fitted instead of |cos i| (T14 {" ".join(f"{v:.2f}" for v in use_t14())} h, 0.05-h errors; the "|cos i|" columns below are T14 in hours)')
        tag += '-t14'
    print(f'\nR3244 three-body fits near DR4\'s astrometric orbit{" with its elements as Gaussian terms" if dr4 else " (eclipses only)"}: '
          f'{len(N.TOB)} times, {NEP} |cos i|', flush=True)
    if '--t14' in sys.argv:    # flat to 12 deg: six periastron angles, outer orbit 1.5 deg from edge-on, nodes -12..+12
        grid = [((w2, inc2, om2), dr4) for w2 in range(0, 360, 60) for inc2 in (88.5, 91.5) for om2 in (-12, -8, -4, 0, 4, 8, 12)]
    elif '--flat2' in sys.argv:  # denser flat grid: twelve periastron angles, outer orbit within 1.5 deg of edge-on
        grid = [((w2, inc2, om2), dr4) for w2 in range(0, 360, 30) for inc2 in (88.5, 91.5) for om2 in (-3, 0, 3)]
        tag += '-flat2'
    elif '--flat' in sys.argv:   # starts within about 10 deg of the pair's plane
        grid = [((w2, inc2, om2), dr4) for w2 in (0, 120, 240) for inc2 in (84, 85.5, 87, 93, 94.5, 96) for om2 in (-10, 0, 10)]
        tag += '-flat'
    else:
        grid = [((w2, inc2, om2), dr4) for w2 in (0, 120, 240) for inc2 in (86, 94) for om2 in range(-165, 180, 30)]
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(job, grid)
    res = [r for r in res if r[1] is not None and r[2] < 1e7]; res.sort(key=lambda r: r[2])
    print(f'{len(res)} of {len(grid)} starts converged; best ten after 150 evaluations:')
    for s, x, c in res[:10]: print('  start w2 {} i2 {} node {}: '.format(*s) + summary(x, c, dr4), flush=True)
    top, seen = [], []
    for s, x, c in res:
        key = (round(x[5]/5), round(x[11]/20), x[10] > 90)
        if key not in seen: seen.append(key); top.append(x)
        if len(top) == 8: break
    with mp.Pool(os.cpu_count()) as pool: out = pool.map(refine, [(x, dr4) for x in top])
    out.sort(key=lambda o: o[1])
    print('Refined (500 evaluations, eight best distinct starts):')
    for x, c in out:
        print('  ' + summary(x, c, dr4))
        try:
            mc, oc = N.forecast(x, years=(2026.9, 2027.9, 2028.9, 2029.9))
            print('     forecast 2026.9-2029.9: |cos i| ' + ' '.join(f'{abs(v):.3f}' for v in mc) + '; primary O - C ' + ' '.join(f'{v:+.0f}' for v in oc) + ' min', flush=True)
        except TypeError:
            print('     forecast: the pair leaves eclipse geometry before then', flush=True)
    json.dump([dict(x=x, chi2=c) for x, c in out], open(os.path.join(HERE, f'r3244-dr4orbit-fits{tag}.json'), 'w'))


if __name__ == '__main__' and '--branch' in sys.argv:
    for tag in ('-dr4-flat', '-dr4-flat2', '-dr4-t14'):
        f = os.path.join(HERE, f'r3244-dr4orbit-fits{tag}.json')
        if not os.path.exists(f): continue
        print(f"\nWhich astrometric branch the fits r3244-dr4orbit-fits{tag}.json put the pair's velocity on "
              f"(rms km/s against DR4's orbit as a velocity curve, K3 8.47 km/s: published omega 1.43 / twin 181.43; model rms):")
        for s_ in json.load(open(f)):
            (a, b), sd = branch(s_['x'], 8.47, P2D, E2D, 1.43, TPD)
            print(f"  P2 {s_['x'][5]:6.1f} chi2 {s_['chi2']:8.1f}: published {a:5.1f}  twin {b:5.1f}  (model swing rms {sd:.1f})")

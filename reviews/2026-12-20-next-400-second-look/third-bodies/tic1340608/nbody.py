"""TIC 1340608: what third body tilts the 7.83-d pair into eclipse? Three-body fits (rebound IAS15, observer on +z,
light travel of the pair's centre of mass included) to the measurements of events.py and secondary.py:
  - 11 primary mid-times (sectors 62, 89, 99; fit errors with a 0.5-min floor) and the usable secondary mid-times;
  - the impact parameter of each primary, as b x r1 (r1 = 0.0676 from the eclipse durations at circular speed): the
    model's value is 2 pi d_min/(P v_sky) at its own conjunction, so the comparison needs no stellar radius; error =
    the fit error of b (0.002 floor) times r1; the common shift of all b with k (events-shape.json) is not included;
  - no eclipse in sector 35 (2021.1) and sector 8 (2019.1): b > 1.23 at those conjunctions, one-sided (0.01 per unit;
    sector 8 only in the refinement);
  - e sin w = -0.027 +- 0.030 of the pair at BTJD 3730 (secondary.py; Gaia DR4's SB1 gives -0.052 +- 0.05).
Pair: 1.25 + 0.37 Msun (TIC radius 1.24 Rsun and log g 4.35 give 1.25; Gaia DR4 SB1 K1 = 28.6 km/s, f(m) = 0.0189
Msun gives m2 = 0.37 at i = 86 deg; star 2 in front at primary). Free: inner P1, sqrt(e1) cos/sin w1, conjunction time
near BTJD 3734.22, i1; outer P2, sqrt(e2) cos/sin w2, periastron time, log10 m3, outer inclination, outer node
(relative to the pair's). Starts: a grid of P2 (40-2000 d), outer phases and tilts, 25 evaluations each; the best
distinct starts are refined (--refine). Everything scales with the masses as m3/(m1 + m2 + m3) at fixed periods.
Run from the repository root (2 processes):
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/nbody.py > .../nbody-output.txt
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/nbody.py --refine >> .../nbody-output.txt
  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/nbody.py --short >> .../nbody-output.txt
Writes nbody-fits.json, nbody-refined.json and nbody-fits-short.json beside this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 3730.0
M1, M2 = 1.25, 0.37
PREF = 7.830410
shape = json.load(open(os.path.join(HERE, 'events-shape.json'))); R1C, K = shape['r1'], shape['k']
ev = pd.read_csv(os.path.join(HERE, 'events.csv'))
pe = ev[ev.kind == 'P'].sort_values('t_mid'); se = ev[(ev.kind == 'S') & ~ev['flags'].astype(str).str.contains('not usable')].sort_values('t_mid')
lim = ev[(ev.kind == 'P-limit') & (ev['product'] == 'cube-3x3')].sort_values('t_mid')
TOB = np.r_[pe.t_mid.values, se.t_mid.values, lim.t_mid.values]
KIND = np.array(['P']*len(pe) + ['S']*len(se) + ['L']*len(lim))
TERR = np.r_[np.hypot(pe.t_err_min.values.astype(float), 0.5), np.hypot(se.t_err_min.values.astype(float), 0.5), np.ones(len(lim))]/1440
BOB = pe.b.values.astype(float)*R1C; BERR = np.maximum(pe.b_err.values.astype(float), 0.002)*R1C
BLIM, BLIM_ERR = 1.23*R1C, 0.01*R1C
ESW, ESW_ERR = -0.027, 0.030
NP_, NS_, NL_ = len(pe), len(se), len(lim)
USE_S8 = '--refine' in sys.argv or '--predict' in sys.argv      # the grid search skips sector 8's limit (speed); the refinement applies it


def kepler_M(nu, e):
    E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); return E - e*math.sin(E)


def build(p):
    P1, a1, b1, Tc, i1, P2, a2, b2, T2, lm3, inc2, om2 = p
    e1, e2 = a1*a1 + b1*b1, a2*a2 + b2*b2
    if e1 >= 0.5 or e2 >= 0.9: return None
    w1 = math.atan2(b1, a1); Mc = kepler_M(math.pi/2 - w1, e1); M0 = Mc + 2*math.pi*(EP - Tc)/P1
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = EP
    sim.add(m=M1); sim.add(m=M2, P=P1, e=e1, omega=w1, M=M0, inc=math.radians(i1), Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), T=T2, inc=math.radians(inc2), Omega=math.radians(om2))
    sim.move_to_com(); return sim


def conj(sim, t, want):
    """integrate to the conjunction nearest t (minimum sky separation, star 2 in front if want > 0); returns observed
    time, d_min (AU), sky speed (AU/d)"""
    tg = t
    for _ in range(8):
        sim.integrate(tg, exact_finish_time=1); a, b = sim.particles[0], sim.particles[1]
        x, y, z, vx, vy = b.x - a.x, b.y - a.y, b.z - a.z, b.vx - a.vx, b.vy - a.vy
        if np.sign(z) != want: return None
        st = (x*vx + y*vy)/(vx*vx + vy*vy); tg -= st
        if abs(st) < 2e-7: break
    sim.integrate(tg, exact_finish_time=1); a, b = sim.particles[0], sim.particles[1]
    x, y, vx, vy = b.x - a.x, b.y - a.y, b.vx - a.vx, b.vy - a.vy
    zc = (M1*a.z + M2*b.z)/(M1 + M2)
    return tg - zc/C, math.hypot(x, y), math.hypot(vx, vy)


def model(p, tob=None, kind=None):
    tob = TOB if tob is None else tob; kind = KIND if kind is None else kind
    mt = np.full(len(tob), np.nan); mb = np.full(len(tob), np.nan); order = np.argsort(tob)
    for direction in (-1, 1):
        sim = build(p)
        if sim is None: return None
        if direction < 0: sim.dt = -0.01
        idx = [j for j in order if (tob[j] < EP) == (direction < 0)]
        if direction < 0: idx = idx[::-1]
        for j in idx:
            if kind[j] == 'L' and tob[j] < 2000 and not USE_S8: continue
            r = conj(sim, tob[j], -1 if kind[j] == 'S' else 1)
            if r is None: return None
            mt[j] = r[0]; mb[j] = 2*math.pi*r[1]/(PREF*r[2])
    return mt, mb


def F(p):
    try: m = model(p)
    except Exception: m = None
    n = NP_ + NS_ + NP_ + NL_ + 1
    if m is None: return np.full(n, 1e3)
    mt, mb = m
    rt = (TOB[:NP_ + NS_] - mt[:NP_ + NS_])/TERR[:NP_ + NS_]
    rb = (BOB - mb[:NP_])/BERR
    ml = mb[NP_ + NS_:]; rl = np.where(np.isfinite(ml), np.maximum(BLIM - ml, 0.0)/BLIM_ERR, 0.0)
    e1 = p[1]**2 + p[2]**2; w1 = math.atan2(p[2], p[1])
    r = np.concatenate([rt, rb, rl, [(e1*math.sin(w1) - ESW)/ESW_ERR]])
    return np.where(np.isfinite(r), r, 1e3)


TC0 = 3734.22096
LO = [7.80, -0.5, -0.5, TC0 - 0.2, 80, 30, -0.9, -0.9, 0, -2.5, 0, -180]
HI = [7.86, 0.5, 0.5, TC0 + 0.2, 90, 3000, 0.9, 0.9, 8000, 0.7, 180, 180]
XS = [1e-5, 0.003, 0.003, 0.001, 0.01, 0.5, 0.02, 0.02, 2.0, 0.03, 0.5, 1.0]


def start_inner():
    ec, es = -0.0102, -0.027; e = math.hypot(ec, es); w = math.atan2(es, ec)
    return [PREF, math.sqrt(e)*math.cos(w), math.sqrt(e)*math.sin(w), TC0, 85.81]


def job(start):
    P2, ph, inc2, om2, e2 = start[:5]; m3 = start[5] if len(start) > 5 else 0.4
    p0 = start_inner() + [P2, math.sqrt(e2)*0.8, math.sqrt(e2)*0.6, EP + ph*P2, math.log10(m3), inc2, om2]
    try: r = least_squares(F, np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=25)
    except Exception: return start, None, 1e12
    return start, list(r.x), float(np.sum(r.fun**2))


def refine(x):
    r = least_squares(F, np.clip(x, np.array(LO) + 1e-9, np.array(HI) - 1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=80)
    return list(r.x), float(np.sum(r.fun**2))


def mutual(x):
    c1, c2 = math.cos(math.radians(x[4])), math.cos(math.radians(x[10]))
    return math.degrees(math.acos(max(-1, min(1, c1*c2 + math.sqrt(1 - c1*c1)*math.sqrt(1 - c2*c2)*math.cos(math.radians(x[11]))))))


def summary(x, c):
    r = F(x); ct = float(np.sum(r[:NP_]**2)); cs = float(np.sum(r[NP_:NP_ + NS_]**2)); cb = float(np.sum(r[NP_ + NS_:2*NP_ + NS_]**2)); cl = float(np.sum(r[2*NP_ + NS_:-1]**2))
    return (f'chi2 {c:7.1f} (primary times {ct:.1f}/{NP_}, secondary times {cs:.1f}/{NS_}, b {cb:.1f}/{NP_}, limits {cl:.1f}, e sin w {r[-1]**2:.1f})  P2 {x[5]:7.1f} d  e2 {x[6]**2 + x[7]**2:.2f}  '
            f'm3 {10**x[9]:.3f}  i2 {x[10]:.1f}  node {x[11]:+.1f}  mutual {mutual(x):.1f} deg  e1 {x[1]**2 + x[2]**2:.3f}')


if __name__ == '__main__':
    n = NP_ + NS_
    if '--short' in sys.argv:
        # short outer periods: the main grid's starts (e2 0.25, m3 0.4) fail below 80 d; gentler starts (e2 0.05, m3 0.1)
        grid = [(P2, ph, inc2, om2, 0.05, 0.1) for P2 in (50, 58, 66.5, 76, 88, 100) for ph in (0.25, 0.75) for inc2, om2 in ((80, -15), (100, -15))]
        with mp.Pool(2) as pool: res = pool.map(job, grid, chunksize=1)
        res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
        print(f'Short outer periods (starts P2 50-100 d, e2 0.05, m3 0.1; 25 evaluations each; sector 8 limit not applied): {len(res)} starts')
        for s, x, c in res[:8]: print(f'  start P2 {s[0]:6.1f} phase {s[1]:.2f} tilt {s[2]}/{s[3]}: ' + summary(x, c), flush=True)
        json.dump([dict(start=s, x=x, chi2=c) for s, x, c in res], open(os.path.join(HERE, 'nbody-fits-short.json'), 'w'))
    elif '--refine' not in sys.argv:
        def Fi(z): return F(list(z) + [500.0, 0.0, 0.0, EP, -6.0, 90.0, 0.0])
        z = least_squares(Fi, start_inner(), bounds=(LO[:5], HI[:5]), x_scale=XS[:5], max_nfev=100)
        print(f'TIC 1340608 pair alone (no third body): chi2 {np.sum(z.fun**2):.1f} for {len(z.fun)} data: primary times {np.sum(z.fun[:NP_]**2):.1f}, secondary times {np.sum(z.fun[NP_:n]**2):.1f}, b {np.sum(z.fun[n:n + NP_]**2):.1f}', flush=True)
        grid = [(P2, ph, inc2, om2, 0.25) for P2 in (45, 66.5, 83, 111, 166, 222, 333, 364, 500, 800, 1300, 2000) for ph in (0.25, 0.75) for inc2, om2 in ((70, 25), (70, -25), (110, 25), (110, -25))]
        with mp.Pool(2) as pool: res = pool.map(job, grid, chunksize=1)
        res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
        print(f'Three-body starts: {NP_} primary times, {NS_} secondary times, {NP_} impact parameters, {NL_} no-eclipse limits, 1 prior; {len(res)} starts (25 evaluations each)')
        for s, x, c in res[:40]: print(f'  start P2 {s[0]:6.1f} phase {s[1]:.2f} tilt {s[2]}/{s[3]}: ' + summary(x, c), flush=True)
        json.dump([dict(start=s, x=x, chi2=c) for s, x, c in res], open(os.path.join(HERE, 'nbody-fits.json'), 'w'))
    else:
        fits_ = json.load(open(os.path.join(HERE, 'nbody-fits.json'))); seen, top = [], []
        for f in fits_:
            if all(abs(f['x'][5] - s)/s > 0.04 for s in seen): seen.append(f['x'][5]); top.append(f['x'])
            if len(top) == 8: break
        with mp.Pool(2) as pool: out = pool.map(refine, top, chunksize=1)
        out.sort(key=lambda o: o[1])
        print(f'Refined (80 evaluations, sector 8 limit applied, from the {len(top)} best starts with distinct P2):')
        for x, c in out: print('  ' + summary(x, c), flush=True)
        json.dump([dict(x=x, chi2=c) for x, c in out], open(os.path.join(HERE, 'nbody-refined.json'), 'w'))

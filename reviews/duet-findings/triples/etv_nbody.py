"""Coplanar three-body fits of every TESS eclipse time, primaries and secondaries, for eclipsing pairs whose
secondaries swing differently from their primaries (R3164, R3124; timing/additions-dec20-secondaries-output.txt; R2215, additions-dec19-secondaries-output.txt; R1155,
timing/r1155_events.py),
by the method of r1732_nbody.py: Newtonian integration (rebound IAS15), both orbits edge-on and coplanar (sky plane
x-y, observer at +z), light travel of the pair's centre of mass included, primary eclipse = star 2 (the less massive)
in front, plus the primary-to-secondary width ratio as one datum (half-width ~ 1/sky speed; sigma 0.08). Times from
timing/triple_events.py (<name>-events.csv), each with its fit error and a 1-min floor. Masses held (timing fixes
mass ratios, not the scale): M1 1.1 Msun and M2 from the Gaia DR4 SB1 mass function at i = 90 deg.
Free: the pair's osculating P1, sqrt(e1)cos/sin w1, mean longitude, and the third body's P2, sqrt(e2)cos/sin w2, mean
longitude, log m3, at the epoch EP (before the first event).
Modes (first argument the row name):
        python3 etv_nbody.py R3164            two-body reference, profile over P2 (fixed, NSTART random starts
                                              each (default 4, NFEV 60 evaluations), 18 values 60-3000 d), free polish from the best (<name>-nbody-best.json), forecast
        python3 etv_nbody.py R3164 scan       seeded continuation scan over P2 near the best
        MAXSEC=98 python3 etv_nbody.py R3124 [predict]   fit sectors <= 98 only; predict: the held-out events
        python3 etv_nbody.py R3164 leaveout   each TESS cycle's events left out, refitted from the best and the
                                              profile's next-best seed, left-out events predicted (<name>-nbody-leaveout.json)
pip install rebound numpy scipy astropy. Profile about 30-60 min on 4 cores."""
import os, sys, csv, math, json, multiprocessing as mp
import numpy as np, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
C = 173.1446326846693; G = 2.959122082855911e-4
STARS = {
    # tic, P1 (d), M1, M2 (Msun; M2 from DR4 SB1 f(m) at i 90 deg), width ratio Tp/Ts (triple_events.py trapezoids),
    # epoch EP (BTJD), starting e cos w and e sin w (secondary phase and width ratio)
    'R3164': dict(tic=370237418, P1=13.46106, M1=1.1, M2=0.69, WR=7.19/5.42, EP=1300.0, ecw=-0.14, esw=-0.14),
    # R3124: e 0.42 from DR4's velocities, so the two eclipses sit at different separations and their width ratio is not a
    # speed ratio; r3124_joint.py drops it and fits the velocities instead
    'R3124': dict(tic=327712844, P1=11.77678, M1=1.1, M2=0.57, WR=5.64/3.85, EP=1300.0, ecw=-0.26, esw=-0.19),
    # R2215: no DR4 orbit in the table; near-equal depths (22 and 19 ppt), masses taken 1.3 + 1.2; its grazing 17-21-h
    # eclipses make the width ratio a poor speed ratio, so it is not used
    'R2215': dict(tic=137544508, P1=17.63877, M1=1.3, M2=1.2, WR=None, EP=1800.0, ecw=-0.114, esw=0.107),
    # R1155: no spectroscopic orbit; 165 and 112 ppt eclipses of near-equal width at M_T about 2.2 (parallax 2.16 mas),
    # so two similar F stars, 1.3 + 1.2 Msun assumed; cube times from timing/r1155_events.py (sectors 65, 99-102)
    'R1155': dict(tic=412945441, P1=15.7434, M1=1.3, M2=1.2, WR=None, EP=3050.0, ecw=0.005, esw=0.0),
    # R1026: G 12.82 at Gaia DR4's parallax 6.57 mas (M_G 6.9 for the whole system) and V-shaped 2.3-h eclipses, so two
    # K dwarfs, 0.7 + 0.6 Msun assumed; cube times from timing/compact_events.py (sector 92 only)
    'R1026': dict(tic=155675618, P1=3.237947, M1=0.7, M2=0.6, WR=None, EP=3800.0, ecw=0.0, esw=0.0),
    # R1485: G 12.45 at DR4's parallax 2.08 mas (M_G about 4.0), 63- and 9.5-ppt eclipses of equal width with the secondary
    # at phase 0.509, so an F/G primary and a K companion, 1.15 + 0.75 Msun assumed; cube times from timing/compact_events.py
    'R1485': dict(tic=357041465, P1=4.799513, M1=1.15, M2=0.75, WR=None, EP=2330.0, ecw=0.014, esw=0.0),
    # R902: 155- and 86-ppt cube eclipses of equal width (3.57 and 3.53 h), secondary at phase 0.407 in sector 7's fold
    # (e cos w about -0.14); no magnitude in the table, so 1.0 + 0.85 Msun assumed; cube times from compact_events.py
    'R902': dict(tic=292951454, P1=4.5779489, M1=1.0, M2=0.85, WR=None, EP=3660.0, ecw=-0.14, esw=0.0),
    # R2102: G 10.58 at DR4's parallax 3.89 mas (M_G about 3.5) with 87- and 79-ppt cube eclipses, secondary at phase 0.494,
    # so two near-twin F stars, 1.25 + 1.2 Msun assumed; cube times from compact_events.py (sectors 35, 61, 87, 89)
    'R2102': dict(tic=60551295, P1=13.3430761, M1=1.25, M2=1.2, WR=None, EP=2250.0, ecw=-0.009, esw=0.0),
    # R2964: G 12.70 at parallax 2.31 mas (M_G about 4.5), a 41-ppt primary and no secondary the cubes can time, so a G star
    # with a much fainter companion, 1.0 + 0.5 Msun assumed; cube primaries from compact_events.py (sectors 43-45, 71)
    'R2964': dict(tic=62321464, P1=3.69784208, M1=1.0, M2=0.5, WR=None, EP=2470.0, ecw=0.0, esw=0.0),
    # R2260: G 12.96 at DR4's parallax 1.84 mas (M_G about 4.3), 74- and 5-ppt eclipses, so an F/G primary and a K
    # companion, 1.15 + 0.7 Msun assumed; cube times from compact_events.py
    'R2260': dict(tic=165597503, P1=10.66497349, M1=1.15, M2=0.7, WR=None, EP=2630.0, ecw=-0.044, esw=0.0),
    # R1511: G 12.20 at parallax 0.91 mas (M_G about 2.0 with the third star in it), 51- and 47-ppt eclipses, secondary at phase 0.599,
    # so two similar F stars, 1.4 + 1.35 Msun assumed; times from timing/r1511_events.py; r1511_dr4.py runs the fit
    'R1511': dict(tic=452919476, P1=11.09072, M1=1.4, M2=1.35, WR=None, EP=1760.0, ecw=0.155, esw=0.0),
}
NAME = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in STARS else 'R3164'
ARGS = [a for a in sys.argv[1:] if a not in STARS]
CF = STARS[NAME]; M1, M2, EP, P1 = CF['M1'], CF['M2'], CF['EP'], CF['P1']
EV = list(csv.DictReader(open(os.path.join(HERE, '..', 'timing', f'{NAME.lower()}-events.csv'))))
MAXSEC = int(os.environ.get('MAXSEC', 999))   # fit only sectors <= MAXSEC (the rest held out; outputs tagged -s<MAXSEC>)
HELD = [r for r in EV if int(r['sector']) > MAXSEC]; EV = [r for r in EV if int(r['sector']) <= MAXSEC]
TOB = np.array([float(r['btjd']) for r in EV]); KIND = np.array(['P' if r['kind'] == 'pri' else 'S' for r in EV])
ERR = np.hypot(np.array([float(r['err_min']) for r in EV]), 1.0) / 1440
SEC = np.array([int(r['sector']) for r in EV])
CYC = [1, 14, 27, 40, 56, 70, 84, 97, 108, 135]   # first sector of TESS cycles 1-9 (cycle 9 from 108, nominal)
YEAR = np.array([max(i + 1 for i, c in enumerate(CYC) if s >= c) for s in SEC])
WR, WR_ERR = CF['WR'], 0.08
LO = [P1 - 0.12, -0.75, -0.75, -40, 30, -0.68, -0.68, -40, -2.0]
HI = [P1 + 0.12, 0.75, 0.75, 40, 6000, 0.68, 0.68, 40, 0.4]
XS = [1e-4, 0.02, 0.02, 0.02, 1.0, 0.03, 0.03, 0.05, 0.05]
HW = 0.55*P1
LNFEV = int(os.environ.get('LNFEV', 120))  # scan and leave-out fits
NSTART, NFEV = int(os.environ.get('NSTART', 4)), int(os.environ.get('NFEV', 60))  # profile: starts per P2, evaluations per fit
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

OUTER_NODE = 0.0   # outer orbit's node about the line of sight, radians: both orbits edge-on, mutual inclination = OUTER_NODE

def build(p):
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
    e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
    if e1 >= 0.8 or e2 >= 0.95: return None
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'
    sim.add(m=M1); sim.add(m=M2, P=P1, e=e1, omega=math.atan2(b1, a1), l=l1, inc=math.pi/2, Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), l=l2, inc=math.pi/2, Omega=OUTER_NODE)
    sim.move_to_com(); sim.t = EP; return sim

def state(sim):
    p1, p2 = sim.particles[0], sim.particles[1]
    return (p2.x - p1.x, p2.vx - p1.vx, p2.z - p1.z, (M1*p1.z + M2*p2.z)/(M1 + M2), p2.y - p1.y)

def conj(sim, a, b, dt=0.25):
    """pair conjunctions between a and b: (observer time, kind, sky speed au/d)"""
    out = []; sim.integrate(a, exact_finish_time=1); t = a; s0 = state(sim)
    while t < b:
        sim.integrate(t + dt, exact_finish_time=1); s1 = state(sim)
        if np.sign(s0[0]) != np.sign(s1[0]):
            x0, v0, x1, v1 = s0[0], s0[1], s1[0], s1[1]; u = x0/(x0 - x1)
            for _ in range(6):
                H = (2*u**3-3*u**2+1)*x0+(u**3-2*u**2+u)*dt*v0+(-2*u**3+3*u**2)*x1+(u**3-u**2)*dt*v1
                dH = (6*u**2-6*u)*x0+(3*u**2-4*u+1)*dt*v0+(-6*u**2+6*u)*x1+(3*u**2-2*u)*dt*v1
                u -= H/dH
            f = lambda k: s0[k] + u*(s1[k] - s0[k])
            out.append((t + u*dt - f(3)/C, 'P' if f(2) > 0 else 'S', abs(f(1))))
        t += dt; s0 = s1
    return out

def windows(tob):
    w = []
    for t in np.sort(tob):
        if w and t - HW < w[-1][1]: w[-1][1] = t + HW
        else: w.append([t - HW, t + HW])
    return w

def model(p, tob):
    sim = build(p)
    if sim is None: return None
    m = []
    for a, b in windows(tob): m += conj(sim, a, b)
    return m

def resid(p, tob=TOB, kind=KIND, err=ERR):
    m = model(p, tob)
    n = len(tob) + (1 if WR else 0)
    if m is None: return np.full(n, 30.0)
    r = np.empty(n); vp, vs = [], []
    for j, (t, k) in enumerate(zip(tob, kind)):
        c = [x for x in m if x[1] == k]
        if not c: return np.full(n, 30.0)
        x = min(c, key=lambda x: abs(x[0] - t)); r[j] = (t - x[0])/err[j]
        (vp if k == 'P' else vs).append(x[2])
    if WR: r[-1] = ((np.mean(vs)/np.mean(vp) if vp and vs else 1.0) - WR)/WR_ERR
    return r

def fit(p0, fixP2=None, nfev=300, tob=TOB, kind=KIND, err=ERR):
    lo, hi, xs = list(LO), list(HI), list(XS)
    if fixP2 is not None:
        f = lambda q: resid(list(q[:4]) + [fixP2] + list(q[4:]), tob, kind, err)
        q0 = list(p0[:4]) + list(p0[5:]); lo = lo[:4] + lo[5:]; hi = hi[:4] + hi[5:]; xs = xs[:4] + xs[5:]
    else:
        f = lambda q: resid(q, tob, kind, err); q0 = list(p0)
    q0 = np.clip(q0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(f, q0, bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    x = list(r.x) if fixP2 is None else list(r.x[:4]) + [fixP2] + list(r.x[4:])
    return float(np.sum(r.fun**2)), x

def two_body():
    """Keplerian pair (third body 1e-6 Msun far away): only P1, e1, w1, l1 free"""
    tail = [9000, 0.0, 0.0, 0.0, -6]; best = None
    e = math.hypot(CF['ecw'], CF['esw'])
    for w in np.radians(np.arange(0, 360, 30)):
        for l1 in np.linspace(-math.pi, math.pi, 24, endpoint=False):
            p = [P1, math.sqrt(e)*math.cos(w), math.sqrt(e)*math.sin(w), l1] + tail
            c = float(np.sum(resid(p)**2))
            if best is None or c < best[0]: best = (c, p)
    r = least_squares(lambda q: resid(list(q) + tail), np.clip(best[1][:4], np.array(LO[:4]) + 1e-9, np.array(HI[:4]) - 1e-9),
                      bounds=(LO[:4], HI[:4]), x_scale=XS[:4], max_nfev=300)
    return float(np.sum(r.fun**2)), list(r.x) + tail

def starts(P2, bases, n=8, seed=0):
    rng = np.random.default_rng(seed + int(P2))
    out = []
    for i in range(n):
        base = bases[i % len(bases)]
        e2 = rng.uniform(0.0, 0.6); w2 = rng.uniform(-math.pi, math.pi)
        out.append(list(base[:4]) + [P2, math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2),
                                     rng.uniform(-math.pi, math.pi), math.log10(rng.choice([0.3, 0.6, 1.0]))])
    return out

def job(args):
    P2, p0 = args
    try: c, x = fit(p0, fixP2=P2, nfev=NFEV)
    except Exception: return (P2, 1e9, p0)
    return (P2, c, x)

def leave_job(args):
    s, x0 = args; k = YEAR != s
    try: c, x = fit(x0, nfev=LNFEV, tob=TOB[k], kind=KIND[k], err=ERR[k])
    except Exception: return (s, 1e9, x0)
    return (s, c, x)

def scan_job(args):
    P2, x0 = args
    try: c, x = fit(x0, fixP2=P2, nfev=LNFEV)
    except Exception: return (P2, 1e9, x0)
    return (P2, c, x)

def describe(x):
    e1 = x[1]**2 + x[2]**2; w1 = math.atan2(x[2], x[1]); e2 = x[5]**2 + x[6]**2
    return (f'P2 {x[4]:7.1f} d  e2 {e2:.2f}  w2 {math.degrees(math.atan2(x[6], x[5])):4.0f}  m3 {10**x[8]:.2f} Msun  '
            f'e1 {e1:.3f} (e cos w {e1*math.cos(w1):+.3f}, e sin w {e1*math.sin(w1):+.3f})')

def stats(x):
    e2 = x[5]**2 + x[6]**2; m3 = 10**x[8]
    a2 = (G*(M1 + M2 + m3)*(x[4]/(2*math.pi))**2)**(1/3); a1 = (G*(M1 + M2)*(P1/(2*math.pi))**2)**(1/3)
    crit = 2.8*(1 + m3/(M1 + M2))**0.4*(1 + e2)**0.4/(1 - e2)**1.2
    return a1, a2, crit, a2*m3/(M1 + M2 + m3)*499.0/60

def report(x, c):
    r = resid(x)
    nd = len(r); say(f'  chi2 {c:.1f} for {nd} data, {nd - 9} dof; {describe(x)}')
    say('  time residuals (min): ' + ' '.join(f'{k}{s} {v*e*1440:+.1f}' for k, s, v, e in zip(KIND, SEC, r[:len(TOB)], ERR)) +
        (f'; width ratio pull {r[-1]:+.2f}' if WR else ''))
    a1, a2, crit, ltt = stats(x)
    say(f'  outer a {a2:.2f} au, inner a {a1:.3f} au, a2/a1 {a2/a1:.1f} (Mardling-Aarseth limit {crit:.1f}); light-travel half-amplitude <= {ltt:.1f} min')
    ws = []
    for t in (1330, 1670, 2050, 2370, 3110, 3160, 3840, 3900, 4400):
        s = build(x); s.integrate(t, exact_finish_time=1); o = s.particles[1].orbit(primary=s.particles[0])
        ws.append(f'{t}: e {o.e:.3f} w {math.degrees(o.omega) % 360:.0f}')
    say('  model inner orbit (osculating) at BTJD: ' + '; '.join(ws))

if __name__ == '__main__':
    mode = ARGS[0] if ARGS else 'profile'
    tag = NAME.lower() + (f'-s{MAXSEC}' if MAXSEC < 999 else '')
    say(f'{NAME} / TIC {CF["tic"]}: {len(TOB)} eclipse times ({(KIND=="P").sum()} P, {(KIND=="S").sum()} S), sectors '
        f'{sorted(set(SEC.tolist()))}; width ratio {f"{WR:.3f}" if WR else "not used"}; M1 {M1}, M2 {M2} Msun')
    if mode == 'profile':
        c2, x2 = two_body(); r = resid(x2)
        say(f'Two bodies (Keplerian pair): chi2 {c2:.0f} for {len(r)} data; {describe(x2)}')
        say('  time residuals (min): ' + ' '.join(f'{k}{s} {v*e*1440:+.0f}' for k, s, v, e in zip(KIND, SEC, r[:len(TOB)], ERR)))
        bases = [x2]
        grid = [round(v, 1) for v in np.geomspace(60, 3000, 18)]
        tasks = [(P2, s) for P2 in grid for s in starts(P2, bases, n=NSTART)]
        with mp.Pool(4) as pool: res = pool.map(job, tasks)
        prof = {}
        for P2, c, x in res:
            if P2 not in prof or c < prof[P2][0]: prof[P2] = (c, x)
        say(f'Profile over P2 (fixed), best of {NSTART} starts each, chi2 for {len(r)} data, 8 free:')
        for P2 in grid:
            c, x = prof[P2]; say(f'  {c:8.1f}  {describe(x)}')
        P2b = min(prof, key=lambda k: prof[k][0])
        c, x = fit(prof[P2b][1], nfev=500)
        say(f'Free polish from P2 {P2b}:'); report(x, c)
        good = sorted([(cc, P2) for P2, (cc, _) in prof.items()])
        say('  P2 grid values within chi2 +9 of the profile minimum: ' + ', '.join(f'{P2:.0f}' for cc, P2 in good if cc < good[0][0] + 9))
        json.dump(dict(chi2=c, p=list(map(float, x)), two_body=[c2, list(map(float, x2))],
                       profile={str(k): [v[0], list(map(float, v[1]))] for k, v in prof.items()}),
                  open(os.path.join(HERE, f'{tag}-nbody-best.json'), 'w'))
        from astropy.time import Time
        fc = conj(build(x), 4380.0, 4800.0)
        say('Forecast (best fit), BTJD 4380-4800: ' + '; '.join(f'{k} {Time(t + 2457000, format="jd").iso[:16]}' for t, k, _ in fc[:6]) + ' ...')
        open(os.path.join(HERE, f'{tag}-nbody-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'predict':
        best = json.load(open(os.path.join(HERE, f'{tag}-nbody-best.json')))
        seeds = [('best', best['chi2'], best['p'])] + [(f'profile P2 {k}', v[0], v[1]) for k, v in sorted(best['profile'].items(), key=lambda kv: kv[1][0])[:3]]
        tob = np.array([float(r['btjd']) for r in HELD]); kd = np.array(['P' if r['kind'] == 'pri' else 'S' for r in HELD])
        say(f'Held-out events (sectors > {MAXSEC}): {len(tob)}; observed minus predicted (min) from the fit to sectors <= {MAXSEC}:')
        for lab, c, x in seeds:
            m = model(x, tob); pr = []
            for t, kk, r in zip(tob, kd, HELD):
                y = min([y for y in m if y[1] == kk], key=lambda y: abs(y[0] - t))
                pr.append(f'{kk}{r["sector"]} {(t - y[0])*1440:+.1f}')
            say(f'  {lab} (chi2 {c:.1f}; {describe(x)}): ' + ' '.join(pr))
        open(os.path.join(HERE, f'{tag}-nbody-predict-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'scan':
        best = json.load(open(os.path.join(HERE, f'{tag}-nbody-best.json')))
        P2b = best['p'][4]
        grid = [round(v, 1) for v in P2b*np.geomspace(0.6, 1.7, 12)]
        with mp.Pool(4) as pool: res = pool.map(scan_job, [(P2, best['p']) for P2 in grid])
        prof = dict((P2, (c, x)) for P2, c, x in res)
        for _ in range(1):
            tasks = [(P2, prof[grid[j]][1]) for i, P2 in enumerate(grid) for j in (i - 1, i + 1) if 0 <= j < len(grid)]
            with mp.Pool(4) as pool: r2 = pool.map(scan_job, tasks)
            for P2, c, x in r2:
                if c < prof[P2][0]: prof[P2] = (c, x)
        say(f'Seeded scan over P2 {grid[0]:.0f}-{grid[-1]:.0f} d (fixed), from the best solution and then each neighbour\'s (best free chi2 {best["chi2"]:.1f}):')
        for P2 in grid: say(f'  {prof[P2][0]:8.1f}  {describe(prof[P2][1])}')
        cm = min(v[0] for v in prof.values()); ok = [P2 for P2 in grid if prof[P2][0] < cm + 4]
        say(f'  P2 within chi2 +4 of the scan minimum: {min(ok):.0f}-{max(ok):.0f} d; m3 {min(10**prof[p][1][8] for p in ok):.2f}-'
            f'{max(10**prof[p][1][8] for p in ok):.2f} Msun; e2 {min(prof[p][1][5]**2+prof[p][1][6]**2 for p in ok):.2f}-'
            f'{max(prof[p][1][5]**2+prof[p][1][6]**2 for p in ok):.2f}')
        open(os.path.join(HERE, f'{tag}-nbody-scan-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'leaveout':
        best = json.load(open(os.path.join(HERE, f'{tag}-nbody-best.json')))
        seeds = [best['p']] + [v[1] for _, v in sorted(best['profile'].items(), key=lambda kv: kv[1][0])[:1]]
        yrs = sorted(set(YEAR.tolist())); keep = []
        with mp.Pool(4) as pool: res = pool.map(leave_job, [(s, x0) for s in yrs for x0 in seeds])
        for s in yrs:
            c, x = min([r for r in res if r[0] == s], key=lambda r: r[1])[1:]
            k = YEAR != s; m = model(x, TOB[~k]); pr = []
            for t, kk, e in zip(TOB[~k], KIND[~k], ERR[~k]):
                y = min([y for y in m if y[1] == kk], key=lambda y: abs(y[0] - t))
                pr.append(f'{kk} {(t - y[0])*1440:+.1f}')
            keep.append([f'TESS cycle {s} left out', float(c), list(map(float, x))])
            say(f'TESS cycle {s} left out: chi2 {c:.1f} on the rest; {describe(x)}; left-out events, observed minus predicted (min): ' + ' '.join(pr))
        open(os.path.join(HERE, f'{tag}-nbody-leaveout-output.txt'), 'w').write('\n'.join(OUT) + '\n')
        json.dump(keep, open(os.path.join(HERE, f'{tag}-nbody-leaveout.json'), 'w'))

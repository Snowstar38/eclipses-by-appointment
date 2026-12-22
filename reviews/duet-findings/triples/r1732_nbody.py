"""R1732 (TIC 47056924): coplanar three-body fit of every TESS eclipse time (timing/r1732-events.csv: 7 primaries and
4 secondaries, sectors 8-99) plus the primary-to-secondary width ratio (4.00 h / 2.80 h in the 200-s templates).
Newtonian integration (rebound IAS15), both orbits edge-on and coplanar (sky plane x-y, observer at +z), light travel
of the pair's centre of mass included. Primary eclipse = star 2 in front. Near-twin pair (depths 342/356 ppt): masses
1.1 + 1.1 Msun held (timing fixes mass ratios, not the scale). The width ratio enters as one residual: the ratio of
the pair's sky-plane speeds at secondary and primary conjunction (half-depth width ~ 1/speed for central eclipses),
sigma 0.08 (the V-shaped eclipses are not quite central). Errors: each time's fit error with a 1-min floor.
Free: the pair's osculating P1, sqrt(e1)cos/sin w1, mean longitude, and the third body's P2, sqrt(e2)cos/sin w2, mean
longitude, log m3, at BTJD 1500 (before the first event). 12 data, 9 parameters.
Modes:  python3 r1732_nbody.py            two-body and steady-apsidal references, profile over P2 (fixed P2, 8 random
                                          starts each, 120-1500 d), free polish from the best, forecast (r1732-nbody-best.json)
        python3 r1732_nbody.py scan       P2 300-540 d seeded from the best solution and then from neighbours
        python3 r1732_nbody.py scan fine  the same, P2 393-403 d in 1-d steps
        python3 r1732_nbody.py spread     forecast 2026 Dec - 2027 Mar from the best and the leave-one-out fits near 398 d
        python3 r1732_nbody.py passages   where star 3 lines up with the pair in the best flat solution, 2019-2028
        python3 r1732_nbody.py leaveout   each sector's events left out, refitted from the best seeds, left-out events predicted
pip install rebound numpy scipy astropy. Profile about 25 min on 4 cores; scan and leaveout about 10-20 min each."""
import os, sys, csv, math, json, multiprocessing as mp
import numpy as np, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 1500.0
M1 = M2 = 1.1
EV = list(csv.DictReader(open(os.path.join(HERE, '..', 'timing', 'r1732-events.csv'))))
TOB = np.array([float(r['btjd']) for r in EV]); KIND = np.array(['P' if r['kind'] == 'pri' else 'S' for r in EV])
ERR = np.hypot(np.array([float(r['err_min']) for r in EV]), 1.0) / 1440
SEC = np.array([int(r['sector']) for r in EV])
WR, WR_ERR = 4.00 / 2.80, 0.08
LO = [20.40, -0.6, -0.6, -40, 30, -0.68, -0.68, -40, -2.0]
HI = [20.66, 0.6, 0.6, 40, 3000, 0.68, 0.68, 40, 0.1]
XS = [1e-4, 0.02, 0.02, 0.02, 1.0, 0.03, 0.03, 0.05, 0.05]
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def build(p):
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
    e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
    if e1 >= 0.8 or e2 >= 0.95: return None
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'
    sim.add(m=M1); sim.add(m=M2, P=P1, e=e1, omega=math.atan2(b1, a1), l=l1, inc=math.pi/2, Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), l=l2, inc=math.pi/2, Omega=0.0)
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
        if w and t - 11 < w[-1][1]: w[-1][1] = t + 11
        else: w.append([t - 11, t + 11])
    return w

def model(p, tob):
    sim = build(p)
    if sim is None: return None
    m = []
    for a, b in windows(tob): m += conj(sim, a, b)
    return m

def resid(p, tob=TOB, kind=KIND, err=ERR):
    m = model(p, tob)
    n = len(tob) + 1
    if m is None: return np.full(n, 30.0)
    r = np.empty(n); vp, vs = [], []
    for j, (t, k) in enumerate(zip(tob, kind)):
        c = [x for x in m if x[1] == k]
        if not c: return np.full(n, 30.0)
        x = min(c, key=lambda x: abs(x[0] - t)); r[j] = (t - x[0])/err[j]
        (vp if k == 'P' else vs).append(x[2])
    r[-1] = ((np.mean(vs)/np.mean(vp) if vp and vs else 1.0) - WR)/WR_ERR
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

def two_body(sign=None):
    """Keplerian pair (third body 1e-6 Msun far away): only P1, e1, w1, l1 free; sign picks the sign of e sin w"""
    tail = [5000, 0.0, 0.0, 0.0, -6]
    best = None
    for a1, b1 in [(-0.25, 0.40), (-0.25, -0.40), (-0.33, 0.30), (-0.33, -0.30)]:
        if sign is not None and np.sign(b1) != sign: continue
        for l1 in np.linspace(-math.pi, math.pi, 24, endpoint=False):
            p = [20.53294, a1, b1, l1] + tail
            c = float(np.sum(resid(p)**2))
            if best is None or c < best[0]: best = (c, p)
    lo, hi = list(LO[:4]), list(HI[:4])
    if sign is not None:
        if sign > 0: lo[2] = 0.0
        else: hi[2] = 0.0
    r = least_squares(lambda q: resid(list(q) + tail), np.clip(best[1][:4], np.array(lo) + 1e-9, np.array(hi) - 1e-9),
                      bounds=(lo, hi), x_scale=XS[:4], max_nfev=300)
    return float(np.sum(r.fun**2)), list(r.x) + tail

def apsidal_only():
    """Keplerian pair whose periastron turns steadily (anomalistic period, e, omega at BTJD 3000, d omega/dt, a
    periastron time): conjunction times from apsidal_rates.t_conj, primary = conjunction A. Grid of starts."""
    sys.path.insert(0, os.path.join(HERE, '..', 'timing')); import apsidal_rates as A
    def mod(p):
        Pa, e, w0, wd, T0 = p; out = []
        for ti, ki in zip(TOB, KIND):
            tc = A.t_conj(e, w0 + wd*(ti - 3000)/365.25, Pa, 'A' if ki == 'P' else 'B')
            out.append(T0 + np.round((ti - T0 - tc)/Pa)*Pa + tc)
        return np.array(out)
    best = None
    for e in (0.15, 0.2, 0.25, 0.3):
        for w0 in np.radians(np.arange(0, 360, 20)):
            for T0 in np.linspace(3000, 3020.5, 12):
                r = least_squares(lambda p: (TOB - mod(p))/ERR, [20.5329, e, w0, math.radians(5.5), T0],
                                  bounds=([20.4, 0.01, -20, -1, 2950], [20.7, 0.6, 20, 1, 3050]), max_nfev=300)
                c = float(np.sum(r.fun**2))
                if best is None or c < best[0]: best = (c, r.x, (TOB - mod(r.x))*1440)
    return best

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
    try: c, x = fit(p0, fixP2=P2, nfev=150)
    except Exception: return (P2, 1e9, p0)
    return (P2, c, x)

def leave_job(args):
    s, x0 = args; k = SEC != s
    try: c, x = fit(x0, nfev=300, tob=TOB[k], kind=KIND[k], err=ERR[k])
    except Exception: return (s, 1e9, x0)
    return (s, c, x)

def scan_job(args):
    P2, x0 = args
    try: c, x = fit(x0, fixP2=P2, nfev=200)
    except Exception: return (P2, 1e9, x0)
    return (P2, c, x)

def describe(x):
    e1 = x[1]**2 + x[2]**2; w1 = math.atan2(x[2], x[1]); e2 = x[5]**2 + x[6]**2
    return (f'P2 {x[4]:7.1f} d  e2 {e2:.2f}  w2 {math.degrees(math.atan2(x[6], x[5])):4.0f}  m3 {10**x[8]:.2f} Msun  '
            f'e1 {e1:.3f} (e cos w {e1*math.cos(w1):+.3f}, e sin w {e1*math.sin(w1):+.3f})')

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'profile'
    say(f'R1732 / TIC 47056924: {len(TOB)} eclipse times ({(KIND=="P").sum()} P, {(KIND=="S").sum()} S), sectors '
        f'{sorted(set(SEC.tolist()))}; width ratio {WR:.3f} +- {WR_ERR}; M1 = M2 = {M1} Msun')
    if mode == 'profile':
        bases = []
        for sg in (+1, -1):
            c2, x2 = two_body(sg); bases.append(x2)
            r = resid(x2); say(f'Two bodies (Keplerian pair, e sin w {"+" if sg > 0 else "-"}): chi2 {c2:.0f} for {len(r)} data; '
                               f'time residuals (min) ' + ' '.join(f'{v*e*1440:+.0f}' for v, e in zip(r[:-1], ERR)) + f'; width pull {r[-1]:+.1f}')
        ca, xa, ra = apsidal_only()
        say(f'Keplerian pair with steady apsidal motion (5 free): chi2 {ca:.0f} for 11 times; e {xa[1]:.2f} (bound 0.6), '
            f'dw/dt {math.degrees(xa[3]):.2f} deg/yr; residuals (min) ' + ' '.join(f'{v:+.0f}' for v in ra))
        grid = [round(v, 1) for v in np.geomspace(120, 1500, 22)]
        tasks = [(P2, s) for P2 in grid for s in starts(P2, bases)]
        with mp.Pool(4) as pool: res = pool.map(job, tasks)
        prof = {}
        for P2, c, x in res:
            if P2 not in prof or c < prof[P2][0]: prof[P2] = (c, x)
        say('Profile over P2 (fixed), best of 8 starts each, chi2 for 12 data (11 times + width ratio), 8 free:')
        for P2 in grid:
            c, x = prof[P2]; say(f'  {c:8.1f}  {describe(x)}')
        P2b = min(prof, key=lambda k: prof[k][0])
        c, x = fit(prof[P2b][1], nfev=400)
        r = resid(x)
        say(f'Free polish from P2 {P2b}: chi2 {c:.1f} (3 dof); {describe(x)}')
        say('  time residuals (min): ' + ' '.join(f'{k}{s} {v*e*1440:+.1f}' for k, s, v, e in zip(KIND, SEC, r[:-1], ERR)) +
            f'; width ratio pull {r[-1]:+.2f}')
        a2 = (G*(M1 + M2 + 10**x[8])*(x[4]/(2*math.pi))**2)**(1/3); a1 = (G*(M1 + M2)*(20.533/(2*math.pi))**2)**(1/3)
        e2 = x[5]**2 + x[6]**2
        crit = 2.8*(1 + 10**x[8]/(M1 + M2))**0.4*(1 + e2)**0.4/(1 - e2)**1.2
        say(f'  outer a {a2:.2f} au, inner a {a1:.3f} au, a2/a1 {a2/a1:.1f} (Mardling-Aarseth limit {crit:.1f}); '
            f'light-travel half-amplitude <= {a2*(10**x[8])/(M1+M2+10**x[8])*499.0/60:.1f} min')
        ws = []
        for t in (1526, 2265, 3004, 3723, 4062, 4400, 4800):
            s = build(x); s.integrate(t, exact_finish_time=1); o = s.particles[1].orbit(primary=s.particles[0])
            ws.append(f'{t}: e {o.e:.3f} w {math.degrees(o.omega) % 360:.0f}')
        say('  model inner orbit (osculating) at BTJD: ' + '; '.join(ws))
        good = sorted([(c, P2) for P2, (c, _) in prof.items()])
        say('  P2 grid values within chi2 +4 of the profile minimum: ' + ', '.join(f'{P2:.0f}' for c, P2 in good if c < good[0][0] + 4))
        json.dump(dict(chi2=c, p=list(map(float, x)), profile={str(k): [v[0], list(map(float, v[1]))] for k, v in prof.items()}),
                  open(os.path.join(HERE, 'r1732-nbody-best.json'), 'w'))
        # forecast: next primaries and secondaries 2026 Dec - 2027 Dec
        from astropy.time import Time
        sim = build(x); fc = conj(sim, 4390.0, 4760.0)
        say('Forecast (best fit), BTJD 4390-4760: ' + '; '.join(f'{k} {Time(t + 2457000, format="jd").iso[:16]}' for t, k, _ in fc[:8]) + ' ...')
        open(os.path.join(HERE, 'r1732-nbody-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'leaveout':
        best = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))
        seeds = [best['p']] + [v[1] for _, v in sorted(best['profile'].items(), key=lambda kv: kv[1][0])[:3]]
        secs = sorted(set(SEC.tolist()))
        with mp.Pool(4) as pool: res = pool.map(leave_job, [(s, x0) for s in secs for x0 in seeds])
        for s in secs:
            c, x = min([r for r in res if r[0] == s], key=lambda r: r[1])[1:]
            k = SEC != s; m = model(x, TOB[~k]); pr = []
            for t, kk, e in zip(TOB[~k], KIND[~k], ERR[~k]):
                y = min([y for y in m if y[1] == kk], key=lambda y: abs(y[0] - t))
                pr.append(f'{kk} {(t - y[0])*1440:+.1f} min ({(t - y[0])/e:+.1f} sigma)')
            say(f'Sector {s} left out: chi2 {c:.1f} on the rest; {describe(x)}; left-out events, observed minus predicted: ' + '; '.join(pr))
        open(os.path.join(HERE, 'r1732-nbody-leaveout-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'spread':
        from astropy.time import Time
        best = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))
        with mp.Pool(3) as pool: res = pool.map(leave_job, [(s, best['p']) for s in (8, 35, 99)])
        sols = [('all sectors', best['p'])] + [(f'sector {s} left out', x) for s, c, x in res if abs(x[4] - 398) < 5]
        say('Forecast spread: primaries and secondaries 2026 December to 2027 March from the best fit and from the leave-one-sector-out '
            'fits that stay at P2 396-400 d:')
        tab = {}
        for lab, x in sols:
            for t, k, _ in conj(build(x), 4390.0, 4480.0): tab.setdefault((k, round(t/20.53)), []).append((lab, t))
        for (k, _), v in sorted(tab.items(), key=lambda kv: kv[1][0][1]):
            ts = np.array([t for _, t in v]); t0 = [t for lab, t in v if lab == 'all sectors']
            if not t0: continue
            say(f'  {k} {Time(t0[0] + 2457000, format="jd").iso[:16]} UTC; others ' + ', '.join(f'{(t - t0[0])*1440:+.0f}' for lab, t in v if lab != 'all sectors') + ' min')
        open(os.path.join(HERE, 'r1732-nbody-spread-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'passages':
        from astropy.time import Time
        x = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))['p']
        say('Best flat solution: star 3 lined up with the pair\'s centre (sky x), BTJD 1500-5200, and the pair\'s own sky separation then:')
        sim = build(x); t = 1500.0; prev = None
        while t < 5200:
            sim.integrate(t, exact_finish_time=1); p = sim.particles
            xc = (M1*p[0].x + M2*p[1].x)/(M1 + M2); zc = (M1*p[0].z + M2*p[1].z)/(M1 + M2); d = p[2].x - xc
            if prev is not None and np.sign(d) != np.sign(prev):
                say(f'  BTJD {t:.1f} ({Time(t + 2457000, format="jd").iso[:10]}): star 3 {"in front of" if p[2].z > zc else "behind"} the pair, '
                    f'inner stars {abs(p[0].x - p[1].x):.3f} au apart')
            prev = d; t += 0.05
        say('Overlaps of star 3 with an inner star (sky |dx| < 0.0102 au, R 1.3 + 0.9 Rsun) inside the TESS sectors:')
        for a, b in ((1515, 1545), (2252, 2282), (2986, 3016), (3714, 3746), (4043, 4075)):
            sim = build(x); sim.integrate(a, exact_finish_time=1); t = a; ev = []
            while t < b:
                sim.integrate(t, exact_finish_time=1); p = sim.particles
                for i in (0, 1):
                    if abs(p[2].x - p[i].x) < 0.0102: ev.append((t, i + 1, 'in front of' if p[2].z > p[i].z else 'behind'))
                t += 0.01
            grp = []
            for e in ev:
                if grp and e[0] - grp[-1][-1][0] < 0.05 and e[1] == grp[-1][-1][1]: grp[-1].append(e)
                else: grp.append([e])
            say(f'  BTJD {a}-{b}: ' + ('; '.join(f'{g[0][0]:.2f}-{g[-1][0]:.2f} star 3 {g[0][2]} star {g[0][1]}' for g in grp) if grp else 'none'))
        open(os.path.join(HERE, 'r1732-nbody-passages-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    elif mode == 'scan':
        best = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))
        grid = [round(v, 1) for v in np.arange(300, 541, 10)]
        if len(sys.argv) > 2 and sys.argv[2] == 'fine': grid = [round(v, 1) for v in np.arange(393, 403.1, 1.0)]
        with mp.Pool(4) as pool: res = pool.map(scan_job, [(P2, best['p']) for P2 in grid])
        prof = dict((P2, (c, x)) for P2, c, x in res)
        # second sweep seeded from each neighbour's solution (continuation outward from the best)
        for _ in range(2):
            tasks = []
            for i, P2 in enumerate(grid):
                for j in (i - 1, i + 1):
                    if 0 <= j < len(grid): tasks.append((P2, prof[grid[j]][1]))
            with mp.Pool(4) as pool: r2 = pool.map(scan_job, tasks)
            for P2, c, x in r2:
                if c < prof[P2][0]: prof[P2] = (c, x)
        say(f'Seeded scan over P2 {grid[0]:.0f}-{grid[-1]:.0f} d (fixed), from the best solution and then from each neighbour\'s, chi2 for 12 data, 8 free '
            f'(best free fit chi2 {best["chi2"]:.1f}):')
        for P2 in grid: say(f'  {prof[P2][0]:8.1f}  {describe(prof[P2][1])}')
        cm = min(v[0] for v in prof.values())
        ok = [P2 for P2 in grid if prof[P2][0] < cm + 4]
        say(f'  P2 within chi2 +4 of the scan minimum: {min(ok):.0f}-{max(ok):.0f} d; m3 there {min(10**prof[p][1][8] for p in ok):.2f}-'
            f'{max(10**prof[p][1][8] for p in ok):.2f} Msun; e2 {min(prof[p][1][5]**2+prof[p][1][6]**2 for p in ok):.2f}-'
            f'{max(prof[p][1][5]**2+prof[p][1][6]**2 for p in ok):.2f}')
        tag = '-fine' if grid[1] - grid[0] < 5 else ''
        open(os.path.join(HERE, f'r1732-nbody-scan{tag}-output.txt'), 'w').write('\n'.join(OUT) + '\n')

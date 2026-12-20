"""R2347 (TIC 234527336, 13.28 d): what third body turns the pair's orbit through the eclipse band in a few years and moves
its eclipses by up to 20 min within a month?  Three-body fits (rebound IAS15, observer on +z, light travel of the pair's
centre of mass included) to
  - the 23 QLP mid-times of r2347_model.py (fit errors with a 0.5-min floor), primaries and secondaries;
  - |cos i| of the pair at the three eclipsing epochs from the same model (0.0458, 0.0089, 0.0513 at BTJD 2087, 3183,
    3906; 0.001 error floor), with the sign of cos i left free (the eclipses cannot tell it);
  - the grazing eclipses of 2018 (r2347_2018.py: sector 1 and sector 2 fitted on their own) and sector 104's (2026.4)
    T14 of 6.11 h in the full-frame cubes (r2347_band.py), which the same model gives at |cos i| 0.067 +- 0.003.
Pair: 1.1 + 1.3 Msun (assumed; the larger, occulting star 2 heavier; r1 0.0375, r2 0.0527 give R1 1.2, R2 1.6 Rsun).
Free: inner P1, sqrt(e1) cos/sin w1, conjunction time near BTJD 2800, i1; outer P2, sqrt(e2) cos/sin w2, periastron time,
log m3, outer inclination and node. Starts: with --wide, a grid of P2 (45-800 d), three outer phases and two tilts (the 288-d orbit wins);
by default, P2 250-330 d, five outer phases and two tilts.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_nbody.py > reviews/duet-findings/triples/r2347-nbody-output.txt
  then  python3 reviews/duet-findings/triples/r2347_nbody.py --refine >> reviews/duet-findings/triples/r2347-nbody-output.txt"""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
C = 173.1446326846693; G = 2.959122082855911e-4; EP = 2800.0
M1, M2 = 1.1, 1.3; R12 = 0.0902
P0, T00 = 13.282375, 3026.2948215
ev = pd.read_csv(os.path.join(HERE, 'r2347-model-events.csv')).sort_values('t_mid').reset_index(drop=True)
TOB = ev.t_mid.values; KIND = ev.kind.values; ERR = np.hypot(ev.t_err_min.values, 0.5)/1440
S1CI, S1E, S2CI, S2E = 0.0893, 0.0008, 0.0882, 0.0005   # r2347-2018-output.txt, error from the depth slope (about 1.2 ppt per 0.001)
CI = [(1339.0, S1CI, S1E), (1367.0, S2CI, S2E), (2087.0, 0.0458, 0.001), (3183.0, 0.0089, 0.001), (3906.0, 0.0513, 0.001), (4182.0, 0.067, 0.003)]
EPT = np.array([c[0] for c in CI]); ECI = np.array([c[1] for c in CI]); ECE = np.array([c[2] for c in CI])
NOECL = 1360.0
TPRED = TOB.copy()


def kepler_M(nu, e):
    E = 2*math.atan2(math.sqrt(1-e)*math.sin(nu/2), math.sqrt(1+e)*math.cos(nu/2)); return E - e*math.sin(E)


def build(p):
    P1, a1, b1, Tc, i1, P2, a2, b2, T2, lm3, inc2, om2 = p
    e1, e2 = a1*a1 + b1*b1, a2*a2 + b2*b2
    if e1 >= 0.6 or e2 >= 0.9: return None
    w1 = math.atan2(b1, a1); Mc = kepler_M(math.pi/2 - w1, e1); M0 = Mc + 2*math.pi*(EP - Tc)/P1
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = EP
    sim.add(m=M1); sim.add(m=M2, P=P1, e=e1, omega=w1, M=M0, inc=math.radians(i1), Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), T=T2, inc=math.radians(inc2), Omega=math.radians(om2))
    sim.move_to_com(); return sim


def rel(sim):
    a, b = sim.particles[0], sim.particles[1]; return b.x - a.x, b.vx - a.vx, b.z - a.z


def zcom(sim):
    a, b = sim.particles[0], sim.particles[1]; return (M1*a.z + M2*b.z)/(M1 + M2)


def cosi(sim):
    o = sim.particles[1].orbit(primary=sim.particles[0]); return math.cos(o.inc)


def model(p):
    """model times for TOB (in order), cos i at EPT and at NOECL"""
    q = [(t, 'T', j) for j, t in enumerate(TOB)] + [(t, 'I', j) for j, t in enumerate(EPT)] + [(NOECL, 'N', 0)]
    q.sort()
    # integrate both ways from EP: backward part first on its own simulation
    out_t = np.full(len(TOB), np.nan); out_c = np.full(len(EPT), np.nan); noecl = np.nan
    for direction in (-1, 1):
        sim = build(p)
        if sim is None: return None
        if direction < 0: sim.dt = -0.01
        items = [x for x in q if (x[0] < EP) == (direction < 0)]
        items = items[::-1] if direction < 0 else items
        for t, k, j in items:
            if k == 'T':
                want = 1 if KIND[j] == 'P' else -1; tg = t
                for _ in range(6):
                    sim.integrate(tg, exact_finish_time=1); x, vx, z = rel(sim)
                    if np.sign(z) != want: return None
                    tg = tg - x/vx
                    if abs(x/vx) < 1e-6: break
                sim.integrate(tg, exact_finish_time=1)
                out_t[j] = tg - zcom(sim)/C
            else:
                sim.integrate(t, exact_finish_time=1)
                if k == 'I': out_c[j] = cosi(sim)
                else: noecl = cosi(sim)
    return out_t, out_c, noecl


def F(p):
    try: m = model(p)
    except Exception: m = None
    if m is None or not np.all(np.isfinite(m[0])): return np.full(len(TOB) + len(EPT), 1e3)
    mt, mc, nc = m
    rt = (TOB - mt)/ERR; rc = (ECI - np.abs(mc))/ECE
    return np.concatenate([rt, rc])


LO = [13.25, -0.6, -0.6, 2790, 80, 30, -0.9, -0.9, 0, -2.0, 0, -180]
HI = [13.32, 0.6, 0.6, 2810, 100, 1200, 0.9, 0.9, 6000, 0.6, 180, 180]
XS = [1e-5, 0.003, 0.003, 0.002, 0.02, 0.5, 0.02, 0.02, 2.0, 0.03, 0.5, 1.0]


def job(start):
    P2, ph, inc2, om2 = start
    tc = 2800 + ((T00 - 2800) % P0); w = math.radians(-2.0); e = 0.118
    p0 = [P0, math.sqrt(e)*math.cos(w), math.sqrt(e)*math.sin(w), tc, 90.0, P2, 0.3, 0.3, 2800 + ph*P2, math.log10(0.5), inc2, om2]
    try:
        r = least_squares(F, np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=80)
    except Exception as ex:
        return start, None, 1e12, str(ex)[:80]
    return start, list(r.x), float(np.sum(r.fun**2)), ''


def summary(x, c):
    m = model(x); mt, mc, nc = m; n = len(TOB)
    r = F(x); ct = float(np.sum(r[:n]**2)); cc = float(np.sum(r[n:]**2))
    e2 = x[6]**2 + x[7]**2
    o = build(x); mu = math.degrees(math.acos(max(-1, min(1, math.cos(math.radians(x[4]))*math.cos(math.radians(x[10])) + math.sin(math.radians(x[4]))*math.sin(math.radians(x[10]))*math.cos(math.radians(x[11]))))))
    return (f'chi2 {c:8.1f} (times {ct:.1f} for {n}, |cos i| {cc:.1f} for {len(EPT)})  P2 {x[5]:6.1f}  e2 {e2:.2f}  m3 {10**x[9]:.2f}  '
            f'i2 {x[10]:.1f}  node {x[11]:+.1f}  mutual {mu:.1f}  cos i ' + ' '.join(f'{v:+.4f}' for v in mc))


if __name__ == '__main__' and '--refine' not in sys.argv:
    import sys as _s
    if '--wide' in _s.argv:
        grid = [(P2, ph, inc2, om2) for P2 in (45, 70, 100, 140, 200, 280, 400, 560, 800) for ph in (0.0, 0.33, 0.67) for inc2, om2 in ((60, 30), (120, -30))]
    else:
        grid = [(P2, ph, inc2, om2) for P2 in (250, 270, 290, 310, 330) for ph in (0.0, 0.2, 0.4, 0.6, 0.8) for inc2, om2 in ((70, -30), (110, 30))]
    with mp.Pool(4) as pool: res = pool.map(job, grid)
    res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
    # the pair alone: inner orbit only, a 1e-4 Msun third body
    def Fi(z): return F(list(z) + [300.0, 0.0, 0.0, 2800.0, -4.0, 90.0, 0.0])
    tc = 2800 + ((T00 - 2800) % P0); w = math.radians(-2.0); e = 0.118
    z = least_squares(Fi, [P0, math.sqrt(e)*math.cos(w), math.sqrt(e)*math.sin(w), tc, 90.0], bounds=(LO[:5], HI[:5]), x_scale=XS[:5], max_nfev=200)
    print(f'R2347 pair alone: chi2 {np.sum(z.fun**2):.1f} (times {np.sum(z.fun[:len(TOB)]**2):.1f} for {len(TOB)})')
    print(f'R2347 three-body fits: {len(TOB)} eclipse times, {len(EPT)} |cos i|; {len(res)} starts converged')
    for start, x, c, _ in res[:12]:
        print(f'  start P2 {start[0]:4d} phase {start[1]:.2f} tilt {start[2]}/{start[3]}: ' + summary(x, c), flush=True)
    json.dump([dict(start=s, x=x, chi2=c) for s, x, c, _ in res], open(os.path.join(HERE, 'r2347-nbody-fits.json'), 'w'))


def refine(x):
    r = least_squares(F, np.clip(x, np.array(LO) + 1e-9, np.array(HI) - 1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=400)
    return list(r.x), float(np.sum(r.fun**2))


def forecast(x, years=(2026.9, 2027.4, 2027.9, 2028.4, 2028.9)):
    """cos i and primary O - C (min, against the 2020-25 primary line) at later dates"""
    global TOB, KIND, ERR, EPT
    keep = (TOB, KIND, ERR, EPT)
    ts = np.array([(y - 2014.94)*365.25 for y in years])
    n = np.round((ts - T00)/P0); tp = T00 + n*P0
    TOB, KIND, ERR, EPT = tp, np.array(['P']*len(tp)), np.ones(len(tp)), tp
    try: mt, mc, _ = model(x)
    finally: TOB, KIND, ERR, EPT = keep
    return mc, (mt - tp)*1440


if __name__ == '__main__' and '--refine' in sys.argv:
    fits_ = json.load(open(os.path.join(HERE, 'r2347-nbody-fits.json')))
    seen, top = [], []
    for f in fits_:
        if all(abs(f['x'][5] - s) > 8 or abs(abs(f['x'][10] - 90) - abs(s2 - 90)) > 5 for s, s2 in seen):
            seen.append((f['x'][5], f['x'][10])); top.append(f['x'])
        if len(top) == 6: break
    with mp.Pool(4) as pool: out = pool.map(refine, top)
    out.sort(key=lambda o: o[1])
    print('Refined (400 evaluations from the six best distinct starts):')
    for x, c in out:
        print('  ' + summary(x, c))
        mc, oc = forecast(x)
        print('     forecast 2026.9-2028.9: |cos i| ' + ' '.join(f'{abs(v):.3f}' for v in mc) + ' (eclipses stop above 0.090); primary O - C ' + ' '.join(f'{v:+.0f}' for v in oc) + ' min')
    json.dump([dict(x=x, chi2=c) for x, c in out], open(os.path.join(HERE, 'r2347-nbody-refined.json'), 'w'))

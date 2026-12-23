"""Compact triples whose outer orbit Gaia DR4 publishes: the TESS cube eclipse times (timing/<row>-events.csv from
timing/compact_events.py) against DR4's outer orbit, with etv_nbody.py's three-body model, both orbits edge-on and the outer
orbit's node about the line of sight free in steps (OUTER_NODE: 0 is coplanar prograde, 180 deg coplanar retrograde, so the
step is the mutual inclination when both are edge-on).
  R1026 (TIC 155675618; 3.238 d; sector 92 only): DR4 AstroSpectroSB1 P 58.383 +- 0.027 d, e 0.329 +- 0.027,
        omega 213.4 +- 6.3, T_peri -27.75 +- 0.94 d from J2017.5 (BTJD 936.875), i 93.4 +- 1.9, a0 0.513 +- 0.015 mas, parallax 6.568 mas.
  R2102 (TIC 60551295; 13.343 d; sectors 35, 61, 87, 89): DR4 Orbital P 363.50 +- 0.43 d, e 0.151 +- 0.023,
        omega 86.2 +- 8.0, T_peri -99.5 +- 7.2 d, i 99.3 +- 6.3, a0 0.797 +- 0.072 mas, parallax 3.892 mas.
  R2260 (TIC 165597503; 10.665 d): DR4 Orbital P 406.70 +- 1.57 d, e 0.204 +- 0.048, omega 263.0 +- 12.4, T_peri +74.0 +- 14.1 d
        from J2017.5, i 93.4 +- 1.9, a0 0.360 +- 0.011 mas, parallax 1.840 mas.
  R2964 (TIC 62321464; 3.698 d; primaries in sectors 43-45 and 71): the house's census of new DR4 outer solutions gives
        P 99.354 d, e 0.284, significance 16.1, and no further elements here.
  R1485 (TIC 357041465; 4.800 d; sectors 38, 39, 65, 66, 93): DR4 Orbital P 78.59 +- 0.23 d, e 0.21 +- 0.23,
        omega 190 +- 62, T_peri -21.0 +- 13.2 d, i 91.1 +- 6.1, a0 0.064 +- 0.007 mas, parallax 2.083 mas.
Modes (python3 compact_dr4.py <row> <mode>):
  fixed   DR4's P, e, T_peri and omega held exactly, on both omega branches (the third body's omega = DR4's + 180 deg, as if
          DR4 measured the pair, or = DR4's, as if it measured the third star); the pair and log m3 free; for every node
          step 0-330 deg (30-deg steps), and with m3 also held at the dark-third value DR4's photocentre gives;
  forecast  (R1026, R2260) every fixed-mode solution within chi2 4 of the best, its primaries in the row's next TESS
          sectors (R1026: sector 116, nominal BTJD 4492-4519; R2260: sectors 121-123, BTJD 4629-4711; tess-point) against the two-body pair carried forward, and its outer
          conjunctions with the third body in front;
  limit   (R902, R2964) DR4's period held, e2, omega, the outer phase and the pair free (8 starts over e2 0-0.6 and the outer
          phase) at each third mass on a grid and node 0 and 180 deg: the least chi2 each third mass allows;
  joint   (R2102) all nine parameters free with DR4's P, e, T_peri and omega (mod 180 deg) as Gaussian priors, at the
          nodes in NODES (default 180), 6 starts each from the free run's best at that node and from DR4's elements;
  free    all nine parameters free (DR4 as the start only), 6 starts each from the best fixed solution at that node (or the
          best node) and, where an earlier free run's best exists, from it; at the best node, 0 deg and any listed in the
          environment variable NODES; reports the outer orbit each finds against DR4's. R1485's free run was made
          twice (NODES=15,30,330,345,180 the second time), the second starting from the first's best.
Masses held as etv_nbody.STARS gives them. Each row's times carry their fit error and etv_nbody's 1-min floor.
Run from the repository root (NFEV=80; NFEV=60 for limit):  python3 reviews/duet-findings/triples/compact_dr4.py R1485 fixed > reviews/duet-findings/triples/r1485-dr4-fixed-output.txt
Writes <row>-dr4-<mode>.json next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROW = sys.argv[1]; MODE = sys.argv[2] if len(sys.argv) > 2 else 'fixed'
argv = sys.argv; sys.argv = ['etv_nbody.py', ROW]
import etv_nbody as E  # noqa: E402
sys.argv = argv
J2017_5 = 936.875   # DR4 t_periastron counts from J2017.5 = BTJD 936.875 (DR3's from J2016.0)
DR4S = {
    'R1026': dict(P=58.38261, eP=0.02674, e=0.32927, ee=0.02717, w=213.366, ew=6.348, Tp=J2017_5 - 27.74672, eTp=0.93684,
                  a0=0.51324, ea0=0.01533, plx=6.56797),
    'R1485': dict(P=78.59044, eP=0.23112, e=0.20535, ee=0.23444, w=190.302, ew=61.778, Tp=J2017_5 - 20.96263, eTp=13.1654,
                  a0=0.06354, ea0=0.00696, plx=2.08275),
    'R902': dict(P=47.73367, eP=0.15917, e=0.17582, ee=0.25846, w=144.881, ew=79.012, Tp=J2017_5 - 4.55726, eTp=9.84024,
                 a0=0.23587, ea0=0.04135, plx=2.15861),
    'R2102': dict(P=363.50417, eP=0.42726, e=0.15098, ee=0.02323, w=86.214, ew=7.980, Tp=J2017_5 - 99.52755, eTp=7.19527,
                  a0=0.79675, ea0=0.07198, plx=3.89205),
    'R2260': dict(P=406.70380, eP=1.56662, e=0.20405, ee=0.04792, w=262.977, ew=12.393, Tp=J2017_5 + 74.04531, eTp=14.06859,
                  a0=0.36005, ea0=0.01074, plx=1.83988),
    # R2964: only the period and eccentricity of the house's census of new DR4 outer solutions (significance 16.1); limit mode only
    'R2964': dict(P=99.3539, eP=None, e=0.283786, ee=None, w=None, ew=None, Tp=None, eTp=None, a0=None, ea0=None, plx=2.30645),
}
DR4 = DR4S[ROW]
NF = int(os.environ.get('NFEV', 150))
NODES = list(range(0, 360, 30))


def outer(p):
    sim = E.build(p)
    if sim is None: return None
    ps = sim.particles; o = ps[2].orbit(primary=sim.com(first=0, last=2)); m3 = ps[2].m; M = ps[0].m + ps[1].m + m3
    T = sim.t - o.M/(2*math.pi)*o.P; k = round((DR4['Tp'] - T)/o.P)
    return dict(P=o.P, e=o.e, w=math.degrees(o.omega) % 360, Tp=T + k*o.P, m3=m3, a0=o.a*m3/M*DR4['plx'])


def dark_m3():
    """third mass whose pair-about-centre orbit, at DR4's parallax, is DR4's photocentre orbit (a dark third body)"""
    a12 = DR4['a0']/DR4['plx']; m = 0.3
    for _ in range(80):
        a = (E.G*(E.M1 + E.M2 + m)*(DR4['P']/(2*math.pi))**2)**(1/3); m = a12*(E.M1 + E.M2)/(a - a12)
    return m


def outer_params(branch, P2=None, e2=None, w=None):
    P2 = DR4['P'] if P2 is None else P2; e2 = DR4['e'] if e2 is None else e2
    w = math.radians(DR4['w'] + (180.0 if branch == 'pair' else 0.0)) if w is None else w
    M = 2*math.pi*(E.EP - DR4['Tp'])/P2
    return [P2, math.sqrt(e2)*math.cos(w), math.sqrt(e2)*math.sin(w), (M + w + math.pi) % (2*math.pi) - math.pi]


def fit_fixed(a):
    node, br, base, lm3_hold = a
    E.OUTER_NODE = math.radians(node); op = outer_params(br)
    best = None
    for dl in (0.0,):
        for lm in ([lm3_hold] if lm3_hold is not None else [math.log10(0.1), math.log10(0.5)]):
            if lm3_hold is None:
                f = lambda q: E.resid(list(q[:4]) + op + [q[4]])
                lo, hi, xs = E.LO[:4] + [E.LO[8]], E.HI[:4] + [E.HI[8]], E.XS[:4] + [E.XS[8]]; q0 = list(base[:3]) + [base[3] + dl, lm]
            else:
                f = lambda q: E.resid(list(q[:4]) + op + [lm3_hold])
                lo, hi, xs = E.LO[:4], E.HI[:4], E.XS[:4]; q0 = list(base[:3]) + [base[3] + dl]
            try: r = least_squares(f, np.clip(q0, np.array(lo) + 1e-9, np.array(hi) - 1e-9), bounds=(lo, hi), x_scale=xs, max_nfev=NF)
            except Exception: continue
            if best is None or r.cost < best.cost: best = r
    if best is None: return node, br, None, None
    x = list(best.x[:4]) + op + [best.x[4] if lm3_hold is None else lm3_hold]
    return node, br, 2*best.cost, x


def fit_free(a):
    node, p0 = a
    E.OUTER_NODE = math.radians(node)
    try: r = least_squares(E.resid, np.clip(p0, np.array(E.LO) + 1e-9, np.array(E.HI) - 1e-9), bounds=(E.LO, E.HI), x_scale=E.XS, max_nfev=NF*2)
    except Exception: return node, None, None
    return node, 2*r.cost, list(r.x)


def lim_job(a):
    node, m3, p0 = a; E.OUTER_NODE = math.radians(node); lm = math.log10(m3)
    f = lambda q: E.resid(list(q[:4]) + [DR4['P']] + list(q[4:]) + [lm])
    lo = E.LO[:4] + E.LO[5:8]; hi = E.HI[:4] + E.HI[5:8]; xs = E.XS[:4] + E.XS[5:8]
    q0 = np.clip(list(p0[:4]) + list(p0[5:8]), np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    try: r = least_squares(f, q0, bounds=(lo, hi), x_scale=xs, max_nfev=NF)
    except Exception: return node, m3, 1e9
    return node, m3, 2*r.cost


def resid_joint(p):
    r = E.resid(p); o = outer(p)
    if o is None or not np.all(np.isfinite(r)): return np.full(len(E.TOB) + 4, 1e3)
    dw = ((o['w'] - DR4['w'] + 90) % 180) - 90
    return np.r_[r, (o['P'] - DR4['P'])/DR4['eP'], (o['e'] - DR4['e'])/DR4['ee'], (o['Tp'] - DR4['Tp'])/DR4['eTp'], dw/DR4['ew']]


def joint_job(a):
    node, p0 = a; E.OUTER_NODE = math.radians(node)
    try: r = least_squares(resid_joint, np.clip(p0, np.array(E.LO) + 1e-9, np.array(E.HI) - 1e-9), bounds=(E.LO, E.HI), x_scale=E.XS, max_nfev=NF*2)
    except Exception: return node, None, None
    return node, 2*r.cost, list(r.x)


def main():
    out = {}
    m3d = dark_m3() if DR4['a0'] is not None else None
    head = (f'{ROW}: {len(E.TOB)} eclipse times ({(E.KIND == "P").sum()} P, {(E.KIND == "S").sum()} S), sectors {sorted(set(E.SEC.tolist()))}; '
            f'pair {E.M1} + {E.M2} Msun; DR4 P {DR4["P"]:.3f} d, e {DR4["e"]:.3f}')
    if DR4['Tp']: head += f', omega {DR4["w"]:.1f}, T_peri BTJD {DR4["Tp"]:.2f}'
    print(head + '; ' + (f'dark third body from DR4\'s photocentre orbit: m3 {m3d:.3f} Msun' if m3d else 'no DR4 photocentre size here'))
    c2, x2 = E.two_body(); out['two_body'] = dict(chi2=c2, x=[float(v) for v in x2])
    print(f'two bodies (Keplerian pair): chi2 {c2:.1f} for {len(E.TOB)} times ({len(E.TOB) - 4} dof)', flush=True)
    if MODE == 'joint':
        fr = json.load(open(os.path.join(HERE, f'{ROW.lower()}-dr4-free.json')))['free']
        nodes = [int(v) for v in os.environ.get('NODES', '180').split(',') if v]
        rng = np.random.default_rng(13); jobs = []
        for node in nodes:
            fb = [z for z in fr if z['node'] == node]
            for i in range(6):
                if fb and i % 2 == 0: p0 = np.array(fb[0]['x']); p0[7] += 0.3*rng.normal()*(i > 0)
                else:
                    br = 'pair' if i % 4 == 1 else 'third'
                    p0 = np.array(list(x2[:4]) + outer_params(br) + [math.log10(m3d)]); p0[8] += 0.1*rng.normal()
                jobs.append((node, p0))
        with mp.Pool(4) as pool: rr = pool.map(joint_job, jobs)
        out['joint'] = []
        for node in nodes:
            c, x = min([(c, x) for n, c, x in rr if n == node and c is not None], key=lambda z: z[0])
            E.OUTER_NODE = math.radians(node); o = outer(x); ct = float(np.sum(E.resid(x)**2))
            print(f"  node {node:3d}: total {c:.1f}, times chi2 {ct:.1f} for {len(E.TOB)}; P2 {o['P']:.2f} d (DR4 {DR4['P']:.2f}), e2 {o['e']:.3f} "
                  f"(DR4 {DR4['e']:.3f}), omega3 {o['w']:.1f} (DR4 {DR4['w']:.1f} mod 180), T_peri {o['Tp']:.1f} (DR4 {DR4['Tp']:.1f}), "
                  f"m3 {o['m3']:.3f} Msun, dark-third photocentre {o['a0']:.3f} mas (DR4 {DR4['a0']:.3f})", flush=True)
            out['joint'].append(dict(node=node, total=c, times_chi2=ct, x=[float(v) for v in x], **o))
    elif MODE == 'limit':
        M3GRID = (0.05, 0.1, 0.2, 0.4) + ((m3d,) if m3d else (0.8,))
        rng = np.random.default_rng(7); jobs = []
        for node in (0, 180):
            for m3 in M3GRID:
                for i in range(8):
                    e2 = 0.6*i/7; w = rng.uniform(-math.pi, math.pi); l2 = rng.uniform(-math.pi, math.pi)
                    jobs.append((node, m3, list(x2[:4]) + [DR4['P'], math.sqrt(e2)*math.cos(w), math.sqrt(e2)*math.sin(w), l2, math.log10(m3)]))
        with mp.Pool(4) as pool: rr = pool.map(lim_job, jobs)
        out['limit'] = []
        for node in (0, 180):
            for m3 in M3GRID:
                c = min(r[2] for r in rr if r[0] == node and r[1] == m3)
                print(f'  node {node:3d}: m3 {m3:.3f} Msun{" (dark third from DR4 a0)" if m3 == m3d else ""}: least chi2 {c:.1f} '
                      f'for {len(E.TOB)} times', flush=True)
                out['limit'].append(dict(node=node, m3=m3, chi2=c))
    elif MODE == 'forecast':
        fx = json.load(open(os.path.join(HERE, f'{ROW.lower()}-dr4-fixed.json')))['fixed']
        ok = {k: v for k, v in fx.items() if v['x'] is not None}
        cb = min(v['chi2'] for v in ok.values()); W = {'R1026': (4492.0, 4519.0), 'R2260': (4629.0, 4711.0)}[ROW]
        sim2 = E.build(x2); ref = [z[0] for t0 in np.arange(*W, 2.0) for z in E.conj(sim2, t0, t0 + 2.0) if z[1] == 'P']
        print(f'two-body primaries in BTJD {W[0]:.0f}-{W[1]:.0f}: {len(ref)}, first BTJD {ref[0]:.4f}')
        out['forecast'] = {}
        for k in sorted(ok, key=lambda k: ok[k]['chi2']):
            if ok[k]['chi2'] > cb + 4: continue
            x = ok[k]['x']; E.OUTER_NODE = math.radians(int(k.split('|')[0])); sim = E.build(x)
            ev = [z[0] for t0 in np.arange(*W, 2.0) for z in E.conj(sim, t0, t0 + 2.0) if z[1] == 'P']
            d = [(t - min(ref, key=lambda r: abs(r - t)))*1440 for t in ev]
            print(f'  {k} (chi2 {ok[k]["chi2"]:.1f}, e1 {x[1]**2 + x[2]**2:.3f}, m3 {10**x[8]:.2f}): primaries {min(d):+.1f} to {max(d):+.1f} min '
                  f'from the two-body pair; ' + ', '.join(f'{t:.4f}' for t in ev), flush=True)
            out['forecast'][k] = dict(chi2=ok[k]['chi2'], s116_primaries=ev, offset_min=d)
    elif MODE == 'fixed':
        jobs = [(n, br, x2, None) for n in NODES for br in ('pair', 'third')] + \
               [(n, br, x2, math.log10(m3d)) for n in NODES for br in ('pair', 'third')]
        with mp.Pool(4) as pool: rr = pool.map(fit_fixed, jobs)
        res = {}
        for (n, br, c, x), j in zip(rr, jobs):
            res[(n, br, 'free m3' if j[3] is None else 'dark m3')] = (c, x)
        print("DR4's outer orbit held exactly; chi2 by node (mutual inclination when both orbits are edge-on):")
        for br in ('pair', 'third'):
            for n in NODES:
                cf, xf = res[(n, br, 'free m3')]; cd, _ = res[(n, br, 'dark m3')]
                print(f'  {br:5s} node {n:3d}: m3 free {10**xf[8] if xf else float("nan"):.3f} Msun chi2 {cf:8.1f} | '
                      f'm3 {m3d:.3f} held chi2 {cd:8.1f}', flush=True)
        out['fixed'] = {f'{k[0]}|{k[1]}|{k[2]}': dict(chi2=v[0], x=v[1]) for k, v in res.items()}
    else:
        fx = json.load(open(os.path.join(HERE, f'{ROW.lower()}-dr4-fixed.json')))['fixed']
        ok = {k: v for k, v in fx.items() if v['x'] is not None and k.endswith('free m3')}
        kb = min(ok, key=lambda k: ok[k]['chi2']); nb = int(kb.split('|')[0])
        rng = np.random.default_rng(11); jobs = []
        nodes = sorted({nb, 0} | set(int(v) for v in os.environ.get('NODES', '').split(',') if v))
        prev = os.path.join(HERE, f'{ROW.lower()}-dr4-free.json')
        seed = min(json.load(open(prev))['free'], key=lambda z: z['chi2'])['x'] if os.path.exists(prev) else None
        for node in nodes:
            k0 = min([k for k in ok if int(k.split('|')[0]) == (node if node % 30 == 0 else nb)], key=lambda k: ok[k]['chi2'])
            for i in range(6):
                p0 = np.array(seed if (seed is not None and i % 2) else ok[k0]['x']); p0[4] *= 1 + 0.003*rng.normal()*(i > 0); p0[7] += 0.2*rng.normal()*(i > 0)
                p0[5:7] += 0.05*rng.normal(size=2)*(i > 0); p0[8] += 0.1*rng.normal()*(i > 0); jobs.append((node, p0))
        with mp.Pool(4) as pool: rr = pool.map(fit_free, jobs)
        out['free'] = []
        for node in nodes:
            cand = [(c, x) for n, c, x in rr if n == node and c is not None]
            c, x = min(cand, key=lambda z: z[0]); E.OUTER_NODE = math.radians(node); o = outer(x)
            print(f"  node {node:3d}: chi2 {c:.1f} for {len(E.TOB)} ({len(E.TOB) - 9} dof); P2 {o['P']:.2f} d (DR4 {DR4['P']:.2f}), "
                  f"e2 {o['e']:.3f} (DR4 {DR4['e']:.3f}), omega3 {o['w']:.1f}, T_peri {o['Tp']:.1f} (DR4 {DR4['Tp']:.1f}), "
                  f"m3 {o['m3']:.3f} Msun, dark-third photocentre {o['a0']:.3f} mas (DR4 {DR4['a0']:.3f})", flush=True)
            r = E.resid(x)
            print('     residuals (min): ' + ' '.join(f'{k}{s} {v*e*1440:+.1f}' for k, s, v, e in zip(E.KIND, E.SEC, r, E.ERR)))
            out['free'].append(dict(node=node, chi2=c, x=[float(v) for v in x], **o))
    json.dump(out, open(os.path.join(HERE, f'{ROW.lower()}-dr4-{MODE}.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()

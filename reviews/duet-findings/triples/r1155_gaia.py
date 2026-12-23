"""R1155 (TIC 412945441): the 17 TESS eclipse times (timing/r1155-events.csv) fitted jointly with the outer orbit Gaia
measures three ways: DR4's Orbital solution (e 0.264 +- 0.044, T_peri BTJD 872.1 +- 7.3, counted from J2017.5 = BTJD
936.875), the outer period from DR4's 133 epoch-astrometry transits and 35 epoch velocities (218.50 and 218.3 d; taken
here as a mean period of 218.4 +- 0.3 d; the house's from-house-r1155-dr4 RESULT.md), and the sign the velocities give:
they follow the third star's lines and move opposite the pair, so the pair's omega in etv_nbody's frame is DR4's
published 330.9 + 180 = 150.9 +- 12.1 deg (not mod 180).  etv_nbody.py's coplanar edge-on three-body model; the mean
outer period is the osculating P2 x 0.9935 +- 0.002 (r1155_mean_period.py).
Cases: the pair 1.3 + 1.2 Msun as before; the pair scaled 0.85x and 1.2x; a 2-min timing floor (1-min default).
For each best fit: the third star's line-of-sight semi-amplitude K3 and the pair's K12 (the outer orbit only), against
the 28-30 km/s quadrature swing of the velocities (a lower bound on K3 if the pair's lines still dilute them), and the
eclipse times in TESS sectors 112-114 and 2027 against the line through the 2026 primaries.
Run from the repository root:  python3 reviews/duet-findings/triples/r1155_gaia.py > reviews/duet-findings/triples/r1155-gaia-output.txt
Seeded from r1155-joint-j2017.json (the house's rerun of r1155_dr4.py's joint fit at the J2017.5 epoch).
Writes r1155-gaia.json next to this script.
  NODES=-30,-15,15,30 python3 reviews/duet-findings/triples/r1155_gaia.py nodes > reviews/duet-findings/triples/r1155-gaia-nodes-output.txt
                                              mutual inclination (outer node turned, both orbits edge-on), seeded from r1155-gaia.json"""
import os, sys, math, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = ['etv_nbody.py', 'R1155']
import etv_nbody as E  # noqa: E402
sys.argv = argv
import r1155_dr4 as D  # noqa: E402
GA = dict(P=218.4, eP=0.3, e=0.26420, ee=0.04383, w=330.875 + 180.0, ew=12.074, Tp=936.875 - 64.73237, eTp=7.2704)
F, EF = 0.9935, 0.002
NF = int(os.environ.get('NFEV', 150))
KMS = 1731.456837   # au/day -> km/s
M0 = (E.M1, E.M2)


def setm(s):
    E.M1, E.M2 = M0[0]*s, M0[1]*s


def outer(p):
    sim = E.build(p)
    if sim is None: return None
    ps = sim.particles; com = sim.com(first=0, last=2); o = ps[2].orbit(primary=com)
    T = sim.t - o.M/(2*math.pi)*o.P; T += round((GA['Tp'] - T)/o.P)*o.P
    m3 = ps[2].m; M = ps[0].m + ps[1].m + m3
    n = 2*math.pi/o.P; a = o.a; K = n*a/math.sqrt(1 - o.e**2)*KMS   # both orbits edge-on
    return dict(P=o.P, e=o.e, w=math.degrees(o.omega) % 360, Tp=T, m3=m3, K3=K*(ps[0].m + ps[1].m)/M, K12=K*m3/M)


def resid(p, floor=1.0):
    r = E.resid(p) if floor == 1.0 else E.resid(p, err=np.sqrt(E.ERR**2 + (floor**2 - 1.0)/1440**2))
    o = outer(p)
    if o is None or not np.all(np.isfinite(r)): return np.full(len(E.TOB) + 4, 1e3)
    dw = ((o['w'] - GA['w'] + 180) % 360) - 180; sP = math.hypot(GA['eP'], EF*o['P'])
    return np.r_[r, (o['P']*F - GA['P'])/sP, (o['e'] - GA['e'])/GA['ee'], (o['Tp'] - GA['Tp'])/GA['eTp'], dw/GA['ew']]


def job(a):
    p0, sc, fl = a[:3]; setm(sc); E.OUTER_NODE = math.radians(a[3]) if len(a) > 3 else 0.0
    try: r = least_squares(lambda p: resid(p, fl), p0, bounds=(E.LO, E.HI), x_scale=E.XS, max_nfev=NF)
    except Exception: return None
    rt = E.resid(r.x); o = outer(r.x)
    return dict(scale=sc, floor=fl, node=a[3] if len(a) > 3 else 0.0, total=float(np.sum(resid(r.x, fl)**2)), times_chi2=float(np.sum(rt**2)), x=list(r.x), **o)


def starts(rng, base, n):
    """the first start is the seed itself; the others jitter its outer orbit and third mass"""
    out = [np.array(base)]
    for k in range(n - 1):
        p = np.array(base, float).copy(); p[4] *= 1 + 0.003*rng.normal(); p[5:7] += 0.03*rng.normal(size=2)
        p[7] += 0.05*rng.normal(); p[8] += 0.08*rng.normal()
        out.append(np.clip(p, np.array(E.LO) + 1e-9, np.array(E.HI) - 1e-9))
    return out


def nodes():
    """NODES=-30,-15,15,30 python3 r1155_gaia.py nodes: the default pair with the outer orbit's node turned about the line of
    sight by each angle (both orbits stay edge-on, so the angle is the mutual inclination), seeded from r1155-gaia.json"""
    E.HI[8] = 0.7; rng = np.random.default_rng(12)
    seed = json.load(open(os.path.join(HERE, 'r1155-gaia.json')))['1.0_1.0']['x']
    nd = [float(v) for v in os.environ.get('NODES', '-30,-15,15,30').split(',')]
    jobs = [(p0, 1.0, 1.0, n) for n in nd for p0 in starts(rng, seed, int(os.environ.get('NSTART', 6)))]
    with mp.Pool(4) as pool: rr = pool.map(job, jobs)
    print(f'R1155, pair 1.3 + 1.2 Msun, Gaia priors as in the default run; outer node turned about the line of sight:')
    for n in nd:
        c = [r for r in rr if r is not None and r['node'] == n]
        if not c: continue
        r = min(c, key=lambda z: z['total'])
        print(f"  node {n:+5.0f} deg: total {r['total']:.1f}, times chi2 {r['times_chi2']:.1f} for {len(E.TOB)}; P2 osc {r['P']:.2f}, e2 {r['e']:.3f}, "
              f"omega {r['w']:.1f}, T_peri {r['Tp']:.1f}, m3 {r['m3']:.2f} Msun", flush=True)


if __name__ == '__main__' and 'nodes' in sys.argv[1:]:
    nodes()
elif __name__ == '__main__':
    E.HI[8] = 0.7
    # seed: the house's J2017.5 joint refit of r1155_dr4.py (r1155-joint-j2017.json, best 'joint' solution)
    base = json.load(open(os.path.join(HERE, 'r1155-joint-j2017.json')))['joint'][0]['x']; rng = np.random.default_rng(11)
    cases = [(1.0, 1.0), (0.85, 1.0), (1.2, 1.0), (1.0, 2.0)]
    jobs = [(p0, sc, fl) for sc, fl in cases for p0 in starts(rng, base, int(os.environ.get('NSTART', 8)))]
    with mp.Pool(4) as pool: rr = pool.map(job, jobs)
    res = {}
    for r in rr:
        if r is None: continue
        k = (r['scale'], r['floor'])
        if k not in res or r['total'] < res[k]['total']: res[k] = r
    print(f"R1155: {len(E.TOB)} eclipse times; Gaia priors: mean P2 {GA['P']} +- {GA['eP']} d, e2 {GA['e']:.3f} +- {GA['ee']:.3f}, "
          f"T_peri BTJD {GA['Tp']:.1f} +- {GA['eTp']:.1f}, pair omega {GA['w'] % 360:.1f} +- {GA['ew']:.1f} (not mod 180)")
    for k, r in sorted(res.items()):
        print(f"  pair x{k[0]:.2f} ({M0[0]*k[0]:.2f} + {M0[1]*k[0]:.2f} Msun), floor {k[1]:.0f} min: total {r['total']:.1f}, times chi2 "
              f"{r['times_chi2']:.1f} for {len(E.TOB)}; P2 osc {r['P']:.2f} (mean ~{r['P']*F:.2f}), e2 {r['e']:.3f}, omega {r['w']:.1f}, "
              f"T_peri {r['Tp']:.1f}, m3 {r['m3']:.2f} Msun; K3 {r['K3']:.1f} km/s, K12 {r['K12']:.1f} km/s", flush=True)
    json.dump({f'{k[0]}_{k[1]}': v for k, v in res.items()}, open(os.path.join(HERE, 'r1155-gaia.json'), 'w'), indent=1)
    # forecast from the default case
    best = res[(1.0, 1.0)]; setm(1.0)
    import csv
    pri = np.array([float(q['btjd']) for q in csv.DictReader(open(os.path.join(HERE, '..', 'timing', 'r1155-events.csv')))
                    if q['kind'] == 'pri' and int(q['sector']) >= 99])
    kk = np.round((pri - pri[0])/15.746); P, T0 = np.polyfit(kk, pri, 1)
    from astropy.time import Time
    print(f'forecast (default case) against the line through the 2026 primaries, BTJD {T0:.4f} + {P:.5f} E:')
    for lab, (sc, fl) in (('default', (1.0, 1.0)), ('pair x0.85', (0.85, 1.0)), ('pair x1.2', (1.2, 1.0))):
        setm(sc); sim = E.build(np.array(res[(sc, fl)]['x'])); ev = E.conj(sim, E.EP, 4850.0)
        line = []
        for t, kind, _ in ev:
            if t < 4384: continue
            n = round((t - T0 - (0.5*P if kind == 'S' else 0))/P); d = (t - (T0 + n*P + (0.5*P if kind == 'S' else 0)))*1440
            if kind == 'P': line.append(f"{Time(t + 2457000, format='jd').iso[:16]} {d:+.0f}")
        print(f'  {lab}: primaries (UTC, minutes from the line): ' + '; '.join(line))

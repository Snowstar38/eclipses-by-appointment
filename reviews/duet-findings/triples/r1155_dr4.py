"""R1155 (TIC 412945441, Gaia DR3 6064395523066141568): its 17 TESS eclipse times (timing/r1155-events.csv) against
Gaia DR4's Orbital solution (P 218.150 +- 0.353 d, e 0.264 +- 0.044, omega 330.9 +- 12.1 deg, T_peri -64.73 +- 7.27 d
from J2017.5 = BTJD 936.875, i 90.9 +- 1.3 deg, a0 0.383 +- 0.010 mas at parallax 2.158 mas, significance 37.6;
triples/dr4-older-outer-orbits.csv), with etv_nbody.py's coplanar edge-on three-body model (pair 1.3 + 1.2 Msun held; third mass allowed up to 5 Msun).
  times    all nine parameters free, started from DR4's outer orbit on both omega branches (the tertiary's omega = DR4's
           or DR4's + 180 deg; an astrometric orbit's omega carries that ambiguity for the timing) and from etv_nbody's
           profile best (P2 187 d), 12 starts each;
  joint    the same with DR4's P2, e2, T_peri and omega (mod 180) as Gaussian priors;
  then the dark-tertiary photocentre size each solution implies (the pair's orbit about the system's centre, a2 m3/M,
  at DR4's parallax) against DR4's a0, and P2 profiled in the times-only fit over 205-235 d (2.5-d steps, 8 starts each,
  seeded alternately from the best times-only and best joint solutions), and coarsely over 150-300 d.
Run from the repository root:  python3 reviews/duet-findings/triples/r1155_dr4.py > reviews/duet-findings/triples/r1155-dr4-output.txt
Writes r1155-dr4.json next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = ['etv_nbody.py', 'R1155']
import etv_nbody as E  # noqa: E402
sys.argv = argv
DR4 = dict(P=218.14967, eP=0.35298, e=0.26420, ee=0.04383, w=330.875, ew=12.074, Tp=936.875 - 64.73237, eTp=7.2704,
           a0=0.38261, ea0=0.01018, plx=2.15825)   # Tp in BTJD (DR4's reference epoch J2017.5 = BTJD 936.875)
NF = int(os.environ.get('NFEV', 200))
E.HI[8] = 0.7   # log m3 up to 5 Msun (etv_nbody's 2.5-Msun cap is reached by the times-only fit)


def outer(p):
    sim = E.build(p)
    if sim is None: return None
    ps = sim.particles; o = ps[2].orbit(primary=sim.com(first=0, last=2)); m3 = ps[2].m; M = ps[0].m + ps[1].m + m3
    tp = EP_T(o, sim.t); return dict(P=o.P, e=o.e, w=math.degrees(o.omega) % 360, Tp=tp, m3=m3,
                                     a0=o.a*m3/M*DR4['plx'])   # dark third body: photocentre = the pair's centre of light ~ its centre of mass


def EP_T(o, t):
    """periastron time nearest DR4's"""
    T = t - o.M/(2*math.pi)*o.P; k = round((DR4['Tp'] - T)/o.P); return T + k*o.P


def resid_joint(p):
    r = E.resid(p)
    o = outer(p)
    if o is None or not np.all(np.isfinite(r)): return np.full(len(E.TOB) + 4, 1e3)
    dw = ((o['w'] - DR4['w'] + 90) % 180) - 90
    return np.r_[r, (o['P'] - DR4['P'])/DR4['eP'], (o['e'] - DR4['e'])/DR4['ee'], (o['Tp'] - DR4['Tp'])/DR4['eTp'], dw/DR4['ew']]


def start(branch, rng, base):
    P2, e2 = DR4['P']*(1 + 0.01*rng.normal()), np.clip(DR4['e'] + 0.05*rng.normal(), 0.02, 0.6)
    w = math.radians(DR4['w'] + (180 if branch else 0) + 10*rng.normal())
    M = 2*math.pi*(E.EP - DR4['Tp'])/P2
    p = list(base[:4]) + [P2, math.sqrt(e2)*math.cos(w), math.sqrt(e2)*math.sin(w), (M + w + math.pi) % (2*math.pi) - math.pi,
                          math.log10(0.5*(1 + 0.3*rng.normal()))]
    return np.clip(p, np.array(E.LO) + 1e-9, np.array(E.HI) - 1e-9)


def fit(p0, f, nfev=NF):
    try: r = least_squares(f, p0, bounds=(E.LO, E.HI), x_scale=E.XS, max_nfev=nfev)
    except Exception: return None
    return r


def job(a):
    p0, mode, br = a
    return fit(p0, E.resid if mode == 'times' else resid_joint), br


def pjob(a):
    P2, p0 = a; lo, hi = list(E.LO), list(E.HI); lo[4], hi[4] = P2 - 1e-6, P2 + 1e-6
    try: return P2, least_squares(E.resid, np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9), bounds=(lo, hi), x_scale=E.XS, max_nfev=200)
    except Exception: return P2, None


def show(tag, r):
    c = float(np.sum(E.resid(r.x)**2)); o = outer(r.x)
    print(f"  {tag}: times chi2 {c:.1f} for {len(E.TOB)}; P2 {o['P']:.1f} d, e2 {o['e']:.3f}, omega3 {o['w']:.1f} deg, T_peri {o['Tp']:.1f} "
          f"(DR4 {DR4['Tp']:.1f}), m3 {o['m3']:.3f} Msun, dark-third photocentre {o['a0']:.3f} mas (DR4 {DR4['a0']:.3f}); "
          f"e1 {r.x[1]**2 + r.x[2]**2:.4f}", flush=True)
    return dict(times_chi2=c, x=list(r.x), **o)


if __name__ == '__main__':
    base = json.load(open(os.path.join(HERE, 'r1155-nbody-best.json')))['p']
    # the previous run's two best solutions of each mode are started from too (r1155-dr4.json, if present), so a rerun keeps
    # the times-only 225-d basin that random starts about DR4's orbit can miss
    _pf = os.path.join(HERE, 'r1155-dr4.json'); PREV = json.load(open(_pf)) if os.path.exists(_pf) else {}
    rng = np.random.default_rng(3); out = {}
    print(f'R1155: {len(E.TOB)} eclipse times; DR4 outer orbit P {DR4["P"]:.2f} d, e {DR4["e"]:.3f}, omega {DR4["w"]:.1f}, T_peri BTJD {DR4["Tp"]:.1f}')
    for mode, f in (('times', E.resid), ('joint', resid_joint)):
        print(f'{mode} fits:')
        jobs = [(start(br, rng, base), mode, br) for br in (0, 1) for k in range(12)] + [(np.array(base), mode, 'profile')] + \
               [(np.array(z['x']), mode, 'previous') for z in PREV.get(mode, [])[:2]]
        with mp.Pool(4) as pool: rr = pool.map(job, jobs)
        res = [(2*r.cost, br, r) for (r, br) in rr if r is not None]
        res.sort(key=lambda z: z[0])
        for cst, br, r in res[:4]:
            out.setdefault(mode, []).append(dict(branch=br, cost=cst, **show(f'start {br}, total {cst:.1f}', r)))
    print('times-only profile over P2 (best of 8 starts each, seeded from the best times-only and joint solutions, P2 held):')
    xb = np.array(out['times'][0]['x']); prof = []
    xj = np.array(out['joint'][0]['x']); grid = list(np.arange(205, 235.1, 2.5)) + [150, 170, 190, 250, 270, 300]
    jobs = []
    for P2 in grid:
        for k in range(8):
            p0 = (xb if k % 2 == 0 else xj).copy(); p0[4] = P2; p0[7] += rng.normal()*0.3*(k > 1); p0[8] += 0.1*rng.normal()*(k > 1)
            jobs.append((P2, p0))
    with mp.Pool(4) as pool: rr = pool.map(pjob, jobs)
    for P2 in sorted(grid):
        cand = [r for q, r in rr if q == P2 and r is not None]
        if not cand: continue
        best = min(cand, key=lambda r: r.cost)
        o = outer(best.x); prof.append((P2, 2*best.cost, o['e'], o['m3']))
        print(f'  P2 {P2:.0f} d: chi2 {2*best.cost:8.1f}, e2 {o["e"]:.2f}, m3 {o["m3"]:.2f}', flush=True)
    out['profile'] = prof
    json.dump(out, open(os.path.join(HERE, 'r1155-dr4.json'), 'w'), indent=1)

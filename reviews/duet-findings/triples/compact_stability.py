"""Long-term stability of the catalogue's compact-triple solutions.

Each system's preferred three-body solution is rebuilt with its own script's build() and masses, then:
  - its Jacobi elements at the fit epoch (P1, e1, P2, e2, mutual inclination, m3/(m1+m2));
  - the Mardling & Aarseth (2001) limit: stable if a_out/a_in > 2.8 (1+q_out)^0.4 (1+e_out)^0.4 (1-e_out)^-1.2 (1 - 0.3 i_mut/180),
    q_out = m3/(m1+m2); the margin is the ratio of the two;
  - a long integration (rebound WHFast, its default Jacobi coordinates, step P1/60, N_OUT outer orbits, default 20,000, fewer where that would pass MAXSTEP = 3e7 steps) with MEGNO
    (about 2 regular, growing chaotic), recording the ranges of e1, e2, the inner semi-major axis and the mutual inclination.
Solutions taken (file, entry): see load() below.  Systems whose fits are Keplerian light travel only, or have no saved
three-body vector (R952's tilted fit, R1549, R1678), are not included.

Run from the repository root:  python3 reviews/duet-findings/triples/compact_stability.py > reviews/duet-findings/triples/compact-stability-output.txt
  N_OUT=50000 python3 ... --only R2164,R3244   longer integrations for chosen systems
Writes compact-stability.csv next to this script."""
import os, sys, math, json, csv, time, importlib
import numpy as np, rebound
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..')); os.chdir(ROOT)
sys.argv = sys.argv[:1] + [a for a in sys.argv[1:]]
ONLY = None
if '--only' in sys.argv: ONLY = sys.argv[sys.argv.index('--only') + 1].split(',')
N_OUT = int(os.environ.get('N_OUT', 20000)); MAXSTEP = float(os.environ.get('MAXSTEP', 3e7))
J = lambda f: json.load(open(os.path.join(HERE, f)))


def load(name):
    """returns a rebound Simulation (three stars, Jacobi order) for the named system's preferred solution, and a label"""
    argv = sys.argv; sys.argv = ['x']
    try:
        if name in ('R1732',):
            m = importlib.import_module('r1732_nbody'); return m.build(J('r1732-nbody-best.json')['p']), 'r1732-nbody-best.json'
        if name in ('R3164', 'R3124', 'R2215', 'R1155'):
            sys.argv = ['x', name]; m = importlib.import_module('etv_nbody'); importlib.reload(m)
            if name == 'R1155': p, lab = J('r1155-gaia.json')['1.0_1.0']['x'], 'r1155-gaia.json (times + Gaia priors, pair 1.3 + 1.2)'
            elif name == 'R3164': p, lab = J('r3164-joint-coplanar.json')['joint']['p'], 'r3164-joint-coplanar.json joint (times + RVs + DR4 priors)'
            elif name == 'R3124': p, lab = J('r3124-joint-best.json')['p'], 'r3124-joint-best.json (long-period family edge)'
            else: p, lab = J('r2215-nbody-best.json')['p'], 'r2215-nbody-best.json'
            return m.build(p), lab
        if name == 'R2164':
            m = importlib.import_module('r2164_nbody'); d = J('r2164-nbody-best.json'); q = d['q']; m1 = 2.0/(1 + q)
            return m.Model(m1, 2.0 - m1).build(d['p']), 'r2164-nbody-best.json (M1 + M2 = 2.0, q fitted)'
        if name in ('R2347', 'R3241', 'R3244', 'R2502'):
            N = importlib.import_module('r2347_nbody')
            if name == 'R2347': N.M1, N.M2 = 1.1, 1.3; x, lab = J('r2347-nbody-earthshine.json')[0]['x'], 'r2347-nbody-earthshine.json 234.5-d basin'
            if name == 'R3241': N.M1, N.M2 = 1.0, 0.8; x, lab = J('r3241-joint.json')[0]['x'], 'r3241-joint.json best (times + DR4)'
            if name == 'R3244': N.M1, N.M2 = 1.2, 0.27; x, lab = J('r3244-joint-leaveout.json')['-1']['x'], 'r3244-joint-leaveout.json all data'
            if name == 'R2502': N.M1, N.M2 = 1.4, 0.9; x, lab = J('r2502-nbody-capped.json')['refined'][0]['x'], 'r2502-nbody-capped.json (Earthshine, m3 <= 0.7, 789 d)'
            return N.build(x), lab
        if name == 'R012':
            m = importlib.import_module('r012_nbody'); return m.Model().build(J('r012-nbody-best.json')['coplanar'][1]), 'r012-nbody-best.json coplanar'
        if name == 'R692':
            m = importlib.import_module('r692_nbody'); return m.Model().build(J('r692-nbody-best.json')['coplanar']), 'r692-nbody-best.json coplanar'
        if name == 'R2916':
            m = importlib.import_module('r2916_nbody'); d = J('r2916-nbody-trap.json')
            return m.build(d['x'], d['free_outer'], d['branch']), 'r2916-nbody-trap.json (86-deg solution, DR4 outer orbit held)'
    finally:
        sys.argv = argv


SYSTEMS = ['R2164', 'R1155', 'R012', 'R3244', 'R2916', 'R2347', 'R1732', 'R3241', 'R2215', 'R692', 'R2502', 'R3164', 'R3124']


def elements(sim):
    ps = sim.particles; o1 = ps[1].orbit(primary=ps[0])
    com = sim.com(first=0, last=2); o2 = ps[2].orbit(primary=com)
    h1 = np.array([o1.hvec.x, o1.hvec.y, o1.hvec.z]); h2 = np.array([o2.hvec.x, o2.hvec.y, o2.hvec.z])
    imut = math.degrees(math.acos(np.clip(h1 @ h2 / np.linalg.norm(h1) / np.linalg.norm(h2), -1, 1)))
    return o1, o2, imut


def ma_limit(q, e2, imut):
    return 2.8*(1 + q)**0.4*(1 + e2)**0.4*(1 - e2)**-1.2*(1 - 0.3*imut/180)


def run(name):
    sim, lab = load(name)
    m1, m2, m3 = (p.m for p in sim.particles[:3])
    o1, o2, imut = elements(sim); q = m3/(m1 + m2)
    lim = ma_limit(q, o2.e, imut); ratio = o2.a/o1.a
    row = dict(system=name, solution=lab, m1=m1, m2=m2, m3=m3, P1=o1.P, e1=o1.e, P2=o2.P, e2=o2.e, i_mut=imut,
               P2_P1=o2.P/o1.P, a2_a1=ratio, ma_limit=lim, ma_margin=ratio/lim)
    s = rebound.Simulation(); s.G = sim.G
    for p in sim.particles[:3]: s.add(p.copy())
    s.move_to_com(); s.integrator = 'whfast'; s.dt = o1.P/60
    s.init_megno(); t0 = time.time()
    e1s, e2s, a1s, ims = [], [], [], []
    n_out = int(min(N_OUT, MAXSTEP/(60*o2.P/o1.P))); tend = n_out*o2.P; nsamp = 400
    for t in np.linspace(tend/nsamp, tend, nsamp):
        s.integrate(t, exact_finish_time=0)
        a, b, im = elements(s); e1s.append(a.e); e2s.append(b.e); a1s.append(a.a); ims.append(im)
        if not np.isfinite(a.a) or a.a <= 0 or b.e >= 1: break
    row.update(n_out=n_out, megno=s.megno(), e1_min=min(e1s), e1_max=max(e1s), e2_min=min(e2s), e2_max=max(e2s),
               da1_rel=(max(a1s) - min(a1s))/o1.a, imut_min=min(ims), imut_max=max(ims), secs=time.time() - t0,
               years=tend/365.25)
    return row


if __name__ == '__main__':
    rows = []
    for nm in SYSTEMS:
        if ONLY and nm not in ONLY: continue
        try: r = run(nm)
        except Exception as ex:
            print(f'{nm}: could not rebuild ({type(ex).__name__}: {ex})', flush=True); continue
        rows.append(r)
        print(f"{nm}: {r['solution']}\n  m {r['m1']:.3f} + {r['m2']:.3f}, m3 {r['m3']:.3f} (q_out {r['m3']/(r['m1']+r['m2']):.3f}); "
              f"P1 {r['P1']:.3f} d e1 {r['e1']:.3f}; P2 {r['P2']:.1f} d e2 {r['e2']:.3f}; i_mut {r['i_mut']:.1f} deg; P2/P1 {r['P2_P1']:.1f}\n"
              f"  a2/a1 {r['a2_a1']:.2f} vs Mardling-Aarseth {r['ma_limit']:.2f}: margin {r['ma_margin']:.2f}\n"
              f"  {r['n_out']} outer orbits ({r['years']:.0f} yr, {r['secs']:.0f} s): MEGNO {r['megno']:.2f}; e1 {r['e1_min']:.3f}-{r['e1_max']:.3f}, "
              f"e2 {r['e2_min']:.3f}-{r['e2_max']:.3f}, a1 range {100*r['da1_rel']:.3f}%, i_mut {r['imut_min']:.1f}-{r['imut_max']:.1f} deg", flush=True)
    out = os.path.join(HERE, 'compact-stability.csv' if not ONLY else 'compact-stability-' + '-'.join(ONLY).lower() + f'-{N_OUT}.csv')
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader()
        for r in rows: w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})

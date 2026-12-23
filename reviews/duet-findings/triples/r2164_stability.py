"""R2164 (TIC 97712001): how far its flat three-body solution sits from the edge of chaos.

compact_stability.py puts R2164's solution 10% outside the Mardling & Aarseth (2001) limit (a2/a1 6.35 against 5.75), the
smallest margin among the catalogue's compact triples, and regular (MEGNO 2.00) over 20,000 outer orbits.  Here:
  (a) the outer eccentricity e2 and (b) the third mass m3 are stepped away from the best fit (everything else held,
      r2164-nbody-best.json, M1 + M2 = 2.0 Msun at the fitted q), each point integrated for N_OUT outer orbits (default
      3,000) with MEGNO; the chaotic edge is where MEGNO leaves 2;
  (c) DRAWS (default 120) solutions drawn from the fit's quoted errors (r2164-nbody-best.json 'err', times 1) with q
      uniform over 0.58-0.76 (the scan's range), each with MEGNO over N_OUT outer orbits and its Mardling-Aarseth margin.
Run from the repository root:  python3 reviews/duet-findings/triples/r2164_stability.py > reviews/duet-findings/triples/r2164-stability-output.txt"""
import os, sys, math, json, importlib
import numpy as np, rebound
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.chdir(os.path.abspath(os.path.join(HERE, '..', '..', '..')))
N_OUT = int(os.environ.get('N_OUT', 3000)); DRAWS = int(os.environ.get('DRAWS', 120))
sys.argv = ['x']; R = importlib.import_module('r2164_nbody'); S = importlib.import_module('compact_stability')
d = json.load(open(os.path.join(HERE, 'r2164-nbody-best.json'))); P0, E0, Q0 = np.array(d['p']), np.array(d['err']), d['q']


def sim_of(p, q):
    m1 = 2.0/(1 + q); return R.Model(m1, 2.0 - m1).build(list(p))


def megno(sim):
    o1, o2, im = S.elements(sim)
    s = rebound.Simulation(); s.G = sim.G
    for p in sim.particles[:3]: s.add(p.copy())
    s.move_to_com(); s.integrator = 'whfast'; s.dt = o1.P/60; s.init_megno()
    try: s.integrate(N_OUT*o2.P, exact_finish_time=0); m = s.megno()
    except Exception: m = float('inf')
    q = sim.particles[2].m/(sim.particles[0].m + sim.particles[1].m)
    return m, (o2.a/o1.a)/S.ma_limit(q, o2.e, im), o2.e, sim.particles[2].m


def with_e2(p, e2):
    p = p.copy(); w = math.atan2(p[6], p[5]); p[5], p[6] = math.sqrt(e2)*math.cos(w), math.sqrt(e2)*math.sin(w); return p


if __name__ == '__main__':
    m, mg, e2, m3 = megno(sim_of(P0, Q0))
    print(f'R2164 best fit (q {Q0:.3f}): e2 {e2:.3f}, m3 {m3:.3f} Msun, Mardling-Aarseth margin {mg:.3f}, MEGNO {m:.2f} over {N_OUT} outer orbits')
    print('(a) e2 stepped (MEGNO, margin):')
    for e in [0.30, 0.34, 0.38, 0.40, 0.42, 0.44, 0.46, 0.48, 0.50, 0.53, 0.56]:
        m, mg, _, _ = megno(sim_of(with_e2(P0, e), Q0)); print(f'  e2 {e:.2f}: MEGNO {m:7.2f}, margin {mg:.3f}', flush=True)
    print('(b) m3 stepped:')
    for f in [1.0, 1.5, 2.0, 2.5, 3.0, 4.0]:
        p = P0.copy(); p[8] = P0[8] + math.log10(f)
        m, mg, _, m3 = megno(sim_of(p, Q0)); print(f'  m3 {m3:.2f} Msun: MEGNO {m:7.2f}, margin {mg:.3f}', flush=True)
    print(f'(c) {DRAWS} draws from the quoted errors, q uniform 0.58-0.76:')
    rng = np.random.default_rng(1); ms, mgs = [], []
    for k in range(DRAWS):
        p = P0 + rng.normal(size=len(P0))*E0; q = rng.uniform(0.58, 0.76)
        m, mg, _, _ = megno(sim_of(p, q)); ms.append(m); mgs.append(mg)
    ms, mgs = np.array(ms), np.array(mgs)
    print(f'  margin {np.percentile(mgs, 2.5):.3f}-{np.percentile(mgs, 97.5):.3f} (95%), median {np.median(mgs):.3f}; '
          f'MEGNO > 2.5 in {np.sum(ms > 2.5)} of {DRAWS} (max {ms.max():.2f})')

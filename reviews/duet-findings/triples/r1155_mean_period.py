"""R1155: the mean outer period of the best three-body solutions (r1155-dr4.json), against their osculating P2 and
Gaia DR4's 218.15 d.  Each solution is integrated (rebound IAS15) for 40 outer orbits from its epoch; the mean period
is the mean interval between successive outer conjunctions with the observer (the tertiary crossing the sky plane
in line with the pair: its sky coordinate x relative to the pair's centre of mass going from + to -), and between successive
periastron passages of the Jacobi outer orbit.  Also the e2 averaged over the run.
Run from the repository root:  python3 reviews/duet-findings/triples/r1155_mean_period.py > reviews/duet-findings/triples/r1155-mean-period-output.txt"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = ['etv_nbody.py', 'R1155']
import etv_nbody as E  # noqa: E402
sys.argv = argv
d = json.load(open(os.path.join(HERE, 'r1155-dr4.json')))
for mode in ('times', 'joint'):
    for s in d[mode][:2]:
        sim = E.build(s['x']); ps = sim.particles; t0 = sim.t
        o = ps[2].orbit(primary=sim.com(first=0, last=2)); P2 = o.P
        dt = P2/400; prevz = None; prevf = None; cz, pp, es = [], [], []
        while sim.t < t0 + 40*P2:
            sim.integrate(sim.t + dt, exact_finish_time=1)
            c = sim.com(first=0, last=2); zz = ps[2].x - c.x   # etv_nbody: sky plane x-y, observer on +z; edge-on orbits lie in x-z
            oo = ps[2].orbit(primary=c); es.append(oo.e)
            if prevz is not None and prevz > 0 >= zz: cz.append(sim.t)
            if prevf is not None and oo.f >= 0 > prevf and abs(oo.f - prevf) < math.pi: pp.append(sim.t)
            prevz, prevf = zz, (oo.f + math.pi) % (2*math.pi) - math.pi
        print(f"{mode} (times chi2 {s['times_chi2']:.1f}): osculating P2 {P2:.2f} d at BTJD {t0:.0f}; mean conjunction interval "
              f"{np.mean(np.diff(cz)):.2f} d ({len(cz)} conjunctions), mean periastron interval {np.mean(np.diff(pp)):.2f} d; "
              f"e2 {np.mean(es):.3f} (range {min(es):.3f}-{max(es):.3f})", flush=True)

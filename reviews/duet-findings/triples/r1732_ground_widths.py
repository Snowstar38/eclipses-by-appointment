"""R1732: the pair's eclipse shapes (r1732_photodyn.py's photodynamical fit: radii, brightness ratio, line of sight, third
light per sector and a time shift per eclipse free, so only the shapes count) on the positions of r1732_ground.py's
solutions (r1732-ground.json), against r1732-tertiary.json's coplanar solution. The common light delay of the ground
solutions is absorbed by the per-eclipse shifts. Writes r1732-ground-widths-output.txt. About 2 min per solution."""
import os, sys, json, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = [argv[0]]
import r1732_ground as G  # noqa: E402
import r1732_photodyn as P  # noqa: E402
sys.argv = argv

def score(a):
    label, x = a
    x = np.array(x, float); p = G.unpack(x)
    P.M1 = P.M2 = x[9]; P.best_p = lambda: p
    def build(pp, j=0.0, psi=0.0):
        G.STATE['j'] = x[11]; G.STATE['psi'] = x[12]; return G.build(pp)
    P.build = build
    ev = P.load(); M = P.Model(ev, P.tracks(ev)); r = P.fit(M)
    return label, 2*r.cost, r.x[:4].tolist(), P.passage(0.0, 0.0, r.x[3])[0][0]

if __name__ == '__main__':
    J = json.load(open(os.path.join(HERE, 'r1732-ground.json')))
    T = json.load(open(os.path.join(HERE, 'r1732-tertiary.json')))['twin2']
    jobs = [('r1732-tertiary.json (M 1.1, flat)', list(T) + [1.1, 0, 0, 0, 0.28, 0.30])]
    jobs += [(k, J[k]) for k in J if k not in ('best', 'best_label')]
    with mp.Pool(4) as pool: out = pool.map(score, jobs)
    c0 = out[0][1]; lines = ["Pair eclipse shapes (photodynamical fit, per-eclipse shifts free) on each solution's positions:"]
    for label, c, q, miss in out:
        lines.append(f"  {label}: chi2 {c:.1f} ({c - c0:+.1f}); R1 {q[0]:.3f} R2 {q[1]:.3f} J {q[2]:.3f} delta {q[3]:+.3f}; "
                     f"star 3's closest approach to twin 2 in sector 8 {miss:.2f} Rsun")
    print('\n'.join(lines)); open(os.path.join(HERE, 'r1732-ground-widths-output.txt'), 'w').write('\n'.join(lines) + '\n')

"""R1155: r1155_dr4.py's joint fit again, with DR4's period compared with the model's mean outer period rather than its
osculating one.  r1155_mean_period.py finds the mean outer period (interval between outer periastra, 40 orbits) 0.4-0.7%
below the osculating P2 at the fit epoch, about 1-1.5 d at 218-226 d; DR4's Keplerian period is a mean over its 5.5 years.
So the prior here is P2_osc x 0.9935 = 218.15 +- 0.35 (0.9935 +- 0.002 from the four solutions there, added in quadrature:
+- 0.56 d), and e2, omega (mod 180) and T_peri as before.  12 starts on each omega branch plus the times-only best.
Run from the repository root:  python3 reviews/duet-findings/triples/r1155_joint_mean.py > reviews/duet-findings/triples/r1155-joint-mean-output.txt
Writes r1155-joint-mean.json next to this script."""
import os, sys, json, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r1155_dr4 as D  # noqa: E402
E, DR4 = D.E, D.DR4
F, EF = 0.9935, 0.002


def resid(p):
    r = E.resid(p); o = D.outer(p)
    if o is None or not np.all(np.isfinite(r)): return np.full(len(E.TOB) + 4, 1e3)
    dw = ((o['w'] - DR4['w'] + 90) % 180) - 90; sP = np.hypot(DR4['eP'], EF*o['P'])
    return np.r_[r, (o['P']*F - DR4['P'])/sP, (o['e'] - DR4['e'])/DR4['ee'], (o['Tp'] - DR4['Tp'])/DR4['eTp'], dw/DR4['ew']]


def job(a):
    p0, br = a
    return D.fit(p0, resid), br


if __name__ == '__main__':
    d = json.load(open(os.path.join(HERE, 'r1155-dr4.json'))); rng = np.random.default_rng(5)
    base = json.load(open(os.path.join(HERE, 'r1155-nbody-best.json')))['p']
    jobs = [(D.start(br, rng, base), br) for br in (0, 1) for k in range(12)] + [(np.array(d['times'][0]['x']), 'times best')]
    with mp.Pool(4) as pool: rr = pool.map(job, jobs)
    res = sorted([(2*r.cost, br, r) for r, br in rr if r is not None], key=lambda z: z[0]); out = []
    print('joint fits, DR4 period against the mean outer period:')
    for c, br, r in res[:4]:
        s = D.show(f'start {br}, total {c:.1f}', r); s['mean_P2'] = s['P']*F; out.append(dict(branch=str(br), cost=c, **s))
        print(f"    mean P2 about {s['P']*F:.1f} d")
    json.dump(out, open(os.path.join(HERE, 'r1155-joint-mean.json'), 'w'), indent=1)

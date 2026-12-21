"""R2916: how fast does the best three-body fit pump the 3.28-d pair's eccentricity, with Gaia DR4's outer elements held
(r2916-nbody.json) and with them free under DR4's errors (r2916-nbody-free.json, r2916_nbody.py --free-outer)?
Each branch's best fit is integrated 300 yr forward from its conjunction time (rebound IAS15, r2916_nbody.build), the pair's
osculating eccentricity read every 0.25 yr. Contact at periastron: a1 (1 - e) = R1 + R2, i.e. e = 1 - rho.
Run from the repository root:  python3 reviews/duet-findings/triples/r2916_pump.py > reviews/duet-findings/triples/r2916-pump-output.txt"""
import os, sys, json
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
for tag, free in (('', False), ('-free', True)):
    sys.argv = ['x'] + (['--free-outer'] if free else [])
    import importlib, r2916_nbody as N; importlib.reload(N)
    J = json.load(open(os.path.join(H, f'r2916-nbody{tag}.json')))
    print(f'outer orbit {"free under DR4 priors" if free else "held at DR4"}:')
    for br in (0, 1):
        x, c2, _ = [r for r in J['top'] if r[2] == br][0]
        rho = N.unpack(x, free)[5]; sim = N.build(np.array(x), free, br); es = []
        for k in range(1, 1201):
            sim.integrate(x[1] + k*0.25*365.25); es.append(sim.particles[1].orbit(primary=sim.particles[0]).e)
        es = np.array(es); yrs = np.arange(1, 1201)*0.25
        first = lambda v: f'{yrs[np.argmax(es >= v)]:.1f}' if (es >= v).any() else 'never'
        lo = es < 0.01; starts = yrs[1:][lo[1:] & ~lo[:-1]]
        print(f'  branch {"published" if br == 0 else "flipped"} (chi2 {c2:.1f}, rho {rho:.4f}): max e {es.max():.3f}; first e >= 0.1, 0.5 and contact '
              f'{1 - rho:.3f} after {first(0.1)}, {first(0.5)} and {first(1 - rho)} yr; e < 0.01 for {lo.mean()*100:.0f}% of 300 yr; returns below 0.01 at '
              + ', '.join(f'{v:.0f}' for v in starts) + ' yr')

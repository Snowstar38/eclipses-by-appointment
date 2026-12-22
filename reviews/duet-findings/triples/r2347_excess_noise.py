"""R2347: Gaia's astrometric excess noise in DR3 (0.125 mas) and DR4 (0.213 mas) against what the fitted orbits leave
behind a single-star track.

For each fourth-body solution of r2347-astrometry-joint.json (P4, B, tc, cos i, Omega), the photocentre track over each
release's span (sampled every 5 d) gets the five-parameter single-star fit of r2347_astrometry.py, and the rms of what is
left, projected on a random scan direction (rms over the two axes divided by sqrt 2), is the excess the fourth body
alone gives. The 234-d third star's photocentre orbit (0.19 mas; e 0.13; orientation unknown) adds its own residual,
averaged over 2000 random orientations; the two add in quadrature on average. Gaia's excess noise is the per-observation
scatter beyond the measurement errors, so the sum is compared with it directly (the observed value also holds the
attitude and calibration excess common to stars of G 12, of order 0.05-0.1 mas in DR3).
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_excess_noise.py [solutions.json] > reviews/duet-findings/triples/r2347-excess-noise-output.txt
Needs numpy, pandas."""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ARGV = sys.argv[1:]
sys.argv = [sys.argv[0], '--uniform']
import r2347_astrometry as G

OBS = {'DR3': 0.12506492, 'DR4': 0.21273473}


def resid_rms(k, x, y, t):
    r = G.REL[k]; fa, fd = G.plx_factors(t); n = len(t); dt = (t - r['tref'])/G.YR
    A = np.zeros((2*n, 5)); A[:n, 0] = 1; A[n:, 1] = 1; A[:n, 2] = dt; A[n:, 3] = dt; A[:n, 4] = fa; A[n:, 4] = fd
    d = np.r_[x, y]; s, *_ = np.linalg.lstsq(A, d, rcond=None); res = d - A@s
    return math.sqrt(np.mean(res**2))      # = sqrt((var_x + var_y)/2): a random scan direction


def track4(t, P4, B, tc, ci, om):
    si = math.sqrt(1 - ci*ci); a = abs(B)*G.AU_PER_MIN*G.PLX/si; sg = 1.0 if B >= 0 else -1.0
    ph = 2*np.pi*(t - tc)/(P4*G.YR); xn = -sg*a*np.sin(ph); yp = sg*a*ci*np.cos(ph)
    return xn*math.sin(om) + yp*math.cos(om), xn*math.cos(om) - yp*math.sin(om)


def wobble(t, n=2000, seed=2, a=0.19, P=233.7, e=0.13):
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        ci = rng.uniform(-1, 1); Om = rng.uniform(0, 2*np.pi); w = rng.uniform(0, 2*np.pi); tp = rng.uniform(0, P)
        M = 2*np.pi*(t - tp)/P; E = M.copy()
        for _ in range(30): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
        X = a*(np.cos(E) - e); Y = a*math.sqrt(1 - e*e)*np.sin(E)
        xo = X*math.cos(w) - Y*math.sin(w); yo = (X*math.sin(w) + Y*math.cos(w))*ci
        out.append((xo*math.sin(Om) + yo*math.cos(Om), xo*math.cos(Om) - yo*math.sin(Om)))
    return out


def main():
    fn = ARGV[0] if ARGV else os.path.join(HERE, 'r2347-astrometry-joint.json')
    rows = json.load(open(fn))
    if 'p' not in rows[0]:   # r2347-astrometry.json: the fixed orbits of r2347-fourth.json with their best geometry
        f4 = {r['P4']: r['p'] for r in json.load(open(os.path.join(HERE, 'r2347-fourth.json')))}
        rows = [dict(P4=r['P4'], p=f4[r['P4']][:17] + [r['cosi'], math.radians(r['Omega'])]) for r in rows]
    T = {k: np.arange(G.REL[k]['t0'], G.REL[k]['t1'], 5.0) for k in ('DR3', 'DR4')}
    W = {}
    for k in T:
        W[k] = math.sqrt(np.mean([resid_rms(k, x, y, T[k])**2 for x, y in wobble(T[k])]))
    print(f"Observed astrometric excess noise: DR3 {OBS['DR3']:.3f} mas, DR4 {OBS['DR4']:.3f} mas (ratio {OBS['DR4']/OBS['DR3']:.2f})")
    print(f"234-d third star alone (0.19 mas photocentre orbit, random orientation): DR3 {W['DR3']:.3f}, DR4 {W['DR4']:.3f} mas")
    print(' P4 (yr)  cos i   fourth body DR3   DR4    with third star DR3   DR4    ratio')
    for r in rows:
        p = r['p']; P4 = r['P4']; B, tc, ci, om = p[15], p[16], p[17], p[18]
        f = {k: resid_rms(k, *track4(T[k], P4, B, tc, ci, om), T[k]) for k in T}
        s = {k: math.hypot(f[k], W[k]) for k in T}
        print(f"  {P4:5.1f}  {ci:+.3f}        {f['DR3']:.3f}        {f['DR4']:.3f}          {s['DR3']:.3f}         {s['DR4']:.3f}     {s['DR4']/s['DR3']:.2f}")
    if 'mu' in rows[0]:
        # forecast: the proper motion a 10.5-yr single-star fit (Gaia DR5 span, 2014.56-2025.04) would give
        t5 = np.arange(-136.5, 3685.5, 5.0); fa, fd = G.plx_factors(t5); n = len(t5); dt = (t5 - 1923.0)/G.YR
        A = np.zeros((2*n, 5)); A[:n, 0] = 1; A[n:, 1] = 1; A[:n, 2] = dt; A[n:, 3] = dt; A[:n, 4] = fa; A[n:, 4] = fd
        print('\nForecast, proper motion over the full 10.5-yr span (2014.56-2025.04; uniform sampling), mas/yr:')
        for r in rows:
            p = r['p']; x, y = track4(t5, r['P4'], p[15], p[16], p[17], p[18])
            s5, *_ = np.linalg.lstsq(A, np.r_[x, y], rcond=None)
            res = np.r_[x, y] - A@s5; ex = math.hypot(math.sqrt(np.mean(res**2)), W['DR4'])
            print(f"  P4 {r['P4']:5.1f}: pmra {r['mu'][0] + s5[2]:+.3f}, pmdec {r['mu'][1] + s5[3]:+.3f}; excess noise about {ex:.2f} mas")


if __name__ == '__main__':
    main()

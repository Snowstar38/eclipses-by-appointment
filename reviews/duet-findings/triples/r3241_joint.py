"""R3241 (TIC 198181362): one joint fit of the eclipse times, the pair's tilt, Gaia DR4's astrometric elements and Gaia
DR4's 44 valid epoch velocities (reviews/2026-12-21-errata-flat-triples/R3241.csv, pulled by the house).
Objective: r3241_dr4orbit.F(p, dr4=True) (times, |cos i| per epoch, the 2019-20 limit, five astrometric terms) plus one
term per velocity, (v - gamma - k1 u0 - k3 w)/sqrt(err^2 + 9^2) in a Student t of 4 degrees of freedom (DR4
epoch velocities carry a tail; two of the 44 sit 3.7 and 5.2 sigma out) with u0 the velocity of the pair's first star about the
pair's centre of mass and w the centre of mass's own velocity, both from the same rebound integration (observer on +z,
radial velocity -v_z; nbodyrv.py's convention), the 9-km/s jitter that the inner Keplerian alone needs there, and gamma
and k1 (the blended RVS line's share of star 1's motion) solved linearly at each step. k3 = 1 (a dark third star; the fit)
and k3 free (a check). Starts: the eight dr4-flat solutions (r3241-dr4orbit-fits-dr4-flat.json), 300 evaluations each.
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_joint.py > reviews/duet-findings/triples/r3241-joint-output.txt
Writes r3241-joint.json next to this script.
  --errors   local (Laplace) errors at the joint best, from r3241-joint.json:
             python3 reviews/duet-findings/triples/r3241_joint.py --errors >> reviews/duet-findings/triples/r3241-joint-output.txt"""
import os, sys, csv, math, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3241_dr4orbit as D
N = D.N
D.setup()
AUD = 1731.456837
RV = [r for r in csv.DictReader(open(os.path.join(HERE, '..', '..', '2026-12-21-errata-flat-triples', 'R3241.csv'))) if r['rv_validity_flag'] == 'true']
TV = np.array([float(r['obs_time_rv']) for r in RV]) - 1802.5   # BTJD (nbodyrv.py)
V = np.array([float(r['radial_velocity']) for r in RV]); EV = np.array([float(r['radial_velocity_error']) for r in RV])
o = np.argsort(TV); TV, V, EV = TV[o], V[o], EV[o]
SV = np.sqrt(EV**2 + 9.0**2)
K3 = 1.0
NU = 4.0


def curves(p):
    sim = N.build(p)
    if sim is None: return None
    sim.dt = -0.01; u0 = np.empty(len(TV)); w = np.empty(len(TV))
    for i in range(len(TV) - 1, -1, -1):
        sim.integrate(TV[i], exact_finish_time=1)
        a, b = sim.particles[0], sim.particles[1]
        vc = (N.M1*a.vz + N.M2*b.vz)/(N.M1 + N.M2)
        u0[i] = -(a.vz - vc)*AUD; w[i] = -vc*AUD
    return u0, w


def rv_resid(p, k3):
    """Student-t (nu 4) velocities as nbodyrv.py has them: gamma, k1 (and k3) by iteratively reweighted least squares, and
    each residual returned as sign(z) sqrt((nu + 1) ln(1 + z^2/nu)), whose square is the t's -2 ln L up to a constant"""
    c = curves(p)
    if c is None: return np.full(len(TV), 50.0), (np.nan,)*3
    u0, w = c; wt = np.ones_like(V)
    for _ in range(8):
        sw = np.sqrt(wt)/SV
        if k3 is None:
            A = np.vstack([np.ones_like(V), u0, w]).T*sw[:, None]; g, k1, kk = np.linalg.lstsq(A, V*sw, rcond=None)[0]
        else:
            A = np.vstack([np.ones_like(V), u0]).T*sw[:, None]; g, k1 = np.linalg.lstsq(A, (V - k3*w)*sw, rcond=None)[0]; kk = k3
        z = (V - g - k1*u0 - kk*w)/SV; wt = (NU + 1)/(NU + z*z)
    return np.sign(z)*np.sqrt((NU + 1)*np.log1p(z*z/NU)), (g, k1, kk)


def F(p, k3=K3):
    return np.r_[D.F(p, True), rv_resid(p, k3)[0]]


def job(x):
    try:
        r = least_squares(F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=300)
    except Exception as e:
        return None
    return list(map(float, r.x)), float(np.sum(r.fun**2))


def describe(x, tag):
    nt = len(D.F(x, False)); a = D.F(x, True); rr, (g, k1, kk) = rv_resid(x, K3); rf, (gf, k1f, kf) = rv_resid(x, None)
    e2 = x[6]**2 + x[7]**2; w2 = math.degrees(math.atan2(x[7], x[6])) % 360; e1 = x[1]**2 + x[2]**2
    mu = math.degrees(math.acos(math.cos(math.radians(x[4]))*math.cos(math.radians(x[10])) + math.sin(math.radians(x[4]))*math.sin(math.radians(x[10]))*math.cos(math.radians(x[11]))))
    nTOB = len(N.TOB)
    print(f'{tag}: total {np.sum(a**2) + np.sum(rr**2):.1f}; times {np.sum(a[:nTOB]**2):.1f}/{nTOB}, tilt {np.sum(a[nTOB:nt]**2):.1f}/{nt - nTOB}, '
          f'astrometry {np.sum(a[nt:]**2):.1f} (pulls {" ".join(f"{v:+.1f}" for v in a[nt:])}), velocities {np.sum(rr**2):.1f}/{len(TV)} '
          f'(gamma {g:+.1f} km/s, k1 {k1:+.3f}; k3 free {kf:+.2f}, chi2 {np.sum(rf**2):.1f})')
    print(f'   P2 {x[5]:.2f} d, e2 {e2:.3f}, omega2 {w2:.1f} deg, m3 {10**x[9]:.3f} Msun, i2 {x[10]:.2f}, node {x[11]:+.2f}, mutual {mu:.2f} deg; '
          f'e1 {e1:.4f}, i1 {x[4]:.3f}')


if __name__ == '__main__' and '--errors' not in sys.argv:
    S = json.load(open(os.path.join(HERE, 'r3241-dr4orbit-fits-dr4-flat.json')))
    print(f'R3241 joint fit: {len(N.TOB)} eclipse times, tilt epochs, DR4 astrometry, {len(TV)} DR4 epoch velocities '
          f'(BTJD {TV.min():.0f} to {TV.max():.0f}; errors + 9 km/s jitter), pair {N.M1} + {N.M2} Msun')
    describe(S[0]['x'], 'dr4-flat best before the velocities (k3 = 1)')
    with mp.Pool(4) as pool: res = pool.map(job, [s['x'] for s in S])
    res = sorted([r for r in res if r is not None], key=lambda r: r[1])
    for k, (x, c) in enumerate(res[:4]): describe(x, f'joint start {k}')
    x = res[0][0]; ks = np.arange(0.4, 1.71, 0.02); c = np.array([np.sum(rv_resid(x, k)[0]**2) for k in ks]); ok = ks[c <= c.min() + 1]
    print(f'Velocity amplitude at the joint best: k3 {ks[c.argmin()]:.2f} (1 sigma {ok.min():.2f}-{ok.max():.2f}); k3 = 0 costs {np.sum(rv_resid(x, 0.0)[0]**2) - c.min():.1f}, k3 = 1 {np.sum(rv_resid(x, 1.0)[0]**2) - c.min():.2f}')
    json.dump([dict(x=x, chi2=c) for x, c in res], open(os.path.join(HERE, 'r3241-joint.json'), 'w'), indent=1)


if __name__ == '__main__' and '--errors' in sys.argv:
    # Laplace errors at the joint best: Jacobian of the residuals, covariance inv(J^T J) scaled by chi2/dof where above 1,
    # derived elements by drawing from that Gaussian (a local approximation; no walk over the posterior)
    x = json.load(open(os.path.join(HERE, 'r3241-joint.json')))[0]['x']
    r = least_squares(F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=3)
    Jm = r.jac; chi2 = float(np.sum(r.fun**2)); dof = len(r.fun) - len(x); sc = max(1.0, chi2/dof)
    C = np.linalg.pinv(Jm.T @ Jm)*sc
    rng = np.random.default_rng(5); d = rng.multivariate_normal(r.x, C, 20000)
    e2 = d[:, 6]**2 + d[:, 7]**2; w2 = np.degrees(np.arctan2(d[:, 7], d[:, 6])) % 360; m3 = 10**d[:, 9]
    mu = np.degrees(np.arccos(np.clip(np.cos(np.radians(d[:, 4]))*np.cos(np.radians(d[:, 10])) + np.sin(np.radians(d[:, 4]))*np.sin(np.radians(d[:, 10]))*np.cos(np.radians(d[:, 11])), -1, 1)))
    e1 = d[:, 1]**2 + d[:, 2]**2
    print(f'\nLaplace errors at the joint best (chi2 {chi2:.1f} for {dof} dof, covariance x {sc:.2f}); median (16-84%):')
    for nm, v, f in (('P2 (d)', d[:, 5], '.2f'), ('e2', e2, '.3f'), ('omega2 (deg)', w2, '.1f'), ('m3 (Msun)', m3, '.3f'), ('i2 (deg)', d[:, 10], '.2f'),
                     ('mutual (deg)', mu, '.2f'), ('e1', e1, '.4f'), ('i1 (deg)', d[:, 4], '.3f')):
        a, b, c = np.percentile(v, [16, 50, 84]); print(f'  {nm:13s} {b:{f}} ({a:{f}} to {c:{f}})')

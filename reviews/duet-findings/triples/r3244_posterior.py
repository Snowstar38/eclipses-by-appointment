"""R3244 (TIC 234331676): posterior of the flat 142-d three-body solution, with the pair's masses free.
Likelihood: the joint objective of r3244_joint_leaveout.py with no pair dropped (22 cube primary times, four model
durations, four secondary offsets, Gaia DR4's five astrometric elements and the twin-branch omega2), its chi2 divided by
chi2_min/dof (the best fit's chi2 is 2.8 times its degrees of freedom, mostly in the times), so the widths are inflated to
match the scatter. Parameters: the twelve of r3244_nbody.py plus the primary's mass M1, uniform 0.9-1.5 Msun, with M2 set by
DR4's SB1 mass function at the 1.2 + 0.27 Msun pair (f = 0.00911 Msun, sin i = 1) and the durations' semi-major axis
following the masses. emcee, 32 walkers from a small ball round the leave-out run's all-pairs best, 4,000 steps, first
1,500 dropped; every walker starts at a point where the model integrates. Reports medians and 16-84% ranges, the mutual inclination, and the 2027 primaries' offsets from the line
T = 2865.00699 + 8.419008 n (monthly, from 200 posterior draws).
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_posterior.py > reviews/duet-findings/triples/r3244-posterior-output.txt
Writes r3244-posterior-chain.npz next to this script (thinned by 10). Needs emcee.
  --forecast   the 2027 primaries again from the saved chain (calendar months of 2027)"""
import os, sys, math, json, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3244_joint_leaveout as JL
import emcee
from astropy.time import Time
D, N = JL.D, JL.N
FM = 0.27**3/(1.2 + 0.27)**2
NW, NS, BURN = 32, int(os.environ.get('R3244_STEPS', 4000)), int(os.environ.get('R3244_BURN', 1500))
LO, HI = np.array(N.LO + [0.9]), np.array(N.HI + [1.5])


def m2(m1):
    x = 0.27
    for _ in range(60): x = (FM*(m1 + x)**2)**(1/3)
    return x


def setm(m1):
    N.M1, N.M2 = m1, m2(m1)
    D.A_MEAN = (N.G*(N.M1 + N.M2)*N.P0**2/(4*math.pi**2))**(1/3)


S2 = 1.0


def lnp(q):
    if np.any(q <= LO) or np.any(q >= HI): return -np.inf
    setm(q[12]); f = JL.F(list(q[:12]), -1)
    c = float(np.sum(f**2))
    return -0.5*c/S2 if np.isfinite(c) and c < 1e5 else -np.inf


def mutual(i1, i2, dn):
    r = np.radians
    return np.degrees(np.arccos(np.clip(np.cos(r(i1))*np.cos(r(i2)) + np.sin(r(i1))*np.sin(r(i2))*np.cos(r(dn)), -1, 1)))


def forecast(q):
    setm(q[12]); n = np.arange(182, 228)   # primaries from late 2026 to early 2028; binned by 2027 month below
    line = 2865.00699 + 8.419008*n
    tob, kind = N.TOB, N.KIND
    try:
        N.TOB, N.KIND = line.copy(), np.array(['P']*len(line)); m = N.model(list(q[:12]))
    finally:
        N.TOB, N.KIND = tob, kind
    return line, (m[0] - line)*1440 if m is not None else None


def report(ch, rng):
    idx = rng.choice(len(ch), 200, replace=False); F = []; bad = 0
    for j in idx:
        line, o = forecast(ch[j])
        if o is not None and np.all(np.isfinite(o)): F.append(o)
        else: bad += 1
    return line, F, bad


if __name__ == '__main__' and '--forecast' in sys.argv:
    z = np.load(os.path.join(HERE, 'r3244-posterior-chain.npz')); ch = z['chain'].reshape(-1, 13); ok = np.isfinite(z['lnp'].reshape(-1)); ch = ch[ok]
    rng = np.random.default_rng(3); line, F, bad = report(ch, rng)
    F = np.array(F); mon = np.array([int(Time(v + 2457000, format='jd').iso[5:7]) - 1 if Time(v + 2457000, format='jd').iso[:4] == '2027' else -1 for v in line])
    print(f'2027 primaries from the saved thinned chain ({len(ch)} samples): offset from T = 2865.00699 + 8.419008 n, minutes, {len(F)} draws ({bad} failed)')
    print('  first three: ' + '; '.join(f'BTJD {line[i] + np.median(F[:, i])/1440:.3f} ({np.percentile(F[:, i], 16)/1440 + line[i]:.3f}-{np.percentile(F[:, i], 84)/1440 + line[i]:.3f})' for i in np.where(mon >= 0)[0][:3]))
    for k in range(12):
        s_ = mon == k; v = F[:, s_]; a, b, c = np.percentile(v.mean(1), [16, 50, 84])
        print(f'  month {k + 1:2d}: {b:+5.1f} ({a:+5.1f} to {c:+5.1f}); single primaries {np.median(v, 0).min():+.0f} to {np.median(v, 0).max():+.0f}')
    sys.exit()

if __name__ == '__main__':
    x0 = np.array(json.load(open(os.path.join(HERE, 'r3244-joint-leaveout.json')))['-1']['x'] + [1.2])
    setm(1.2); c0 = float(np.sum(JL.F(list(x0[:12]), -1)**2)); dof = 36 - 13
    S2 = c0/dof
    print(f'Start: all-pairs joint best, chi2 {c0:.1f} for {dof} dof; chi2 scaled by {S2:.2f}')
    rng = np.random.default_rng(3)
    sc = np.array([1e-6, 2e-3, 2e-3, 2e-3, 0.05, 0.05, 0.005, 0.005, 0.3, 0.01, 0.1, 0.2, 0.02])
    p0 = []
    while len(p0) < NW:   # every walker starts where the model runs (a few points in the ball fail to integrate)
        q = np.clip(x0 + rng.normal(0, 1, 13)*sc, LO + 1e-9, HI - 1e-9)
        if np.isfinite(lnp(q)): p0.append(q)
    p0 = np.array(p0)
    with mp.Pool(4, initializer=lambda s: globals().__setitem__('S2', s), initargs=(S2,)) as pool:
        sm = emcee.EnsembleSampler(NW, 13, lnp, pool=pool)
        sm.run_mcmc(p0, NS, progress=False)
    ch = sm.get_chain(discard=BURN, flat=True); lp = sm.get_log_prob(discard=BURN, flat=True)
    ok = np.isfinite(lp); ch, lp = ch[ok], lp[ok]
    np.savez_compressed(os.path.join(HERE, 'r3244-posterior-chain.npz'), chain=sm.get_chain(discard=BURN, thin=10), lnp=sm.get_log_prob(discard=BURN, thin=10))
    try: tau = sm.get_autocorr_time(discard=BURN, quiet=True); print('autocorrelation times (steps): ' + ' '.join(f'{t:.0f}' for t in tau))
    except Exception as e: print('autocorrelation:', e)
    print(f'acceptance {np.mean(sm.acceptance_fraction):.2f}; {len(ch)} samples; best chi2 in chain {-2*lp.max()*S2:.1f}')
    e1 = ch[:, 1]**2 + ch[:, 2]**2; w1 = np.degrees(np.arctan2(ch[:, 2], ch[:, 1])) % 360
    e2 = ch[:, 6]**2 + ch[:, 7]**2; w2 = np.degrees(np.arctan2(ch[:, 7], ch[:, 6])) % 360
    m3 = 10**ch[:, 9]; mu = mutual(ch[:, 4], ch[:, 10], ch[:, 11]); M2 = np.array([m2(v) for v in ch[:, 12]])
    q = lambda v: np.percentile(v, [16, 50, 84])
    for name, v, fmt in (('P1 (d)', ch[:, 0], '.6f'), ('e1', e1, '.4f'), ('omega1 (deg)', w1, '.0f'), ('i1 (deg)', ch[:, 4], '.2f'),
                         ('P2 (d)', ch[:, 5], '.2f'), ('e2', e2, '.3f'), ('omega2 (deg)', w2, '.0f'), ('m3 (Msun)', m3, '.3f'),
                         ('i2 (deg)', ch[:, 10], '.2f'), ('node (deg)', ch[:, 11], '+.2f'), ('mutual (deg)', mu, '.2f'),
                         ('M1 (Msun)', ch[:, 12], '.2f'), ('M2 (Msun)', M2, '.3f'), ('m3/M1', m3/ch[:, 12], '.3f')):
        a, b, c = q(v); print(f'  {name:13s} {b:{fmt}}  ({a:{fmt}} to {c:{fmt}})')
    print(f'  mutual inclination 95% upper limit {np.percentile(mu, 95):.1f} deg')
    print(f'  correlation m3 with M1 {np.corrcoef(m3, ch[:, 12])[0, 1]:+.2f}')
    idx = rng.choice(len(ch), 200, replace=False); F = []; bad = 0
    for j in idx:
        line, o = forecast(ch[j])
        if o is not None and np.all(np.isfinite(o)): F.append(o)
        else: bad += 1
    F = np.array(F); mon = np.array([int(Time(v + 2457000, format='jd').iso[5:7]) - 1 if Time(v + 2457000, format='jd').iso[:4] == '2027' else -1 for v in line])
    print('  first three: ' + '; '.join(f'BTJD {line[i] + np.median(F[:, i])/1440:.3f} ({np.percentile(F[:, i], 16)/1440 + line[i]:.3f}-{np.percentile(F[:, i], 84)/1440 + line[i]:.3f})' for i in np.where(mon >= 0)[0][:3]))
    print(f'2027 primaries: offset from T = 2865.00699 + 8.419008 n, minutes, median (16-84%) by month, {len(F)} draws ({bad} failed to integrate)')
    for k in range(12):
        s = mon == k
        if s.any():
            v = F[:, s]; a, b, c = np.percentile(v.mean(1), [16, 50, 84])
            print(f'  month {k + 1:2d}: {b:+5.1f} ({a:+5.1f} to {c:+5.1f}); widest single-primary 68% range {max(np.percentile(v[:, i], 84) - np.percentile(v[:, i], 16) for i in range(v.shape[1])):.1f} min')

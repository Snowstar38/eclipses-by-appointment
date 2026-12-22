"""R3124 (TIC 327712844, Gaia DR4 6397886981812793728, 11.78-d pair): the third body refitted with the pair's own
eccentricity taken from the Gaia DR4 epoch velocities instead of the eclipse-width ratio.
Earthshine (house, Dec 22) showed the 50 DR4 velocities fix the pair at e cos w -0.287, e sin w -0.303 (SB1 fit), while
every etv_nbody.py fit put e sin w at -0.12 to -0.19: in an orbit this eccentric the two eclipses sit at different
separations, so their widths differ by chord length as well as speed, and the width ratio is no longer a speed ratio.
Here the width-ratio datum is dropped and the velocities are fitted with the eclipse times in one model.
Model: etv_nbody.py's coplanar edge-on rebound integration (M1 1.1, M2 0.57 Msun held), all TESS eclipse times
(timing/r3124-events.csv), plus the 50 valid DR4 epoch velocities of star 1 (r3124-dr4-epoch-rv.csv; RV = -v_z, with
a free offset gamma and a free scale k1 on star 1's motion about the pair's centre, both linear; the centre's motion is
the model's). Gaia DR4's JerkColour solution (acceleration (+0.003, +0.337) +- (0.004, 0.005) mas/yr^2, jerk
(+0.021, +0.092) +- (0.008, 0.010) mas/yr^3 at J2017.5; Earthshine's accel.py) is a check, not fitted: each solution's
photocentre track (third star dark) is cubic-fitted over DR4's window and compared at the best sky tilt and node
(20% model floor).
Modes:
  python3 r3124_joint.py profile          P2 held on a grid 900-15000 d, 4 starts each, then free polish -> r3124-joint-best.json
  MAXSEC=98 python3 r3124_joint.py profile   the same on sectors <= 98, then the held-out 2026 events predicted
pip install rebound numpy scipy. About 30-60 min on 4 cores."""
import os, sys, csv, math, json, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], 'R3124'] + sys.argv[1:]
sys.path.insert(0, HERE)
import etv_nbody as E
from scipy.optimize import least_squares
E.WR = None                                     # width ratio not used
E.HI[4] = 16000                                 # outer periods up to 16,000 d
AUD = 1731.456837; PLX = 2.2087; BT0 = 936.875
rows = [r for r in csv.DictReader(open(os.path.join(HERE, 'r3124-dr4-epoch-rv.csv'))) if r['rv_validity_flag'].lower() == 'true']
TRV = np.array([float(r['obs_time_rv']) for r in rows]) - 1802.5
VRV = np.array([float(r['radial_velocity']) for r in rows]); ERV = np.array([float(r['radial_velocity_error']) for r in rows])
OBS = np.array([0.0030194534248460247, 0.3370208835917886, 0.021279953841613186, 0.09188015420325958])
OERR = np.array([0.004257865250110626, 0.004969719331711531, 0.008498506620526314, 0.009953643195331097])
TAG = 'r3124-joint' + (f'-s{E.MAXSEC}' if E.MAXSEC < 999 else '')

def track(p, times, what):
    out = np.empty((len(times), 2))
    for sel in (times < E.EP, times >= E.EP):
        idx = np.where(sel)[0]
        if not idx.size: continue
        idx = idx[np.argsort(times[idx])]
        if times[idx[0]] < E.EP: idx = idx[::-1]
        sim = E.build(p); m = E.M1 + E.M2
        if sim is None: return None
        for i in idx:
            sim.integrate(times[i], exact_finish_time=1); a, b = sim.particles[0], sim.particles[1]
            if what == 'rv':
                vc = (E.M1*a.vz + E.M2*b.vz)/m; out[i] = (-(a.vz - vc)*AUD, -vc*AUD)
            else:
                out[i] = ((E.M1*a.x + E.M2*b.x)/m*PLX, (E.M1*a.z + E.M2*b.z)/m*PLX)
    return out

def rv_resid(p):
    U = track(p, TRV, 'rv')
    if U is None: return np.full(len(TRV), 30.0), None
    X = np.c_[np.ones_like(TRV), U[:, 0]]/ERV[:, None]; y = (VRV - U[:, 1])/ERV
    c, *_ = np.linalg.lstsq(X, y, rcond=None); return y - X @ c, c

def total(p): return np.concatenate([E.resid(p), rv_resid(p)[0]])

def fit(p0, fixP2=None, nfev=150):
    lo, hi, xs = list(E.LO), list(E.HI), list(E.XS)
    if fixP2 is not None:
        f = lambda q: total(list(q[:4]) + [fixP2] + list(q[4:]))
        q0 = list(p0[:4]) + list(p0[5:]); lo = lo[:4] + lo[5:]; hi = hi[:4] + hi[5:]; xs = xs[:4] + xs[5:]
    else: f = total; q0 = list(p0)
    q0 = np.clip(q0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(f, q0, bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    x = list(r.x) if fixP2 is None else list(r.x[:4]) + [fixP2] + list(r.x[4:])
    return float(np.sum(r.fun**2)), list(map(float, x))

def accel_check(p):
    y0, y1 = (2014.569 - 2017.5)*365.25 + BT0, (2020.054 - 2017.5)*365.25 + BT0
    T = np.arange(y0, y1 + 0.01, 2.0); X = track(p, T, 'pos'); ty = (T - BT0)/365.25
    A = np.c_[np.ones(len(T)), ty, ty**2/2, ty**3/6]
    cx, *_ = np.linalg.lstsq(A, X[:, 0], rcond=None); cz, *_ = np.linalg.lstsq(A, X[:, 1], rcond=None)
    ax, jx, az, jz = cx[2], cx[3], cz[2], cz[3]; best = None
    for inc in np.radians(np.arange(20, 160.01, 2.0)):
        s, c = math.sin(inc), math.cos(inc)
        for pa in np.radians(np.arange(0, 360, 2.0)):
            u = np.array([math.sin(pa), math.cos(pa)]); w = np.array([math.cos(pa), -math.sin(pa)])
            m = np.r_[ax/s*u + az*c/s*w, jx/s*u + jz*c/s*w]; err = np.hypot(OERR, 0.2*np.abs(m))
            ch = float(np.sum(((m - OBS)/err)**2))
            if best is None or ch < best[0]: best = (ch, math.degrees(inc), math.degrees(pa), m)
    return (ax, jx, az, jz), best

def describe(p):
    r, c = rv_resid(p); t = E.resid(p)
    return f'times {t @ t:6.1f} ({len(t)}) velocities {r @ r:5.1f} ({len(r)}, k1 {c[1]:.2f}) | {E.describe(p)}'

def starts(P2, base, n, seed=0):
    rng = np.random.default_rng(seed + int(P2)); out = []
    for i in range(n):
        e2 = rng.uniform(0.0, 0.6); w2 = rng.uniform(-math.pi, math.pi)
        out.append(list(base[:4]) + [P2, math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2),
                                     rng.uniform(-math.pi, math.pi), math.log10(rng.choice([0.1, 0.3, 0.6, 1.0]))])
    return out

def job(a):
    P2, p0 = a
    try: return (P2,) + fit(p0, fixP2=P2, nfev=80)
    except Exception: return (P2, 1e9, p0)

if __name__ == '__main__':
    out = []; say = lambda s: (print(s, flush=True), out.append(s))
    say(f'R3124: {len(E.TOB)} TESS eclipse times (sectors <= {E.MAXSEC if E.MAXSEC < 999 else "all"}), {len(TRV)} DR4 velocities; '
        f'width ratio not used')
    old = json.load(open(os.path.join(HERE, 'r3124-nbody-best.json')))['p']
    say('etv_nbody best (width ratio fitted), scored here: ' + describe(old))
    # pair-only start with the velocities' e and w: e 0.419, w = atan2(-0.303, -0.287)
    e1, w1 = 0.419, math.atan2(-0.303, -0.287)
    base = [old[0], math.sqrt(e1)*math.cos(w1), math.sqrt(e1)*math.sin(w1), old[3]] + old[4:]
    grid = [900, 1100, 1300, 1470, 1650, 1850, 2100, 2400, 2750, 3150, 3600, 4200, 5000, 6000, 7500, 9500, 12000, 15000]
    tasks = [(P2, s) for P2 in grid for s in starts(P2, base, 5) + [list(base[:4]) + [P2] + old[5:]]]
    with mp.Pool(4) as pool: res = pool.map(job, tasks)
    prof = {}
    for P2, c, x in res:
        if P2 not in prof or c < prof[P2][0]: prof[P2] = (c, x)
    say('Profile over P2 (held), best of 6 starts, times + velocities:')
    for P2 in grid:
        c, x = prof[P2]; (ax, jx, az, jz), (ch, i, pa, m) = accel_check(x)
        say(f'  {c:7.1f}  {describe(x)} | DR4 acc/jerk chi2 {ch:6.1f} at i {i:.0f} PA {pa:.0f} '
            f'(acc {m[0]:+.2f},{m[1]:+.2f} jerk {m[2]:+.2f},{m[3]:+.2f})')
    P2b = min(prof, key=lambda k: prof[k][0]); c, x = fit(prof[P2b][1], nfev=300)
    (_, (ch, i, pa, m)) = accel_check(x)
    say(f'Free polish from P2 {P2b}: chi2 {c:.1f}; {describe(x)} | DR4 acc/jerk chi2 {ch:.1f} at i {i:.0f} PA {pa:.0f}')
    good = sorted((cc, P2) for P2, (cc, _) in prof.items())
    say('  P2 grid values within chi2 +9: ' + ', '.join(f'{P2}' for cc, P2 in good if cc < good[0][0] + 9))
    json.dump(dict(chi2=c, p=x, profile={str(k): v for k, v in prof.items()}), open(os.path.join(HERE, f'{TAG}-best.json'), 'w'))
    if E.HELD:
        tob = np.array([float(r['btjd']) for r in E.HELD]); kd = np.array(['P' if r['kind'] == 'pri' else 'S' for r in E.HELD])
        say(f'Held-out events (sectors > {E.MAXSEC}), observed minus predicted (min):')
        for lab, cc, xx in [('polished', c, x)] + [(f'profile P2 {P2}', prof[P2][0], prof[P2][1]) for _, P2 in good[:5]]:
            mm = E.model(xx, tob)
            pr = [f'{k}{r["sector"]} {(t - min([y for y in mm if y[1] == k], key=lambda y: abs(y[0] - t))[0])*1440:+.1f}'
                  for t, k, r in zip(tob, kd, E.HELD)]
            say(f'  {lab} (chi2 {cc:.1f}): ' + ' '.join(pr))
    open(os.path.join(HERE, f'{TAG}-output.txt'), 'w').write('\n'.join(out) + '\n')

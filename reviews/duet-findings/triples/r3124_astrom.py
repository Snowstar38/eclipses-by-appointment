"""R3124 (TIC 327712844, Gaia DR4 6397886981812793728): eclipse times, DR4 epoch velocities and Gaia DR4's
acceleration-and-jerk solution fitted in one model, with the photocentre's size held at the solution's own
(third star dark, k = 1) and its sky tilt i and node PA free.

r3124_joint.py fits times + velocities and only scores DR4's JerkColour terms afterwards, at the best orientation
and with a 20% model floor. Here those four numbers (acceleration and jerk in RA* and Dec at J2017.5) are a residual
block of the fit itself. The model's terms are a cubic fitted to the pair's centre-of-mass track over DR4's window
(2014.569-2020.054, 2-d sampling), projected on the sky as in r3124_joint.accel_check, so they carry the size the
solution's m3 and a2 give it: no free amplitude.
Errors on DR4's four numbers: the published ones times ERRSCALE (default 1.76: DR4 excess noise in quadrature
over-weights these transits by ~3.4x in chi2, house note from-house-r3124-long-epochs), plus 3% of each value in
quadrature for the cubic-on-uniform-sampling approximation. ERRSCALE=6 reproduces the excess-noise-inflated errors.
Modes:
  python3 r3124_astrom.py              P2 held on r3124_joint's grid, 2 starts each (that profile's best and the
                                        sectors <= 98 profile's best, orientation from a grid), then free polish
  MAXSEC=98 python3 r3124_astrom.py    the same on sectors <= 98, with the 2026 events predicted
Needs r3124-joint-best.json and r3124-joint-s98-best.json (r3124_joint.py profile). About 40 min on 4 cores."""
import os, sys, math, json, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r3124_joint as J
E = J.E
from scipy.optimize import least_squares

ERRSCALE = float(os.environ.get('ERRSCALE', '1.76'))
AERR = np.hypot(ERRSCALE*J.OERR, 0.03*np.abs(J.OBS))
TAG = 'r3124-astrom' + (f'-s{E.MAXSEC}' if E.MAXSEC < 999 else '')
TWIN = np.arange((2014.569 - 2017.5)*365.25 + J.BT0, (2020.054 - 2017.5)*365.25 + J.BT0 + 0.01, 2.0)

def cubic(p):
    X = J.track(p, TWIN, 'pos')
    if X is None: return None
    ty = (TWIN - J.BT0)/365.25; A = np.c_[np.ones(len(ty)), ty, ty**2/2, ty**3/6]
    cx, *_ = np.linalg.lstsq(A, X[:, 0], rcond=None); cz, *_ = np.linalg.lstsq(A, X[:, 1], rcond=None)
    return cx[2], cx[3], cz[2], cz[3]

def sky(terms, inc, pa):
    ax, jx, az, jz = terms; s, c = math.sin(inc), math.cos(inc)
    u = np.array([math.sin(pa), math.cos(pa)]); w = np.array([math.cos(pa), -math.sin(pa)])
    return np.r_[ax/s*u + az*c/s*w, jx/s*u + jz*c/s*w]

def acc_resid(p, inc, pa):
    t = cubic(p)
    if t is None: return np.full(4, 30.0)
    return (sky(t, inc, pa) - J.OBS)/AERR

def best_orientation(p):
    t = cubic(p); best = None
    for inc in np.radians(np.arange(16, 164.01, 2.0)):
        for pa in np.radians(np.arange(0, 360, 2.0)):
            r = (sky(t, inc, pa) - J.OBS)/AERR; c = float(r @ r)
            if best is None or c < best[0]: best = (c, inc, pa)
    return best

def total(q):
    p, inc, pa = list(q[:9]), q[9], q[10]
    return np.concatenate([E.resid(p), J.rv_resid(p)[0], acc_resid(p, inc, pa)])

LO = list(E.LO) + [math.radians(5), -4*math.pi]; HI = list(E.HI) + [math.radians(175), 4*math.pi]
XS = list(E.XS) + [0.1, 0.3]

def fit(q0, fixP2=None, nfev=60):
    keep = [i for i in range(11) if not (fixP2 is not None and i == 4)]
    lo, hi, xs = (np.array([v[i] for i in keep]) for v in (LO, HI, XS))
    def full(x):
        q = np.empty(11); q[keep] = x
        if fixP2 is not None: q[4] = fixP2
        return q
    x0 = np.clip(np.array(q0)[keep], lo + 1e-9, hi - 1e-9)
    r = least_squares(lambda x: total(full(x)), x0, bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    return float(np.sum(r.fun**2)), list(map(float, full(r.x)))

def parts(q):
    p = q[:9]; t = E.resid(p); v, c = J.rv_resid(p); a = acc_resid(p, q[9], q[10])
    a6 = a*AERR/np.hypot(6*J.OERR, 0.03*np.abs(J.OBS))
    return t @ t, v @ v, a @ a, a6 @ a6

def describe(q):
    tt, vv, aa, a6 = parts(q); m = sky(cubic(q[:9]), q[9], q[10])
    return (f'times {tt:6.1f} vel {vv:5.1f} DR4 acc/jerk {aa:6.1f} (x6 errors {a6:5.1f}) i {math.degrees(q[9]):5.1f} '
            f'PA {math.degrees(q[10]) % 360:5.1f} model acc {m[0]:+.3f},{m[1]:+.3f} jerk {m[2]:+.3f},{m[3]:+.3f} | '
            f'{E.describe(q[:9])}')

def job(a):
    P2, p0 = a
    try:
        p0 = list(p0[:4]) + [P2] + list(p0[5:9])
        _, inc, pa = best_orientation(p0)
        return (P2,) + fit(p0 + [inc, pa], fixP2=P2)
    except Exception as ex:
        return (P2, 1e9, list(p0) + [1.5, 0.0])

if __name__ == '__main__':
    out = []; say = lambda s: (print(s, flush=True), out.append(s))
    say(f'R3124: {len(E.TOB)} TESS eclipse times (sectors <= {E.MAXSEC if E.MAXSEC < 999 else "all"}), {len(J.TRV)} DR4 '
        f'velocities, DR4 acceleration+jerk (errors x{ERRSCALE} + 3% floor: {np.round(AERR, 4).tolist()}); k = 1')
    profs = [json.load(open(os.path.join(HERE, f)))['profile'] for f in ('r3124-joint-best.json', 'r3124-joint-s98-best.json')]
    grid = [900, 1100, 1300, 1470, 1650, 1850, 2100, 2400, 2750, 3150, 3600, 4200, 5000, 6000, 7500, 9500, 12000, 15000]
    tasks = [(P2, pr[str(P2)][1]) for P2 in grid for pr in profs]
    with mp.Pool(4) as pool: res = pool.map(job, tasks)
    prof = {}
    for P2, c, x in res:
        if P2 not in prof or c < prof[P2][0]: prof[P2] = (c, x)
    say('Profile over P2 (held), best of 2 starts, times + velocities + DR4 acceleration/jerk:')
    for P2 in grid:
        c, x = prof[P2]; say(f'  {c:7.1f}  {describe(x)}')
    good = sorted((cc, P2) for P2, (cc, _) in prof.items())
    say('  P2 grid values within chi2 +4: ' + ', '.join(f'{P2}' for cc, P2 in good if cc < good[0][0] + 4)
        + ' | within +9: ' + ', '.join(f'{P2}' for cc, P2 in good if cc < good[0][0] + 9))
    P2b = good[0][1]; c, x = fit(prof[P2b][1], nfev=60)
    say(f'Free polish from P2 {P2b}: chi2 {c:.1f}; {describe(x)}')
    json.dump(dict(chi2=c, p=x, errscale=ERRSCALE, profile={str(k): v for k, v in prof.items()}),
              open(os.path.join(HERE, f'{TAG}-best.json'), 'w'))
    if E.HELD:
        tob = np.array([float(r['btjd']) for r in E.HELD]); kd = np.array(['P' if r['kind'] == 'pri' else 'S' for r in E.HELD])
        say(f'Held-out events (sectors > {E.MAXSEC}), observed minus predicted (min):')
        for lab, cc, xx in [('polished', c, x)] + [(f'profile P2 {P2}', prof[P2][0], prof[P2][1]) for _, P2 in good[:5]]:
            mm = E.model(xx[:9], tob)
            pr = [f'{k}{r["sector"]} {(t - min([y for y in mm if y[1] == k], key=lambda y: abs(y[0] - t))[0])*1440:+.1f}'
                  for t, k, r in zip(tob, kd, E.HELD)]
            say(f'  {lab} (chi2 {cc:.1f}): ' + ' '.join(pr))
    open(os.path.join(HERE, f'{TAG}-output.txt'), 'w').write('\n'.join(out) + '\n')

"""R2916 (TIC 409899510): is the pair's third star nearly in its plane, as for R3241 and R3244, rather than at 86 deg?
r2916_nbody.py holds the outer orbit's inclination to the sky at Gaia DR4's 108.0 deg. The eclipses need the pair within
about 8 deg of edge-on (|cos i1| < rho = 0.135), so with the outer orbit at 108 deg no fit can come closer than about 10 deg
to the pair's plane, and the searches all started 12 deg or more from it. Here the outer inclination is free under DR4's
Gaussian prior (108.0 +- 5.2 deg), with P2, e2, omega2 and Tp free under theirs (as --free-outer), and the starts are
nearly flat: outer inclination 98 or 103 deg, inner inclination 84.8 or 95.2 deg (|cos i1| 0.09, now), the pair's node 15 deg from
the outer node or from its opposite, m3 0.5 Msun, both astrometric branches (32 starts, 60 evaluations each; the four best distinct
refined with 200). Everything else is r2916_nbody.py's
(61 cube times, 11 durations as chords, DR4's photocentre size, pair 1.0 + 1.0 Msun circular).
Then the best flat fit and the 86-deg fit are compared, and the flat fit's eccentricity pumping is checked the way
r2916_pump.py checks the 86-deg one (60 yr integration of the inner eccentricity).
--hold holds the mutual inclination at 8-35 deg (below the Kozai-Lidov range) from flat starts; --hold2 warm-starts 15-30 deg
from the best held fit and releases it; --check13 compares the released low-inclination minimum with the 86-deg one (eclipses
alone, a century of inner eccentricity, T14 forecast); --rho refits both with the pair's size from Gaia's absolute magnitude.
Run from the repository root, in this order (each appends to the output):
  python3 reviews/duet-findings/triples/r2916_flat.py > reviews/duet-findings/triples/r2916-flat-output.txt
  then --hold, --hold2, --check13 and --rho, each  >> reviews/duet-findings/triples/r2916-flat-output.txt
Writes r2916-flat.json, r2916-flat-hold.json, r2916-flat-hold2.json, r2916-flat-rho.json."""
import os, sys, math, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ARGV = list(sys.argv); sys.argv = [sys.argv[0]]
import r2916_nbody as N

I2D, EI2 = float(N.o.inclination), float(N.o.inclination_error)


def resid(p, branch):
    N.I2 = math.radians(p[-1])
    r = N.resid(np.asarray(p[:-1]), True, branch)
    return np.r_[r, (p[-1] - I2D)/EI2]


def mutual(p):
    i1, O1, i2 = p[2], p[3], math.radians(p[-1])
    c = math.cos(i1)*math.cos(i2) + math.sin(i1)*math.sin(i2)*math.cos(O1)
    return math.degrees(math.acos(max(-1, min(1, c))))


LO = [3.2760, N.T00 - 0.05, 0.5, -10, 0.02, 0.05, 120, 0.0, -120, N.TPD - 40, 60.0]
HI = [3.2772, N.T00 + 0.05, 2.65, 10, 3.0, 0.3, 129, 0.9, 230, N.TPD + 40, 150.0]


def fit(args):
    p0, branch, nfev = (args + (60,))[:3]
    p0 = np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9)
    try:
        r = least_squares(resid, p0, args=(branch,), bounds=(LO, HI), x_scale='jac', max_nfev=nfev, diff_step=1e-7)
        return r.x.tolist(), float(np.sum(r.fun**2)), branch
    except Exception:
        return None, 1e99, branch


def parts(x, branch):
    r = resid(x, branch); nt = len(N.TOB); nd = len(N.TT)
    return (float(np.sum(r[:nt]**2)), float(np.sum(r[nt:nt + nd]**2)), float(r[nt + nd]**2), float(np.sum(r[nt + nd + 1:nt + nd + 5]**2)), float(r[-1]**2))


def line(x, c2, branch, label):
    t, d, a, pr, pi2 = parts(np.array(x), branch)
    P1, t0, i1, O1, m3, rho, P2, e2, w2, Tp, i2 = x
    return (f'  {label}: chi2 {c2:.1f} (times {t:.1f} for {len(N.TOB)}, T14 {d:.1f} for {len(N.TT)}, a0 {a:.1f}, outer priors {pr:.1f}, i2 prior {pi2:.1f}) | '
            f'm3 {m3:.3f}, i1 {math.degrees(i1):.2f}, i2 {i2:.1f}, Omega1 {math.degrees(O1) % 360:.1f}, mutual {mutual(x):.1f} deg, rho {rho:.4f}, '
            f'P2 {P2:.2f} e2 {e2:.3f} w2 {w2:.1f} Tp {Tp:.1f}')


def pump(x, branch, years=60.0):
    """the inner eccentricity over the next decades (secular check, as r2916_pump.py)"""
    N.I2 = math.radians(x[-1])
    sim = N.build(np.asarray(x[:-1]), True, branch); sim.integrator = 'whfast'; sim.dt = x[0]/40
    out = []
    for y in np.arange(0, years + 0.1, 5.0):
        sim.integrate(sim.t + (5.0*365.25 if y > 0 else 0.0))
        o = sim.particles[1].orbit(primary=sim.particles[0]); out.append((y, o.e))
    return out


if __name__ == '__main__' and '--hold' not in ARGV and '--hold2' not in ARGV and '--check13' not in ARGV and '--rho' not in ARGV:
    starts = []
    for branch in (0, 1):
        for i2 in (98.0, 103.0):
            for i1 in (84.8, 95.2):
                for O1 in (-15.0, 15.0, 165.0, 195.0):
                    p = [N.P0, N.T00, math.radians(i1), math.radians(O1), 0.5, 0.135, N.P2D, N.E2D, N.W2D, N.TPD, i2]
                    if mutual(p) < 30: starts.append((p, branch))
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(fit, starts)
    res = [r for r in res if r[0] is not None]; res.sort(key=lambda r: r[1])
    # refine the four best distinct solutions with 200 evaluations
    top, seen0 = [], []
    for x, c2, br in res:
        if any(abs(mutual(x) - s) < 2 and br == b for s, b in seen0): continue
        seen0.append((mutual(x), br)); top.append((x, br, 200))
        if len(top) == 4: break
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(fit, top) + res
    res = [r for r in res if r[0] is not None]; res.sort(key=lambda r: r[1])
    print(f'R2916 with the outer inclination free under DR4 (108.0 +- {EI2:.1f} deg); {len(starts)} starts within 30 deg of flat, {len(res)} converged')
    seen = []
    for x, c2, br in res:
        mu = mutual(x)
        if any(abs(mu - s) < 2 and br == b for s, b in seen): continue
        seen.append((mu, br)); print(line(x, c2, br, f'branch {"published" if br == 0 else "flipped"}'))
        if len(seen) == 8: break
    # the 86-deg fit of r2916_nbody.py --free-outer with i2 also free, for comparison
    J = json.load(open(os.path.join(HERE, 'r2916-nbody-free.json')))
    x86, c86, b86 = fit((J['x'] + [I2D], J['branch'], 200))
    print(line(x86, c86, b86, '86-deg solution refitted with i2 free'))
    xb, cb, bb = res[0]
    print(f'Best flat-start fit against the 86-deg one: delta chi2 {cb - c86:+.1f}')
    for lab, x, b in (('best flat-start fit', xb, bb), ('86-deg fit', x86, b86)):
        print(f'  inner eccentricity, {lab}: ' + ', '.join(f'{y:.0f} yr {e:.3f}' for y, e in pump(x, b)))
    # forecast of |cos i1| and T14 from the best flat-start fit
    N.I2 = math.radians(xb[-1]); keep = N.TT_BT.copy()
    tq = np.array([1500., 2230., 2975., 3704., 4060., 4400., 4800., 5170., 5530., 5900., 6630.]); N.TT_BT = tq
    _, ci = N.model(np.asarray(xb[:-1]), True, bb); N.TT_BT = keep
    print('  best flat-start fit |cos i1| and T14 (h): ' + ', '.join(f'{2014 + (t + 2457000 - 2456658.5)/365.25:.1f}: {abs(c):.4f} / '
          f'{xb[0]/np.pi*np.sqrt(max(xb[5]**2 - c**2, 0))*24:.2f}' for t, c in zip(tq, ci)))
    json.dump(dict(best=dict(x=xb, chi2=cb, branch=bb), x86=dict(x=x86, chi2=c86, branch=b86), top=[(r[0], r[1], r[2]) for r in res[:10]]),
              open(os.path.join(HERE, 'r2916-flat.json'), 'w'), indent=1)


HOLD = None


def resid_hold(p, branch):
    return np.r_[resid(p, branch), (mutual(p) - HOLD)/0.2]


def fit_hold(args):
    global HOLD
    p0, branch, target = args; HOLD = target
    p0 = np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9)
    try:
        r = least_squares(resid_hold, p0, args=(branch,), bounds=(LO, HI), x_scale='jac', max_nfev=200, diff_step=1e-7)
        return r.x.tolist(), float(np.sum(r.fun[:-1]**2)), branch, target
    except Exception:
        return None, 1e99, branch, target


if __name__ == '__main__' and '--hold' in ARGV:
    # Kozai-Lidov pumping needs a mutual inclination between 39 and 141 deg: hold it below 39 deg and see what the data say
    starts = []
    for target in (8.0, 12.0, 18.0, 25.0, 35.0):
        for i2 in (100.0, 104.0):
            for branch in (0, 1):
                i1 = 95.2; c = (math.cos(math.radians(target)) - math.cos(math.radians(i1))*math.cos(math.radians(i2)))/(math.sin(math.radians(i1))*math.sin(math.radians(i2)))
                if abs(c) > 1: continue
                O1 = math.acos(c)
                starts.append(([N.P0, N.T00, math.radians(i1), O1, 0.5, 0.135, N.P2D, N.E2D, N.W2D, N.TPD, i2], branch, target))
    with mp.Pool(os.cpu_count()) as pool: out = pool.map(fit_hold, starts)
    print('\nMutual inclination held below the Kozai-Lidov range (outer inclination free under DR4; 200 evaluations; chi2 without the hold term):')
    for target in sorted(set(s[2] for s in starts)):
        rows = sorted([o for o in out if o[3] == target and o[0] is not None], key=lambda o: o[1])
        if rows: print(line(rows[0][0], rows[0][1], rows[0][2], f'held at {target:.0f} deg, branch {"published" if rows[0][2] == 0 else "flipped"}'))
    json.dump([dict(x=o[0], chi2=o[1], branch=o[2], target=o[3]) for o in out if o[0] is not None], open(os.path.join(HERE, 'r2916-flat-hold.json'), 'w'))


def fit_free(args):
    p0, branch = args
    return fit((p0, branch, 400))


if __name__ == '__main__' and '--hold2' in ARGV:
    # warm starts from the 18-deg held solution: held at 15-30 deg with 400 evaluations, and released
    H1 = json.load(open(os.path.join(HERE, 'r2916-flat-hold.json')))
    s18 = sorted([h for h in H1 if h['target'] == 18.0], key=lambda h: h['chi2'])[0]
    def fh(args):
        global HOLD
        p0, branch, target = args; HOLD = target
        r = least_squares(resid_hold, np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9), args=(branch,), bounds=(LO, HI), x_scale='jac', max_nfev=400, diff_step=1e-7)
        return r.x.tolist(), float(np.sum(r.fun[:-1]**2)), branch, target
    jobs = [(s18['x'], s18['branch'], t) for t in (15.0, 18.0, 21.0, 25.0, 30.0)]
    with mp.Pool(4) as pool:
        out = pool.map(fh, jobs)
        free = pool.map(fit_free, [(s18['x'], s18['branch'])])
    print('\nWarm starts from the 18-deg solution (400 evaluations; chi2 without the hold term):')
    for o in sorted(out, key=lambda o: o[3]): print(line(o[0], o[1], o[2], f'held at {o[3]:.0f} deg'))
    x, c, b = free[0]; print(line(x, c, b, 'released from the 18-deg solution'))
    json.dump(dict(held=[dict(x=o[0], chi2=o[1], branch=o[2], target=o[3]) for o in out], released=dict(x=x, chi2=c, branch=b)),
              open(os.path.join(HERE, 'r2916-flat-hold2.json'), 'w'))


if __name__ == '__main__' and '--check13' in ARGV:
    # the released low-inclination solution against the 86-deg one: eclipses alone, eccentricity pumping, T14 forecast
    R = json.load(open(os.path.join(HERE, 'r2916-flat-hold2.json')))['released']
    F = json.load(open(os.path.join(HERE, 'r2916-flat.json')))['x86']
    tq = np.array([1500., 2230., 2975., 3704., 4060., 4400., 4800., 5170., 5530., 5900., 6630., 7360., 8090.])
    for lab, s in (('low-inclination solution', R), ('86-deg solution', F)):
        x, b = s['x'], s['branch']; t, d, a, pr, pi2 = parts(np.array(x), b)
        print(f'{lab}: mutual {mutual(x):.1f} deg, chi2 {s["chi2"]:.1f}; eclipses alone (times + T14) {t + d:.1f}; DR4 terms (a0, P2/e2/w2/Tp, i2) {a + pr + pi2:.1f}')
        print('  inner eccentricity: ' + ', '.join(f'{y:.0f} yr {e:.3f}' for y, e in pump(x, b, 100.0)))
        N.I2 = math.radians(x[-1]); keep = N.TT_BT.copy(); N.TT_BT = tq
        _, ci = N.model(np.asarray(x[:-1]), True, b); N.TT_BT = keep
        print('  |cos i1| and T14 (h): ' + ', '.join(f'{2014 + (tt + 2457000 - 2456658.5)/365.25:.1f}: {abs(c):.4f} / {x[0]/np.pi*np.sqrt(max(x[5]**2 - c**2, 0))*24:.2f}' for tt, c in zip(tq, ci)))


RHO0, ERHO = 0.165, 0.015   # two solar-type stars (system M_G 3.8-4.1): R1 + R2 about 1.9 Rsun over a = 11.7 Rsun (1 + 1 Msun, 3.277 d)


def resid_rho(p, branch):
    return np.r_[resid(p, branch), (p[5] - RHO0)/ERHO]


def fit_rho(args):
    p0, branch = args
    r = least_squares(resid_rho, np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9), args=(branch,), bounds=(LO, HI), x_scale='jac', max_nfev=300, diff_step=1e-7)
    return r.x.tolist(), float(np.sum(r.fun**2)), branch


if __name__ == '__main__' and '--rho' in ARGV:
    # both solutions refitted with the pair's size from Gaia's absolute magnitude (rho 0.165 +- 0.015)
    R = json.load(open(os.path.join(HERE, 'r2916-flat-hold2.json')))['released']
    F = json.load(open(os.path.join(HERE, 'r2916-flat.json')))['x86']
    with mp.Pool(2) as pool: out = pool.map(fit_rho, [(R['x'], R['branch']), (F['x'], F['branch'])])
    print(f'\nWith rho = {RHO0} +- {ERHO} (two solar-type stars; 300 evaluations):')
    for (x, c, b), lab in zip(out, ('from the low-inclination solution', 'from the 86-deg solution')):
        print(line(x, c, b, lab) + f'; rho term {((x[5] - RHO0)/ERHO)**2:.1f}')
    json.dump([dict(x=x, chi2=c, branch=b) for x, c, b in out], open(os.path.join(HERE, 'r2916-flat-rho.json'), 'w'))

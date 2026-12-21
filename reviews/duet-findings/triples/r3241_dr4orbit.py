"""R3241 (TIC 198181362, 11.14 d): can the third body Gaia DR4 sees astrometrically (NSS Orbital row: P 236.956 +- 0.547 d,
e 0.162 +- 0.063, i 89.27 +- 1.89 deg, periastron BTJD 847.2 +- 14.6, a0 0.3109 +- 0.0092 mas at parallax 1.3091 mas,
i.e. the pair's own orbit a1 = 0.2375 +- 0.0072 au when the companion is dark) tilt the pair and move its eclipses?
Three-body fits with the machinery of r2347_nbody.py / r3241_nbody.py (rebound IAS15, observer on +z, light travel
included; pair 1.0 + 0.8 Msun) to
  - the 67 free QLP mid-times of r3241_model.py, errors as in r3241_nbody.py;
  - the twelve |cos i| with third light held at 0 (r3241_thirdlight.py: the light curves cannot tell L3 0 from 0.30, and
    Gaia leaves no room for 0.30), errors from r3241_model.py, and the 2019-20 no-eclipse limit recomputed for that
    shape (--early);
  - with --dr4, the astrometric elements that do not depend on the 180-deg branch as Gaussian terms: P2, e2, |cos i2|,
    periastron time and a1 (from P2, m3 and the assumed pair mass).
Starts: P2 237 d, e2 0.16 at three periastron angles, periastron time from DR4, m3 0.56, outer inclination 86 and 94 deg,
twelve outer nodes (the mutual inclination is set by the node), 150 evaluations each; the eight best distinct are refined
with 500 evaluations. --scan (eclipses only) starts flat at P2 120-713 d.
--flat starts instead within about 10 deg of the pair's plane (outer inclination 84-96 deg, nodes
-10, 0, +10 deg), the only geometry in which a 237-d orbit tilts the pair as slowly as observed (secular nodal period
about 75 yr).
Run from the repository root:
  python3 reviews/duet-findings/triples/r3241_dr4orbit.py --early > reviews/duet-findings/triples/r3241-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3241_dr4orbit.py --dr4 >> reviews/duet-findings/triples/r3241-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3241_dr4orbit.py --dr4 --flat >> reviews/duet-findings/triples/r3241-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3241_dr4orbit.py --scan >> reviews/duet-findings/triples/r3241-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3241_dr4orbit.py --branch >> reviews/duet-findings/triples/r3241-dr4orbit-output.txt
  python3 reviews/duet-findings/triples/r3241_dr4orbit.py --forecast >> reviews/duet-findings/triples/r3241-dr4orbit-output.txt
Writes r3241-dr4orbit-early.json, r3241-dr4orbit-fits-{dr4,dr4-flat,scan}.json and r3241-dr4orbit-forecast.csv next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3241_nbody as R
N = R.N

# Gaia DR4 NSS Orbital (astrometric) row for R3241, as the house exported it (errata, 2026-12-20)
P2D, P2E = 236.956, 0.547
E2D, E2E = 0.162, 0.063
CI2D, CI2E = math.cos(math.radians(89.27)), math.radians(1.89)
TPD, TPE = -89.65 + 936.875, 14.6
A1D, A1E = 0.3109/1.3091, math.hypot(0.0092/0.3109, 0.0070/1.3091)*0.3109/1.3091


def thirdlight_epochs(l3='0.00'):
    t = pd.read_csv(os.path.join(HERE, 'r3241-thirdlight-epochs.csv')); t = t[t.l3.astype(str) == l3].sort_values('epoch')
    return t


def early():
    import r3241_model as M
    t = thirdlight_epochs()
    r1, r2, J, L3 = float(t.r1.iloc[0]), float(t.r2.iloc[0]), float(t.J.iloc[0]), float(t.L3.iloc[0])
    a, b = float(t.ecosw.iloc[0]), float(t.esinw.iloc[0])
    ev = []
    for s in range(14, 26):
        if s == 20: continue
        try: tt, f, cad = M.load_sector(s)
        except Exception: continue
        ev += M.windows(tt, f, cad, s, -1)
    y = np.concatenate([e['y'] for e in ev]); noise = np.std(y)
    print(f'2019-20 limit with third light 0 (r1 {r1:.4f}, r2 {r2:.4f}, J {J:.3f}): {len(ev)} eclipse windows')
    lim = None
    for ci in np.arange(0.097, 0.085, -0.001):
        sh = 1 - np.concatenate([M.flux(e['t'] - e['tc0'], e['kind'], ci, a, b, r1, r2, J, L3, e['cad']) for e in ev])
        if sh.sum() == 0: print(f'  |cos i| {ci:.3f}: no eclipse in the model'); continue
        amp = np.sum((1 - y)*sh)/np.sum(sh*sh); aerr = noise/np.sqrt(np.sum(sh*sh))
        print(f'  |cos i| {ci:.3f}: model primary {1e3*sh.max():.1f} ppt; data/model amplitude {amp:+.2f} +- {aerr:.2f}')
        if lim is None and amp + 2*aerr < 1: lim = round(float(ci) + 0.001, 4)
    print(f'  largest |cos i| excluded at 2 sigma: {lim - 0.001:.3f}, so |cos i| >= {lim:.3f} in 2019-20' if lim else '  no limit')
    json.dump(dict(limit=lim), open(os.path.join(HERE, 'r3241-dr4orbit-early.json'), 'w'))


def setup():
    t = thirdlight_epochs(); ep = pd.read_csv(os.path.join(HERE, 'r3241-model-epochs.csv'))
    lim = json.load(open(os.path.join(HERE, 'r3241-dr4orbit-early.json')))['limit']
    N.EPT = np.r_[ep.btjd.values, [1700.0, 1850.0, 2000.0]]
    N.ECI = np.r_[t.cos_i.values, [lim]*3]
    N.ECE = np.r_[np.where(ep.sectors.astype(str) == '41', 0.003, np.hypot(ep.cos_i_err.values, 0.001)), [0.001]*3]
    N.R12 = float(t.r1.iloc[0] + t.r2.iloc[0])
    N.LO[5], N.HI[5] = 150.0, 1500.0


def astro_terms(p):
    P2, a2, b2, T2, lm3, inc2 = p[5], p[6], p[7], p[8], p[9], p[10]
    e2 = a2*a2 + b2*b2; m3 = 10**lm3; Mt = N.M1 + N.M2 + m3
    a = (N.G*Mt*P2**2/(4*math.pi**2))**(1/3); a1 = a*m3/Mt
    dt = ((T2 - TPD + P2/2) % P2) - P2/2; dte = math.hypot(TPE, 0)   # phase of periastron, branch-free
    return np.array([(P2 - P2D)/P2E, (e2 - E2D)/E2E, (abs(math.cos(math.radians(inc2))) - abs(CI2D))/CI2E, dt/dte, (a1 - A1D)/A1E])


def F(p, dr4):
    r = R.F(p)
    return np.r_[r, astro_terms(p)] if dr4 else r


def job(args):
    start, dr4 = args
    w2, inc2, om2 = start[:3]; P2s = start[3] if len(start) > 3 else P2D; inner = R.start_inner()
    e = 0.16; tp = TPD + 8*P2D
    p0 = inner + [P2s, math.sqrt(e)*math.cos(math.radians(w2)), math.sqrt(e)*math.sin(math.radians(w2)), tp, math.log10(0.56), inc2, om2]
    try:
        r = least_squares(F, np.clip(p0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), args=(dr4,), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=150)
    except Exception:
        return start, None, 1e12
    return start, list(r.x), float(np.sum(r.fun**2))


def refine(args):
    x, dr4 = args
    r = least_squares(F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), args=(dr4,), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=500)
    return list(r.x), float(np.sum(r.fun**2))


def summary(x, c, dr4):
    s = R.summary(x, c)
    if dr4:
        q = astro_terms(x); s += '  astrometric pulls ' + ' '.join(f'{v:+.1f}' for v in q) + ' (P2 e2 |cos i2| T_peri a1)'
    return s


if __name__ == '__main__' and '--branch' not in sys.argv and '--forecast' not in sys.argv:
    if '--early' in sys.argv: early(); sys.exit()
    setup(); dr4 = '--dr4' in sys.argv; tag = '-dr4' if dr4 else ''
    n = len(N.TOB)
    print(f'\nR3241 three-body fits near DR4\'s astrometric orbit{" with its elements as Gaussian terms" if dr4 else " (eclipses only)"}: '
          f'{n} times, {R.NEP} |cos i| (third light 0), 2019-20 limit {N.ECI[-1]:.3f}', flush=True)
    if '--scan' in sys.argv:   # eclipses only, flat starts at other outer periods: do the eclipses alone pick 237 d?
        grid = [((w2, inc2, 0, P2), False) for P2 in (120, 170, 237, 300, 360, 467, 600, 713) for w2 in (0, 120, 240) for inc2 in (85.5, 94.5)]
        tag = '-scan'
    elif '--flat' in sys.argv:   # starts within about 10 deg of the pair's plane, outer orbit 3-6 deg from edge-on
        grid = [((w2, inc2, om2), dr4) for w2 in (0, 120, 240) for inc2 in (84, 85.5, 87, 93, 94.5, 96) for om2 in (-10, 0, 10)]
        tag += '-flat'
    else:
        grid = [((w2, inc2, om2), dr4) for w2 in (0, 120, 240) for inc2 in (86, 94) for om2 in range(-165, 180, 30)]
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(job, grid)
    res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
    print(f'{len(res)} of {len(grid)} starts converged; best ten after 150 evaluations:')
    for s, x, c in res[:10]: print('  start w2 {} i2 {} node {}'.format(*s[:3]) + (f' P2 {s[3]}' if len(s) > 3 else '') + ': ' + summary(x, c, dr4), flush=True)
    if '--scan' in sys.argv:
        print('best after 150 evaluations from each starting period:')
        for P2 in sorted({s[3] for s, x, c in res}):
            b = min((r for r in res if r[0][3] == P2), key=lambda r: r[2]); print(f'  from P2 {P2}: ' + summary(b[1], b[2], dr4), flush=True)
    top, seen = [], []
    for s, x, c in res:
        key = (round(x[5]/5), round(x[11]/20), x[10] > 90)
        if key not in seen: seen.append(key); top.append(x)
        if len(top) == 8: break
    if '--scan' in sys.argv:   # refine the best start from each starting period
        top = [min((r for r in res if r[0][3] == P2), key=lambda r: r[2])[1] for P2 in sorted({s[3] for s, x, c in res})]
    with mp.Pool(os.cpu_count()) as pool: out = pool.map(refine, [(x, dr4) for x in top])
    out.sort(key=lambda o: o[1])
    print('Refined (500 evaluations, eight best distinct starts):')
    for x, c in out:
        print('  ' + summary(x, c, dr4))
        try:
            mc, oc = R.forecast(x)
            print('     forecast 2026.0-2030.0: |cos i| ' + ' '.join(f'{abs(v):.3f}' for v in mc) + '; primary O - C ' + ' '.join(f'{v:+.0f}' for v in oc) + ' min', flush=True)
        except TypeError:
            print('     forecast 2026.0-2030.0: the pair leaves eclipse geometry before then', flush=True)
    json.dump([dict(x=x, chi2=c) for x, c in out], open(os.path.join(HERE, f'r3241-dr4orbit-fits{tag}.json'), 'w'))


def branch(x, K3, P2d, ed, wd_deg, tpd):
    """the pair's systemic velocity in the fitted model over 2016-2021 (Gaia DR4's epochs) against DR4's astrometric orbit
    turned into a velocity curve (K3 at the dark-companion amplitude) on the published omega and on its 180-deg twin:
    returns the rms difference (km/s) for each branch"""
    sim = N.build(x); ts = np.linspace(-100, 1800, 200); rv = []
    for direction in (-1, 1):
        s = N.build(x)
        if direction < 0: s.dt = -0.01
        for t in (ts[ts < N.EP][::-1] if direction < 0 else ts[ts >= N.EP]):
            s.integrate(t, exact_finish_time=1); a, b = s.particles[0], s.particles[1]
            rv.append((t, -(N.M1*a.vz + N.M2*b.vz)/(N.M1 + N.M2)*1731.456837))
    rv.sort(); t = np.array([r[0] for r in rv]); v = np.array([r[1] for r in rv]); v -= v.mean()
    out = []
    for w in (wd_deg, wd_deg + 180):
        M = 2*np.pi*(t - tpd)/P2d; E = M.copy()
        for _ in range(30): E = E - (E - ed*np.sin(E) - M)/(1 - ed*np.cos(E))
        nu = 2*np.arctan2(np.sqrt(1 + ed)*np.sin(E/2), np.sqrt(1 - ed)*np.cos(E/2))
        m = K3*(np.cos(nu + math.radians(w)) + ed*math.cos(math.radians(w))); m -= m.mean()
        out.append(float(np.sqrt(np.mean((v - m)**2))))
    return out, float(np.std(v))


if __name__ == '__main__' and '--branch' in sys.argv:
    setup()
    for tag in ('', '-dr4', '-dr4-flat', '-scan'):
        f = os.path.join(HERE, f'r3241-dr4orbit-fits{tag}.json')
        if not os.path.exists(f): continue
        print(f'\nWhich astrometric branch the fits r3241-dr4orbit-fits{tag}.json put the pair\'s velocity on '
              f'(rms km/s against DR4\'s orbit as a velocity curve, K3 11.05 km/s: published omega 331.85 / twin 151.85; model rms):')
        for s in json.load(open(f)):
            (a, b), sd = branch(s['x'], 11.05, P2D, E2D, 331.85, TPD)
            print(f"  P2 {s['x'][5]:6.1f} chi2 {s['chi2']:8.1f}: published {a:5.1f}  twin {b:5.1f}  (model swing rms {sd:.1f})")


if __name__ == '__main__' and '--forecast' in sys.argv:
    # every primary of 2026.0-2028.5 from the best fit with DR4's terms: time, |cos i| and model depths (third light 0)
    import r3241_model as M, pandas as pd
    setup(); best = json.load(open(os.path.join(HERE, 'r3241-dr4orbit-fits-dr4-flat.json')))[0]['x']
    t = thirdlight_epochs(); r1, r2, J, L3 = (float(t[k].iloc[0]) for k in ('r1', 'r2', 'J', 'L3'))
    a, b = float(t.ecosw.iloc[-1]), float(t.esinw.iloc[-1])
    n0, n1 = (int(round(((y - 2014.94)*365.25 - N.T00)/N.P0)) for y in (2026.0, 2028.5))
    keep = (N.TOB, N.KIND, N.ERR, N.EPT)
    tp = N.T00 + np.arange(n0, n1 + 1)*N.P0
    N.TOB, N.KIND, N.ERR, N.EPT = tp, np.array(['P']*len(tp)), np.ones(len(tp)), tp
    try: mt, mc, _ = N.model(best)
    finally: N.TOB, N.KIND, N.ERR, N.EPT = keep
    rows = [dict(cycle=int(n), btjd=round(float(m), 4), year=round(2014.94 + float(m)/365.25, 3), o_minus_c_min=round(float((m - p)*1440), 1),
                 cos_i=round(abs(float(c)), 4), primary_ppt=round(1e3*(1 - M.flux(np.array([0.0]), 'P', abs(c), a, b, r1, r2, J, L3, 1e-6)[0]), 1),
                 secondary_ppt=round(1e3*(1 - M.flux(np.array([0.0]), 'S', abs(c), a, b, r1, r2, J, L3, 1e-6)[0]), 1))
            for n, m, p, c in zip(range(n0, n1 + 1), mt, tp, mc)]
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r3241-dr4orbit-forecast.csv'), index=False)
    d = pd.DataFrame(rows)
    print(f'\nForecast from the best fit with DR4 terms (r3241-dr4orbit-forecast.csv, {len(d)} primaries 2026.0-2028.5, O - C against '
          f'P {N.P0} d, T0 {N.T00}): O - C {d.o_minus_c_min.min():+.0f} to {d.o_minus_c_min.max():+.0f} min; |cos i| {d.cos_i.iloc[0]:.4f} -> '
          f'{d.cos_i.iloc[-1]:.4f}; model primary {d.primary_ppt.iloc[0]:.0f} -> {d.primary_ppt.iloc[-1]:.0f} ppt (third light 0)')

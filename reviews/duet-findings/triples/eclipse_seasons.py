"""When the compact triples R2347, R3241 and R3244 eclipse, 1890-2100: their three-body solutions run back over the
era of the photographic plates and forward through this century.

Each solution (REBOUND, r2347_nbody.build with that system's masses) is integrated from its epoch (BTJD 2800) back to
1890 and forward to 2100 (IAS15), and every 20 d the pair's osculating orbit gives its inclination to the sky and
e, omega. A primary (secondary) eclipse happens when the separation projected at conjunction,
|cos i| (1 - e^2)/(1 + e sin omega) (with - for the secondary), is below r1 + r2 of the system's eclipse model:
R2347 0.0902 (r2347_model.py), R3241 0.0929 (r3241_model.py, third light 0), R3244 0.0993 (r3244_model.py).
Solutions: R2347, the slow-term fit (r2347-quad-pernight.json, best of 'free') and the 3-min-floor fit without the term
(r2347-nbody-asassn-floor.json); R3241, every fit with DR4's terms within 20 of the best in chi2
(r3241-dr4orbit-fits-dr4-flat.json); R3244, the joint fit of all sectors (r3244-joint-leaveout.json, '-1', M1 1.2) and 12 draws from the second half of
its posterior chain (r3244-posterior-chain.npz, each with its own M1 and r3244_posterior.m2).
Over a century the fourth body of R2347 (r2347_fourth.py) is left out; it changes the triple's orbit on a much longer
timescale than the 234-d star changes the pair's.
Run from the repository root:  python3 reviews/duet-findings/triples/eclipse_seasons.py > reviews/duet-findings/triples/eclipse-seasons-output.txt
Writes eclipse-seasons.csv (system, solution, year, cos_i, primary, secondary). Needs numpy, pandas, rebound."""
import os, sys, json, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0]]
import r2347_nbody as N

Y0, Y1, STEP = 1890.0, 2100.0, 20.0


def btjd(y): return (y - 2014.94)*365.25


def year(t): return 2014.94 + t/365.25


def track(x, m1, m2):
    N.M1, N.M2 = m1, m2
    out = []
    for direction in (-1, 1):
        sim = N.build(x)
        if sim is None: return None
        ts = np.arange(N.EP, btjd(Y0), -STEP) if direction < 0 else np.arange(N.EP + STEP, btjd(Y1), STEP)
        if direction < 0: sim.dt = -0.01
        for t in ts:
            sim.integrate(t, exact_finish_time=1)
            o = sim.particles[1].orbit(primary=sim.particles[0])
            out.append((t, math.cos(o.inc), o.e, o.omega))
    out.sort()
    return np.array(out)


def visible(tr, r12):
    t, ci, e, w = tr.T
    q = np.abs(ci)*(1 - e*e)
    return t, ci, q/(1 + e*np.sin(w)) < r12, q/(1 - e*np.sin(w)) < r12


def windows(t, v):
    out = []; on = None
    for k in range(len(t)):
        if v[k] and on is None: on = t[k]
        if not v[k] and on is not None: out.append((year(on), year(t[k - 1]))); on = None
    if on is not None: out.append((year(on), year(t[-1])))
    return out


def fmt(w):
    return ', '.join(f'{a:.1f}-{b:.1f}' for a, b in w) if w else 'none'


SYSTEMS = []
q = json.load(open(os.path.join(HERE, 'r2347-quad-pernight.json')))['free']
qb = min(q, key=lambda o: o['chi2'])
fl = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))
SYSTEMS.append(('R2347', 1.1, 1.3, 0.0902, [('slow-term fit', qb['p'][:12], qb['chi2'])] +
                [(f'3-min floor fit {k}', o['x'][:12], o['chi2']) for k, o in enumerate(fl)]))
f41 = json.load(open(os.path.join(HERE, 'r3241-dr4orbit-fits-dr4-flat.json'))); b41 = min(o['chi2'] for o in f41)
SYSTEMS.append(('R3241', 1.0, 0.8, 0.0929, [(f'DR4-terms fit {k}', o['x'][:12], o['chi2']) for k, o in enumerate(f41) if o['chi2'] < b41 + 20]))
import r3244_posterior as RP
jb = json.load(open(os.path.join(HERE, 'r3244-joint-leaveout.json')))['-1']
ch = np.load(os.path.join(HERE, 'r3244-posterior-chain.npz'))['chain']; ch = ch[ch.shape[0]//2:].reshape(-1, ch.shape[-1])
draws = ch[np.random.default_rng(3).choice(len(ch), 12, replace=False)]
SYSTEMS.append(('R3244', 1.2, RP.m2(1.2), 0.0993, [('joint fit (all sectors)', jb['x'][:12], jb['chi2'])] +
                [(f'posterior draw {k} (M1 {q[12]:.2f})', list(q[:12]), float('nan'), q[12], RP.m2(q[12])) for k, q in enumerate(draws)]))


def main():
    rows = []
    print(f'Eclipse seasons {Y0:.0f}-{Y1:.0f} (primary windows, then secondary; |cos i| range; sampled every {STEP:.0f} d)')
    for name, m1, m2, r12, sols in SYSTEMS:
        print(f'\n{name} (pair {m1} + {m2} Msun, r1 + r2 {r12}):')
        for sol in sols:
            lab, x, c = sol[:3]; mm1, mm2 = (sol[3], sol[4]) if len(sol) > 3 else (m1, m2)
            tr = track(x, mm1, mm2)
            if tr is None: print(f'  {lab}: did not build'); continue
            t, ci, vp, vs = visible(tr, r12)
            wp, ws = windows(t, vp), windows(t, vs)
            a = np.abs(ci); ys = [w[0] for w in wp if w[1] - w[0] > 1.0 and w[0] > Y0 + 1]
            print(f'  {lab} (chi2 {c:.1f}): |cos i| up to {a.max():.4f}; eclipsing {100*np.mean(vp | vs):.0f}% of the time'
                  + (f'; primary seasons begin {", ".join(f"{y:.0f}" for y in ys)}' if ys else ''))
            print(f'    primary   {fmt(wp)}')
            print(f'    secondary {fmt(ws)}')
            for k in range(0, len(t), 9):
                rows.append(dict(system=name, solution=lab, year=round(year(t[k]), 3), cos_i=round(float(ci[k]), 5),
                                 primary=bool(vp[k]), secondary=bool(vs[k])))
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'eclipse-seasons.csv'), index=False)


if __name__ == '__main__':
    main()

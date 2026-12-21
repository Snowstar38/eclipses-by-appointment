"""R3244: does the outer periastron angle the eclipse times choose (omega2 ~127 deg, neither Gaia DR4 branch) come from
one part of the timing baseline? r3244_dr4orbit.py's --dr4 --t14 fit (DR4's P2, e2, |cos i2|, periastron time and a1 as
Gaussian terms, omega2 free, the four durations fitted) rerun on subsets of the times:
  --drop 1,2         leave out the 30-min-cadence sector 1-2 times (any comma list of sector pairs' first sectors' members)
  --cube             the 22 full-frame-cube times of r3244_cube.py in place of the 19 QLP times (the 'used' rows)
  --jack             every sector pair left out in turn (cube times), omega2 and chi2 per subset
  --quad             (with --seed) one more free parameter: a quadratic term in the eclipse times, q (min) x (E/200)^2
                     with E the cycle count from BTJD 2865.007, the slow part of a distant fourth body's light travel or a
                     steady period change; the solutions above each seeded from their own json as well
  --seed             instead of the 84 flat starts, refine (500 evaluations) from the solutions already found on all 19 QLP
                     times: r3244-dr4orbit-fits-dr4-t14.json and the house's omega2-held runs on both Gaia branches
                     (reviews/2026-12-21-errata-flat-triples/r3244-omega2-{twin,published}.json), so a subset's fit starts
                     where the full set's minima are
Without --seed, the same 84 flat starts and evaluation counts as --t14. The output file is the seeded runs, from the
repository root:
  python3 reviews/duet-findings/triples/r3244_drop.py --seed > reviews/duet-findings/triples/r3244-drop-output.txt
  for d in 1,2 28,29 68,69 95,96; do python3 reviews/duet-findings/triples/r3244_drop.py --seed --drop $d >> reviews/duet-findings/triples/r3244-drop-output.txt; done
  python3 reviews/duet-findings/triples/r3244_drop.py --residuals >> reviews/duet-findings/triples/r3244-drop-output.txt
  python3 reviews/duet-findings/triples/r3244_drop.py --seed --quad >> reviews/duet-findings/triples/r3244-drop-output.txt
Writes r3244-drop-<tag>[-seed].json next to this script (about 4 min a run on four cores)."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SAVED = list(sys.argv); sys.argv = [sys.argv[0], '--dr4', '--t14']
import r3244_dr4orbit as D
sys.argv = SAVED
N = D.N
D.use_t14()
W2D, W2E = 1.433307, 11.029254
PAIRS = {1: (1, 2), 28: (28, 29), 68: (68, 69), 95: (95, 96)}
GRID = [((w2, inc2, om2), True) for w2 in range(0, 360, 60) for inc2 in (88.5, 91.5) for om2 in (-12, -8, -4, 0, 4, 8, 12)]
SECT_EDGES = [(0, 1400, 1), (2000, 2120, 28), (3100, 3220, 68), (3850, 3950, 95)]


def pair_of(t):
    for lo, hi, p in SECT_EDGES:
        if lo <= t < hi: return p
    return None


def set_times(cube, drop):
    if cube:
        c = pd.read_csv(os.path.join(HERE, 'r3244-cube-times.csv')); c = c[c.used == 1]
        t, err, kind = c.t_cube.values, np.hypot(c.err_min.values, 0.5)/1440, np.array(['P']*len(c))
    else:
        ev = pd.read_csv(os.path.join(HERE, 'r3244-model-events.csv')); ev = ev[ev.free == 1].sort_values('t_mid')
        t, err, kind = ev.t_mid.values, np.hypot(ev.t_err_min.values, 0.5)/1440, ev.kind.values
    keep = np.array([pair_of(x) not in drop for x in t])
    o = np.argsort(t[keep]); N.TOB, N.ERR, N.KIND = t[keep][o], err[keep][o], kind[keep][o]
    N.TPRED = N.TOB.copy()


def omega(x): return math.degrees(math.atan2(x[7], x[6])) % 360


def dev(w, ref): return (w - ref + 180) % 360 - 180


def seeds():
    xs = [f['x'] for f in json.load(open(os.path.join(HERE, 'r3244-dr4orbit-fits-dr4-t14.json')))]
    for b in ('twin', 'published'):
        f = os.path.join(HERE, '..', '..', '2026-12-21-errata-flat-triples', f'r3244-omega2-{b}.json')
        if os.path.exists(f): xs += [g['x'] for g in json.load(open(f))[:3]]
    return xs


QE = None


def quad_wrap():
    """make D.F take 13 parameters: the 12 of the three-body model and q, which moves the observed times by -q (E/200)^2 min"""
    global QE
    F12 = D.F
    def F13(p, dr4):
        tob = N.TOB
        N.TOB = tob - p[12]*((tob - N.T00)/N.P0/200.0)**2/1440
        try: return F12(list(p[:12]), dr4)
        finally: N.TOB = tob
    D.F = F13
    N.LO = list(N.LO[:12]) + [-200.0]; N.HI = list(N.HI[:12]) + [200.0]; N.XS = list(N.XS[:12]) + [5.0]


def run_seed(tag, cube, drop):
    set_times(cube, drop)
    xs = seeds()
    if '--quad' in sys.argv:
        for t2 in ('qlp-no1', 'qlp-no28', 'qlp-no68', 'qlp-no95'):
            f = os.path.join(HERE, f'r3244-drop-{t2}-seed.json')
            if os.path.exists(f): xs.append(min(json.load(open(f)), key=lambda g: g['chi2'])['x'])
        xs = [list(x[:12]) + [0.0] for x in xs]; quad_wrap(); tag += '-quad'
    with mp.Pool(os.cpu_count()) as pool: out = pool.map(D.refine, [(x, True) for x in xs])
    print(f'\n{tag} (seeded): {"cube" if cube else "QLP"} times, sector pairs left out {sorted(drop) or "none"}, {len(N.TOB)} times; '
          f'{len(xs)} starts from the all-times solutions (start omega2 {", ".join(f"{omega(x):.0f}" for x in xs)}), refined (500 evaluations):', flush=True)
    for x, c in sorted(out, key=lambda o: o[1]):
        w = omega(x); qs = ''
        if len(x) > 12:
            r = D.F(x, True); n = len(N.TOB)
            qs = f'  quadratic {x[12]:+.1f} min per (200 cycles)^2 (times {np.sum(np.array(r[:n])**2):.1f} for {n})'
            x = list(x[:12])
        print('  ' + D.summary(x, c, True) + f'  omega2 {w:.1f} (published {dev(w, W2D)/W2E:+.1f} sigma, twin {dev(w, W2D + 180)/W2E:+.1f} sigma)' + qs, flush=True)
    json.dump([dict(x=x, chi2=c, omega2=omega(x)) for x, c in out], open(os.path.join(HERE, f'r3244-drop-{tag}-seed.json'), 'w'))


def run(tag, cube, drop):
    if '--seed' in sys.argv: return run_seed(tag, cube, drop)
    set_times(cube, drop)
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(D.job, GRID)
    res = [r for r in res if r[1] is not None and r[2] < 1e7]; res.sort(key=lambda r: r[2])
    top, seen = [], []
    for s, x, c in res:
        key = (round(x[5]/5), round(x[11]/20), x[10] > 90)
        if key not in seen: seen.append(key); top.append(x)
        if len(top) == 4: break
    with mp.Pool(os.cpu_count()) as pool: out = pool.map(D.refine, [(x, True) for x in top])
    out.sort(key=lambda o: o[1])
    print(f'\n{tag}: {"cube" if cube else "QLP"} times, sector pairs left out {sorted(drop) or "none"}, {len(N.TOB)} times; '
          f'{len(res)} of {len(GRID)} starts converged; four best distinct refined (500 evaluations):', flush=True)
    for x, c in out:
        w = omega(x)
        print('  ' + D.summary(x, c, True) + f'  omega2 {w:.1f} (published {dev(w, W2D)/W2E:+.1f} sigma, twin {dev(w, W2D + 180)/W2E:+.1f} sigma)', flush=True)
    json.dump([dict(x=x, chi2=c, omega2=omega(x)) for x, c in out], open(os.path.join(HERE, f'r3244-drop-{tag}.json'), 'w'))
    return out


def residuals():
    """each seeded leave-one-pair-out solution's residuals on all 19 QLP times, against DR4's outer periastra"""
    set_times(False, set()); tp = D.TPD + D.P2D*np.arange(0, 25)
    print('\nResiduals (min) of each leave-one-pair-out best solution on all 19 QLP times; days from the nearest DR4 periastron (BTJD 945.09 + 142.079 n):')
    sols = {}
    for tag in ('qlp-no1', 'qlp-no28', 'qlp-no68', 'qlp-no95'):
        f = os.path.join(HERE, f'r3244-drop-{tag}-seed.json')
        if os.path.exists(f): sols[tag] = min(json.load(open(f)), key=lambda g: g['chi2'])['x']
    R = {k: (N.TOB - N.model(x)[0])*1440 for k, x in sols.items()}
    print('     BTJD   pair  peri(d)  ' + '  '.join(f'{k:>9s}' for k in R))
    for j, t in enumerate(N.TOB):
        k = np.argmin(np.abs(tp - t))
        print(f'  {t:9.3f}  {pair_of(t):3d}  {t - tp[k]:+6.1f}   ' + '  '.join(f'{R[q][j]:+9.1f}' for q in R))


if __name__ == '__main__' and '--residuals' in sys.argv:
    residuals(); sys.exit()
if __name__ == '__main__':
    cube = '--cube' in sys.argv
    if '--jack' in sys.argv:
        run('cube-all', True, set())
        for p in PAIRS: run(f'cube-no{p}', True, {p})
    else:
        drop = set(int(v) for v in sys.argv[sys.argv.index('--drop') + 1].split(',')) if '--drop' in sys.argv else set()
        drop = {p for p in PAIRS if any(s in drop for s in PAIRS[p])}
        run(('cube' if cube else 'qlp') + ('-no' + '-'.join(str(p) for p in sorted(drop)) if drop else '-all'), cube, drop)

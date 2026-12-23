"""Inclination-driven (von Zeipel-Lidov-Kozai) eccentricity cycles in the tilted compact-triple solutions, with the
short-range forces that can quench them.

The tilted solutions (R2916's 86-deg and its lower-mutual alternatives; R2502's capped refits, r2502-nbody-capped.json, and uncapped fits) are rebuilt with their own
scripts' build() (as compact_stability.py does) and integrated with rebound IAS15 for YEARS (default 300), three ways:
  newton   point masses only;
  gr       plus general relativity (REBOUNDx gr_full);
  gr+tide  plus the conservative tidal bulges of both inner stars (REBOUNDx tides_constant_time_lag, time lag 0),
           Love number K2 (default 0.03, about twice a main-sequence apsidal constant; K2=0.1 env for a stiff upper case).
Star radii: R2916 from the fitted rho = (R1 + R2)/a1, split equally; R2502 from r2502_nbody.py's R12 = (R1 + R2)/a1,
split 0.6/0.4. Reported: the inner pair's e1 range, the first time its periastron a1(1 - e1) falls below R1 + R2
(contact), and the mutual inclination range.  A pair whose fitted solution drives it to contact within centuries cannot
have been in that configuration for long: the fitted state is then either short-lived or the wrong solution.

Run from the repository root:  python3 reviews/duet-findings/triples/compact_zlk.py > reviews/duet-findings/triples/compact-zlk-output.txt
Writes compact-zlk.csv next to this script."""
import os, sys, math, json, csv, importlib
import numpy as np, rebound, reboundx
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.chdir(os.path.abspath(os.path.join(HERE, '..', '..', '..')))
YEARS = float(os.environ.get('YEARS', 300)); K2 = float(os.environ.get('K2', 0.03)); C = 173.1446326846693
J = lambda f: json.load(open(os.path.join(HERE, f)))


def solutions():
    argv = sys.argv; sys.argv = ['x']
    N = importlib.import_module('r2916_nbody'); sys.argv = argv
    t = J('r2916-nbody-trap.json'); out = []
    def r2916(lab, x, free, branch, i2=None):
        if i2 is not None: N.I2 = math.radians(i2)
        sim = N.build(x, free, branch); a1 = sim.particles[1].orbit(primary=sim.particles[0]).a; rho = x[5]
        out.append((lab, sim, (rho*a1/2, rho*a1/2)))
    I2_0 = N.I2
    r2916('R2916 trapezoid fit (DR4 outer held)', t['x'], t['free_outer'], t['branch'])
    f = J('r2916-flat.json')
    for k in ('best', 'x86'):
        r2916(f'R2916 r2916-flat.json {k} (i2 free)', f[k]['x'][:-1], True, f[k]['branch'], f[k]['x'][-1])
    for fn in ('r2916-flat-hold.json', 'r2916-flat-hold2.json', 'r2916-flat-rho.json'):
        d = J(fn); e = d.get('best', d) if isinstance(d, dict) else d[0]
        if isinstance(e, dict) and 'x' in e:
            x = e['x']; r2916(f'R2916 {fn}', x[:-1] if len(x) == 11 else x, len(x) >= 10, e.get('branch', 0), x[-1] if len(x) == 11 else None)
    N.I2 = I2_0
    M = importlib.import_module('r2347_nbody'); M.M1, M.M2 = 1.4, 0.9; R12 = 0.1282
    sets = [(f"r2502-nbody-capped.json, {r['label']} (chi2 {r['chi2']:.0f})", r['x']) for r in J('r2502-nbody-capped.json')['refined']]
    sets += [(f"r2502-nbody-fits.json #{k} (uncapped, chi2 {r['chi2']:.0f})", r['x']) for k, r in enumerate(J('r2502-nbody-fits.json')[:4])]
    for lab, x in sets:
        sim = M.build(x); a1 = sim.particles[1].orbit(primary=sim.particles[0]).a
        out.append((f'R2502 {lab}', sim, (0.6*R12*a1, 0.4*R12*a1)))
    return out


def imut(s):
    ps = s.particles; o1 = ps[1].orbit(primary=ps[0]); o2 = ps[2].orbit(primary=s.com(first=0, last=2))
    h1 = np.array([o1.hvec.x, o1.hvec.y, o1.hvec.z]); h2 = np.array([o2.hvec.x, o2.hvec.y, o2.hvec.z])
    return o1, o2, math.degrees(math.acos(np.clip(h1 @ h2/np.linalg.norm(h1)/np.linalg.norm(h2), -1, 1)))


def run(sim, radii, mode):
    s = rebound.Simulation(); s.G = sim.G
    for p in sim.particles[:3]: s.add(p.copy())
    s.particles[0].r, s.particles[1].r = radii; s.move_to_com(); s.integrator = 'ias15'; t0 = s.t
    if mode != 'newton':
        rx = reboundx.Extras(s); g = rx.load_force('gr_full'); rx.add_force(g); g.params['c'] = C
        if mode == 'gr+tide':
            td = rx.load_force('tides_constant_time_lag'); rx.add_force(td)
            for p in s.particles[:2]: p.params['tctl_k2'] = K2; p.params['tctl_tau'] = 0.0
    e1s, ims, tcon = [], [], None; P2 = imut(s)[1].P
    for t in t0 + np.arange(1, int(YEARS*365.25/(P2/8)) + 1)*(P2/8):
        s.integrate(t, exact_finish_time=0); o1, o2, im = imut(s); e1s.append(o1.e); ims.append(im)
        if tcon is None and o1.a*(1 - o1.e) < sum(radii): tcon = (s.t - t0)/365.25; break
    return dict(e1_min=min(e1s), e1_max=max(e1s), contact_yr=tcon, imut_min=min(ims), imut_max=max(ims))


if __name__ == '__main__':
    rows = []
    for lab, sim, radii in solutions():
        o1, o2, im = imut(sim)
        tz = (o2.P**2/o1.P)*((sim.particles[0].m + sim.particles[1].m + sim.particles[2].m)/sim.particles[2].m)*(1 - o2.e**2)**1.5/365.25
        print(f'{lab}: P1 {o1.P:.3f} d e1 {o1.e:.3f}, P2 {o2.P:.1f} d e2 {o2.e:.3f}, m3 {sim.particles[2].m:.2f}, i_mut {im:.1f} deg; '
              f'(R1 + R2)/a1 {sum(radii)/o1.a:.3f} (contact at e1 > {1 - sum(radii)/o1.a:.3f}); ZLK time scale ~{tz:.0f} yr', flush=True)
        for mode in ('newton', 'gr', 'gr+tide'):
            r = run(sim, radii, mode); r.update(solution=lab, mode=mode, K2=K2 if mode == 'gr+tide' else '', i_mut0=im, P1=o1.P, e1_0=o1.e,
                                                P2=o2.P, e2=o2.e, m3=sim.particles[2].m, years=YEARS)
            rows.append(r)
            c = f"contact after {r['contact_yr']:.1f} yr" if r['contact_yr'] is not None else f'no contact in {YEARS:.0f} yr'
            print(f"  {mode:8s} e1 {r['e1_min']:.3f}-{r['e1_max']:.3f}, i_mut {r['imut_min']:.1f}-{r['imut_max']:.1f} deg, {c}", flush=True)
    with open(os.path.join(HERE, 'compact-zlk.csv' if K2 == 0.03 else f'compact-zlk-k2-{K2:g}.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['solution', 'mode', 'K2', 'P1', 'e1_0', 'P2', 'e2', 'm3', 'i_mut0', 'years', 'e1_min', 'e1_max',
                                          'imut_min', 'imut_max', 'contact_yr']); w.writeheader()
        for r in rows: w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})

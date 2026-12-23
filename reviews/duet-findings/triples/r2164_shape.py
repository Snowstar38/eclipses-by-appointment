"""R2164 (TIC 97712001): compact_shape.py's eclipse-duration test of the mutual inclination, on R2164's own per-eclipse
durations (r2164-events.csv, QLP trapezoids, sectors 33-87; sector 6's 30-min frames smear T14 and are left out).
R2164's pair turns its periastron once in 14 years, which lengthens one eclipse and shortens the other, so the series used
is each sector's half-sum of the mean primary and mean secondary T14 (e sin w drops out to first order); its error is from
the events' scatter about each sector's means (0.02 h where a kind has one event). The three-body solution is
r2164-nbody-best.json (pair 2.0 Msun at q 0.668, held as in r2164_nbody.py), integrated with the outer orbit's normal at
mutual inclination j from the pair's and at 36 azimuths about it, the epoch's own inclination fitted, for radius sums
1.15 and 1.4 times the main-sequence sum (the main-sequence sum itself is too small for the 5.5-h eclipses at a = 17 Rsun).
Run from the repository root:  python3 reviews/duet-findings/triples/r2164_shape.py > reviews/duet-findings/triples/r2164-shape-output.txt"""
import os, sys, math, json, csv, types
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.stats import chi2 as CHI2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import compact_shape as CS   # noqa: E402
B = json.load(open(os.path.join(HERE, 'r2164-nbody-best.json'))); q = B['q']
E = types.SimpleNamespace(G=2.959122082855911e-4, M1=2.0/(1 + q), M2=2.0*q/(1 + q), EP=2500.0)
X = B['p']
JS = (0.0, 0.05, 0.1, 0.15, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0)


def series():
    ev = list(csv.DictReader(open(os.path.join(HERE, 'r2164-events.csv'))))
    out = []
    for s in sorted({int(e['sector']) for e in ev}):
        if s == 6: continue
        m, er, tt = {}, {}, []
        for k in 'PS':
            g = [float(e['T14_h']) for e in ev if int(e['sector']) == s and e['kind'] == k]
            tt += [float(e['t_mid']) for e in ev if int(e['sector']) == s and e['kind'] == k]
            m[k] = np.mean(g); er[k] = max(0.01, np.std(g, ddof=1)/math.sqrt(len(g))) if len(g) > 1 else 0.02
        out.append(dict(sector=s, t=float(np.mean(tt)), TP=m['P'], TS=m['S'], T14=(m['P'] + m['S'])/2,
                        eT=0.5*math.hypot(er['P'], er['S'])))
        print(f"  s{s} (BTJD {np.mean(tt):.1f}): primary {m['P']:.3f} +- {er['P']:.3f} h, secondary {m['S']:.3f} +- {er['S']:.3f} h, "
              f"half-sum {(m['P'] + m['S'])/2:.3f} +- {out[-1]['eT']:.3f} h")
    return out


def one(a):
    i1, j, psi, times = a
    n1 = np.array([0.0, -math.sin(i1), math.cos(i1)]); e1 = np.array([1.0, 0.0, 0.0]); e2 = np.cross(n1, e1)
    jr, pr = math.radians(j), math.radians(psi)
    n2 = math.cos(jr)*n1 + math.sin(jr)*(math.cos(pr)*e1 + math.sin(pr)*e2)
    sim, i2 = CS.build(E, X, i1, n2); c = []
    for t in times:
        sim.integrate(t, exact_finish_time=1); c.append(CS.cos_i(sim))
    return j, psi, c


def main():
    print("R2164 eclipse durations by sector (QLP per-eclipse trapezoids, r2164-events.csv)")
    meas = series()
    T = np.array([o['T14'] for o in meas]); eT = np.array([o['eT'] for o in meas]); w = 1/eT**2; Tm = (w*T).sum()/w.sum()
    tt = np.array([o['t'] for o in meas]); A = np.vstack([np.ones_like(tt), (tt - tt.mean())/365.25]).T
    cv = np.linalg.inv(A.T @ (A*w[:, None])); sl = cv @ A.T @ (w*T)
    flat = float((((T - Tm)/eT)**2).sum()); dof = len(T) - 1
    print(f"  half-sum weighted mean {Tm:.3f} h, chi2 {flat:.1f} for {dof} about it; line {sl[1]*60:+.2f} +- {math.sqrt(cv[1, 1])*60:.2f} min/yr "
          f"over {(tt.max() - tt.min())/365.25:.1f} yr")
    P1 = X[0]; a_rs = ((E.M1 + E.M2)*(P1/365.25)**2)**(1/3)*215.032; RS0 = E.M1**0.8 + E.M2**0.8
    sc = max(1.0, flat/dof); res = {}
    import multiprocessing as mp
    for RS in (1.15*RS0, 1.4*RS0):
        T0 = P1*24/math.pi*math.asin(min(1.0, RS/a_rs))
        if T0 <= T.max(): print(f"  R1+R2 {RS:.2f}: central T14 {T0:.2f} h too short"); continue
        b0 = math.sqrt(1 - (Tm/T0)**2); i1 = math.acos(b0*RS/a_rs)
        jobs = [(i1, j, psi, list(tt)) for j in JS for psi in (CS.PSI if j > 0 else [0])]
        with mp.Pool(4) as pool: sims = pool.map(one, jobs)
        rows = []
        for j, psi, c in sims:
            c = np.array(c)
            def chi(d):
                b = np.abs(c - c[0] + d)*a_rs/RS
                pred = np.where(b < 1, T0*np.sqrt(np.clip(1 - b*b, 0, 1)), 0.0); return float((((pred - T)/eT)**2).sum())
            dg = np.linspace(-1.2*RS/a_rs, 1.2*RS/a_rs, 241); cg = np.array([chi(d) for d in dg]); st = dg[1] - dg[0]; best = float(cg.min())
            for k in np.argsort(cg)[:4]:
                best = min(best, float(minimize_scalar(chi, bounds=(dg[k] - st, dg[k] + st), method='bounded', options=dict(xatol=1e-8)).fun))
            rows.append(dict(j=j, psi=psi, chi2=best, p=float(CHI2.sf(best, dof)), p_scaled=float(CHI2.sf(best/sc, dof)), dcos=float(c.max() - c.min())))
        print(f"  R1+R2 {RS:.2f} Rsun (central T14 {T0:.2f} h; pair i {math.degrees(i1):.2f} deg, b {b0:.2f}); a = {a_rs:.1f} Rsun; "
              f"errors scaled by sqrt({sc:.2f}) for the 'scaled' share:")
        for j in JS:
            g = [r for r in rows if r['j'] == j]
            print(f"    j {j:5.2f}: min chi2 {min(r['chi2'] for r in g):7.1f}, median {np.median([r['chi2'] for r in g]):9.1f}; cos i range "
                  f"{np.median([r['dcos'] for r in g]):.4f}; share of phases allowed {sum(r['p'] > 0.0027 for r in g)}/{len(g)}, "
                  f"scaled {sum(r['p_scaled'] > 0.0027 for r in g)}/{len(g)}")
        res[f'{RS:.2f}'] = rows
    json.dump(CS.rnd(dict(measured=meas, model=res)), open(os.path.join(HERE, 'r2164-shape.json'), 'w'), separators=(',', ':'))


if __name__ == '__main__':
    main()

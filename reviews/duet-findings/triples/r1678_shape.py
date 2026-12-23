"""R1678 (TIC 297650480, 9.338 d): does its eclipse duration allow the mutual inclination near 20 deg that the leading-order
dynamical timing term suggests (triples/r1678_dynamical.py, |B|/A = 0.11)?  compact_shape.py's test, for a row with no
three-body solution of its own.
  measure  each TESS sector's 3x3 full-frame cube light curve (sectors 18, 19, 25, 52, 58, 59, 79, 86; compact_events.get_lc,
           cached), a window about each eclipse's QLP time (triples/orbital-timing-events.csv; sector 25 from
           r1678-ffi-times.csv), divided by a line outside it; one trapezoid per sector and kind, integrated over each
           sector's frame time (30 min in 18-25, 10 min in 52, 200 s after), errors inflated by the 1-h binned scatter.
           Each sector's duration is the equal-weight mean of its primary and secondary T14, each divided by that kind's
           own mean over the sectors (so a change of e sin w drops out to first order).
  model    a pair of 1.1 + 0.9 Msun on 9.338 d (circular) and a third star on Gaia's outer orbit (P2 220.2 d, e2 0.19) at
           the lightest mass the timing allows (m3/M123 0.42, so 1.45 Msun; a heavier one turns the pair faster), integrated
           by rebound with the outer orbit's normal at mutual inclination j and 36 azimuths about the pair's (the phase of
           the precession cycle), the epoch's own inclination fitted, for radius sums 2.0 and 2.5 Rsun; chi2 of the
           duration series for each j, and the share of phases with p > 0.0027 (also with errors scaled until a constant fits).
Run from the repository root (network for cubes not cached):  python3 reviews/duet-findings/triples/r1678_shape.py > reviews/duet-findings/triples/r1678-shape-output.txt"""
import os, sys, math, json, types
import numpy as np, pandas as pd
from scipy.optimize import least_squares, minimize_scalar
from scipy.stats import chi2 as CHI2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import compact_shape as CS   # noqa: E402
CE = CS.CE
RA, DEC, P1 = 43.7109167, 68.2595556, 9.338199
SECTORS = [18, 19, 25, 52, 58, 59, 79, 86]
E = types.SimpleNamespace(G=2.959122082855911e-4, M1=1.1, M2=0.9, EP=1800.0)
M3 = 0.42/0.58*(E.M1 + E.M2)
X = [P1, 0.0, 0.0, 0.0, 220.2, math.sqrt(0.19), 0.0, 0.0, math.log10(M3)]
JS = (0.0, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0)


def trap_exp(x, d, T, ti, texp):
    """trapezoid averaged over a frame of length texp (days)"""
    k = np.linspace(-0.5, 0.5, 9)*texp
    return np.mean([CS.trap(x + o, 0.0, d, T, ti) for o in k], axis=0)


def events():
    ev = pd.read_csv(os.path.join(HERE, 'orbital-timing-events.csv')); ev = ev[ev.review_id == 'R1678']
    out = [(int(r.sector), r.kind, float(r.btjd)) for r in ev.itertuples()]
    ff = pd.read_csv(os.path.join(HERE, 'r1678-ffi-times.csv'))
    out += [(int(r.sector), r.kind, float(r.btjd)) for r in ff.itertuples() if int(r.sector) == 25]
    return out


def measure():
    CE.RA, CE.DEC = RA, DEC
    ev = events(); res = {}
    for s in SECTORS:
        r = CE.get_lc('R1678', s)
        if r is None: print(f'  s{s}: not on a cube'); continue
        t, f, cam, ccd = r; texp = float(np.median(np.diff(t)))
        for kind in ('pri', 'sec'):
            g = []
            for (ss, k, c) in ev:
                if ss != s or k != kind: continue
                m = np.abs(t - c) < 0.6; x, y = t[m] - c, f[m]; o = np.abs(x) > 0.22
                if (x[o] < 0).sum() < 4 or (x[o] > 0).sum() < 4 or (np.abs(x) < 0.08).sum() < 3: continue
                k1 = np.polyfit(x[o], y[o], 1); g.append((x, y/np.polyval(k1, x)))
            if not g: continue
            x = np.concatenate([a for a, _ in g]); y = np.concatenate([b for _, b in g])
            rr = least_squares(lambda p: trap_exp(x, *p, texp) - y, [0.08 if kind == 'pri' else 0.04, 0.2, 0.06],
                               bounds=([0, 0.05, 0.005], [0.5, 0.4, 0.2]))
            rms = np.std(rr.fun); cov = np.linalg.pinv(rr.jac.T @ rr.jac)*rms**2
            nb = max(2, int(round(1/24/texp))); bs, n0 = [], 0
            for a, _ in g:
                q = rr.fun[n0:n0 + len(a)][np.argsort(a)]; n0 += len(a); kk = len(q)//nb
                if kk: bs.append(q[:kk*nb].reshape(kk, nb).mean(1))
            beta = max(1.0, np.std(np.concatenate(bs))*math.sqrt(nb)/rms) if bs and nb > 1 else 1.0
            e_ = np.sqrt(np.diag(cov))*beta
            res[(s, kind)] = dict(t=float(np.mean([c for (ss, k, c) in ev if ss == s and k == kind])), T14=rr.x[1]*24, eT=e_[1]*24,
                                  depth=rr.x[0], n=len(g), texp=texp*1440)
            print(f"  s{s} {kind} ({len(g)} eclipses, camera {cam}, {texp*1440:.1f}-min frames, beta {beta:.2f}): depth {rr.x[0]*1e3:.1f} ppt, "
                  f"T14 {rr.x[1]*24:.3f} +- {e_[1]*24:.3f} h, ingress {rr.x[2]*24:.2f} h", flush=True)
    return res


def one(a):
    i1, j, psi, times = a
    n1 = np.array([0.0, -math.sin(i1), math.cos(i1)]); e1 = np.array([1.0, 0.0, 0.0]); e2 = np.cross(n1, e1)
    jr, pr = math.radians(j), math.radians(psi)
    n2 = math.cos(jr)*n1 + math.sin(jr)*(math.cos(pr)*e1 + math.sin(pr)*e2)
    sim, _ = CS.build(E, X, i1, n2); c = []
    for t in times:
        sim.integrate(t, exact_finish_time=1); c.append(CS.cos_i(sim))
    return j, psi, c


def main():
    print("R1678 eclipse durations by sector (cube trapezoids at QLP eclipse times, frame time modelled)")
    res = measure()
    Tm = {}
    for k in ('pri', 'sec'):
        v = [(o['T14'], o['eT']) for (s, kk), o in res.items() if kk == k]; w = np.array([1/e**2 for _, e in v])
        Tm[k] = float((w*np.array([t for t, _ in v])).sum()/w.sum())
    rows = []
    for s in SECTORS:
        a, b = res.get((s, 'pri')), res.get((s, 'sec'))
        if a is None or b is None: continue
        r = 0.5*(a['T14']/Tm['pri'] + b['T14']/Tm['sec']); er = 0.5*math.hypot(a['eT']/Tm['pri'], b['eT']/Tm['sec'])
        rows.append(dict(sector=s, t=0.5*(a['t'] + b['t']), T14=r*Tm['pri'], eT=er*Tm['pri']))
        print(f"  s{s}: combined {r*Tm['pri']:.3f} +- {er*Tm['pri']:.3f} h (primary scale)")
    T = np.array([o['T14'] for o in rows]); eT = np.array([o['eT'] for o in rows]); w = 1/eT**2; tt = np.array([o['t'] for o in rows])
    Tw = (w*T).sum()/w.sum(); flat = float((((T - Tw)/eT)**2).sum()); dof = len(T) - 1; sc = max(1.0, flat/dof)
    A = np.vstack([np.ones_like(tt), (tt - tt.mean())/365.25]).T; cv = np.linalg.inv(A.T @ (A*w[:, None])); sl = cv @ A.T @ (w*T)
    print(f"  combined: chi2 {flat:.1f} for {dof} about one value ({Tw:.3f} h); line {sl[1]*60:+.2f} +- {math.sqrt(cv[1, 1])*60:.2f} min/yr "
          f"over {(tt.max() - tt.min())/365.25:.1f} yr")
    a_rs = ((E.M1 + E.M2)*(P1/365.25)**2)**(1/3)*215.032; out = {}
    import multiprocessing as mp
    for RS in (2.0, 2.5):
        T0 = P1*24/math.pi*math.asin(min(1.0, RS/a_rs))
        if T0 <= T.max(): print(f"  R1+R2 {RS}: central T14 {T0:.2f} h too short"); continue
        b0 = math.sqrt(1 - (Tw/T0)**2); i1 = math.acos(b0*RS/a_rs)
        jobs = [(i1, j, psi, list(tt)) for j in JS for psi in (CS.PSI if j > 0 else [0])]
        with mp.Pool(4) as pool: sims = pool.map(one, jobs)
        rr = []
        for j, psi, c in sims:
            c = np.array(c)
            def chi(d):
                b = np.abs(c - c[0] + d)*a_rs/RS
                pred = np.where(b < 1, T0*np.sqrt(np.clip(1 - b*b, 0, 1)), 0.0); return float((((pred - T)/eT)**2).sum())
            dg = np.linspace(-1.2*RS/a_rs, 1.2*RS/a_rs, 241); cg = np.array([chi(d) for d in dg]); st = dg[1] - dg[0]; best = float(cg.min())
            for k in np.argsort(cg)[:4]:
                best = min(best, float(minimize_scalar(chi, bounds=(dg[k] - st, dg[k] + st), method='bounded', options=dict(xatol=1e-8)).fun))
            rr.append(dict(j=j, psi=psi, chi2=best, p=float(CHI2.sf(best, dof)), p_scaled=float(CHI2.sf(best/sc, dof)), dcos=float(c.max() - c.min())))
        print(f"  R1+R2 {RS} Rsun (central T14 {T0:.2f} h; pair i {math.degrees(i1):.2f} deg, b {b0:.2f}); a = {a_rs:.1f} Rsun; m3 {M3:.2f} Msun; "
              f"errors scaled by sqrt({sc:.2f}) for the 'scaled' share:")
        for j in JS:
            g = [r for r in rr if r['j'] == j]
            print(f"    j {j:5.2f}: min chi2 {min(r['chi2'] for r in g):8.1f}, median {np.median([r['chi2'] for r in g]):9.1f}; cos i range "
                  f"{np.median([r['dcos'] for r in g]):.4f}; share of phases allowed {sum(r['p'] > 0.0027 for r in g)}/{len(g)}, "
                  f"scaled {sum(r['p_scaled'] > 0.0027 for r in g)}/{len(g)}")
        out[str(RS)] = rr
    json.dump(CS.rnd(dict(measured={f'{k[0]}_{k[1]}': v for k, v in res.items()}, combined=rows, model=out)),
              open(os.path.join(HERE, 'r1678-shape.json'), 'w'), separators=(',', ':'))


if __name__ == '__main__':
    main()

"""Compact triples: how far can the pair's orbit be tilted against the outer orbit, given that its eclipse duration is
measured in several TESS years?  A pair tilted by j against its outer orbit precesses about the system's total angular
momentum (a few to a few tens of years at these outer periods), so its sky inclination, and with it the eclipse duration,
changes unless j is small or the pair happens to sit at a turning point of that cycle.
  measure  each sector's 3x3 full-frame cube light curve (timing/compact_events.get_lc; cached in timing/cube-lc-cache/), a
           window of +-HW d about each eclipse's own time from timing/<row>-events.csv (r1155-events.csv for R1155),
           divided by a line through |dt| > OUT; one trapezoid (depth, T14, ingress) per sector; the error from the residual rms and
           the Jacobian, inflated by beta (1-h binned against unbinned residual rms, at least 1). T14 does not depend on
           the aperture's dilution.
  model    the row's three-body solution (BEST below) integrated by rebound with the outer orbit's normal placed at mutual
           inclination j from the pair's, at azimuth psi about it (every 10 deg: the phase of the precession cycle), the
           pair's sky inclination read at each sector's middle; the primary's T14 for a circular pair of radius sum RS
           (two values about the main-sequence sum for the row's masses, the larger 1.25x; a sum too small to make the
           longest measured T14 is skipped), with a free constant added to cos i (the epoch's own inclination) fitted;
           the combined T14 series' chi2 against the measured one. For each j: the share of psi whose chi2 has p > 0.0027, and the
           same share weighted by how well the outer orbit's sky inclination matches Gaia DR4's (|i2 - 90| against
           |i_DR4 - 90|, Gaussian, since the two inclination conventions need not share a sign).
Both eclipse kinds are measured; the model fits each sector's T14 as the weighted mean, over the two kinds, of T14
divided by that kind's own mean over the sectors (so the secondary's different chord drops out), times the primary's mean.
Rows: R1155 (check against r1155_shape.py), R1485, R2102, R2260.
Run from the repository root (network for cubes not cached):  python3 reviews/duet-findings/triples/compact_shape.py R1485 [R2102 ...] > reviews/duet-findings/triples/compact-shape-output.txt
Writes compact-shape.json next to this script."""
import os, sys, math, json, csv
import numpy as np
from scipy.optimize import least_squares, minimize_scalar
from scipy.stats import chi2 as CHI2
HERE = os.path.dirname(os.path.abspath(__file__)); TIM = os.path.join(HERE, '..', 'timing')
sys.path.insert(0, HERE); sys.path.insert(0, TIM)
argv = sys.argv; sys.argv = [argv[0]]
import compact_events as CE   # noqa: E402
sys.argv = argv
trap = CE.trap
CE.CFG.setdefault('R1155', (204.558574, -56.118821, 15.743439, [65, 99, 100, 101, 102]))
BEST = {   # (json, key, how to pick, Gaia DR4 outer inclination and error)
    'R1155': ('r1155-gaia.json', '1.0_1.0', None, 90.9, 1.3),
    'R1485': ('r1485-dr4-free.json', 'free', 'min', 91.1, 6.1),
    'R2102': ('r2102-dr4-joint.json', 'joint', 'min', 99.3, 6.3),
    'R2260': ('r2260-dr4-fixed.json', 'fixed', '0|pair|free m3', 93.4, 1.9),
}
HW, OUT = 0.45, 0.17
JS = (0.0, 0.05, 0.1, 0.15, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 20.0, 30.0)
PSI = np.arange(0, 360, 10)


def rnd(o):
    """floats to 5 significant figures, for a compact json"""
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [rnd(v) for v in o]
    if isinstance(o, (float, np.floating)): return float(f'{float(o):.5g}')
    if isinstance(o, np.integer): return int(o)
    return o


def measure(row, kind):
    ra, dec, P, sectors = CE.CFG[row]
    CE.RA, CE.DEC = ra, dec
    evf = os.path.join(TIM, f'{row.lower()}-events.csv')
    ev = [e for e in csv.DictReader(open(evf)) if e['kind'] == kind]
    out = []
    for s in sorted({int(e['sector']) for e in ev}):
        r = CE.get_lc(row, s)
        if r is None: continue
        t, f, cam, ccd = r; g = []
        for e in ev:
            if int(e['sector']) != s: continue
            c = float(e['btjd']); m = np.abs(t - c) < HW
            x, y = t[m] - c, f[m]; o = np.abs(x) > OUT
            if (x[o] < 0).sum() < 10 or (x[o] > 0).sum() < 10 or (np.abs(x) < 0.12).sum() < 15: continue
            k = np.polyfit(x[o], y[o], 1); g.append((x, y/np.polyval(k, x)))
        if not g: continue
        x = np.concatenate([a for a, _ in g]); y = np.concatenate([b for _, b in g])
        d0 = float(e['depth'])
        rr = least_squares(lambda p: trap(x, 0.0, *p) - y, [d0, 0.2, 0.06])
        rms = np.std(rr.fun); cov = np.linalg.inv(rr.jac.T @ rr.jac)*rms**2
        dt = np.median(np.concatenate([np.diff(a) for a, _ in g]))*1440; nb = max(2, int(round(60/dt))); bs, n0 = [], 0
        for a, _ in g:
            q = rr.fun[n0:n0 + len(a)][np.argsort(a)]; n0 += len(a); kk = len(q)//nb
            if kk: bs.append(q[:kk*nb].reshape(kk, nb).mean(1))
        beta = max(1.0, np.std(np.concatenate(bs))*math.sqrt(nb)/rms) if bs else 1.0
        e_ = np.sqrt(np.diag(cov))*beta
        mid = float(np.mean([float(e['btjd']) for e in ev if int(e['sector']) == s]))
        out.append(dict(sector=s, cam=cam, ccd=ccd, n=len(g), t=mid, depth=rr.x[0], ed=e_[0], T14=rr.x[1]*24, eT=e_[1]*24,
                        tin=rr.x[2]*24, ein=e_[2]*24, beta=beta))
        print(f"  s{s} ({len(g)} {'primaries' if kind == 'pri' else 'secondaries'}, camera {cam} CCD {ccd}, BTJD {mid:.1f}, beta {beta:.2f}): depth {rr.x[0]*1e3:.1f} +- {e_[0]*1e3:.1f} ppt, "
              f"T14 {rr.x[1]*24:.3f} +- {e_[1]*24:.3f} h, ingress {rr.x[2]*24:.2f} +- {e_[2]*24:.2f} h", flush=True)
    T = np.array([o['T14'] for o in out]); eT = np.array([o['eT'] for o in out]); w = 1/eT**2
    m = (w*T).sum()/w.sum(); c2 = ((T - m)**2*w).sum()
    tt = np.array([o['t'] for o in out]); A = np.vstack([np.ones_like(tt), (tt - tt.mean())/365.25]).T
    cov = np.linalg.inv(A.T @ (A*w[:, None])); sl = cov @ A.T @ (w*T)
    print(f"  T14 weighted mean {m:.3f} h, chi2 {c2:.1f} for {len(T) - 1} about it; line {sl[1]*60:+.2f} +- {math.sqrt(cov[1, 1])*60:.2f} min/yr "
          f"over {(tt.max() - tt.min())/365.25:.1f} yr", flush=True)
    return out


def load_best(row):
    fn, key, how, _, _ = BEST[row]; d = json.load(open(os.path.join(HERE, fn)))[key]
    if how is None: return d['x'], 0.0
    if how == 'min': b = min(d, key=lambda z: z.get('total', z.get('chi2'))); return b['x'], math.radians(b['node'])
    return d[how]['x'], 0.0


def build(E, x, i1, n2):
    import rebound
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = x
    i2 = math.acos(max(-1, min(1, n2[2]))); O2 = math.atan2(n2[0], -n2[1])
    sim = rebound.Simulation(); sim.G = E.G; sim.integrator = 'ias15'
    sim.add(m=E.M1); sim.add(m=E.M2, P=P1, e=a1*a1 + b1*b1, omega=math.atan2(b1, a1), l=l1, inc=i1, Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=a2*a2 + b2*b2, omega=math.atan2(b2, a2), l=l2, inc=i2, Omega=O2)
    sim.move_to_com(); sim.t = E.EP; return sim, math.degrees(i2)


def cos_i(sim):
    p0, p1 = sim.particles[0], sim.particles[1]
    h = np.cross([p1.x - p0.x, p1.y - p0.y, p1.z - p0.z], [p1.vx - p0.vx, p1.vy - p0.vy, p1.vz - p0.vz]); return h[2]/np.linalg.norm(h)


def one(args):
    row, x, i1, j, psi, times = args
    argv = sys.argv; sys.argv = ['etv_nbody.py', row]
    import etv_nbody as E
    sys.argv = argv
    n1 = np.array([0.0, -math.sin(i1), math.cos(i1)])
    e1 = np.array([1.0, 0.0, 0.0]); e2 = np.cross(n1, e1)
    jr, pr = math.radians(j), math.radians(psi)
    n2 = math.cos(jr)*n1 + math.sin(jr)*(math.cos(pr)*e1 + math.sin(pr)*e2)
    sim, i2 = build(E, x, i1, n2); c = []
    for t in times:
        sim.integrate(t, exact_finish_time=1); c.append(cos_i(sim))
    return j, psi, i2, c


def main(row):
    print(f"=== {row}", flush=True)
    print('  primaries:'); mp_ = measure(row, 'pri'); print('  secondaries:'); ms_ = measure(row, 'sec')
    Tm = {}
    for k, mm in (('pri', mp_), ('sec', ms_)):
        w_ = np.array([1/o['eT']**2 for o in mm]); Tm[k] = float((w_*np.array([o['T14'] for o in mm])).sum()/w_.sum())
    sec_by = {o['sector']: o for o in ms_}; meas = []
    for o in mp_:
        r1, e1 = o['T14']/Tm['pri'], o['eT']/Tm['pri']; q = sec_by.get(o['sector'])
        if q is not None:
            r2, e2 = q['T14']/Tm['sec'], q['eT']/Tm['sec']; ww = np.array([1/e1**2, 1/e2**2])
            r, er = float((ww*np.array([r1, r2])).sum()/ww.sum()), float(1/math.sqrt(ww.sum()))
        else: r, er = r1, e1
        meas.append(dict(o, T14=r*Tm['pri'], eT=er*Tm['pri']))
    Tc = np.array([o['T14'] for o in meas]); ec = np.array([o['eT'] for o in meas]); wc = 1/ec**2
    tt = np.array([o['t'] for o in meas]); A = np.vstack([np.ones_like(tt), (tt - tt.mean())/365.25]).T
    cv = np.linalg.inv(A.T @ (A*wc[:, None])); sl = cv @ A.T @ (wc*Tc)
    print(f"  both kinds combined (primary scale): chi2 {(((Tc - (wc*Tc).sum()/wc.sum())/ec)**2).sum():.1f} for {len(Tc) - 1} about the mean; "
          f"line {sl[1]*60:+.2f} +- {math.sqrt(cv[1, 1])*60:.2f} min/yr", flush=True)
    argv = sys.argv; sys.argv = ['etv_nbody.py', row]
    sys.modules.pop('etv_nbody', None)   # etv_nbody reads the row at import: a fresh copy per row (the pool's workers fork from it)
    import etv_nbody as E
    sys.argv = argv
    x, _ = load_best(row); P1 = x[0]
    a_rs = ((E.M1 + E.M2)*(P1/365.25)**2)**(1/3)*215.032
    T = np.array([o['T14'] for o in meas]); eT = np.array([o['eT'] for o in meas]); times = [o['t'] for o in meas]
    w = 1/eT**2; Tm = (w*T).sum()/w.sum()
    RS0 = E.M1**0.8 + E.M2**0.8; res = {}
    import multiprocessing as mp
    for RS in (RS0, 1.25*RS0):
        T0 = P1*24/math.pi*math.asin(min(1.0, RS/a_rs))
        if T0 <= T.max():
            print(f"  R1+R2 {RS:.2f} Rsun: central T14 {T0:.2f} h, under the measured {T.max():.2f}: skipped"); continue
        b0 = math.sqrt(1 - (Tm/T0)**2); i1 = math.acos(b0*RS/a_rs)
        jobs = [(row, x, i1, j, psi, times) for j in JS for psi in (PSI if j > 0 else [0])]
        with mp.Pool(4) as pool: sims = pool.map(one, jobs)
        dof = len(T) - 1; rows = []
        for j, psi, i2, c in sims:
            c = np.array(c)
            def chi(d):
                b = np.abs(c - c[0] + d)*a_rs/RS
                pred = np.where(b < 1, T0*np.sqrt(np.clip(1 - b*b, 0, 1)), 0.0); return float((((pred - T)/eT)**2).sum())
            # chi2 against the epoch constant has two valleys (b either side of the stars' centre line): grid, then refine
            # each grid minimum's neighbourhood
            dg = np.linspace(-1.2*RS/a_rs, 1.2*RS/a_rs, 241); cg = np.array([chi(d) for d in dg]); step = dg[1] - dg[0]
            best = float(cg.min())
            for k in np.argsort(cg)[:4]:
                r = minimize_scalar(chi, bounds=(dg[k] - step, dg[k] + step), method='bounded', options=dict(xatol=1e-8))
                best = min(best, float(r.fun))
            wt = math.exp(-0.5*((abs(i2 - 90) - abs(BEST[row][3] - 90))/BEST[row][4])**2)
            rows.append(dict(j=j, psi=psi, i2=i2, chi2=best, p=float(CHI2.sf(best, dof)), w=wt, dcos=float(c.max() - c.min())))
        print(f"  R1+R2 {RS:.2f} Rsun (central T14 {T0:.2f} h; pair i {math.degrees(i1):.2f} deg, b {b0:.2f}); a = {a_rs:.1f} Rsun; "
              f"chi2 of the {len(T)} sector T14s for each mutual inclination j over {len(PSI)} precession phases:")
        flat = [r for r in rows if r['j'] == 0][0]['chi2']; sc = max(1.0, flat/dof)   # errors scaled until no tilt fits
        for r in rows: r['p_scaled'] = float(CHI2.sf(r['chi2']/sc, dof))
        print(f"    (with errors scaled by sqrt({sc:.2f}) so that no tilt gives chi2/dof 1: the 'scaled' share)")
        for j in JS:
            g = [r for r in rows if r['j'] == j]; ok = [r for r in g if r['p'] > 0.0027]; oks = [r for r in g if r['p_scaled'] > 0.0027]
            wsum = sum(r['w'] for r in g); wok = sum(r['w'] for r in ok)
            print(f"    j {j:5.2f}: min chi2 {min(r['chi2'] for r in g):7.1f}, median {np.median([r['chi2'] for r in g]):9.1f}; "
                  f"cos i range over the data {np.median([r['dcos'] for r in g]):.4f}; share of phases allowed {len(ok)}/{len(g)}"
                  + (f", DR4-weighted {wok/wsum:.2f}" if wsum > 0 else '') + f", scaled {len(oks)}/{len(g)}")
        res[f'{RS:.2f}'] = rows
    return dict(measured_pri=mp_, measured_sec=ms_, combined=meas, model=res)


if __name__ == '__main__':
    out = {}
    fn = os.path.join(HERE, 'compact-shape.json')
    if os.path.exists(fn): out = json.load(open(fn))
    for row in sys.argv[1:] or ['R1485', 'R2102', 'R2260', 'R1155']:
        out[row] = main(row)
        json.dump(rnd(out), open(fn, 'w'), separators=(',', ':'))

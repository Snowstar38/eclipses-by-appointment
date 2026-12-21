"""Eclipse-duration drift of the catalogue's eclipsing pairs that carry a Gaia DR4 outer orbit with an inclination,
against the nodal precession that orbit drives.

Rows: every catalogue row whose DR4 two-body solution (errata's DR4 join) has a period over 20 times the eclipse period,
an inclination, and a solution type other than OrbitalAlternative, with two or more QLP sectors in the switch search at
depth/err >= 10 and >= 50% in-box coverage.

  fetch    QLP light curves of those sectors (ffi-pixels/qlp_lc.py cache)
  run      per-sector trapezoid T14 (exposure-averaged, ingress fraction from the strongest sector), drift by weighted line
  model    (PB_TRAP=1: trapezoid response, precession-budget-trap-output.txt)
           secular (quadrupole) precession on the DR4 outer orbit: inner node rate, d i1/dt, d ln T14/dt;
           Monte Carlo of the expected drifts for isotropic and near-coplanar mutual inclinations against the measured ones
Outputs: precession-budget-sectors.csv, precession-budget.csv, precession-budget-output.txt (model)."""
import csv, sys, os, math, collections
import numpy as np
from scipy.optimize import least_squares
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, '..', '..')
sys.path.insert(0, os.path.join(H, '..', 'ffi-pixels'))
import qlp_lc

DR4 = os.path.join(R, '2026-12-08-errata-run98-asks', 'dr4-orbits.csv')
SW = os.path.join(H, 'switch-search-sectors.csv')


def rows():
    sel = {}
    for x in csv.DictReader(open(DR4)):
        if x['inclination'] and x['eclipse_period_d'] and x['nss_solution_type'] != 'OrbitalAlternative' \
                and float(x['period']) > 20 * float(x['eclipse_period_d']):
            sel[x['row_id']] = x
    by = collections.defaultdict(list)
    for x in csv.DictReader(open(SW)):
        if x['row_id'] in sel and x['depth_ppt'] and x['err_ppt'] and float(x['err_ppt']) > 0 \
                and float(x['depth_ppt']) / float(x['err_ppt']) >= 10 and float(x['coverage'] or 0) >= 0.5:
            by[x['row_id']].append(x)
    return {k: (sel[k], v) for k, v in by.items() if len(v) >= 2}


def cadence(s):
    return 30 / 1440 if s <= 26 else (10 / 1440 if s <= 55 else 200 / 86400)


def trap(t, tc, d, T, f, texp):
    # trapezoid of total width T, ingress fraction f, averaged over the exposure (7 sub-samples)
    o = np.linspace(-0.5, 0.5, 7) * texp
    tt = (t[:, None] + o[None, :]) - tc
    a = np.abs(tt); ti = f * T
    m = np.clip((T / 2 - a) / max(ti, 1e-5), 0, 1)
    return 1 - d * m.mean(1)


def events(lc, P, T0, T14, s):
    t, fl, q = lc['TIME'], lc['SAP_FLUX'], lc['QUALITY']
    g = np.isfinite(t) & np.isfinite(fl) & (q == 0)
    t, fl = t[g], fl[g]
    if len(t) < 50: return None
    n0, n1 = math.ceil((t.min() - T0) / P - 0.1), math.floor((t.max() - T0) / P + 0.1)
    T, F, E = [], [], []
    for n in range(n0, n1 + 1):
        tc = T0 + n * P
        w = np.abs(t - tc) < 1.6 * T14
        out = w & (np.abs(t - tc) > 0.65 * T14)
        if w.sum() < 8 or out.sum() < 4: continue
        inn = np.abs(t - tc) < 0.4 * T14
        if inn.sum() < 2: continue
        c = np.polyfit(t[out] - tc, fl[out], 1)
        y = fl[w] / np.polyval(c, t[w] - tc)
        T.append(t[w] - tc); F.append(y); E.append(np.full(w.sum(), np.std(fl[out] / np.polyval(c, t[out] - tc)) + 1e-6))
    if not T: return None
    return np.concatenate(T), np.concatenate(F), np.concatenate(E), len(T)


def fitsec(ev, T14, d0, f, texp):
    x, y, e, n = ev
    def res(p): return (y - trap(x, p[0], p[1], p[2], f, texp)) / e
    p0 = [0, d0, T14]
    try:
        r = least_squares(res, p0, bounds=([-0.5 * T14, 0, 0.3 * T14], [0.5 * T14, 1, 2.5 * T14]))
    except Exception: return None
    J = r.jac; chi2 = (r.fun ** 2).sum(); dof = max(len(y) - 3, 1)
    try: C = np.linalg.inv(J.T @ J) * max(1, chi2 / dof)
    except Exception: return None
    return r.x, np.sqrt(np.diag(C)), chi2 / dof


def fetch():
    import concurrent.futures as cf
    jobs = [(int(x['sector']), int(x['tic'])) for k, (d, v) in rows().items() for x in v]
    with cf.ThreadPoolExecutor(24) as ex: list(ex.map(lambda a: qlp_lc.fetch(*a), jobs))
    print(len(jobs), 'sector files')


def run():
    out = []; summ = []
    for k, (d, v) in sorted(rows().items()):
        tic = int(v[0]['tic']); P = float(v[0]['P_fit']); T0 = float(v[0]['T0']); T14 = float(v[0]['T14_h']) / 24
        sec = []
        for x in v:
            s = int(x['sector']); p = qlp_lc.fetch(s, tic)
            if not p: continue
            try: lc = qlp_lc.read(p)
            except Exception: continue
            ev = events(lc, P, T0 + float(x['shift_h'] or 0) / 24, T14, s)
            if ev is None or ev[3] < 1: continue
            sec.append((s, ev, float(x['depth_ppt']) / 1000, float(x['shift_h'] or 0) / 24))
        if len(sec) < 2: continue
        # ingress fraction from the strongest sector (grid)
        best = max(sec, key=lambda z: z[2] * math.sqrt(len(z[1][0])))
        bf, bc = 0.25, 1e99
        for f in np.arange(0.05, 0.51, 0.05):
            r = fitsec(best[1], T14, best[2], f, cadence(best[0]))
            if r is None: continue
            x_, y_, e_, _ = best[1]
            c2 = (((y_ - trap(x_, r[0][0], r[0][1], r[0][2], f, cadence(best[0]))) / e_) ** 2).sum()
            if c2 < bc: bc, bf = c2, f
        pts = []
        for s, ev, d0, sh in sec:
            r = fitsec(ev, T14, d0, bf, cadence(s))
            if r is None: continue
            (tc, dep, T), (etc, edep, eT), c2 = r
            tmid = float(np.median(ev[0])) if False else None
            out.append(dict(row_id=k, tic=tic, sector=s, n_events=ev[3], f_ing=round(bf, 2), T14_h=round(T * 24, 4),
                            T14_err_h=round(eT * 24, 4), depth_ppt=round(dep * 1000, 2), depth_err_ppt=round(edep * 1000, 2),
                            shift_min=round((tc + sh) * 1440, 2), chi2nu=round(c2, 2)))
            pts.append((s, T * 24, eT * 24))
        if len(pts) < 2: continue
        # sector mid-times: TESS sector s starts near BTJD 1325 + 27.4 (s-1)
        tt = np.array([1338.5 + 27.4 * (p[0] - 1) for p in pts]) / 365.25
        y = np.array([p[1] for p in pts]); e = np.array([p[2] for p in pts]); w = 1 / e ** 2
        A = np.vstack([np.ones_like(tt), tt - tt.mean()]).T
        C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y))
        chi2 = float((((y - A @ b)) ** 2 * w).sum()); dof = len(y) - 2
        sc = math.sqrt(max(1, chi2 / dof)) if dof > 0 else 1
        summ.append(dict(row_id=k, tic=tic, P1=P, n_sec=len(pts), span_yr=round(tt.max() - tt.min(), 2), T14_h=round(float(b[0]), 3),
                         drift_min_yr=round(b[1] * 60, 3), drift_err=round(math.sqrt(C[1, 1]) * 60 * sc, 3),
                         drift_pct_yr=round(100 * b[1] / b[0], 3), drift_pct_err=round(100 * math.sqrt(C[1, 1]) * sc / b[0], 3),
                         chi2=round(chi2, 1), dof=dof, P3=float(d['period']), e3=float(d['eccentricity'] or 0),
                         i3=float(d['inclination']), sol=d['nss_solution_type'], sig=d['significance']))
    with open(os.path.join(H, 'precession-budget-sectors.csv'), 'w', newline='') as f:
        wr = csv.DictWriter(f, out[0].keys()); wr.writeheader(); wr.writerows(out)
    with open(os.path.join(H, 'precession-budget.csv'), 'w', newline='') as f:
        wr = csv.DictWriter(f, summ[0].keys()); wr.writeheader(); wr.writerows(summ)
    print(len(summ), 'rows with a drift')


Q3 = tuple(float(v) for v in os.environ.get('PB_Q3', '0.10,0.35').split(','))
XB = float(os.environ.get('PB_XMAX', '0.95'))
TRAP = bool(os.environ.get('PB_TRAP'))


def trap_R(xb, rng):
    """PB_TRAP=1: the drift of a trapezoid T14 measured as run() measures it, over the chord's, at scaled impact xb and a
    radius ratio drawn uniform 0.2-1.0 (trapezoid-response.csv, trapezoid_response.py)"""
    g = [r for r in csv.DictReader(open(os.path.join(H, 'trapezoid-response.csv'))) if r['cadence'] == '200s']
    ks = sorted({float(r['k']) for r in g}); xs = sorted({float(r['x']) for r in g})
    tab = {(float(r['k']), float(r['x'])): float(r['R']) for r in g}
    M = np.array([[tab[(k, x)] for x in xs] for k in ks])
    kk = rng.uniform(0.2, 1.0, len(xb))
    rx = np.array([np.interp(xb, xs, M[i]) for i in range(len(ks))])
    return np.array([np.interp(kk[j], ks, rx[:, j]) for j in range(len(xb))])


def model(ndraw=4000, seed=1):
    """Likelihood of each row's DR4 outer inclination i3 AND its measured drift as a function of the mutual inclination.
    The eclipsing pair's orbit normal lies in the sky plane (i1 = 90); the outer normal sits at imut from it with a uniform
    azimuth phi: cos i3 = sin(imut) sin(phi), and the inner normal, precessing about the outer one, moves at
    d i1/dt = dOmega/dt sin(imut) cos(phi), with dOmega/dt = (3 pi/2)(m3/Mtot) P1/P3^2 (1-e3^2)^-1.5 cos(imut)."""
    rng = np.random.default_rng(seed)
    dr4 = {x['row_id']: x for x in csv.DictReader(open(DR4)) if x['inclination'] and x['nss_solution_type'] != 'OrbitalAlternative'
           and x['eclipse_period_d'] and float(x['period']) > 20 * float(x['eclipse_period_d'])}
    S = list(csv.DictReader(open(os.path.join(H, 'precession-budget.csv'))))
    pc = os.path.join(H, 'precession-cube.csv')
    CUBE = {x['row_id']: x for x in csv.DictReader(open(pc))} if os.path.exists(pc) else {}
    REPL = []
    infl = 1.2   # drift/error scatter of the duration survey's whole sample
    lines = []
    pr = lambda *a: lines.append(' '.join(str(z) for z in a))
    pr('Rows:', len(S), '(DR4 outer orbit with inclination, P3 > 20 P1, >= 2 strong QLP sectors); drift errors x', infl)
    pr('Model: i1 = 90; outer normal at imut, azimuth phi uniform: cos i3 = sin(imut) sin(phi);')
    pr('  d i1/dt = W0 cos(imut) sin(imut) cos(phi), W0 = (3 pi/2)(m3/Mtot) P1/P3^2 (1-e3^2)^-1.5;')
    pr('  d ln T14/dt = (P1/(pi T14)) x/sqrt(1-x^2) d i1/dt, x = b/(1+k) uniform 0-%.2f;' % XB + ' M12 = 2.0, m3/Mtot uniform %.2f-%.2f;' % Q3)
    pr('  DR4 i3 error floored at 1 deg.')
    pr('')
    cen = np.arange(1, 90, 2.0)   # folded imut grid (deg); prograde and retrograde give the same i3 and |drift|
    Lg, Ld = {}, {}
    obs = {}
    for x in S:
        d = dr4[x['row_id']]
        P1, P3, e3 = float(x['P1']), float(x['P3']), min(float(x['e3']), 0.95); T14 = float(x['T14_h']) / 24
        i3o = float(d['inclination']); si3 = max(float(d['inclination_error'] or 1), 1.0)
        o, e = abs(float(x['drift_pct_yr'])), max(float(x['drift_pct_err']), 1e-3) * infl
        cb = CUBE.get(x['row_id'])
        if cb and cb['cube_drift'] != '':
            # second photometry in the same sectors: where it disagrees by more than 3 sigma, take the cube's drift
            # with the difference as its error
            dq, eq, dc, ec = float(cb['qlp_drift']), float(cb['qlp_err']), float(cb['cube_drift']), float(cb['cube_err'])
            if abs(dq - dc) > 3 * math.hypot(eq, ec):
                sc = float(x['drift_pct_yr']) / dq if dq else 0
                o, e = abs(dc * sc), max(abs(dq - dc) * abs(sc), e)
                REPL.append((x['row_id'], round(float(x['drift_pct_yr']), 2), round(dc * sc, 2), round(e, 2)))
        obs[x['row_id']] = (o, e)
        q3 = rng.uniform(Q3[0], Q3[1], ndraw); Mt = 2.0 / (1 - q3); xb = rng.uniform(0, XB, ndraw)
        W0 = 1.5 * math.pi * q3 * P1 / P3 ** 2 * (1 - e3 ** 2) ** -1.5 * 365.25
        geo = 100 * (P1 / (math.pi * T14)) * xb / np.sqrt(1 - xb ** 2)
        if TRAP: geo = geo * trap_R(xb, rng)
        phi = rng.uniform(0, 2 * math.pi, ndraw)
        lg, ld = [], []
        for a in cen:
            im = math.radians(a)
            i3 = np.degrees(np.arccos(np.sin(im) * np.sin(phi)))
            gi = np.exp(-0.5 * ((i3 - i3o) / si3) ** 2) / si3
            r = np.abs(W0 * math.cos(im) * math.sin(im) * np.cos(phi) * geo)
            gd = (np.exp(-0.5 * ((o - r) / e) ** 2) + np.exp(-0.5 * ((o + r) / e) ** 2)) / e
            lg.append(gi.mean()); ld.append((gi * gd).mean())
        Lg[x['row_id']] = np.array(lg); Ld[x['row_id']] = np.array(ld)
    for r in REPL: pr(f'Cube photometry disagrees with QLP for {r[0]}: drift {r[1]:+.2f} %/yr (QLP) taken as {r[2]:+.2f} +- {r[3]:.2f}')
    if REPL: pr('')
    iso = np.sin(np.radians(cen)); iso /= iso.sum()
    def fit(L, cut):
        cop = (cen < cut).astype(float); cop /= cop.sum()
        fs = np.linspace(0, 0.995, 200)
        ll = np.array([sum(math.log(max(((f * cop + (1 - f) * iso) * L[k]).sum(), 1e-300)) for k in L) for f in fs])
        ok = fs[ll >= ll.max() - 0.5]
        return fs[ll.argmax()], ok.min(), ok.max(), ll.max() - ll[0]
    for cut in (10, 20):
        f, a, b, dl = fit(Lg, cut)
        pr(f'Inclination alone, coplanar part imut < {cut} deg mixed with isotropic: f = {f:.2f} ({a:.2f}-{b:.2f}), lnL gain over isotropic {dl:.1f}')
        f, a, b, dl = fit(Ld, cut)
        pr(f'Inclination and drift together, imut < {cut} deg:                       f = {f:.2f} ({a:.2f}-{b:.2f}), lnL gain over isotropic {dl:.1f}')
    # the drift's own information: lnL(drift | i3, prior) summed over rows, coplanar mixture against isotropic
    for cut in (10, 20):
        cop = (cen < cut).astype(float); cop /= cop.sum()
        fg = fit(Lg, cut)[0]
        def dl(f):
            p = f * cop + (1 - f) * iso
            return sum(math.log(max((p * Ld[k]).sum(), 1e-300) / max((p * Lg[k]).sum(), 1e-300)) for k in Ld)
        pr(f'Drift given i3 (imut < {cut} deg): lnL at f = {fg:.2f} minus at f = 0: {dl(fg) - dl(0):+.1f}')
        if cut == 10:
            p1 = fg * cop + (1 - fg) * iso
            con = sorted(((math.log(max((p1 * Ld[k]).sum(), 1e-300) / max((p1 * Lg[k]).sum(), 1e-300))
                           - math.log(max((iso * Ld[k]).sum(), 1e-300) / max((iso * Lg[k]).sum(), 1e-300)), k) for k in Ld), reverse=True)
            pr('  rows giving most: ' + ', '.join(f'{k} {v:+.1f}' for v, k in con[:8]) + '; most against: ' + ', '.join(f'{k} {v:+.1f}' for v, k in con[-4:]))
    pr('')
    nobs = sum(1 for k in obs if obs[k][0] > 3 * obs[k][1])
    pr('Rows with |drift| > 3 sigma:', nobs)
    for cut, f in ((10, 0.0), (10, 0.5), (10, 0.8)):
        cop = (cen < cut).astype(float); cop /= cop.sum(); prior = f * cop + (1 - f) * iso
        n = 0.0; ps = []
        for x in S:
            k = x['row_id']; d = dr4[k]
            P1, P3, e3 = float(x['P1']), float(x['P3']), min(float(x['e3']), 0.95); T14 = float(x['T14_h']) / 24
            o, e = obs[k]
            post = prior * Lg[k]; post = post / post.sum()
            im = np.radians(rng.choice(cen, 3000, p=post)); phi = rng.uniform(0, 2 * math.pi, 3000)
            i3o = math.radians(float(d['inclination']))
            # keep phi consistent with the observed i3
            q3 = rng.uniform(Q3[0], Q3[1], 3000); xb = rng.uniform(0, XB, 3000)
            ci = np.clip(math.cos(i3o) / np.sin(im), -1, 1); phi = np.arcsin(ci); phi = np.where(rng.random(3000) < 0.5, phi, math.pi - phi)
            W0 = 1.5 * math.pi * q3 * P1 / P3 ** 2 * (1 - e3 ** 2) ** -1.5 * 365.25
            r = np.abs(100 * W0 * np.cos(im) * np.sin(im) * np.cos(phi) * (P1 / (math.pi * T14)) * xb / np.sqrt(1 - xb ** 2))
            if TRAP: r = r * trap_R(xb, rng)
            pk = float((np.abs(r + rng.normal(0, e, 3000)) > 3 * e).mean()); n += pk; ps.append(pk)
        dist = np.array([1.0])
        for pk in ps: dist = np.convolve(dist, [1 - pk, pk])
        pr(f'  expected 3-sigma drifts, coplanar fraction {f} (imut < {cut}):', round(n, 1),
           f'; P(<= {nobs}) = {dist[:nobs + 1].sum():.2g}')
    pr('')
    pr('Per row: drift (%/yr, errors inflated); the largest drift the DR4 orbit drives at x = 0.5, m3/Mtot = 0.2 over imut')
    pr('  consistent with i3; the imut (folded, deg) range where the joint likelihood is within 1/e of its peak, and with i3 alone.')
    for x in sorted(S, key=lambda x: -abs(float(x['drift_pct_yr'])) / max(float(x['drift_pct_err']), 1e-3)):
        k = x['row_id']; d = dr4[k]
        P1, P3, e3 = float(x['P1']), float(x['P3']), min(float(x['e3']), 0.95); T14 = float(x['T14_h']) / 24
        i3 = math.radians(float(d['inclination']))
        W0 = 1.5 * math.pi * 0.2 * P1 / P3 ** 2 * (1 - e3 ** 2) ** -1.5 * 365.25
        best = 0
        for a in np.arange(0.5, 90, 0.5):
            im = math.radians(a); s_ = math.cos(i3) / math.sin(im)
            if abs(s_) > 1: continue
            best = max(best, abs(W0 * math.cos(im) * math.sin(im) * math.sqrt(1 - s_ * s_)))
        rmax = 100 * best * (P1 / (math.pi * T14)) * 0.5 / math.sqrt(0.75)
        def rg(l):
            okb = cen[l >= l.max() / math.e] if l.max() > 0 else []
            return f'{okb.min() - 1:.0f}-{okb.max() + 1:.0f}' if len(okb) else 'none'
        o, e = obs[k]
        pr(f"  {k:6s} P1 {P1:8.3f} P3 {P3:7.0f} e3 {e3:.2f} i3 {float(d['inclination']):6.1f} drift {float(x['drift_pct_yr']):+7.2f} +- {e:5.2f}"
           f"  max(0.5) {rmax:7.2f}  imut {rg(Ld[k]):>6s} (i3 alone {rg(Lg[k])})")
    if os.environ.get('PB_Q3') or os.environ.get('PB_XMAX'): print('\n'.join(lines[:22])); return
    open(os.path.join(H, 'precession-budget-trap-output.txt' if TRAP else 'precession-budget-output.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    {'fetch': fetch, 'run': run, 'model': model}[sys.argv[1]]()

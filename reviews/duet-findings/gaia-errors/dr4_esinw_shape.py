"""Gaia DR4's e sin w against the eclipses' shapes, with the host star setting the orbital speed.

Sample: the 64 rows of dr4-ecc-compare.csv (DR4 spectroscopic orbit at the eclipse period,
secondary eclipse detected). For each, every QLP sector to s98 (raw SAP flux, quality 0) is
cut into windows of 1.5 eclipse lengths around each primary and secondary (phase2 from
dr4-ecc-eclipses.csv; centres from a flattened fold), each window divided by a straight line
through its points more than 0.6 lengths out, and the stacks binned per cadence.

Both stacks are fitted together with gaia-geometry/eclipse_shape.py's limb-darkened two-sphere
model, as in r1179_shape.py: shared k = R2/R1, b1, primary speed v1 and e sin w, with
b2 = b1 q, v2 = v1 / q, q = (1 + e sin w)/(1 - e sin w); the primary's depth scale D and the
companion's light L2 free. The prior on the speed, in R1 per day:

    v1 = 2 pi a / (P R1) (1 + e sin w) / sqrt(1 - e^2),   e^2 = (e cos w)^2 + (e sin w)^2

with R1, M1 and Teff from host-table/earthshine-pop-results-855.csv, e cos w from the
secondary's phase, and M2 from DR4's K1 and the mass function at i = 90 (SB2: M1 K1/K2);
log-normal width 0.15. The star crossed at primary is taken to be the host and Gaia's star,
so DR4's e sin w is e sin(w_DR4) (column esinw_dr4; esinw_dr4_flip is the other branch).
Fitted twice: e sin w free (error from the Jacobian with each stack's errors scaled by its
reduced chi^2, at least 1), and fixed at DR4's value; dchi2 = chi2(DR4) - chi2(free). Then a
chi2 profile over e sin w from -0.5 to 0.5 in steps of 0.025 (prof_min, the 1-sigma range
prof_lo..prof_hi, and dchi2 at 0, at DR4's value and at DR4's value with w + 180).

--summary calibrates on the orbits that must be circular (P < 6 d, secondary at 0.500 +- 0.005,
DR4 e < 0.06), separately for flat-bottomed pairs (trapezoid flat fraction >= 0.4 in either
eclipse) and partial ones, and tests the eccentric rows with that rms added as a floor, on the
branch the secondary's phase picks (dr4-ecc-compare.csv) or the better one where it cannot.

usage: python3 dr4_esinw_shape.py [repo-root=.] [n-processes=4] [ids]   (NumPy, SciPy; QLP from
the public bucket, cached in ~/.cache/eba-qlp) -> dr4-esinw-shape.csv
       EBA_LDFREE=1 python3 dr4_esinw_shape.py . 4 R1053,R1104,R1215,R1221,R1261,R1282,R1609,R1631
           -> dr4-esinw-shape-ldfree.csv (primary's linear limb darkening free)
       EBA_INJECT=1 python3 dr4_esinw_shape.py . 4 R1192,R1378,R1339,R1175,R1162,R1178,R1401,R1221,R1372,R1215,R1261,R1104,R1265,R1282,R1609,R1169,R1053
           -> dr4-esinw-shape-inject.csv (the 17 partial controls rebuilt as their e sin w = 0 fit plus noise)
       EBA_QUAD=1 python3 dr4_esinw_shape.py . 4 <the same 17>,R1631
           -> dr4-esinw-shape-quad.csv (each window divided by a parabola)
       EBA_NOPRIOR=1 python3 dr4_esinw_shape.py . 4 <the same 17>
           -> dr4-esinw-shape-noprior.csv (no prior on the speed)
       EBA_ALL=1 python3 dr4_esinw_shape.py . 4 R1104,R1215,R1221,R1282,R1175,R1339,R1261,R1609
           -> dr4-esinw-shape-all.csv (parabola, no speed prior and the companion's limb darkening free, together)
       EBA_SWAP=1 python3 dr4_esinw_shape.py . 4 <the same>   -> dr4-esinw-shape-swap.csv (as EBA_ALL, with the
           companion occulted at primary and transiting at secondary: the host in front at the deeper eclipse)
       python3 dr4_esinw_shape.py --summary   (dr4-esinw-shape-output.txt)
"""
import csv, importlib.util, math, os, sys
import numpy as np
from scipy.optimize import least_squares

root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else '.'
here = os.path.dirname(os.path.abspath(__file__))


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    argv = sys.argv; sys.argv = [argv[0], root]; spec.loader.exec_module(m); sys.argv = argv
    return m


es = mod('es', os.path.join(here, '..', 'gaia-geometry', 'eclipse_shape.py'))
q = mod('q', os.path.join(here, '..', 'ffi-pixels', 'qlp_lc.py'))
G = 6.674e-11; MSUN = 1.989e30
INJECT = os.environ.get('EBA_INJECT') == '1'   # replace both stacks by the e sin w = 0 best fit plus Gaussian noise
SWAP = os.environ.get('EBA_SWAP') == '1'   # roles swapped: the companion occulted at primary, transiting at secondary (with EBA_ALL's options)
ALL = os.environ.get('EBA_ALL') == '1' or SWAP   # parabola baseline, no speed prior and the companion's limb darkening free, together
LDFREE = os.environ.get('EBA_LDFREE') == '1'
LD2FREE = os.environ.get('EBA_LD2FREE') == '1' or ALL   # the occulted companion's linear limb darkening free (0.45 + du)
QUAD = os.environ.get('EBA_QUAD') == '1' or ALL
VW = 10.0 if (os.environ.get('EBA_NOPRIOR') == '1' or ALL) else 0.15   # width of the speed prior (log)   # each window divided by a parabola, not a straight line   # primary's linear limb darkening free (u1 + du)


def m2_from(m1, P, K1, e, K2=None):
    if K2:
        return m1 * K1 / K2
    f = P * 86400 * (K1 * 1e3) ** 3 * (1 - e * e) ** 1.5 / (2 * math.pi * G) / MSUN
    m2 = max(f, 0.05)
    for _ in range(200):
        m2 = (f * (m1 + m2) ** 2) ** (1 / 3)
    return m2


def sample():
    cmp_ = list(csv.DictReader(open(os.path.join(here, 'dr4-ecc-compare.csv'))))
    ecl = {r['review_id']: r for r in csv.DictReader(open(os.path.join(here, 'dr4-ecc-eclipses.csv')))}
    host = {r['review_id']: r for r in csv.DictReader(open(os.path.join(here, '..', 'host-table', 'earthshine-pop-results-855.csv')))}
    g = {r['review_id']: r for r in csv.DictReader(open(os.path.join(root, 'reviews/2026-12-10-earthshine-dr4-p-or-2p/dr4-p-or-2p.csv')))}
    out = []
    for c in cmp_:
        rid = c['review_id']; a = ecl[rid]; h = host[rid]; gg = g[rid]
        e, se = float(c['e_dr4']), float(c['e_dr4_err']); w, sw = math.radians(float(c['w_dr4'])), math.radians(float(c['w_dr4_err']))
        K1 = float(gg['semi_amplitude_primary']); K2 = float(gg['semi_amplitude_secondary']) if gg['semi_amplitude_secondary'] else None
        m1 = float(h['mass']) if h['mass'] else 1.0
        out.append(dict(id=rid, tic=int(a['tic']), P=float(a['P']), sol=c['solution_type'], e=e, se=se, w=w, sw=sw,
                        esw=e * math.sin(w), esw_err=math.hypot(math.sin(w) * se, e * math.cos(w) * sw),
                        ph2=float(a['phase2']), ecw=float(c['ecosw_ecl']), W1=float(a['T14_1_h']) / 24, W2=float(a['T14_2_h']) / 24,
                        d1=float(a['depth1']), d2=float(a['depth2']), R1=float(h['rad']), M1=m1, teff=float(h['teff']) if h['teff'] else 5800,
                        M2=m2_from(m1, float(a['P']), K1, e, K2), flip=c['branch_flip']))
    return out


def lightcurve(tic):
    T, F, C = [], [], []
    for s, p in q.sectors(tic):
        d = q.read(p, cols=('TIME', 'SAP_FLUX', 'QUALITY'))
        if 'SAP_FLUX' not in d:
            continue
        ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
        if ok.sum() < 100:
            continue
        t = d['TIME'][ok]; T.append(t); F.append(d['SAP_FLUX'][ok] / np.median(d['SAP_FLUX'][ok])); C.append(np.full(t.size, float(np.median(np.diff(t)))))
    if not T:
        return None
    return map(np.concatenate, (T, F, C))


def stack(t, f, c, tc, P, W):
    dt = (t - tc + P / 2) % P - P / 2; cyc = np.round((t - tc) / P); keep = np.abs(dt) < 1.5 * W
    dt, ff, cc, cy = dt[keep], f[keep], c[keep], cyc[keep]
    ok = np.zeros(dt.size, bool); fn = ff.copy()
    for n in np.unique(cy):
        m = cy == n; o = m & (np.abs(dt) > 0.6 * W)
        if (o & (dt < 0)).sum() < 4 or (o & (dt > 0)).sum() < 4 or (m & (np.abs(dt) < 0.3 * W)).sum() < 2:
            continue
        pf = np.polyfit(dt[o], ff[o], 2 if QUAD else 1); fn[m] = ff[m] / np.polyval(pf, dt[m]); ok[m] = True
    dt, ff, cc = dt[ok], fn[ok], cc[ok]
    Tb, Fb, Cb, Sb = [], [], [], []
    for cv in np.unique(np.round(cc, 4)):
        m = np.round(cc, 4) == cv; oot = m & (np.abs(dt) > 0.6 * W)
        if oot.sum() < 10:
            continue
        sc = 1.4826 * np.median(np.abs(ff[oot] - np.median(ff[oot]))); w = max(W / 50, cv / 3)
        ii = np.floor(dt[m] / w).astype(int)
        for i in np.unique(ii):
            j = ii == i
            if j.sum() < 2:
                continue
            Tb.append(dt[m][j].mean()); Fb.append(ff[m][j].mean()); Sb.append(max(sc, 1e-5) / math.sqrt(j.sum())); Cb.append(math.sqrt(cv ** 2 + w ** 2))
    return np.array(Tb), np.array(Fb), np.array(Cb), np.array(Sb)


def occ(tt_, cad, k, b2, v2, L2, t0, ua=0.45):
    tt = (tt_[:, None] + es.SUB[None, :] * cad[:, None]) - t0
    z = np.sqrt(b2 ** 2 + (v2 * tt) ** 2).ravel()
    return 1 - L2 * es.blocked(z / k, 1 / k, ua, 0.20).reshape(tt.shape).mean(1)


def one(s):
    lc = lightcurve(s['tic'])
    if lc is None:
        return dict(review_id=s['id'], note='no QLP')
    t, f, c = lc; P = s['P']
    fl = f / np.array([np.median(f[np.abs(t - x) < max(0.5, 2 * s['W1'])]) for x in t]) if t.size < 60000 else f
    nb = int(min(2000, max(300, 4 * P / s['W1']))); idx = ((t / P) % 1 * nb).astype(int)
    med = np.array([np.median(fl[idx == i]) if (idx == i).sum() > 2 else 1.0 for i in range(nb)])
    tc1 = (np.argmin(med) + 0.5) / nb * P
    W1, W2 = s['W1'], s['W2']
    tp, fp, cp, sp = stack(t, f, c, tc1, P, W1); ts, fs, cs, ss = stack(t, f, c, tc1 + s['ph2'] * P, P, W2)
    if tp.size < 20 or ts.size < 20:
        return dict(review_id=s['id'], note='too few bins')
    u1, u2 = es.ld(s['teff'])
    a_rsun = ((s['M1'] + s['M2']) * (P / 365.25) ** 2) ** (1 / 3) * 215.03
    vcirc = 2 * math.pi * a_rsun / (P * s['R1']); ecw = s['ecw']

    def res(p, fix=None, sc=(1.0, 1.0)):
        k, b1, lnv, D, t1, esw, L2, t2 = p[:8]
        du = p[8] if (LDFREE or LD2FREE) else 0.0
        if fix is not None:
            esw = fix
        qq = (1 + esw) / (1 - esw); e2 = min(esw * esw + ecw * ecw, 0.95)
        if SWAP:
            m1 = occ(tp, cp, k, b1, math.exp(lnv), L2, t1, 0.45 + (du if LD2FREE else 0.0))
            m2 = es.model([k, b1 * qq, lnv - math.log(qq), D, t2], ts, cs, u1 + (du if LDFREE else 0.0), u2)
        else:
            m1 = es.model([k, b1, lnv, D, t1], tp, cp, u1 + (du if LDFREE else 0.0), u2)
            m2 = occ(ts, cs, k, b1 * qq, math.exp(lnv) / qq, L2, t2, 0.45 + (du if LD2FREE else 0.0))
        lv0 = math.log(vcirc * (1 + esw) / math.sqrt(1 - e2))
        return np.concatenate([(fp - m1) / (sp * sc[0]), (fs - m2) / (ss * sc[1]), [(lnv - lv0) / VW]])

    lv = math.log(vcirc)
    lo = [0.03, 0, lv - 2.5, 0.005, -0.3 * W1, -0.7, 1e-5, -0.3 * W2]
    hi = [2.5, 3.0, lv + 2.5, 1.0, 0.3 * W1, 0.7, 0.95, 0.3 * W2]
    if LDFREE:
        lo.append(-0.4); hi.append(0.4)
    if LD2FREE:
        lo.append(-0.45); hi.append(0.45)
    ext = [0.0] if (LDFREE or LD2FREE) else []
    k0 = math.sqrt(max(s['d1'], 1e-3))
    if INJECT:
        best = None
        for kk in (0.6 * k0, 1.2 * k0, 0.8):
            for bb in (0.2, 0.7, 1.0, 1.4):
                x0 = [kk, bb, lv, 0.5, 0, 0.0, min(max(s['d1'] if SWAP else s['d2'], 1e-3), 0.9 if SWAP else 0.5), 0] + ([0.0] if (LDFREE or LD2FREE) else [])
                x0 = [min(max(v, l + 1e-6), h - 1e-6) for v, l, h in zip(x0, lo, hi)]
                r = least_squares(lambda p: res(p, 0.0), x0, bounds=(lo, hi), max_nfev=300)
                if best is None or r.cost < best.cost:
                    best = r
        k, b1, lnv, D, t1, _, L2, t2 = best.x[:8]
        rng = np.random.default_rng(s['tic'])
        fp = es.model([k, b1, lnv, D, t1], tp, cp, u1, u2) + rng.normal(0, sp)
        fs = occ(ts, cs, k, b1, math.exp(lnv), L2, t2) + rng.normal(0, ss)
    fits = {}
    for lab, fix in (('free', None), ('dr4', s['esw'])):
        best = None
        starts = (s['esw'],) if fix is not None else sorted({round(s['esw'], 3), 0.0, -0.15, 0.15})
        for esw0 in starts:
            for kk in (0.6 * k0, 1.2 * k0, 0.8):
                for bb in (0.2, 0.7, 1.0, 1.4):
                    x0 = [kk, bb, math.log(vcirc * (1 + esw0)), 0.5, 0, esw0, min(max(s['d1'] if SWAP else s['d2'], 1e-3), 0.9 if SWAP else 0.5), 0] + ext
                    x0 = [min(max(v, l + 1e-6), h - 1e-6) for v, l, h in zip(x0, lo, hi)]
                    try:
                        r = least_squares(lambda p: res(p, fix), x0, bounds=(lo, hi), max_nfev=300)
                    except Exception:
                        continue
                    if best is None or r.cost < best.cost:
                        best = r
        fits[lab] = best
    r0 = res(fits['free'].x); n1 = tp.size
    sc = (max(1, math.sqrt(np.mean(r0[:n1] ** 2))), max(1, math.sqrt(np.mean(r0[n1:-1] ** 2))))
    chi, row = {}, {}
    for lab, fix in (('free', None), ('dr4', s['esw'])):
        r = least_squares(lambda p: res(p, fix, sc), fits[lab].x, bounds=(lo, hi), max_nfev=300)
        chi[lab] = 2 * r.cost; fits[lab] = r
    # profile of chi2 over e sin w, warm-started along the grid both ways plus fresh starts
    grid = np.round(np.arange(-0.5, 0.5001, 0.025), 3); prof = {}
    def fitfix(g, x0s):
        best = None
        for x0 in x0s:
            x0 = [min(max(v, l + 1e-6), h - 1e-6) for v, l, h in zip(x0, lo, hi)]
            try:
                r = least_squares(lambda p: res(p, g, sc), x0, bounds=(lo, hi), max_nfev=200)
            except Exception:
                continue
            if best is None or r.cost < best.cost:
                best = r
        return best
    fresh = lambda g: [[kk, bb, math.log(vcirc * (1 + g)), 0.5, 0, g, min(max(s['d1'] if SWAP else s['d2'], 1e-3), 0.9 if SWAP else 0.5), 0] + ext for kk in (0.6 * k0, 1.2 * k0) for bb in (0.3, 0.9, 1.3)]
    i0 = int(np.argmin(np.abs(grid - fits['free'].x[5])))
    for order in (range(i0, grid.size), range(i0, -1, -1)):
        prev = fits['free'].x
        for i in order:
            g = grid[i]; xs = fresh(g) + [list(prev[:5]) + [g] + list(prev[6:])]
            if g in prof:
                xs.append(list(prof[g][1]))
            r = fitfix(g, xs)
            if g not in prof or r.cost < prof[g][0]:
                prof[g] = (r.cost, r.x)
            prev = prof[g][1]
    cmin = min(fits['free'].cost, min(v[0] for v in prof.values()))
    pg = np.array(sorted(prof)); pc = np.array([2 * (prof[g][0] - cmin) for g in pg])
    inside = pg[pc <= 1.0]
    lo1, hi1 = (float(inside.min()), float(inside.max())) if inside.size else (float('nan'), float('nan'))
    at = lambda v: float(np.interp(v, pg, pc))
    x = fits['free'].x
    try:
        cov = np.linalg.inv(fits['free'].jac.T @ fits['free'].jac); err = math.sqrt(cov[5, 5])
    except np.linalg.LinAlgError:
        err = float('nan')
    xd = fits['dr4'].x; qq = (1 + x[5]) / (1 - x[5])
    return dict(review_id=s['id'], tic=s['tic'], solution_type=s['sol'], P=round(P, 6), R1=s['R1'], M1=s['M1'], M2=round(s['M2'], 3),
                e_dr4=s['e'], esinw_dr4=round(s['esw'], 4), esinw_dr4_err=round(s['esw_err'], 4), esinw_dr4_flip=round(-s['esw'], 4),
                ecosw_ecl=ecw, n_bins1=tp.size, n_bins2=ts.size, err_scale1=round(sc[0], 2), err_scale2=round(sc[1], 2),
                esinw_phot=round(x[5], 4), esinw_phot_err=round(err, 4), k=round(x[0], 3), b1=round(x[1], 3), b2=round(x[1] * qq, 3),
                v1_over_circ=round(math.exp(x[2]) / vcirc, 3), D=round(x[3], 3), L2=round(x[6], 4),
                z=round((x[5] - s['esw']) / math.hypot(err, s['esw_err']), 2) if err == err else '',
                dchi2=round(chi['dr4'] - chi['free'], 1), chi2_raw_free=round(float(np.sum(r0 ** 2)), 1), n_bins=int(tp.size + ts.size), prof_lo=lo1, prof_hi=hi1, dchi2_zero=round(at(0.0), 1),
                dchi2_dr4=round(at(s['esw']), 1), dchi2_dr4_flip=round(at(-s['esw']), 1), prof_min=round(float(pg[np.argmin(pc)]), 3), k_dr4=round(xd[0], 3), b1_dr4=round(xd[1], 3),
                v1_over_circ_dr4=round(math.exp(xd[2]) / vcirc, 3), L2_dr4=round(xd[6], 4), du=round(x[8], 3) if (LDFREE or LD2FREE) else '', note='')


def summary():
    """Calibrate on orbits that must be circular, then test DR4 with that floor added."""
    rows = list(csv.DictReader(open(os.path.join(here, 'dr4-esinw-shape.csv'))))
    cmp_ = {r['review_id']: r for r in csv.DictReader(open(os.path.join(here, 'dr4-ecc-compare.csv')))}
    f = lambda r, k: float(r[k])
    ecl = {r['review_id']: r for r in csv.DictReader(open(os.path.join(here, 'dr4-ecc-eclipses.csv')))}
    flat = lambda r: max(f(ecl[r['review_id']], 'flat1'), f(ecl[r['review_id']], 'flat2')) >= 0.4
    ctl = [r for r in rows if f(r, 'P') < 6 and abs(f(r, 'ecosw_ecl')) < 0.005 and f(r, 'e_dr4') < 0.06]
    floor = {}
    for lab, sub in (('all', ctl), ('flat-bottomed', [r for r in ctl if flat(r)]), ('partial', [r for r in ctl if not flat(r)])):
        x = np.array([f(r, 'prof_min') for r in sub]); d0 = np.array([f(r, 'dchi2_zero') for r in sub])
        floor[lab] = math.sqrt((x ** 2).mean())
        print(f'control {lab} (P < 6 d, secondary at 0.500 +- 0.005, DR4 e < 0.06): {len(sub)} rows; profile minimum median {np.median(x):+.3f}, '
              f'{(x > 0.01).sum()} positive, {(x < -0.01).sum()} negative, rms {floor[lab]:.3f}; dchi2 at e sin w = 0 above 4: {(d0 > 4).sum()}, above 9: {(d0 > 9).sum()}')
        if lab != 'all':
            print('   ' + ', '.join(f"{r['review_id']} {f(r, 'prof_min'):+.3f}" for r in sorted(sub, key=lambda r: f(r, 'prof_min'))))
    ld = os.path.join(here, 'dr4-esinw-shape-ldfree.csv')
    if os.path.exists(ld):
        a = {r['review_id']: r for r in rows}
        for r in csv.DictReader(open(ld)):
            print(f"  primary limb darkening free, {r['review_id']}: minimum {f(a[r['review_id']], 'prof_min'):+.3f} -> {f(r, 'prof_min'):+.3f}, "
                  f"dchi2(0) {f(a[r['review_id']], 'dchi2_zero'):.1f} -> {f(r, 'dchi2_zero'):.1f} (du {f(r, 'du'):+.2f})")
    inj = os.path.join(here, 'dr4-esinw-shape-inject.csv')
    if os.path.exists(inj):
        ri = list(csv.DictReader(open(inj))); xi = np.array([f(r, 'prof_min') for r in ri]); di = np.array([f(r, 'dchi2_zero') for r in ri])
        print(f'injected e sin w = 0 (partial controls, own noise): {len(ri)} rows, minimum rms {math.sqrt((xi ** 2).mean()):.3f}, median {np.median(xi):+.3f}, '
              f'max {xi.max():+.3f}; dchi2 at 0 above 4: {(di > 4).sum()}, above 9: {(di > 9).sum()}')
    qd = os.path.join(here, 'dr4-esinw-shape-quad.csv')
    if os.path.exists(qd):
        a = {r['review_id']: r for r in rows}; rq = list(csv.DictReader(open(qd)))
        for r in rq:
            print(f"  parabola baseline, {r['review_id']}: minimum {f(a[r['review_id']], 'prof_min'):+.3f} -> {f(r, 'prof_min'):+.3f}, "
                  f"dchi2(0) {f(a[r['review_id']], 'dchi2_zero'):.1f} -> {f(r, 'dchi2_zero'):.1f}, dchi2(DR4) -> {f(r, 'dchi2_dr4'):.1f}")
        xq = np.array([f(r, 'prof_min') for r in rq if r['review_id'] != 'R1631']); dq = np.array([f(r, 'dchi2_zero') for r in rq if r['review_id'] != 'R1631'])
        print(f'  parabola baseline, partial controls: rms {math.sqrt((xq ** 2).mean()):.3f}, median {np.median(xq):+.3f}, dchi2(0) above 9: {(dq > 9).sum()}')
    npf = os.path.join(here, 'dr4-esinw-shape-noprior.csv')
    if os.path.exists(npf):
        rn = list(csv.DictReader(open(npf))); xn = np.array([f(r, 'prof_min') for r in rn]); dn = np.array([f(r, 'dchi2_zero') for r in rn])
        vv = np.array([f(r, 'v1_over_circ') for r in ctl if not flat(r)]); vf = np.array([f(r, 'v1_over_circ') for r in ctl if flat(r)])
        print(f'no speed prior (partial controls): rms {math.sqrt((xn ** 2).mean()):.3f}, median {np.median(xn):+.3f}; dchi2(0) above 9: '
              + ', '.join(r['review_id'] for r in rn if f(r, 'dchi2_zero') > 9) + f'; with the prior, v1/v_host median {np.median(vv):.2f} '
              f'({vv.min():.2f}-{vv.max():.2f}) partial, {np.median(vf):.2f} ({vf.min():.2f}-{vf.max():.2f}) flat-bottomed')
    print(f"\nDR4 against the eclipses, floor added ({floor['flat-bottomed']:.3f} where either eclipse is flat-bottomed, flat fraction >= 0.4; {floor['partial']:.3f} otherwise): z = (minimum - DR4) / sqrt(half-width^2 + DR4 error^2 + floor^2)")
    print('branch: w + 180 where the secondary phase picks it (|e cos w| > 3 sigma and the phase z worse by > 3 on the other branch), '
          'else Gaia\'s star eclipsed at primary; "either" where DR4 e cos w is under 3 sigma')
    zs = []
    for r in rows:
        g = cmp_[r['review_id']]; e = f(g, 'e_dr4'); w = math.radians(f(g, 'w_dr4'))
        ecw = e * math.cos(w); secw = math.hypot(math.cos(w) * f(g, 'e_dr4_err'), e * math.sin(w) * math.radians(f(g, 'w_dr4_err')))
        if not (e > 3 * f(g, 'e_dr4_err') or abs(f(r, 'ecosw_ecl')) > 0.03):
            continue
        dec = abs(ecw) > 3 * secw
        flip = dec and abs(f(g, 'z_phase_noflip')) - abs(f(g, 'z_phase')) > 3
        lo_, hi_ = f(r, 'prof_lo'), f(r, 'prof_hi'); hw = (hi_ - lo_) / 2 if lo_ == lo_ else 0.0125
        hw = max(hw, 0.0125)
        cands = [-f(r, 'esinw_dr4')] if flip else ([f(r, 'esinw_dr4')] if dec else [f(r, 'esinw_dr4'), -f(r, 'esinw_dr4')])
        fl = floor['flat-bottomed'] if flat(r) else floor['partial']
        z, cb = min((((f(r, 'prof_min') - c) / math.sqrt(hw ** 2 + f(r, 'esinw_dr4_err') ** 2 + fl ** 2), c) for c in cands), key=lambda t: abs(t[0]))
        zs.append(z)
        print(f"{r['review_id']:6s} {r['solution_type'][:6]:6s} P {f(r, 'P'):7.3f} e {e:.3f}  branch {'w+180' if flip else ('Gaia' if dec else 'either'):6s} "
              f"DR4 e sin w {cb:+.3f} +- {f(r, 'esinw_dr4_err'):.3f}  eclipses {f(r, 'prof_min'):+.3f} [{lo_:+.3f}, {hi_:+.3f}] {'flat' if flat(r) else 'partial'}  z {z:+.2f}")
    zs = np.array(zs)
    print(f'{zs.size} eccentric rows: median |z| {np.median(np.abs(zs)):.2f}, |z| > 2: {(np.abs(zs) > 2).sum()}, |z| > 3: {(np.abs(zs) > 3).sum()}')


if __name__ == '__main__':
    if '--summary' in sys.argv:
        summary(); sys.exit()
    from multiprocessing import Pool
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    S = sample()
    if len(sys.argv) > 3:
        S = [s for s in S if s['id'] in sys.argv[3].split(',')]
    with Pool(n) as pool:
        out = []
        for r in pool.imap_unordered(one, S):
            print({k: r.get(k) for k in ('review_id', 'esinw_dr4', 'esinw_phot', 'esinw_phot_err', 'z', 'dchi2', 'b1', 'b2', 'note')}, flush=True)
            out.append(r)
    keys = max(out, key=len).keys()
    out.sort(key=lambda r: int(r['review_id'][1:]))
    with open(os.path.join(here, 'dr4-esinw-shape-inject.csv' if INJECT else 'dr4-esinw-shape-swap.csv' if SWAP else 'dr4-esinw-shape-all.csv' if ALL else 'dr4-esinw-shape-noprior.csv' if VW > 1 else ('dr4-esinw-shape-quad.csv' if QUAD else ('dr4-esinw-shape-ldfree.csv' if LDFREE else ('dr4-esinw-shape-ld2free.csv' if LD2FREE else 'dr4-esinw-shape.csv')))), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(keys), lineterminator='\n', restval=''); w.writeheader(); w.writerows(out)

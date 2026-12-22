"""R2347 (TIC 234527336): can a slow change of the pair's period (a long-period fourth body, seen over 2018-2026 as a
quadratic term in the eclipse times) put the pre-2020 times early while keeping 2020-2026?
Same data and weights as r2347_asassn.py --floor (27 TESS times with a 3-min floor, 6 TESS |cos i|, Earthshine's ASAS-SN
half-year depths and shifts, TESS's grazing 2018 primaries), with one more parameter: q, added to every model eclipse time
as q * ((t - 2023.0 yr))^2 (q in min per yr^2). Fitted from the 3-min-floor solution with q started at 0, -1 and -2, and with
q held at a grid of values (orbit refitted each time).
Options:
  --pernight  errata's per-night ASAS-SN times (r2347-asassn-pernight-times.csv, 30 eclipses, inflated errors) in place of
              the half-year shifts, fitted directly with one free constant; prints their chi2.
  --points    r2347_asassn_points.py's separate primary and secondary half-year shifts in place of the half-year shifts.
  --tess      the 27 TESS times and the six TESS |cos i| only.
  --basin     from the best q-free fit (r2347-quad.json): refits with q held at 0 and with q free (with --tess: TESS only).
  --rms       TESS timing rms and chi2 at a 0.5-min floor for the saved fits (r2347-quad-rms-output.txt).
  --masses    pairs of 0.85 + 1.0 and 1.4 + 1.7 Msun, q free (with --pernight: from r2347-quad-pernight.json).
Each mode writes r2347-quad-<mode>.json and its output is r2347-quad-<mode>-output.txt.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_quad.py > reviews/duet-findings/triples/r2347-quad-output.txt
Writes r2347-quad.json (or r2347-quad-points.json). Needs numpy, scipy, pandas, rebound."""
import os, sys, json, math, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_asassn as A
import r2347_nbody as N

TREF = (2023.0 - 2014.936)*365.25
Q = [0.0]
_model = N.model


def model_q(p):
    r = _model(p)
    if r is None: return None
    t, c, n = r
    return t + Q[0]*((t - TREF)/365.25)**2/1440, c, n


N.model = model_q
N.ERR = np.hypot(N.ERR*1440, 3.0)/1440            # the 3-min floor of r2347_asassn.py --floor
POINTS = '--points' in sys.argv
TESS = '--tess' in sys.argv
NIGHT = '--pernight' in sys.argv

if POINTS:
    PT = pd.read_csv(os.path.join(HERE, 'r2347-asassn-points.csv'))
    PT = PT[(PT.kind != 'both') & ~PT.edge & (PT.inj_sd < 30)].reset_index(drop=True)
    PT_T, PT_K = [], []
    for _, r in PT.iterrows():
        tp, kk = A.CYC[r.half] if r.half in A.CYC else (None, None)
        if tp is None:
            n = np.arange(math.ceil((A.yr2btjd(r.half) - A.LINE_T0)/A.LINE_P), math.floor((A.yr2btjd(r.half + 0.5) - A.LINE_T0)/A.LINE_P) + 1)
            tp = np.r_[A.LINE_T0 + n*A.LINE_P, A.LINE_T0 + (n + 0.573)*A.LINE_P]; kk = np.r_[['P']*len(n), ['S']*len(n)]
        m = kk == r.kind
        PT_T.append(tp[m]); PT_K.append(kk[m])
    FL = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
    REFX = FL['x']
    _q = Q[0]; Q[0] = 0.0
    PT_REF = [A.at(REFX, t, k)[0] for t, k in zip(PT_T, PT_K)]     # the points' reference: the 3-min-floor fit (q 0)
    Q[0] = _q


def extra_points(x, c0):
    rs = []
    for i, r in PT.iterrows():
        m = A.at(x, PT_T[i], PT_K[i])
        if m is None: return None
        sh = np.mean((m[0] - PT_REF[i])*1440)
        rs.append((sh + c0 - r.shift_min)/r.inj_sd)
    return np.array(rs)


if NIGHT:
    # errata's per-night ASAS-SN table: time = predict2347.csv's conjunction for that cycle + shift; fitted directly
    PN = pd.read_csv(os.path.join(HERE, 'r2347-asassn-pernight-times.csv'))
    PN_T = PN.t_btjd.values; PN_K = PN.kind.values; PN_E = PN.err_min_inflated.values


def extra_night(x, c0):
    m = A.at(x, PN_T, PN_K)
    if m is None or not np.all(np.isfinite(m[0])): return None
    return ((PN_T - m[0])*1440 - c0)/PN_E


def Fq(p, qfix=None):
    if qfix is None: Q[0] = p[-1]; p = p[:-1]
    else: Q[0] = qfix
    x, nuis = list(p[:12]), p[12:]
    base = N.F(x)
    if TESS: return base
    try: e = A.extra(x, nuis)
    except Exception: e = None
    if e is None: return np.r_[base, np.full(40, 1e3)]
    if NIGHT:
        en = extra_night(x, nuis[2])
        if en is None: return np.r_[base, np.full(40, 1e3)]
        return np.r_[base, en, e[1], e[2]]
    if POINTS:
        ep = extra_points(x, nuis[2])
        if ep is None: return np.r_[base, np.full(40, 1e3)]
        return np.r_[base, ep, e[1], e[2]]
    return np.r_[base, e[0], e[1], e[2]]


def job(args):
    p0, qfix = args
    lo, hi, xs = list(A.LO), list(A.HI), list(A.XS)
    if qfix is None: lo, hi, xs = lo + [-6.0], hi + [6.0], xs + [0.1]
    p0 = np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(lambda z: Fq(z, qfix), p0, bounds=(lo, hi), x_scale=xs, max_nfev=60)
    return list(r.x), float(np.sum(r.fun**2)), qfix


def show(p, c, qfix):
    q = p[-1] if qfix is None else qfix
    x = p[:12] if qfix is None else p[:12]
    nuis = p[12:15]
    Q[0] = q
    base = N.F(list(x)); nt = len(N.TOB)
    e = A.extra(list(x), nuis)
    print(f'  q {q:+.2f} min/yr^2  chi2 {c:.1f}: TESS times {np.sum(base[:nt]**2):.1f} (27), |cos i| {np.sum(base[nt:]**2):.1f} (6), '
          f'ASAS-SN depths {np.sum(e[2]**2):.1f} (16), 2018 primaries {np.sum(e[1]**2):.1f} (oc {e[4]:+.1f}, seen -7)')
    print('    ' + N.summary(list(x), float(np.sum(base**2))))
    if NIGHT:
        en = extra_night(list(x), nuis[2])
        print(f'    ASAS-SN per-night times chi2 {np.sum(en**2):.1f} for {len(en)} (constant {nuis[2]:+.1f} min)')
    sh = e[3]
    print('    ASAS-SN half-year shifts model/seen: ' + '  '.join(f'{y:.1f} {s:+.0f}/{o:+.0f}' for y, s, o, k in
                                                       zip(A.H.half_year, sh, A.H.shift_min, A.SHM) if k))


def job_mass(args):
    m1, m2, p0 = args
    N.M1, N.M2 = m1, m2
    return (m1, m2) + job((p0, None))


if __name__ == '__main__' and '--rms' in sys.argv:
    # TESS timing residuals (rms, and chi2 with a 0.5-min floor in place of the 3-min one) for the saved fits
    E0 = np.sqrt(np.maximum((N.ERR*1440)**2 - 9.0, 0))
    def tess(p, q):
        Q[0] = q; t = N.model(list(p[:12]))[0]; r = (N.TOB - t)*1440
        return np.sqrt(np.mean(r**2)), np.sum((r/np.hypot(E0, 0.5))**2)
    fl = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]['x']
    rows = [('3-min-floor fit without the term (r2347-nbody-asassn-floor.json)', fl, 0.0)]
    for f in ('r2347-quad.json', 'r2347-quad-pernight.json'):
        d = json.load(open(os.path.join(HERE, f)))
        b = min(d['free'], key=lambda o: o['chi2'])['p']; z = [o for o in d['grid'] if o['q'] == 0.0][0]['p']
        rows += [(f'{f} best, q free', b, b[15]), (f'{f}, q held at 0', z, 0.0)]
    for f in ('r2347-quad-basin-tess.json',):
        d = json.load(open(os.path.join(HERE, f)))
        rows += [(f'{f}, TESS only, q held at 0', d[0]['p'], 0.0), (f'{f}, TESS only, q free', d[1]['p'], d[1]['p'][15])]
    print('TESS eclipse times (27): rms and chi2 at a 0.5-min floor')
    for lab, p, q in rows:
        rms, c = tess(p, q)
        print(f'  {lab:60s} q {q:+.2f}: rms {rms:.2f} min, chi2 {c:.1f}')
    sys.exit()


if __name__ == '__main__' and '--masses' in sys.argv:
    # the pair's masses are assumed (1.1 + 1.3 Msun): is the slow term still wanted for lighter or heavier pairs?
    qb = min(json.load(open(os.path.join(HERE, f'r2347-quad{"-pernight" if NIGHT else ""}.json')))['free'], key=lambda o: o['chi2'])['p']
    p0 = np.array(qb)
    jobs = [(m1, m2, p0) for m1, m2 in ((0.85, 1.0), (1.4, 1.7))]
    jobs += [(m1, m2, np.r_[p0[:15], 0.0]) for m1, m2 in ((0.85, 1.0), (1.4, 1.7))]
    with mp.Pool(4) as pool: out = pool.map(job_mass, jobs)
    print('Pair masses other than 1.1 + 1.3 Msun, q free (started at the best q and at 0):')
    for m1, m2, p, c, qf in out:
        N.M1, N.M2 = m1, m2
        print(f'pair {m1} + {m2} Msun:'); show(p, c, qf)
    sys.exit()


if __name__ == '__main__' and '--basin' in sys.argv:
    # is the gain the quadratic term or the e2 ~ 0.1 orbit it led to? Start from the best q-free solution and refit
    # with q held at 0 (all data and TESS only) and with q free on TESS only
    qb = min(json.load(open(os.path.join(HERE, 'r2347-quad.json')))['free'], key=lambda o: o['chi2'])['p']
    p12 = np.array(qb[:15])
    jobs = [(p12, 0.0), (np.r_[p12, qb[15]], None)]
    with mp.Pool(2) as pool: out = pool.map(job, jobs)
    lab = 'TESS only' if TESS else 'all data'
    print(f'From the best q-free solution (q {qb[15]:+.2f}, e2 {qb[6]**2 + qb[7]**2:.2f}), {lab}:')
    for (p, c, qf), nm in zip(out, ('q held at 0', 'q free')):
        print(nm); show(p, c, qf)
    json.dump([dict(p=p, chi2=c, q=qf) for p, c, qf in out], open(os.path.join(HERE, f'r2347-quad-basin{"-tess" if TESS else ""}.json'), 'w'))
    sys.exit()

if __name__ == '__main__':
    FL = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
    p0 = np.array(FL['x'] + FL['nuis'])
    tag = '-points' if POINTS else '-tess' if TESS else '-pernight' if NIGHT else ''
    with mp.Pool(4) as pool:
        free = pool.map(job, [(np.r_[p0, q], None) for q in (0.0, -1.0, -2.0, 1.0)])
        grid = pool.map(job, [(p0, q) for q in (-3.0, -2.0, -1.0, 0.0, 1.0)])
    print('q free (started at 0, -1, -2, +1; 60 iterations):')
    for p, c, qf in sorted(free, key=lambda o: o[1]): show(p, c, qf)
    print('\nq held (orbit refitted):')
    for p, c, qf in grid: show(p, c, qf)
    json.dump(dict(free=[dict(p=p, chi2=c) for p, c, _ in free], grid=[dict(q=qf, p=p, chi2=c) for p, c, qf in grid]),
              open(os.path.join(HERE, f'r2347-quad{tag}.json'), 'w'))

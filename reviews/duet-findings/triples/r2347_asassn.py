"""R2347 (TIC 234527336): the three-body fit with Earthshine's ASAS-SN g measurements (2019-2026) added.
ASAS-SN light curves themselves are not in the repository: Earthshine fitted them (4,467 points, 469 inside eclipses) with
this folder's physical eclipse model at the 234.5-d solution's |cos i| per cycle, and reported per half-year
  - a depth scale s against that solution's primary depth (16 half-years, 2019.0-2026.5), and
  - a time shift against that solution (9 half-years with enough points inside eclipses), each with errors from injections.
Those numbers are r2347-asassn-halfyears.csv. They are turned into constraints on any solution x:
  - depth: observed g depth = s * (the 234.5-d solution's depth). Each half-year's effective date is where the 234.5-d
    solution's TESS-band primary depth equals Earthshine's listed model depth (so the date follows where the visits fell).
    The model g depth is r2347_model.py's primary depth at |cos i| of x on that date, with the g-band surface-brightness
    ratio J_g and third light L3_g free (two numbers for all half-years);
  - time: the mean over the half-year's primaries and secondaries of (t_x - t_234.5), against the shift, plus one free
    constant (so only the differences between half-years count);
  - 2018: TESS's grazing sector-2 primaries (r2347_2018.py) sit 7 min before that script's 2020-25 primary line (P 13.282375,
    T0 BTJD 3026.297257; -2 to -8 min across its fits), given an 8-min error.
These are added to r2347_s104.py's data (27 TESS eclipse times, 6 |cos i|), and the fit is rerun from four starts.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_asassn.py > reviews/duet-findings/triples/r2347-asassn-output.txt
Writes r2347-nbody-asassn.json."""
import os, sys, json, math, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_nbody as N
import r2347_model as M

BEST = json.load(open(os.path.join(HERE, 'r2347-model-best.json')))
ES = json.load(open(os.path.join(HERE, 'r2347-nbody-earthshine.json')))
S104 = json.load(open(os.path.join(HERE, 'r2347-nbody-s104.json')))
REF = json.load(open(os.path.join(HERE, 'r2347-nbody-refined.json')))
X0 = ES[0]['x']                      # Earthshine's 234.5-d solution: the reference of the ASAS-SN numbers
H = pd.read_csv(os.path.join(HERE, 'r2347-asassn-halfyears.csv'))
ECW, ESW = 0.111, -0.005
LINE_P, LINE_T0 = 13.282427766, 3026.2948215          # r2347_model.py's ephemeris: only to list each half-year's cycles
L18_P, L18_T0 = 13.282375, 3159.121007 - 10*13.282375  # r2347_2018.py's primary line, which its shifts are against
C2018 = np.array([-125, -124]); O2018, E2018 = -7.0, 8.0

# sector 104's four times, as in r2347_s104.py
b = pd.read_csv(os.path.join(HERE, 'r2347-band.csv')); b = b[b.sector == 104]
SH = {'P': 0.83, 'S': -0.88}
T104 = np.array([t + SH[k]/1440 for t, k in zip(b.t_fit, b.kind)])
o = np.argsort(np.r_[N.TOB, T104])
N.TOB = np.r_[N.TOB, T104][o]; N.KIND = np.r_[N.KIND, b.kind.values][o]; N.ERR = np.r_[N.ERR, np.ones(len(T104))/1440][o]


def yr2btjd(y): return (y - 2014.936)*365.25


def at(x, ts, kinds):
    keep = (N.TOB, N.KIND, N.ERR, N.EPT)
    o = np.argsort(ts); ts = np.asarray(ts, float)[o]; kinds = np.asarray(kinds)[o]
    N.TOB, N.KIND, N.ERR, N.EPT = ts, kinds, np.ones(len(ts)), ts
    try: r = N.model(x)
    finally: N.TOB, N.KIND, N.ERR, N.EPT = keep
    if r is None: return None
    inv = np.empty_like(o); inv[o] = np.arange(len(o))
    return r[0][inv], r[1][inv]


def depth(ci, J=BEST['J'], L3=BEST['L3']):
    return 1e3*(1 - M.flux(np.array([0.0]), 'P', abs(ci), ECW, ESW, BEST['r1'], BEST['r2'], J, L3, 0.0)[0])


# primary and secondary conjunction times in each half-year (nominal; the model returns the actual ones)
CYC = {}
for y in H.half_year:
    n = np.arange(math.ceil((yr2btjd(y) - LINE_T0)/LINE_P), math.floor((yr2btjd(y + 0.5) - LINE_T0)/LINE_P) + 1)
    CYC[y] = (np.r_[LINE_T0 + n*LINE_P, LINE_T0 + (n + 0.573)*LINE_P], np.r_[['P']*len(n), ['S']*len(n)])
ALLT = np.concatenate([CYC[y][0] for y in H.half_year] + [L18_T0 + C2018*L18_P])
ALLK = np.concatenate([CYC[y][1] for y in H.half_year] + [['P']*len(C2018)])

# effective date of each half-year's depth: where the 234.5-d solution's primary depth matches Earthshine's listed one
_r0 = at(X0, ALLT, ALLK)
T0SOL = _r0[0]
TEFF = []
for y, d in zip(H.half_year, H.model_depth_sol0_ppt):
    tp, kk = CYC[y]; m = (kk == 'P'); idx = np.where(np.isin(ALLT, tp[m]))[0]
    ds = np.array([depth(_r0[1][j]) for j in idx])
    TEFF.append(ALLT[idx][np.argmin(np.abs(ds - d))] if d < 297.0 else ALLT[idx][len(idx)//2])
TEFF = np.array(TEFF)
OBS_D = H.scale.values*H.model_depth_sol0_ppt.values; OBS_DE = H.scale_err.values*H.model_depth_sol0_ppt.values
SHM = H.shift_min.notna().values


def extra(x, nuis):
    """residuals of the ASAS-SN depths, shifts and the 2018 primaries for solution x; nuis = J_g, L3_g, constant (min)"""
    Jg, L3g, c0 = nuis
    r = at(x, np.r_[ALLT, TEFF], np.r_[ALLK, ['P']*len(TEFF)])
    if r is None or not np.all(np.isfinite(r[0])): return None
    tt, ci = r[0][:len(ALLT)], r[1][len(ALLT):]
    dt = (tt - T0SOL)*1440
    sh, j = [], 0
    for y in H.half_year:
        n = len(CYC[y][0]); sh.append(np.mean(dt[j:j + n])); j += n
    sh = np.array(sh)
    rs = (sh[SHM] + c0 - H.shift_min.values[SHM])/H.shift_sd_min.values[SHM]
    t18 = tt[-len(C2018):]; oc18 = np.mean((t18 - (L18_T0 + C2018*L18_P))*1440)
    r18 = np.array([(oc18 - O2018)/E2018])
    md = np.array([depth(c, Jg, L3g) for c in ci])
    rd = (md - OBS_D)/OBS_DE
    return rs, r18, rd, sh + c0, oc18, md, ci


def Fall(p):
    x, nuis = list(p[:12]), p[12:]
    base = N.F(x)
    e = None
    try: e = extra(x, nuis)
    except Exception: e = None
    if e is None: return np.r_[base, np.full(len(H) + SHM.sum() + 1, 1e3)]
    return np.r_[base, e[0], e[1], e[2]]


LO = list(N.LO) + [0.3, 0.0, -60]; HI = list(N.HI) + [3.0, 0.6, 60]; XS = list(N.XS) + [0.01, 0.005, 0.5]


def fit_nuis(x):
    """best J_g, L3_g, constant for a fixed solution"""
    def f(z):
        e = extra(x, z)
        return np.full(len(H) + SHM.sum() + 1, 1e3) if e is None else np.r_[e[0], e[1], e[2]]
    r = least_squares(f, [BEST['J'], BEST['L3'], 0.0], bounds=([0.3, 0.0, -60], [3.0, 0.6, 60]), max_nfev=200)
    return list(r.x)


def job(x):
    z = fit_nuis(x); p0 = np.clip(list(x) + z, np.array(LO) + 1e-9, np.array(HI) - 1e-9)
    c0 = float(np.sum(Fall(p0)**2))
    r = least_squares(Fall, p0, bounds=(LO, HI), x_scale=XS, max_nfev=500)
    return c0, list(r.x), float(np.sum(r.fun**2))


def report(p, label):
    x, nuis = list(p[:12]), p[12:]
    base = N.F(x); nt = len(N.TOB)
    rs, r18, rd, sh, oc18, md, ci = extra(x, nuis)
    tot = float(np.sum(base**2) + np.sum(rs**2) + np.sum(r18**2) + np.sum(rd**2))
    print(f'{label}: total chi2 {tot:.1f} = TESS times {np.sum(base[:nt]**2):.1f} (27) + TESS |cos i| {np.sum(base[nt:]**2):.1f} (6)'
          f' + ASAS-SN shifts {np.sum(rs**2):.1f} (9) + 2018 primaries {np.sum(r18**2):.1f} (1) + ASAS-SN depths {np.sum(rd**2):.1f} (16)')
    print('   ' + N.summary(x, float(np.sum(base**2))))
    print(f'   g band: J_g {nuis[0]:.3f}  L3_g {nuis[1]:.3f}  shift constant {nuis[2]:+.1f} min;  2018 primaries {oc18:+.1f} min against the line (seen {O2018:+.0f})')
    print('   half-year  date      |cos i|  depth model/seen (ppt)   shift model/seen (min)')
    k = 0
    for i, y in enumerate(H.half_year):
        s = f'{sh[i]:+6.1f} / {H.shift_min.values[i]:+6.1f} +- {H.shift_sd_min.values[i]:.1f}' if SHM[i] else ''
        print(f'   {y:.1f}     {2014.936 + TEFF[i]/365.25:.2f}   {abs(ci[i]):.4f}   {md[i]:6.1f} / {OBS_D[i]:6.1f} +- {OBS_DE[i]:5.1f}   {s}')
    # end of eclipses: first primary after 2026.9 with depth (TESS band) under 2 ppt
    ts = LINE_T0 + np.arange(math.ceil((yr2btjd(2026.9) - LINE_T0)/LINE_P), math.ceil((yr2btjd(2030.0) - LINE_T0)/LINE_P))*LINE_P
    r = at(x, ts, ['P']*len(ts))
    dd = np.array([depth(c) for c in r[1]])
    end = next((2014.936 + t/365.25 for t, d in zip(ts, dd) if d < 2.0), None)
    yrs = [2027.0, 2027.5, 2028.0, 2028.5]
    dsel = [dd[np.argmin(np.abs(ts - yr2btjd(y)))] for y in yrs]
    print('   TESS-band primary depth 2027.0/2027.5/2028.0/2028.5: ' + ' '.join(f'{d:.0f}' for d in dsel) + f' ppt; eclipses end ' + (f'~{end:.2f}' if end else 'after 2030'))
    return tot


if __name__ == "__main__" and "--starts" not in sys.argv and "--floor" not in sys.argv and "--masses" not in sys.argv:
    print('Reference solutions with only J_g, L3_g and the constant fitted:')
    starts = [('Earthshine 234.5 d (ASAS-SN reference)', ES[0]['x']), ('234-d refit with sector 104 (catalogue)', S104[0]['x']),
              ('Earthshine 240.3 d', ES[1]['x']), ('263-d refit with sector 104', S104[1]['x'])]
    for name, x in starts:
        report(list(x) + fit_nuis(x), name)
    with mp.Pool(4) as pool: out = pool.map(job, [x for _, x in starts])
    print('\nRefits of all 12 orbit parameters with J_g, L3_g and the constant (500 evaluations):')
    res = []
    for (name, _), (c0, p, c) in sorted(zip(starts, out), key=lambda o: o[1][2]):
        report(p, f'from {name} (chi2 {c0:.1f})')
        res.append(dict(start=name, x=p[:12], nuis=p[12:], chi2=c))
    json.dump(res, open(os.path.join(HERE, 'r2347-nbody-asassn.json'), 'w'))


def job_long(p0):
    p0 = np.clip(p0, np.array(LO) + 1e-9, np.array(HI) - 1e-9)
    r = least_squares(Fall, p0, bounds=(LO, HI), x_scale=XS, max_nfev=800)
    return list(r.x), float(np.sum(r.fun**2))


if __name__ == '__main__' and '--starts' in sys.argv:
    # can any orbit near the 234-d basin also put 2018 and 2019.5 early? Eight starts spread around the joint fit
    best = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn.json')))[0]
    xb = np.array(best['x'] + best['nuis'])
    rng = np.random.default_rng(2347)
    starts = []
    for P2 in (222.0, 228.0, 240.0, 246.0):
        for dw in (-40.0, 40.0):
            p = xb.copy(); p[5] = P2
            e2 = p[6]**2 + p[7]**2; w2 = math.atan2(p[7], p[6]) + math.radians(dw)
            p[6], p[7] = math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2)
            p[8] += rng.uniform(-20, 20); p[9] += rng.uniform(-0.1, 0.1)
            starts.append(p)
    with mp.Pool(4) as pool: out = pool.map(job_long, starts)
    print('\nEight further starts (P2 222-246 d, w2 +-40 deg, 800 evaluations):')
    res = []
    for p, c in sorted(out, key=lambda o: o[1]):
        report(p, f'start P2 {p[5]:.1f}')
        res.append(dict(x=p[:12], nuis=p[12:], chi2=c))
    json.dump(res, open(os.path.join(HERE, 'r2347-nbody-asassn-starts.json'), 'w'))


if __name__ == '__main__' and '--floor' in sys.argv:
    # the model misses TESS's times by several minutes (chi2 ~11 a time at a 0.5-min floor), so the times outweigh every
    # |cos i|; refit with a 3-min floor on the TESS times (Earthshine's joint fits scale theirs by 3.2 with a 2.8-min jitter)
    N.ERR = np.hypot(N.ERR*1440, 3.0)/1440
    sols = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn.json')))
    starts = [np.array(sols[0]['x'] + sols[0]['nuis']), np.array(list(ES[0]['x']) + fit_nuis(ES[0]['x']))]
    with mp.Pool(2) as pool: out = pool.map(job_long, starts)
    print('\nWith a 3-min floor on the TESS times (800 evaluations; TESS times chi2 below is at the 3-min floor):')
    res = []
    for p, c in sorted(out, key=lambda o: o[1]):
        report(p, f'3-min floor, P2 {p[5]:.1f}')
        res.append(dict(x=p[:12], nuis=p[12:], chi2=c))
    json.dump(res, open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json'), 'w'))


def job_mass(args):
    m1, m2, p0 = args
    N.M1, N.M2 = m1, m2
    p, c = job_long(p0)
    return m1, m2, p, c


if __name__ == '__main__' and '--masses' in sys.argv:
    # the pair's masses are assumed (1.1 + 1.3 Msun); do lighter or heavier pairs move 2018 and 2019.5 earlier? (3-min floor)
    N.ERR = np.hypot(N.ERR*1440, 3.0)/1440
    ff = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
    p0 = np.array(ff['x'] + ff['nuis'])
    with mp.Pool(4) as pool: out = pool.map(job_mass, [(0.85, 1.0, p0), (1.0, 1.15, p0), (1.25, 1.5, p0), (1.4, 1.7, p0)])
    print('\nPair masses other than 1.1 + 1.3 Msun (3-min floor, 800 evaluations from the 3-min-floor fit):')
    res = []
    for m1, m2, p, c in out:
        N.M1, N.M2 = m1, m2
        report(p, f'pair {m1} + {m2} Msun')
        res.append(dict(m1=m1, m2=m2, x=p[:12], nuis=p[12:], chi2=c))
    json.dump(res, open(os.path.join(HERE, 'r2347-nbody-asassn-masses.json'), 'w'))

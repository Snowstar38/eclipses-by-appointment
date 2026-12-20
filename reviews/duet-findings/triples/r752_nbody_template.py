"""R752 (TIC 64829183, 43.143 d) three-body fit on the fixed-shape eclipse times of r752_template_times.py.
Eclipses used (QLP SAP flux): primaries of sectors 16, 24, 57 and 77; secondaries of 17 (egress in flagged cadences, kept),
24, 57 (egress partly missing, flagged cadences kept) and 84. The sector 16 secondary is left out (its egress lies in
flagged cadences with 8.6 ppt scatter). Time errors: fit error with a 0.5-min floor (QLP and TESS-SPOC differ by up to
3.8 min on sector 57's primary; QLP, cube and TESS-SPOC agree on 77's). Durations: the trapezoid T14 of
r752-events.csv for the six fully covered eclipses (0.05-h floor); the two partial secondaries carry no duration.
Model: r692_nbody.Model with R752's numbers (DR4 SB2 K1 53.48, K2 54.71 km/s, inner e 0.284; NssMultipleOrbits SB2SB1
outer P2 2,275.3 +- 3.2 d, e2 0.248 +- 0.067, omega2 39.2 +- 15.0 deg, K 2.68 +- 0.16 km/s, periastron BTJD 1843.7 +- 101).
Fits: (a) the pair alone (0.01 Msun third body); (b) coplanar, outer P2, e2, omega2, periastron and m3 free with DR4's
values and K as Gaussian priors, started from eight outer phases; (c) DR4's tertiary exactly as published; (d) tilted,
outer inclination and node free, started from DR4-prior best fits.
Run from the repository root:  python3 reviews/duet-findings/triples/r752_nbody_template.py > reviews/duet-findings/triples/r752-nbody-template-output.txt
  then  python3 reviews/duet-findings/triples/r752_nbody_template.py --tilt >> reviews/duet-findings/triples/r752-nbody-template-output.txt"""
import math, sys, os, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r692_nbody as N

D = N.D
tt = pd.read_csv(D + 'r752-template-times.csv'); tr = pd.read_csv(D + 'r752-events.csv')
USE = [(16, 'P', 0, 0), (17, 'S', 0, 1), (24, 'S', 4, 0), (24, 'P', 5, 0), (57, 'S', 25, 1), (57, 'P', 26, 0), (77, 'P', 38, 0), (84, 'S', 42, 0)]
FULL = {(16, 'P'), (24, 'S'), (24, 'P'), (57, 'P'), (77, 'P'), (84, 'S')}
rows = []
for s, k, cy, fl in USE:
    r = tt[(tt.sector == s) & (tt['product'] == 'qlp') & (tt.kind == k) & (tt.flagged_kept == fl)].iloc[0]
    d = tr[(tr.sector == s) & (tr.kind == ('pri' if k == 'P' else 'sec')) & (tr['product'] == 'qlp')]
    T14 = float(d.T14_h.iloc[0]) if ((s, k) in FULL and len(d)) else 23.0
    eT = float(d.T14_err_h.iloc[0]) if ((s, k) in FULL and len(d)) else 1e3
    rows.append((s, k, r.t_mid, r.t_err_min, T14, eT))
ev = pd.DataFrame(rows, columns=['sector', 'kind', 't', 'e_min', 'T14', 'eT14']).sort_values('t').reset_index(drop=True)
N.TOB = ev.t.values; N.KIND = ev.kind.values; N.SEC = ev.sector.values
N.ERR = np.hypot(ev.e_min.values, 0.5)/1440; N.T14 = ev.T14.values/24; N.ET14 = np.hypot(ev.eT14.values, 0.05)/24
o = pd.read_csv(D + 'dr4-sb-tertiary-orbits.csv').set_index('row_id').loc['R752']
N.K1, N.K2i = 53.483363973308, 54.71494756206804; E1 = 0.2836819838816615
N.MSIN3 = 1.0361e-7*(N.K1+N.K2i)**3*o.period*(1-E1**2)**1.5
N.DR4 = DR4 = dict(P=o.period2, eP=o.period2_error, e=o.eccentricity2, ee=o.eccentricity2_error, w=math.radians(o.arg_periastron2),
                   ew=math.radians(o.arg_periastron2_error), T=o.t_periastron2 + 936.875, eT=o.t_periastron2_error,
                   K=o.semi_amplitude_primary2, eK=o.semi_amplitude_primary2_error)
N.HW = 1.0; N.SWIN = 10.0
TOB, KIND, n = N.TOB, N.KIND, len(N.TOB)
# P1, a1, b1, Tc, i1, P2, a2, b2, T2, lm3, S (+ inc2, node2)
LO = [43.0, -0.8, -0.8, 2795, 85.0, 2200, -0.95, -0.95, 0, -2.5, 3.0]
HI = [43.3, 0.8, 0.8, 2850, 90.0, 2350, 0.95, 0.95, 5000, 0.5, 25.0]
XS = [1e-5, 0.003, 0.003, 0.002, 0.05, 2.0, 0.02, 0.02, 20.0, 0.03, 0.05]

def chi(M, r):
    return float(np.sum(r.fun[:n]**2)), float(np.sum(r.fun[n:2*n]**2)), float(np.sum(r.fun[2*n:]**2))

def resid(M, p):
    mt, md = M.events(p); return ' '.join(f'{KIND[j]}{N.SEC[j]} {(TOB[j]-mt[j])*1440:+.1f}' for j in range(n))

def fit_free(p0, tilt=False, nfev=200):
    M = N.Model(tilt); lo, hi, xs = list(LO), list(HI), list(XS)
    if tilt: lo += [20, -180]; hi += [160, 180]; xs += [1.0, 2.0]
    r = least_squares(lambda q: M.F(list(q)), np.clip(p0, np.array(lo)+1e-9, np.array(hi)-1e-9), bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    return r, M

def fit_fixed_outer(p0, outer, nfev=100):
    """inner elements and S free; outer (P2, a2, b2, T2, lm3) held"""
    M = N.Model(); idx = [0, 1, 2, 3, 4, 10]
    def full(z): q = list(p0); [q.__setitem__(i, v) for i, v in zip(idx, z)]; q[5:10] = outer; return q
    lo = [LO[i] for i in idx]; hi = [HI[i] for i in idx]; xs = [XS[i] for i in idx]
    r = least_squares(lambda z: M.F(full(z))[:2*n], np.clip([p0[i] for i in idx], np.array(lo)+1e-9, np.array(hi)-1e-9), bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    return r, M, full(r.x)

def phase_job(k):
    T2 = DR4['T'] + k*DR4['P']/8; e2, w2 = DR4['e'], DR4['w']
    p0 = list(P0[:5]) + [DR4['P'], math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2), T2, math.log10(0.5), P0[10]]
    r, M = fit_free(p0); return k, list(r.x), chi(M, r)

P0 = None
if __name__ == '__main__' and '--tilt' not in sys.argv:
    print(f'R752 / TIC 64829183: {n} eclipses, ' + ' '.join(f'{KIND[j]}{N.SEC[j]}' for j in range(n)))
    tc0 = 2800.0 + ((1759.4457 - 2800.0) % 43.1422); w = math.radians(10.6)
    e2, w2 = DR4['e'], DR4['w']; outer_dr4 = [DR4['P'], math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2), DR4['T'], -2.0]
    base = [43.1422, math.sqrt(0.274)*math.cos(w), math.sqrt(0.274)*math.sin(w), tc0, 89.0] + outer_dr4 + [6.3]
    r, M, p = fit_fixed_outer(base, outer_dr4, 150)
    ct, cd = float(np.sum(r.fun[:n]**2)), float(np.sum(r.fun[n:2*n]**2))
    print(f'(a) pair alone: chi2 times {ct:.1f}, durations {cd:.1f} (6 durations); O - model (min): {resid(M, p)}', flush=True)
    P0 = p
    od = list(outer_dr4); od[4] = math.log10(0.5)
    r, M, p = fit_fixed_outer(P0, od, 150)
    print(f'(c) DR4 tertiary as published (m3 0.50 Msun, coplanar): chi2 times {float(np.sum(r.fun[:n]**2)):.1f}, durations {float(np.sum(r.fun[n:2*n]**2)):.1f}; '
          f'model K {M.K_outer(p):.2f}; O - model (min): {resid(M, p)}', flush=True)
    print('(b) coplanar, outer orbit free under DR4 priors; start phase k/8 of P2 from DR4 periastron: chi2 times / durations / priors; m3, P2, e2, w2, T2, K', flush=True)
    with mp.Pool(8) as pool: res = pool.map(phase_job, range(8))
    res.sort(key=lambda x: sum(x[2]))
    for k, x, c in res:
        e2b = x[6]**2 + x[7]**2
        print(f'  k {k}: {c[0]:7.1f} / {c[1]:5.1f} / {c[2]:6.1f}  m3 {10**x[9]:.3f}  P2 {x[5]:.1f}  e2 {e2b:.3f}  w2 {math.degrees(math.atan2(x[7], x[6]))%360:.1f}  T2 {x[8]:.1f}  K {N.Model().K_outer(x):.2f}', flush=True)
    k, xb, cb = res[0]; M = N.Model(); print(f'  best O - model (min): {resid(M, xb)}')
    import json; json.dump(dict(coplanar=xb, chi=cb), open(D + 'r752-nbody-template-best.json', 'w'))


def tilt_job(args):
    inc2, node = args; e2, w2 = DR4['e'], DR4['w']
    m3 = 0.5/abs(math.sin(math.radians(inc2)))
    p0 = list(P0[:5]) + [DR4['P'], math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2), DR4['T'], math.log10(m3), P0[10], inc2, node]
    r, M = fit_free(p0, tilt=True, nfev=150); return inc2, node, list(r.x), chi(M, r)

def mutual(i1, i2, node):
    a, b = math.radians(i1), math.radians(i2)
    return math.degrees(math.acos(max(-1, min(1, math.cos(a)*math.cos(b) + math.sin(a)*math.sin(b)*math.cos(math.radians(node))))))

def run_tilt():
    global P0
    tc0 = 2800.0 + ((1759.4457 - 2800.0) % 43.1422); w = math.radians(10.6)
    e2, w2 = DR4['e'], DR4['w']; outer_dr4 = [DR4['P'], math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2), DR4['T'], -2.0]
    base = [43.1422, math.sqrt(0.274)*math.cos(w), math.sqrt(0.274)*math.sin(w), tc0, 89.0] + outer_dr4 + [6.3]
    r, M, P0 = fit_fixed_outer(base, outer_dr4, 150)
    print('(d) tilted, outer orbit free under DR4 priors, starts at outer inclination i2 and node: chi2 times / durations / priors; m3, e2, w2, T2, K, i2, node, mutual', flush=True)
    grid = [(i2, nd) for i2 in (45, 65, 115, 135) for nd in (-135, -45, 45, 135)]
    with mp.Pool(8) as pool: res = pool.map(tilt_job, grid)
    res.sort(key=lambda x: sum(x[3]))
    for i2, nd, x, c in res:
        e2b = x[6]**2 + x[7]**2
        print(f'  start {i2:3d}/{nd:+4d}: {c[0]:7.1f} / {c[1]:5.1f} / {c[2]:6.1f}  m3 {10**x[9]:.3f}  e2 {e2b:.3f}  w2 {math.degrees(math.atan2(x[7], x[6]))%360:.1f}  '
              f'T2 {x[8]:.1f}  K {N.Model(True).K_outer(x):.2f}  i2 {x[11]:.1f}  node {x[12]:+.1f}  mutual {mutual(x[4], x[11], x[12]):.1f}', flush=True)
    i2, nd, xb, cb = res[0]; M = N.Model(True); print(f'  best O - model (min): {resid(M, xb)}')
    mt, md = M.events(xb); print('  best model T14 (h): ' + ' '.join(f'{KIND[j]}{N.SEC[j]} {md[j]*24:.2f}' for j in range(n)))
    import json; d = json.load(open(D + 'r752-nbody-template-best.json')); d['tilted'] = xb; d['tilted_chi'] = cb
    d['tilted_all'] = [dict(start=[i2, nd], x=x, chi=c) for i2, nd, x, c in res]
    json.dump(d, open(D + 'r752-nbody-template-best.json', 'w'))

if __name__ == '__main__' and '--tilt' in sys.argv:
    run_tilt()

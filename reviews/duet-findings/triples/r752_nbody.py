"""R752 (TIC 64829183, 43.143 d): do Gaia DR4's spectroscopic tertiary (P2 2,275 d) and the pull it implies move the
eclipses as TESS sees them? Eclipse times and durations from triples/r752-events.csv (best product per eclipse;
secondaries more than 1 h off their median T14 are partial and dropped): four primaries (sectors 16, 24, 57, 77) and four
secondaries (16, 17, 24, 84).
DR4 (NssMultipleOrbits SB2SB1; house pull of December 20) gives the pair K1 53.48, K2 54.71 +- 0.24 km/s at 43.1430 d,
e 0.284 (M sin^3 i 4.99 Msun) and the pair's centre of mass on P2 2,275.3 +- 3.2 d, e2 0.248, omega2 39.2 deg, K 2.68 +- 0.16
km/s (mass function 0.0041 Msun: m3 about 0.5 Msun edge-on). Light travel alone spans 4.5 min (a sin i / c); the
tertiary's pull scales as (P1^2/P2)(1 - e2^2)^-1.5/2pi = 206 min per unit m3/M, about 19 min here.
The three-body model is r692_nbody.Model with R752's numbers (coplanar). Test: DR4's outer P2, e2, omega2 and periastron
held, m3 with DR4's K as its prior; inner orbit, i1 and R1 + R2 free (times and durations). Controls: the same with the
outer periastron moved by k/8 of P2 (k = 1..7), and the pair alone (a 0.01 Msun tertiary).
Run from the repository root:  python3 reviews/duet-findings/triples/r752_nbody.py > reviews/duet-findings/triples/r752-nbody-output.txt"""
import math, sys, os
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r692_nbody as N

D = N.D
ev = pd.read_csv(D + 'r752-events.csv')
ev = ev.sort_values('t_err').groupby(['kind', 'cycle']).head(1).sort_values('t_mid').reset_index(drop=True)
med = ev.groupby('kind').T14_h.transform('median'); ev = ev[np.abs(ev.T14_h - med) < 1.0].reset_index(drop=True)
N.TOB = ev.t_mid.values; N.KIND = np.where(ev.kind == 'pri', 'P', 'S'); N.SEC = ev.sector.values
N.ERR = np.hypot(ev.t_err.values, 0.3/1440); N.T14 = ev.T14_h.values/24; N.ET14 = np.hypot(ev.T14_err_h.values, 0.05)/24
o = pd.read_csv(D + 'dr4-sb-tertiary-orbits.csv').set_index('row_id').loc['R752']
N.K1, N.K2i = 53.483363973308, 54.71494756206804; E1 = 0.2836819838816615
N.MSIN3 = 1.0361e-7*(N.K1+N.K2i)**3*o.period*(1-E1**2)**1.5
N.DR4 = DR4 = dict(P=o.period2, eP=o.period2_error, e=o.eccentricity2, ee=o.eccentricity2_error, w=math.radians(o.arg_periastron2),
                   ew=math.radians(o.arg_periastron2_error), T=o.t_periastron2 + 936.875, eT=o.t_periastron2_error,
                   K=o.semi_amplitude_primary2, eK=o.semi_amplitude_primary2_error)
N.HW = 1.0; N.SWIN = 10.0
TOB, KIND, n = N.TOB, N.KIND, len(N.TOB)
lo = [43.0, -0.8, -0.8, 2795, 85.0, -2.5, 3.0]; hi = [43.3, 0.8, 0.8, 2850, 90.0, 0.3, 25.0]; xs = [1e-5, 0.003, 0.003, 0.002, 0.05, 0.03, 0.05]

def run(T2, z0, lm3_fixed=None):
    e2, w2 = DR4['e'], DR4['w']; A2, B2 = math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2)
    M = N.Model()
    def full(z): return [z[0], z[1], z[2], z[3], z[4], DR4['P'], A2, B2, T2, (z[5] if lm3_fixed is None else lm3_fixed), z[6]]
    def F(z):
        v = M.F(full(z)); return np.concatenate([v[:2*n], v[-1:]]) if lm3_fixed is None else v[:2*n]
    r = least_squares(F, np.clip(z0, np.array(lo)+1e-9, np.array(hi)-1e-9), bounds=(lo, hi), x_scale=xs, max_nfev=100)
    return float(np.sum(r.fun**2)), float(np.sum(r.fun[:n]**2)), float(np.sum(r.fun[n:2*n]**2)), list(r.x), M, full

if __name__ == '__main__':
    print(f'R752 / TIC 64829183: {n} eclipses ({(KIND=="P").sum()} P, {(KIND=="S").sum()} S), sectors {sorted(set(int(s) for s in N.SEC))}; M sin^3 i {N.MSIN3:.2f} Msun')
    # inner start: primary at BTJD 1759.4456; the secondary 28.960 d later gives e cos w 0.269 and the T14 ratio 24.38/22.04
    # gives e sin w 0.050 (low-e forms), so e 0.274 (DR4 0.284) and w 10.6 deg
    tc0 = 2800.0 + ((1759.4456 - 2800.0) % 43.1422); w = math.radians(10.6)
    z0 = [43.1422, math.sqrt(0.274)*math.cos(w), math.sqrt(0.274)*math.sin(w), tc0, 89.0, math.log10(0.5), 6.3]
    c0, ct0, cd0, x0, M0, f0 = run(DR4['T'], z0, lm3_fixed=-2.0)
    print(f'Pair alone (0.01 Msun tertiary): chi2 times {ct0:.1f}, durations {cd0:.1f} for {n} + {n}; inner e {x0[1]**2+x0[2]**2:.3f}, '
          f'w {math.degrees(math.atan2(x0[2], x0[1]))%360:.1f} deg, i1 {x0[4]:.2f}, R1 + R2 {x0[6]:.2f} Rsun')
    mt, md = M0.events(f0(x0)); print('   O - model (min): ' + ' '.join(f'{KIND[j]}{N.SEC[j]} {(TOB[j]-mt[j])*1440:+.1f}' for j in range(n)))
    print('DR4 outer orbit held, periastron moved by k/8 P2 (k = 0 is DR4): chi2 total (times + durations + K prior) / times / durations, m3, model K')
    res = []
    for k in range(8):
        T2 = DR4['T'] + k*DR4['P']/8
        best = None
        for lm in (math.log10(0.4),):
            out = run(T2, x0[:5] + [lm, x0[6]])
            if best is None or out[0] < best[0]: best = out
        c, ct, cd, x, M, full = best; res.append((k, c, ct, cd))
        print(f'  k {k}: {c:8.1f} / {ct:7.1f} / {cd:6.1f}  m3 {10**x[5]:.3f}  model K {M.K_outer(full(x)):.2f} (DR4 {DR4["K"]:.2f} +- {DR4["eK"]:.2f})', flush=True)
        if k == 0:
            mt, md = M.events(full(x))
            print('   O - model (min): ' + ' '.join(f'{KIND[j]}{N.SEC[j]} {(TOB[j]-mt[j])*1440:+.1f}' for j in range(n)))
    better = sum(1 for r in res[1:] if r[2] <= res[0][2])
    print(f'Outer phases fitting the times at least as well as DR4\'s own: {better} of 7')
    # DR4's tertiary at the mass its K gives (0.50 Msun edge-on: model K 2.69 km/s), nothing about it fitted
    c, ct, cd, x, M, full = run(DR4['T'], x0[:5] + [math.log10(0.5), x0[6]], lm3_fixed=math.log10(0.5))
    mt, md = M.events(full(x))
    print(f'DR4 tertiary as published, m3 0.50 Msun held: chi2 times {ct:.1f}, durations {cd:.1f}; O - model (min): '
          + ' '.join(f'{KIND[j]}{N.SEC[j]} {(TOB[j]-mt[j])*1440:+.1f}' for j in range(n)))

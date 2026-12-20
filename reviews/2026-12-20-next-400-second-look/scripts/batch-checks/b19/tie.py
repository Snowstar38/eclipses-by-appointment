"""Orbit tie for a given photometric ephemeris: tie.py TIC P eP T0 eT0  (same maths as second_look.orbit_check)"""
import sys, csv, math
import numpy as np
ROOT = '/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
tic = sys.argv[1]; P, eP, T0, eT = [float(v) for v in sys.argv[2:6]]
orow = [r for r in csv.DictReader(open(ROOT + '/orbits/orbit-inputs.csv', encoding='utf-8-sig')) if r['tic'] == tic][0]
def wrap(x): return (x + 0.5) % 1 - 0.5
def conj(q, side):
    Pq, e, om, Tp = q
    v = (np.pi / 2 if side == 'A' else 3 * np.pi / 2) - om
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(v / 2), np.sqrt(1 + e) * np.cos(v / 2))
    return Tp + ((E - e * np.sin(E)) / (2 * np.pi) % 1) * Pq
q = np.array([float(orow[k]) for k in ('period', 'eccentricity', 'arg_periastron', 't_periastron')])
err = np.array([float(orow[k + '_error']) for k in ('period', 'eccentricity', 'arg_periastron', 't_periastron')])
q[2] = np.deg2rad(q[2]); err[2] = np.deg2rad(err[2]); q[3] += 936.875
C = np.eye(4)
for j in range(1, 4):
    for i in range(j):
        try: C[i, j] = C[j, i] = float(orow[f'corr_{i}{j}'])
        except ValueError: pass
cov = C * np.outer(err, err)
n = round((q[3] - T0) / P); te = T0 + n * P
ete = math.hypot(eT, abs(n) * eP)
print('Gaia P %.6f +- %.6f, e %.3f +- %.3f, omega %.0f +- %.0f; photometric P %.7f: dP = %+.2f sigma (Gaia error only), %+.2f (both)' % (q[0], err[0], q[1], err[1], np.rad2deg(q[2]), np.rad2deg(err[2]), P, (P - q[0]) / err[0], (P - q[0]) / math.hypot(err[0], eP)))
for s in 'AB':
    d = wrap((te - conj(q, s)) / q[0])
    J = np.zeros(4)
    for k in range(4):
        h = max(err[k] * 1e-3, 1e-9); qq = q.copy(); qq[k] += h
        J[k] = wrap((te - conj(qq, s)) / qq[0] - d) / h
    sg = math.hypot(math.sqrt(max(J @ cov @ J, 0)), ete / P)
    nu = np.rad2deg(((np.pi / 2 if s == 'A' else 3 * np.pi / 2) - q[2] + np.pi) % (2 * np.pi) - np.pi)
    print('  conj %s (true anomaly %+.0f deg): epoch %+.4f cycles, sigma %.4f, z %+.2f   [epoch propagated %d cycles, +-%.4f cycles]' % (s, nu, d, sg, d / sg, n, ete / P))
sep = (conj(q, 'B') - conj(q, 'A')) / q[0] % 1
print('  predicted phase of B after A: %.3f' % sep)

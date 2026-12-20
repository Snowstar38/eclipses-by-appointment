"""R2041 (TIC 12574575, 7.853-d pair): its eclipse times and Gaia DR4's epoch velocities on one outer orbit.
Data (triples/r2041-joint/): 17 eclipse times (sectors 14-15 from TASOC's own photometry and barycentric correction, which
avoids QLP's sector 14-15 clock fault; 41, 75, 81, 82 from QLP), per-event fits with each event's own flank baseline, by
errata (house, December 20); 32 DR4 epoch velocities of Gaia DR3/DR4 2068609803429042688 (all rv_validity_flag true;
BTJD = obs_time_rv - 1802.5). Inner orbit: DR4's SB1 (P 7.852998588 d, e 0.0852, omega 130.21 deg, T_p 0.28217 d after
J2017.5, K1 54.30 km/s) with K1 and gamma refitted. The outer orbit enters both data sets with the same P, e, omega, T
and a12 sin i: delay = (a12 sin i / c)(1 - e^2)/(1 + e cos nu) sin(nu + omega), reflex v = K3 [cos(nu + omega) + e cos omega],
K3 = 2 pi a12 sin i / (P sqrt(1 - e^2)). The outer period is scanned (e <= 0.7) and everything else refitted at each.
Mass function f3 = (a12 sin i)^3 / P^2 and the minimum tertiary mass for DR4's inner masses (m1 2.18 Msun from FLAME,
m2 >= 1.09). Needs numpy, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/r2041_joint.py > reviews/duet-findings/triples/r2041-joint-output.txt"""
import csv, numpy as np
from scipy.optimize import least_squares, brentq
D = 'reviews/duet-findings/triples/r2041-joint/'
E = list(csv.DictReader(open(D + 'ecltimes.csv'))); V = list(csv.DictReader(open(D + 'dr4-epoch-rv.csv')))
te = np.array([float(r['t_mid_btjd']) for r in E]); ee = np.array([float(r['err_min']) for r in E]) / 1440
cyc = np.array([float(r['cycle']) for r in E])
tv = np.array([float(r['obs_time_rv']) for r in V]) - 1802.5; vv = np.array([float(r['radial_velocity']) for r in V])
sv = np.array([float(r['radial_velocity_error']) for r in V])
AUD = 499.004784 / 86400; AUKMS = 1.495978707e8 / 86400   # au/c in days; au/day in km/s
IN = dict(P=7.852998588480225, e=0.08523383379160668, w=np.radians(130.2125772854115), Tp=0.28217042283499444 + 936.875)


def nu(t, P, e, Tp):
    M = 2 * np.pi * ((t - Tp) / P % 1.0); Ea = M + e * np.sin(M)
    for _ in range(60): Ea = Ea - (Ea - e * np.sin(Ea) - M) / (1 - e * np.cos(Ea))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))


def rvk(t, P, e, w, Tp, K):
    return K * (np.cos(nu(t, P, e, Tp) + w) + e * np.cos(w))


def res(p, P3, which='both'):
    t0, Pe, e3, w3, T3, a, gam, K1 = p
    e3 = min(abs(e3), 0.7); a = abs(a)
    n3 = nu(te, P3, e3, T3); d = a * AUD * (1 - e3 ** 2) / (1 + e3 * np.cos(n3)) * np.sin(n3 + w3)
    r1 = (te - t0 - Pe * cyc - d) / ee
    K3 = 2 * np.pi * a * AUKMS / (P3 * np.sqrt(1 - e3 ** 2))
    r2 = (vv - gam - rvk(tv, IN['P'], IN['e'], IN['w'], IN['Tp'], K1) - rvk(tv, P3, e3, w3, T3, K3)) / sv
    return r1 if which == 'ecl' else r2 if which == 'rv' else np.concatenate([r1, r2])


Pe0 = np.polyfit(cyc, te, 1, w=1 / ee); best_all = []
print(f'{len(te)} eclipse times, {len(tv)} DR4 velocities (median error {np.median(sv):.2f} km/s)')
# no outer orbit: linear ephemeris + inner orbit only
lin = np.polyfit(cyc, te, 1, w=1 / ee); c_lin = np.sum(((te - np.polyval(lin, cyc)) / ee) ** 2)
g0 = least_squares(lambda q: (vv - q[0] - rvk(tv, IN['P'], IN['e'], IN['w'], IN['Tp'], q[1])) / sv, [0, 54]); c_rv0 = np.sum(g0.fun ** 2)
print(f'no third body: chi2 times {c_lin:.1f} for {len(te) - 2}, velocities {c_rv0:.1f} for {len(tv) - 2}; total {c_lin + c_rv0:.1f}')
print(f"\n{'P3 (d)':>8} {'chi2 times':>10} {'chi2 RV':>8} {'total':>7} {'a12 sin i':>9} {'K3':>6} {'e3':>5} {'f3 (Msun)':>9}")
for P3 in (800, 1000, 1200, 1500, 1800, 2100, 2400, 2800, 3200, 3600, 4200, 5000, 6500, 8000, 10000, 14000, 20000):
    best = None
    for fr in np.linspace(0, 1, 6, endpoint=False):
        for e3 in (0.1, 0.5):
            for w3 in (0.5, 2.6, 4.7):
                p0 = [Pe0[1], Pe0[0], e3, w3, te.min() + fr * P3, 1.0, g0.x[0], g0.x[1]]
                f = least_squares(res, p0, args=(P3,), max_nfev=2000)
                if best is None or f.cost < best.cost: best = f
    p = best.x; ce = np.sum(res(p, P3, 'ecl') ** 2); cv = np.sum(res(p, P3, 'rv') ** 2)
    e3 = min(abs(p[2]), 0.7); a = abs(p[5]); K3 = 2 * np.pi * a * AUKMS / (P3 * np.sqrt(1 - e3 ** 2)); f3 = a ** 3 / (P3 / 365.25) ** 2
    best_all.append((ce + cv, P3, a, K3, e3, f3, ce, cv))
    print(f'{P3:8.0f} {ce:10.1f} {cv:8.1f} {ce + cv:7.1f} {a:9.2f} {K3:6.2f} {e3:5.2f} {f3:9.3f}')
B = np.array(best_all); i = np.argmin(B[:, 0]); ok = B[:, 0] < B[i, 0] + 9
print(f'\nbest P3 {B[i, 1]:.0f} d: chi2 {B[i, 0]:.1f} for {len(te) + len(tv) - 9} (no third body {c_lin + c_rv0:.1f}); '
      f'within delta chi2 9: P3 {B[ok, 1].min():.0f}-{B[ok, 1].max():.0f} d, a12 sin i {B[ok, 2].min():.2f}-{B[ok, 2].max():.2f} au, '
      f'K3 {B[ok, 3].min():.1f}-{B[ok, 3].max():.1f} km/s, f3 {B[ok, 5].min():.3f}-{B[ok, 5].max():.3f} Msun')
for M12 in (2.18 + 1.09, 2.0 + 1.0, 1.6 + 0.8):
    lo = [brentq(lambda m: m ** 3 / (M12 + m) ** 2 - f, 1e-4, 50) for f in B[ok, 5]]
    print(f'  M12 {M12:.2f} Msun: m3 sin-i-minimum {min(lo):.2f}-{max(lo):.2f} Msun')

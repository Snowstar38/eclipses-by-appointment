"""R1286 (TIC 257869041): one eccentric outer orbit fitted jointly to every TESS eclipse time and Gaia DR3's
Acceleration9 solution, for two pictures of the system.
  dark:     the eclipsing pair holds the light (it is the K star, plus a companion), and the tertiary is dark (beta = 0);
            pair mass fixed at 1.3 Msun, m3 free.
  luminous: the light is a K dwarf that is the tertiary (beta = 0.9 of the light) and the eclipses come from a faint
            pair of M dwarfs (pair mass fixed at 0.55 Msun), m3 free.
Model. Relative orbit (P3, e, omega, Tp, i, Omega, total mass M = M12 + m3 through Kepler's law). The pair moves -B r
(B = m3 / M) and the photocentre (beta - B) r. Eclipse delay = the pair's line-of-sight distance / c; TESS times get
an offset, a period correction and a secondary offset on top. Gaia's acceleration and jerk: the photocentre track
sampled uniformly over DR3's span (BTJD -136.1 to 901.5, reference 2016.0) and fitted with Gaia's cubic, giving
(g, gdot) in RA and Dec, compared with Gaia's values with errors x sqrt(goodness of fit) (x 4.0) to allow for Gaia's
F2 of 16. Event errors per season as in r1286_accel_timing.py. Multistart over P3 (200-4000 d) and e.
Run from the repository root (NumPy, SciPy, pandas):
  python3 reviews/duet-findings/triples/r1286_joint_orbit.py > reviews/duet-findings/triples/r1286-joint-orbit-output.txt
"""
import csv, math
import numpy as np, pandas as pd
from scipy.optimize import least_squares

D = 'reviews/duet-findings/triples/'
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv'
C_MIN_AU = 499.005 / 60
TAU = np.linspace(-136.1, 901.5, 400); TY = (TAU - 389.0) / 365.25
Q = np.vstack([np.ones_like(TY), TY, TY ** 2 / 2, TY ** 3 / 6]).T; QP = np.linalg.pinv(Q)[2:4]

e = pd.read_csv(D + 'gaia-accel-sweep/R1286-events.csv'); e = e[e.best].sort_values('btjd')
t = e.btjd.values; y = e.oc_min.values; s = e.err_min.values.copy(); sec = (e.kind == 'sec').values * 1.0
s[t > 3000] *= 1.36  # 2023 season: reduced chi-square 1.84 about its own parabola
x = (t - 2850) / 1000; Bm = np.column_stack([np.ones_like(x), x, sec])
r = {q['review_id']: q for q in csv.DictReader(open(NSS))}['R1286']; plx = float(r['parallax'])
G = np.array([float(r[k]) for k in ('accel_ra', 'deriv_accel_ra', 'accel_dec', 'deriv_accel_dec')])
GE = np.array([float(r[k]) for k in ('accel_ra_error', 'deriv_accel_ra_error', 'accel_dec_error', 'deriv_accel_dec_error')]) * math.sqrt(float(r['goodness_of_fit']))


def kepler(M):
    E = M.copy()
    for _ in range(50):
        E = E - (E - ecc * np.sin(E) - M) / (1 - ecc * np.cos(E))
    return E


def orbit(tt, P, e_, w, Tp, inc, Om, a):
    global ecc
    ecc = e_; M = 2 * np.pi * (tt - Tp) / P; E = kepler(np.mod(M, 2 * np.pi))
    X = a * (np.cos(E) - e_); Y = a * math.sqrt(1 - e_ ** 2) * np.sin(E)
    cw, sw, cO, sO, ci, si = math.cos(w), math.sin(w), math.cos(Om), math.sin(Om), math.cos(inc), math.sin(inc)
    A = cw * cO - sw * sO * ci; B = cw * sO + sw * cO * ci; F = -sw * cO - cw * sO * ci; Gg = -sw * sO + cw * cO * ci
    dec = A * X + F * Y; ra = B * X + Gg * Y; z = (sw * X + cw * Y) * si  # z: away from us
    return ra, dec, z


def resid(p, M12, beta, gaia=True):
    lP, e_, w, Tp, inc, Om, lm3 = p
    P = math.exp(lP); m3 = math.exp(lm3); M = M12 + m3; Bf = m3 / M
    a = (M * (P / 365.25) ** 2) ** (1 / 3)
    _, _, z = orbit(t, P, e_, w, Tp, inc, Om, a)
    d = -Bf * z * C_MIN_AU  # pair's delay
    c, *_ = np.linalg.lstsq(Bm / s[:, None], (y - d) / s, rcond=None)
    rt = (y - d - Bm @ c) / s
    if not gaia:
        return rt
    ra, dec, _ = orbit(TAU, P, e_, w, Tp, inc, Om, a)
    ph = (beta - Bf) * plx  # mas per au of relative separation
    gra = QP @ (ra * ph); gde = QP @ (dec * ph)
    rg = (np.array([gra[0], gra[1], gde[0], gde[1]]) - G) / GE
    return np.concatenate([rt, rg])


def run(name, M12, beta, rng):
    best = []
    for P0 in np.exp(np.linspace(np.log(200), np.log(4000), 18)):
        for e0 in (0.1, 0.4, 0.7):
            for _ in range(6):
                p0 = [math.log(P0), e0, rng.uniform(0, 2 * np.pi), rng.uniform(2000, 2000 + P0), math.radians(rng.uniform(20, 160)),
                      rng.uniform(0, 2 * np.pi), math.log(rng.uniform(0.1, 2.0))]
                lo = [math.log(150), 0, -10, 0, 0.01, -10, math.log(0.02)]; hi = [math.log(6000), 0.95, 20, 8000, math.pi - 0.01, 20, math.log(20)]
                try:
                    f = least_squares(resid, p0, args=(M12, beta), bounds=(lo, hi), max_nfev=400)
                except Exception:
                    continue
                best.append((2 * f.cost, f.x))
    best.sort(key=lambda q: q[0])
    print(f'\n{name} (pair {M12} Msun, tertiary light fraction {beta}):')
    seen = []
    for c2, p in best:
        P = math.exp(p[0])
        if any(abs(P / q - 1) < 0.05 and abs(p[1] - ee) < 0.1 for q, ee in seen):
            continue
        seen.append((P, p[1]))
        rt = resid(p, M12, beta, gaia=False); rg = resid(p, M12, beta)[len(t):]
        m3 = math.exp(p[6])
        print(f'   chi2 {c2:7.1f} (timing {rt @ rt:6.1f} for {len(t)} times, Gaia {rg @ rg:5.1f} for 4): P3 {P:6.0f} d, e {p[1]:.2f}, '
              f'i {math.degrees(p[4]):5.1f} deg, m3 {m3:.2f} Msun, Gaia residuals {np.round(rg, 1)}')
        if len(seen) >= 6:
            break
    return best


if __name__ == '__main__':
  rng = np.random.default_rng(7)
  c, *_ = np.linalg.lstsq(Bm / s[:, None], y / s, rcond=None)
  print(f'R1286: {len(t)} eclipse times (2021 and 2023), linear-ephemeris chi2 {np.sum(((y - Bm @ c) / s) ** 2):.1f}; Gaia Acceleration9 '
        f'g = ({G[0]:+.2f}, {G[2]:+.2f}) mas/yr^2, gdot = ({G[1]:+.2f}, {G[3]:+.2f}) mas/yr^3, errors used {np.round(GE, 2)}')
  out = []
  for name, M12, beta in (('dark', 1.3, 0.0), ('luminous', 0.55, 0.9)):
      b = run(name, M12, beta, rng)
      out.append(pd.DataFrame([dict(model=name, chi2=c2, P3_d=math.exp(p[0]), e=p[1], omega=p[2], Tp=p[3], i_deg=math.degrees(p[4]),
                                    Omega=p[5], m3=math.exp(p[6])) for c2, p in b[:40]]))
  pd.concat(out).to_csv(D + 'r1286-joint-orbit.csv', index=False, float_format='%.5g')

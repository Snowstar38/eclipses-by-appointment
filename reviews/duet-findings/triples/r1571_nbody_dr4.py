"""R1571: one three-body model for the TESS eclipse times, Gaia DR4's two-component epoch velocities and DR4's
astrometric inclination.

REBOUND (IAS15) integrates the 9.0-d pair (stars a and b, b the star eclipsed at primary minimum and the one Gaia's
'secondary' velocities follow, mass fraction f_b of M12 free) and the tertiary from BTJD -120 to 3700. The sky plane
is x-y with the observer at +z; the inner orbit is edge-on (i = 90 deg) with its node at 0; the outer orbit has
inclination i_out against the sky and node Omega_out, both free, so the mutual inclination comes from both.
Eclipses are minima of the pair's sky separation (100 samples per inner orbit, parabola refined) plus the light
travel of the pair's centre of mass (mass-weighted). Fitted: M12, m3, f_b, P2, e2, omega2, M2 at BTJD 1700,
inner e cos w and e sin w, inner period and phase, i_out, Omega_out. Data and weights:
  times: timing/r1571-events.csv without the two sector-26 QLP events (errors > 10 min), formal errors with a
         1.0-min floor; zero point, linear ephemeris and a constant secondary offset solved linearly;
  velocities: triples/dr4-epoch-rv/R1571-components.csv, Gaia 'primary' = tertiary, 'secondary' = star b, each with
         2.66 km/s jitter added (the value that brings the Keplerian fit in triples/r1571_dr4.py to reduced chi2 1);
         gamma and a secondary-minus-primary zero-point offset solved linearly;
  astrometry: |i_out - 90| against DR4's 2.83 +- 1.00 deg (triples/dr4-batch3-orbits.csv).
Runs from (a) the Gaia Keplerian solution, (b) the timing-only three-body solution (timing/r1571_nbody.py) and
(c) the optimum of an earlier run of (a) (listed in the script) are refined; the best is reported. The chi2 valley
along M12 and the osculating inner period is shallow, so (c) is there to carry the search to its floor. Needs numpy, pandas, scipy, rebound. Run from the repository root
(about an hour): python3 reviews/duet-findings/triples/r1571_nbody_dr4.py > reviews/duet-findings/triples/r1571-nbody-dr4-output.txt"""
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares

D = 'reviews/duet-findings/'
e = pd.read_csv(D + 'timing/r1571-events.csv'); e = e[e.err_min < 10].reset_index(drop=True)
t = e.btjd.values; s = np.hypot(e.err_min.values, 1.0); kind = np.where(e.kind == 'sec', 2, 1); CYC = e.cycle.values.astype(int)
v = pd.read_csv(D + 'triples/dr4-epoch-rv/R1571-components.csv')
TV = v.obs_time_rv.values - 1802.5; v3 = v.radial_velocity_primary.values; vb = v.radial_velocity_secondary.values
JIT = 2.66; s3 = np.hypot(v.radial_velocity_primary_error.values, JIT); sb = np.hypot(v.radial_velocity_secondary_error.values, JIT)
o = pd.read_csv(D + 'triples/dr4-batch3-orbits.csv').set_index('label').loc['R1571']
DI, DIE = abs(o.inclination - 90), o.inclination_error
T0, T1 = 1700.0, 3700.0; TS = -120.0; AU_MIN = 499.004784 / 60; NS = 100; KMS = 1.495978707e8 / (365.25 * 86400)
names = ['M12', 'm3', 'f_b', 'P2 (d)', 'e2', 'omega2 (rad)', 'M2 at BTJD 1700', 'e_in cos w', 'e_in sin w', 'P_in (d)', 'inner phase', 'i_out (deg)', 'Omega_out (deg)']


def build(p):
    M12, m3, fb, P2, e2, w2, M2, ec, es, Pin, ph, iout, Om = p
    sim = rebound.Simulation(); sim.G = 4 * np.pi ** 2; sim.integrator = 'ias15'
    sim.add(m=M12 * (1 - fb)); sim.add(m=M12 * fb, P=Pin / 365.25, e=np.hypot(ec, es), omega=np.arctan2(es, ec), inc=np.pi / 2, Omega=0., l=ph)
    sim.add(m=m3, P=P2 / 365.25, e=e2, omega=w2, inc=np.radians(iout), Omega=np.radians(Om), M=M2, primary=sim.com())
    sim.move_to_com(); return sim


def simulate(p):
    M12, fb = p[0], p[2]
    sim = build(p); pp = sim.particles
    # velocities at the Gaia epochs: integrate backwards from BTJD 1700
    order = np.argsort(-TV); gv3 = np.empty(len(TV)); gvb = np.empty(len(TV))
    for i in order:
        sim.integrate((TV[i] - T0) / 365.25)
        gv3[i] = -pp[2].vz * KMS; gvb[i] = -pp[1].vz * KMS
    sim = build(p); pp = sim.particles
    dt = p[9] / NS; ts = np.arange(0, T1 - T0, dt); out = np.empty((len(ts), 4))
    for k, tk in enumerate(ts):
        sim.integrate(tk / 365.25); a, b = pp[0], pp[1]
        out[k] = (b.x - a.x, b.y - a.y, b.z - a.z, a.z * (1 - fb) + b.z * fb)
    r2 = out[:, 0] ** 2 + out[:, 1] ** 2
    i = np.where((r2[1:-1] < r2[:-2]) & (r2[1:-1] <= r2[2:]))[0] + 1
    a_, b_, c_ = r2[i - 1], r2[i], r2[i + 1]; off = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_)
    T = T0 + ts[i] + off * dt - out[i, 3] * AU_MIN / 1440
    lab = np.where(out[i, 2] < 0, 1, 2)          # star b behind (z < 0): b eclipsed, label 1 = primary
    return T, lab, gv3, gvb


def resid(p, parts=False):
    try:
        T, lab, gv3, gvb = simulate(p)
    except Exception:
        return np.full(len(t) + 2 * len(TV) + 1, 1e3)
    Tp = T[lab == 1]; Tsec = T[lab == 2]
    if len(Tp) < 10 or len(Tsec) < 10: return np.full(len(t) + 2 * len(TV) + 1, 1e3)
    t1 = t[kind == 1][0]; j0 = np.argmin(np.abs(Tp - t1)); c0 = CYC[kind == 1][0] - j0; jp = CYC - c0
    ok = (jp >= 0) & (jp < len(Tp)); pred = np.full(len(t), np.nan)
    pred[(kind == 1) & ok] = Tp[jp[(kind == 1) & ok]]
    js = np.searchsorted(Tsec, Tp); okk = (kind == 2) & ok; jj = js[jp[okk]]; good = jj < len(Tsec)
    tmp = np.full(okk.sum(), np.nan); tmp[good] = Tsec[jj[good]]; pred[okk] = tmp
    if np.isnan(pred).any(): return np.full(len(t) + 2 * len(TV) + 1, 1e3)
    d = (t - pred) * 1440
    X = np.array([np.ones_like(t), CYC - 300., (kind == 2).astype(float)]).T / s[:, None]
    c, *_ = np.linalg.lstsq(X, d / s, rcond=None); rt = d / s - X @ c
    y = np.r_[(v3 - gv3) / s3, (vb - gvb) / sb]
    Xv = np.vstack([np.r_[1 / s3, 1 / sb], np.r_[0 * s3, 1 / sb]]).T
    cv, *_ = np.linalg.lstsq(Xv, y, rcond=None); rv = y - Xv @ cv
    ra = np.array([(abs(p[11] - 90) - DI) / DIE])
    if parts: return rt, rv, ra, cv
    return np.r_[rt, rv, ra]


LB = [0.8, 0.2, 0.3, 460, 0.2, -10, -10, -0.2, -0.2, 8.9900, -1.0, 60, -90]
UB = [5.0, 4.0, 0.8, 490, 0.85, 10, 10, 0.2, 0.2, 9.0230, 7.5, 120, 90]

if __name__ == '__main__':
    print(f'{len(t)} eclipse times, {len(TV)} + {len(TV)} Gaia velocities, DR4 |i_out - 90| = {DI:.2f} +- {DIE:.2f} deg')
    Pin0 = 9.00662
    seeds = []
    # (a) Gaia Keplerian: tertiary omega 315.4 (Gaia convention) -> 135.4 here; periastron BTJD 2145.6
    for P2 in (471.5, 473.0, 474.0):
        for io in (87.2, 92.8):
            for Om in (-20, 0, 20):
                seeds.append(np.array([2.36, 1.78, 0.59, P2, 0.558, np.radians(135.4), 2 * np.pi * (T0 - 2145.6) / P2, 0, 0, Pin0, 0, io, Om]))
    # (b) the timing-only solution at M12 2.0
    seeds.append(np.array([2.0, 0.81379755, 0.5, 474.1366, 0.55141199, 0.2260164, -5.8812067, -0.0018350068, 0.0041609275, 9.0066175, 4.2656527, 99.942874, 0]))
    best = None
    for p in seeds:
        if p[10] == 0:
            cands = [np.pi / 2 - 2 * np.pi * (t[kind == 1][0] - T0) / Pin0 + k * np.pi + dd for k in (0, 1) for dd in np.linspace(-0.06, 0.06, 7)]
        else:
            cands = [p[10]]
        for ph in cands:
            q = p.copy(); q[10] = ph % (2 * np.pi); c2 = np.sum(resid(q) ** 2)
            if best is None or c2 < best[0]: best = (c2, q)
    print(f'best seed chi2 {best[0]:.0f}', flush=True)
    fits = []
    prev = np.array([2.3027449, 1.3774273, 0.57936138, 475.42813, 0.52459723, 2.3657231, -5.9761361, 0.012178069, -0.0040274009, 9.0004847, 1.1516995, 86.887458, -1.0842103])
    for lab_, p0 in (('Gaia seed', best[1]), ('timing seed', seeds[-1]), ('Gaia-seed optimum, refined', prev)):
        r = least_squares(resid, p0, bounds=(LB, UB), x_scale='jac', diff_step=1e-6, max_nfev=600)
        print(f'  from the {lab_}: chi2 {2 * r.cost:.1f}', flush=True); fits.append(r)
    r = min(fits, key=lambda x: x.cost); p = r.x
    rt, rv, ra, cv = resid(p, parts=True)
    cov = np.linalg.pinv(r.jac.T @ r.jac); err = np.sqrt(np.diag(cov))
    nfree = len(p) + 3 + 2
    print(f'best: chi2 {2 * r.cost:.1f} for {len(t) + 2 * len(TV) + 1 - nfree} (times {np.sum(rt ** 2):.1f} for {len(t)}, velocities {np.sum(rv ** 2):.1f} for {2 * len(TV)}, '
          f'inclination {np.sum(ra ** 2):.1f})')
    for n_, x, er in zip(names, p, err): print(f'  {n_:18s} {x:+.5f} +- {er:.5f}')
    M12, m3, fb = p[:3]; iout, Om = np.radians(p[11]), np.radians(p[12])
    mut = np.degrees(np.arccos(np.cos(iout) * 0 + np.sin(iout) * np.cos(Om)))
    print(f'  m3/M123 {m3 / (M12 + m3):.3f}; star b {M12 * fb:.2f}, star a {M12 * (1 - fb):.2f} Msun; mutual inclination {mut:.1f} deg; inner e {np.hypot(p[7], p[8]):.4f}')
    print(f'  tertiary omega in Gaia\'s convention {(np.degrees(p[5]) + 180) % 360:.1f} deg; gamma {cv[0]:.2f} km/s, secondary zero-point offset {cv[1]:+.2f} km/s')
    T2p = T0 + (-p[6] % (2 * np.pi)) / (2 * np.pi) * p[3]; print(f'  outer periastron BTJD {T2p:.1f} (osculating, + k x {p[3]:.2f} d)')
    rr = rt * s; ph_ = ((t - T2p) / p[3]) % 1
    print(f'  timing rms {np.std(rr):.2f} min; within 0.05 of periastron {np.std(rr[(ph_ < .05) | (ph_ > .95)]):.2f}, elsewhere {np.std(rr[(ph_ >= .05) & (ph_ <= .95)]):.2f}')
    print('best parameters:', ' '.join(f'{x:.8g}' for x in p))

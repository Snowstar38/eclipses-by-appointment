"""R2586 (TIC 394578194, 5.835 d): one outer orbit for the eclipse times, the ASAS-SN ground blocks and Gaia DR4.
Data: the TESS sector means and errata's ASAS-SN blocks exactly as timing/asassn/ltt_ground_ecc.py loads them (a block's
model is the mean over its eclipses); Gaia DR4's 36 epoch velocities (r2586-dr4-epoch-rv.csv, the house's export, BTJD =
obs_time_rv - 1802.5); Gaia DR4's Orbital solution (dr4-additions-outer-orbits.csv: P 2,304 +- 176 d, e 0.349 +- 0.024,
omega 185.7 +- 9.3 deg mod 180, T_peri BTJD 1369.5 +- 32.7 counted from J2017.5, i 86.2, a0 2.30 mas, parallax 2.70 mas).
Model: O-C = c0 + c1 n + A [r/a (1 - e^2)... ] i.e. the pair's light travel z/c with half-amplitude A (min) on P, e, omega
(the pair's), T_peri; the velocities = gamma + K1 (sin, cos) at the eclipse phase (circular inner orbit, linear) + s x the
pair's outer velocity dz/dt that A implies (s = 1: the velocities follow the eclipsed primary; s free as a check).
Velocity errors scaled by 1.8 (the inner fit's chi2 per point; the house found x1.7-1.8).  Gaia's e, T_peri and omega
(mod 180) enter as Gaussian priors; DR4's period only in the last case.  Reported: P, e, A, the pair's omega against DR4's
(branch), k = A over the photocentre half-amplitude (7.1 min; k < 0 is the pair moving opposite the photocentre: a third
star brighter than its mass share), the least third mass (i3 = 86 deg, pair 2 Msun), the next periastron, primaries in
TESS sectors 112-114 against the house ephemeris, and the adopted orbit's residuals point by point.
Run from the repository root:  python3 reviews/duet-findings/triples/r2586_gaia_joint.py > reviews/duet-findings/triples/r2586-gaia-joint-output.txt"""
import os, sys, math
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'timing', 'asassn'))
import ltt_ground_ecc as L  # noqa: E402
eph, groups, Y, S, N, KIND = L.load('R2586')
GD = pd.read_csv(os.path.join(HERE, 'dr4-additions-outer-orbits.csv')).set_index('row_id').loc['R2586']
DR4 = dict(P=float(GD.period), eP=float(GD.period_error), e=float(GD.eccentricity), ee=float(GD.eccentricity_error),
           w=float(GD.arg_periastron), ew=float(GD.arg_periastron_error), Tp=936.875 + float(GD.t_periastron),
           eTp=float(GD.t_periastron_error), inc=float(GD.inclination), a0=float(GD.semi_major_axis), plx=float(GD.parallax))
APH = DR4['a0']/DR4['plx']*8.3167*math.sin(math.radians(DR4['inc']))   # photocentre light-travel half-amplitude, min
RV = pd.read_csv(os.path.join(HERE, 'r2586-dr4-epoch-rv.csv')); RV = RV[RV.rv_validity_flag.astype(str).str.lower() == 'true']
tv = RV.obs_time_rv.values - 1802.5; vv = RV.radial_velocity.values; sv = RV.radial_velocity_error.values*1.8
PH = 2*np.pi*(tv - eph['t0'])/eph['p']
KMS = 1731.456837/8.3167   # (min of light per day) -> km/s: 1 au/d = 1731.46 km/s


def kep(t, P, e, Tp):
    M = np.mod(2*np.pi*(t - Tp)/P, 2*np.pi); E = M.copy()
    for _ in range(50): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))


def z(t, P, e, w, Tp):      # unit-A light-travel shape
    v = kep(t, P, e, Tp); return (1 - e*e)/(1 + e*np.cos(v))*np.sin(v + w)


def zdot(t, P, e, w, Tp):   # d(A z)/dt per unit A, in min/day
    v = kep(t, P, e, Tp); return 2*np.pi/(P*math.sqrt(1 - e*e))*(np.cos(v + w) + e*math.cos(w))


def solve(X, y, s):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, y/s, rcond=None); return c, (y - X @ c)/s


def resid(q, use_rv=True, sfree=False, pprior=False, full=False):
    P, sec, ses, tpo = q[:4]; e = sec**2 + ses**2; w = math.atan2(ses, sec)
    if e >= 0.92: return np.full(200, 1e3)
    Tp = DR4['Tp'] + tpo
    zz = np.array([np.mean(z(g, P, e, w, Tp)) for g in groups])
    ct, rt = solve(np.column_stack([np.ones_like(N), N, zz]), Y, S); A = ct[2]
    out = [rt]
    if use_rv:
        vo = A*KMS*zdot(tv, P, e, w, Tp)
        if sfree:
            cv, rv = solve(np.column_stack([np.ones_like(tv), np.sin(PH), np.cos(PH), vo]), vv, sv)
        else:
            cv, rv = solve(np.column_stack([np.ones_like(tv), np.sin(PH), np.cos(PH)]), vv - vo, sv)
        out.append(rv)
    dw = (math.degrees(w) - DR4['w'] + 90) % 180 - 90
    out.append([(e - DR4['e'])/DR4['ee'], tpo/DR4['eTp'], dw/DR4['ew']])
    if pprior: out.append([(P - DR4['P'])/DR4['eP']])
    r = np.concatenate([np.atleast_1d(np.asarray(x, float)) for x in out])
    if full: return r, ct, (cv if use_rv else None), rt, (rv if use_rv else None)
    return r


def m3min(A, P, m12=2.0, inc=86.2):
    a12 = abs(A)/8.3167/math.sin(math.radians(inc)); f = a12**3/(P/365.25)**2; m = 0.5
    for _ in range(80): m = (f*(m12 + m)**2)**(1/3)
    return m


def run(lab, **kw):
    best = None
    for P0 in np.arange(1900, 4001, 150):
        for e0 in (0.2, 0.35, 0.5, 0.7):
            for wb in (0, 180):
                w0 = math.radians(DR4['w'] + wb)
                for t0 in (-30, 0, 30):
                    q0 = [P0, math.sqrt(e0)*math.cos(w0), math.sqrt(e0)*math.sin(w0), t0]
                    try: r = least_squares(lambda q: resid(q, **kw), q0, x_scale=[50, 0.05, 0.05, 5], max_nfev=400)
                    except Exception: continue
                    if best is None or r.cost < best.cost: best = r
    q = best.x; r, ct, cv, rt, rv = resid(q, full=True, **kw)
    P = q[0]; e = q[1]**2 + q[2]**2; w = math.degrees(math.atan2(q[2], q[1])) % 360; Tp = DR4['Tp'] + q[3]; A = ct[2]
    br = 'published' if abs((w - DR4['w'] + 180) % 360 - 180) < 90 else 'published + 180'
    k = A/APH*(1 if br == 'published' else -1)
    line = (f"{lab}: total chi2 {2*best.cost:.1f}; times {np.sum(rt**2):.1f} for {len(rt)}"
            + (f", velocities {np.sum(rv**2):.1f} for {len(rv)}" if rv is not None else '')
            + f"; P {P:.0f} d, e {e:.3f}, pair omega {w:.1f} ({br} branch), T_peri BTJD {Tp:.1f} ({q[3]:+.1f} d from DR4), "
              f"A {A:+.2f} min, k {k:+.2f}, K12 {abs(A)*KMS*2*math.pi/(P*math.sqrt(1 - e*e)):.2f} km/s, m3 >= {m3min(A, P):.2f} Msun")
    if cv is not None and len(cv) == 4: line += f"; velocity scale s {cv[3]:+.2f}"
    print(line, flush=True)
    return q, ct


if __name__ == '__main__':
    print(f"R2586: {int(np.sum(KIND == 'tess'))} TESS sector means, {int(np.sum(KIND == 'ground'))} ground blocks, {len(tv)} DR4 velocities; "
          f"photocentre half-amplitude {APH:.2f} min")
    _, rl = solve(np.column_stack([np.ones_like(N), N]), Y, S); print(f'line alone: times chi2 {np.sum(rl**2):.1f}')
    _, r0 = solve(np.column_stack([np.ones_like(tv), np.sin(PH), np.cos(PH)]), vv, sv)
    print(f'velocities, inner orbit alone: chi2 {np.sum(r0**2):.1f} for {len(tv)} (errors x1.8)')
    run('times + ground, DR4 e/T_peri/omega priors', use_rv=False)
    run('times + ground + velocities (s = 1)')
    q, ct = run('times + ground + velocities, s free', sfree=True)
    q, ct = run('times + ground + velocities (s = 1) + DR4 period prior', pprior=True)
    qb, cb = run('times + ground + velocities (s = 1), adopted (no period prior)')
    P, e, w, Tp = qb[0], qb[1]**2 + qb[2]**2, math.atan2(qb[2], qb[1]), DR4['Tp'] + qb[3]
    _, _, _, rt, _ = resid(qb, full=True)
    print('adopted orbit, times residuals (z): ' + ', '.join(f"{k} {2014 + (np.mean(g) + 2457000 - 2456658.5)/365.25:.2f} {z:+.1f}"
                                                         for k, g, z in zip(KIND, groups, rt)))
    nxt = Tp + math.ceil((4400 - Tp)/P)*P
    from astropy.time import Time
    print(f"next periastron of the adopted orbit: BTJD {nxt:.0f} ({Time(nxt + 2457000, format='jd').iso[:10]})")
    for s, t in L.SECTORS.items():
        n = round((t - eph['t0'])/eph['p']); d = cb[0] + cb[1]*n + cb[2]*z(np.array([t]), P, e, w, Tp)[0]
        print(f'  sector {s} (BTJD {t:.0f}): primaries {d:+.1f} min against the ephemeris T0 {eph["t0"]:.6f} + {eph["p"]:.7f} n')

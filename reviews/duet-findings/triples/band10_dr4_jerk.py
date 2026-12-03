"""Gaia DR4's astrometric acceleration and jerk, and its epoch velocities, against the light-travel candidates R1188 and
R1238 from the 10-20 ppt timing sweep.

DR4 fits a JerkColour solution to both (triples/dr4-batch3-accel.csv, Gaia's NssAccelerationAstro rows delivered by the
house): position, proper motion, acceleration and its derivative about J2017.5. As in triples/dr4_jerk_timing.py, one
outer orbit (P, e, omega, periastron, i, node, m3; pair mass M12 fixed; a dark tertiary, so the photocentre is the
pair) is fitted jointly to the sector-mean eclipse times (timing/etv-sweep-band10-sectors.csv, primaries and
secondaries, linear trend and a secondary offset solved inside, errors with the jitter that brings a parabola to
reduced chi2 1) and to Gaia's four numbers, reproduced by a cubic fitted to the model's sky track over 2014.57-2020.08.
For R1188 the DR4 epoch velocities (triples/dr4-epoch-rv/R1188.csv, valid rows) are fitted too: the 2.83-d pair's own
orbit as a free sinusoid (its lines are blended, K about 8 km/s) plus a constant, on top of the model's
line-of-sight velocity of the pair, with the jitter that brings the constant-gamma fit to reduced chi2 1.
R1238's velocities show no 4.57-d orbit at all (the RVS light is not the pair's), so they are left out of its fit.
Needs numpy, pandas, scipy. Run from the repository root; writes triples/band10-dr4-jerk-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares, brentq

D = 'reviews/duet-findings/'
KMS = 4.740470; C_AU_MIN = 499.004784 / 60
rng = np.random.default_rng(11)
g = pd.read_csv(D + 'triples/dr4-batch3-accel.csv').set_index('label')
S = pd.read_csv(D + 'timing/etv-sweep-band10-sectors.csv')
PIN = {'R1188': 2.83357, 'R1238': 4.56611}


def year(btjd):
    return 2000.0 + (btjd + 2457000.0 - 2451545.0) / 365.25


def kepE(M, e):
    E = M + e * np.sin(M)
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def pair_xyzv(ty, P, e, w, tp, inc, Om, m3, M12):
    """pair's offset from the centre of mass (au; north, east, away) and its velocity away from us (km/s)"""
    a = (M12 + m3) ** (1 / 3) * P ** (2 / 3) * m3 / (M12 + m3)
    E = kepE(2 * np.pi * (ty - tp) / P, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    r = a * (1 - e * np.cos(E)); u = nu + w
    x = r * (np.cos(u) * np.cos(Om) - np.sin(u) * np.sin(Om) * np.cos(inc))
    y = r * (np.cos(u) * np.sin(Om) + np.sin(u) * np.cos(Om) * np.cos(inc))
    z = r * np.sin(u) * np.sin(inc)
    K = 2 * np.pi * a * np.sin(inc) / (P * np.sqrt(1 - e * e)) * KMS
    vz = K * (np.cos(u) + e * np.cos(w))
    return -x, -y, -z, -vz


TG = np.linspace(2014.57, 2020.08, 400); TAU = TG - 2017.5
PG = np.linalg.pinv(np.vstack([np.ones_like(TAU), TAU, TAU ** 2, TAU ** 3]).T)


def gaia_pred(p, M12, plx):
    x, y, _, _ = pair_xyzv(TG, *p, M12)
    cn = PG @ (x * plx); ce = PG @ (y * plx)
    return np.array([2 * ce[2], 2 * cn[2], 6 * ce[3], 6 * cn[3]])


def unpack(q):
    lP, se, ce, ph, ci, Om, lm = q
    e = min(se * se + ce * ce, 0.9); w = np.arctan2(se, ce); P = np.exp(lP)
    return P, e, w, ph * P, np.arccos(np.clip(ci, -1, 1)), Om, np.exp(lm)


def data(rid):
    a = S[S.review_id == rid]
    t, oc, s, sec = a.btjd.values, a.oc_min.values, a.err_min.values, (a.kind == 'sec').values.astype(float)
    A = np.vstack([np.ones_like(t), (t - 2500) / 365.25, (t - 2500) ** 2 / 1e6, sec]).T
    jit = 0.0
    def c2(j):
        w = 1 / np.hypot(s, j); c, *_ = np.linalg.lstsq(A * w[:, None], oc * w, rcond=None)
        return np.sum(((oc - A @ c) * w) ** 2) - (len(t) - 4)
    if c2(0) > 0: jit = brentq(c2, 0, 60)
    out = dict(t=t, oc=oc, s=np.hypot(s, jit), sec=sec, jit=jit)
    if rid == 'R1188':
        v = pd.read_csv(D + 'triples/dr4-epoch-rv/R1188.csv'); v = v[v.rv_validity_flag == True]
        T = v.obs_time_rv.values - 1802.5; ph = 2 * np.pi * T / PIN[rid]
        B = np.vstack([np.ones_like(T), np.sin(ph), np.cos(ph)]).T; e_ = v.radial_velocity_error.values; vv = v.radial_velocity.values
        def c3(j):
            w = 1 / np.hypot(e_, j); c, *_ = np.linalg.lstsq(B * w[:, None], vv * w, rcond=None)
            return np.sum(((vv - B @ c) * w) ** 2) - (len(T) - 3)
        rj = brentq(c3, 0, 50) if c3(0) > 0 else 0.0
        out.update(T=T, B=B, v=vv, ev=np.hypot(e_, rj), rvjit=rj)
    return out


def make_res(rid, M12, Pfix=None, use_rv=True):
    d = data(rid); ty = year(d['t']); r = g.loc[rid]; plx = r.parallax
    obs = np.array([r.acceleration_ra, r.acceleration_dec, r.derivative_acceleration_ra, r.derivative_acceleration_dec])
    err = np.array([r.acceleration_ra_error, r.acceleration_dec_error, r.derivative_acceleration_ra_error, r.derivative_acceleration_dec_error])
    A = np.vstack([np.ones_like(d['t']), (d['t'] - 2500) / 365.25, d['sec']]).T / d['s'][:, None]
    rv = use_rv and 'T' in d
    if rv:
        tyv = year(d['T']); Bw = d['B'] / d['ev'][:, None]

    def res(q):
        if Pfix is not None: q = np.r_[np.log(Pfix), q]
        p = unpack(q)
        _, _, z, _ = pair_xyzv(ty, *p, M12)
        y = (d['oc'] - z * C_AU_MIN) / d['s']        # away (z > 0) delays the eclipse
        c, *_ = np.linalg.lstsq(A, y, rcond=None); out = [y - A @ c, (obs - gaia_pred(p, M12, plx)) / err]
        if rv:
            _, _, _, vz = pair_xyzv(tyv, *p, M12)
            yv = (d['v'] - vz) / d['ev']; cv, *_ = np.linalg.lstsq(Bw, yv, rcond=None); out.append(yv - Bw @ cv)
        return np.concatenate(out)
    return res, d


def best(rid, M12, Pfix=None, starts=40, use_rv=True):
    res, d = make_res(rid, M12, Pfix, use_rv)
    bb = None
    for _ in range(starts):
        q0 = [np.log(rng.uniform(4, 60)), *rng.normal(0, 0.4, 2), rng.uniform(0, 1), rng.uniform(-1, 1),
              rng.uniform(0, 2 * np.pi), np.log(rng.uniform(0.08, 1.5))]
        if Pfix is not None: q0 = q0[1:]
        try: f = least_squares(res, q0, max_nfev=3000)
        except Exception: continue
        c = np.sum(f.fun ** 2)
        if bb is None or c < bb[0]: bb = (c, f.x if Pfix is None else np.r_[np.log(Pfix), f.x], f.fun)
    return bb, d


def parts(fun, d):
    n = len(d['t']); return np.sum(fun[:n] ** 2), np.sum(fun[n:n + 4] ** 2), np.sum(fun[n + 4:] ** 2)


def run(task):
    rid, M12, Pf, rv = task
    (c, q, fun), d = best(rid, M12, Pf, 12 if Pf is None else 8, rv)
    return task, c, q, parts(fun, d), len(d['t']), len(d.get('T', []))


PGRID = (5, 6, 8, 12, 20, 40)

if __name__ == '__main__':
    from multiprocessing import Pool
    RIDS = ['R1188', 'R1238']
    tasks = [(r, m, None, True) for r in RIDS for m in (1.6, 2.0, 2.6)] + [('R1188', 2.0, None, False)] + \
            [(r, 2.0, P, True) for r in RIDS for P in PGRID] + [('R1188', 2.0, P, False) for P in PGRID]
    with Pool(4) as pool:
        out = pool.map(run, tasks)
    L = []
    for rid in RIDS:
        r = g.loc[rid]; d = data(rid)
        asky = np.hypot(r.acceleration_ra, r.acceleration_dec); jsky = np.hypot(r.derivative_acceleration_ra, r.derivative_acceleration_dec)
        L.append(f"{rid} (DR4 {r.source_id}): acceleration {asky:.3f} mas/yr^2 ({asky / np.hypot(r.acceleration_ra_error, r.acceleration_dec_error) * np.sqrt(2):.0f} sigma), "
                 f"{asky / r.parallax * KMS:.3f} km/s/yr on the sky at parallax {r.parallax:.3f} mas; jerk {jsky:.3f} mas/yr^3 "
                 f"({jsky / np.hypot(r.derivative_acceleration_ra_error, r.derivative_acceleration_dec_error) * np.sqrt(2):.1f} sigma); "
                 f"{len(d['t'])} sector-mean times, timing jitter {d['jit']:.2f} min" + (f"; {len(d['T'])} epoch velocities, jitter {d['rvjit']:.2f} km/s" if 'T' in d else ''))
        for rv in ((True, False) if rid == 'R1188' else (True,)):
            tag = 'times + Gaia acceleration + epoch velocities' if (rv and rid == 'R1188') else 'times + Gaia acceleration'
            L.append(f"  {tag}:")
            for (rr, M12, Pf, rv_), c, q, (ct, cg, cv), n, nv in out:
                if rr == rid and Pf is None and rv_ == rv:
                    P, e, w, tp, inc, Om, m3 = unpack(q)
                    L.append(f"    M12 {M12}: best chi2 {c:.1f} (times {ct:.1f} for {n}, Gaia {cg:.1f} for 4" + (f", velocities {cv:.1f} for {nv}" if nv and rv else '') +
                             f"): P {P:.1f} yr, e {e:.2f}, i {np.degrees(inc):.0f} deg, m3 {m3:.2f} Msun, separation {((M12 + m3) * P ** 2) ** (1 / 3):.1f} au")
            rows = [(Pf, c, q, pr) for (rr, M12, Pf, rv_), c, q, pr, n, nv in out if rr == rid and Pf is not None and rv_ == rv]
            cmin = min([x[1] for x in rows] + [c for (rr, M12, Pf, rv_), c, q, pr, n, nv in out if rr == rid and Pf is None and rv_ == rv and M12 == 2.0])
            L.append("    profile at M12 2.0, outer period (yr): delta chi2 (times, Gaia" + (", velocities" if rv and rid == 'R1188' else '') + ") [e, m3]: " +
                     '; '.join(f"{Pf}: {c - cmin:+.1f} ({pr[0]:.1f}, {pr[1]:.1f}" + (f", {pr[2]:.1f}" if rv and rid == 'R1188' else '') + f") [{unpack(q)[1]:.2f}, {unpack(q)[6]:.2f}]" for Pf, c, q, pr in sorted(rows)))
    txt = '\n'.join(L); print(txt); open(D + 'triples/band10-dr4-jerk-output.txt', 'w').write(txt + '\n')

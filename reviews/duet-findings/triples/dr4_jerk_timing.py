"""Gaia DR4's astrometric acceleration and jerk against the eclipse-timing tertiaries of R596, R1831, R423 and R1259.

Gaia DR4 (Earthshine's pull on release day, triples/dr4-jerk.csv) fits a `JerkColour` solution, position,
proper motion, acceleration and its derivative about J2017.5, to these four eclipse-timing systems; none has a
DR4 orbit. For a tertiary on an orbit much longer than DR4's 66 months, the pair's track on the sky is that
polynomial, and its motion along the line of sight is the eclipse delay. So one outer orbit (P, e, omega,
periastron, i, node, m3; pair mass M12 fixed at 1.2, 1.6 or 2.0 Msun; a dark tertiary, so the photocentre is the
pair) is fitted to the eclipse times (linear ephemeris and secondary offset solved inside) and to Gaia's four
numbers (acceleration and jerk in RA and Dec), Gaia's being reproduced by a cubic fitted to the model's sky track
sampled evenly over 2014.57-2020.08. Reported: Gaia's sky acceleration in km/s/yr, the best joint fit, and the
outer periods, separations and tertiary masses that fit both (delta chi2 < 4 from the best, profiled over P).
Needs numpy, pandas, scipy. Run from the repository root; writes triples/dr4-jerk-timing-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

D = 'reviews/duet-findings/'
G4 = 4 * np.pi ** 2              # G in au^3 / (Msun yr^2)
C_AU_D = 173.1446                # light speed, au per day
KMS = 4.740470                   # km/s per au/yr
rng = np.random.default_rng(7)
g = pd.read_csv(D + 'triples/dr4-jerk.csv').set_index('review_id')


def times(rid):
    """(t_btjd, cycle incl. 0.5 for secondaries, is_secondary, err_days)"""
    if rid in ('R596', 'R1831'):
        d = pd.read_csv(D + f'timing/{rid.lower()}-ffi-times.csv').dropna(subset=['cycle'])
        sec = (d.kind == 'secondary').values
        return d.t_mid_btjd.values, d.cycle.values + 0.5 * sec, sec.astype(float), d.err_min.values / 1440, 0.0
    if rid == 'R1259':
        d = pd.read_csv(D + 'timing/ltt-candidates-events.csv'); d = d[(d.review_id == rid) & d.best]
        sec = (d.kind == 'sec').values
        return d.btjd.values, d.cycle.values + 0.5 * sec, sec.astype(float), d.err_d.values, 0.0
    e = pd.read_csv(D + 'timing/etv4-times.csv'); e = e[e.rid == rid]
    f = pd.read_csv(D + 'timing/ffi-times.csv'); f = f[(f.rid == rid) & (f.sector >= 100)]
    d = pd.concat([e[['cycle', 't_mid_btjd', 'err_s']], f[['cycle', 't_mid_btjd', 'err_s']]])
    return d.t_mid_btjd.values, d.cycle.values.astype(float), np.zeros(len(d)), d.err_s.values / 86400, 30.0 / 86400


def parabola_jitter(rid):
    """jitter (days) that brings a parabola + secondary offset to reduced chi2 1 (0 if already below)"""
    t, n, sec, s, jit = times(rid)
    if jit:
        return jit
    A = np.vstack([np.ones_like(t), n, n ** 2, sec]).T
    for j in np.linspace(0, 300, 3001) / 86400:
        w = 1 / np.hypot(s, j); c, *_ = np.linalg.lstsq(A * w[:, None], t * w, rcond=None)
        if np.sum(((t - A @ c) * w) ** 2) <= len(t) - 4:
            return j
    return j


def year(btjd):
    return 2000.0 + (btjd + 2457000.0 - 2451545.0) / 365.25


def kepE(M, e):
    E = M + e * np.sin(M)
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def pair_xyz(ty, P, e, w, tp, inc, Om, m3, M12):
    """pair's offset from the centre of mass (au): north, east, away from us"""
    a = (M12 + m3) ** (1 / 3) * P ** (2 / 3) * m3 / (M12 + m3)
    E = kepE(2 * np.pi * (ty - tp) / P, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    r = a * (1 - e * np.cos(E)); u = nu + w
    x = r * (np.cos(u) * np.cos(Om) - np.sin(u) * np.sin(Om) * np.cos(inc))
    y = r * (np.cos(u) * np.sin(Om) + np.sin(u) * np.cos(Om) * np.cos(inc))
    z = r * np.sin(u) * np.sin(inc)
    return -x, -y, -z


TG = np.linspace(2014.57, 2020.08, 400); TAU = TG - 2017.5
VG = np.vstack([np.ones_like(TAU), TAU, TAU ** 2, TAU ** 3]).T
PG = np.linalg.pinv(VG)


def gaia_pred(p, M12, plx):
    x, y, _ = pair_xyz(TG, *p, M12)
    cn = PG @ (x * plx); ce = PG @ (y * plx)
    return np.array([2 * ce[2], 2 * cn[2], 6 * ce[3], 6 * cn[3]])   # acc RA, acc Dec, jerk RA, jerk Dec (mas/yr^2, ^3)


def unpack(q):
    lP, se, ce, ph, ci, Om, lm = q
    e = min(se * se + ce * ce, 0.9); w = np.arctan2(se, ce); P = np.exp(lP)
    return P, e, w, ph * P, np.arccos(np.clip(ci, -1, 1)), Om, np.exp(lm)


def make_res(rid, M12, Pfix=None):
    t, n, sec, s, jit = times(rid); s = np.hypot(s, jit if jit else JIT[rid]); ty = year(t)
    r = g.loc[rid]; plx = r.parallax
    obs = np.array([r.acceleration_ra, r.acceleration_dec, r.derivative_acceleration_ra, r.derivative_acceleration_dec])
    err = np.array([r.acceleration_ra_error, r.acceleration_dec_error, r.derivative_acceleration_ra_error, r.derivative_acceleration_dec_error])
    A = np.vstack([np.ones_like(t), n, sec]).T / s[:, None]

    def res(q):
        if Pfix is not None:
            q = np.r_[np.log(Pfix), q]
        p = unpack(q)
        _, _, z = pair_xyz(ty, *p, M12)
        y = (t - z / C_AU_D) / s        # z > 0 (away) delays the eclipse: observed t = linear + z/c
        c, *_ = np.linalg.lstsq(A, y, rcond=None)
        rt = y - A @ c
        rg = (obs - gaia_pred(p, M12, plx)) / err
        return np.r_[rt, rg]
    return res, len(t)


def best(rid, M12, Pfix=None, starts=60):
    res, n = make_res(rid, M12, Pfix)
    bb = None
    for _ in range(starts):
        q0 = [np.log(rng.uniform(6, 60)), *rng.normal(0, 0.4, 2), rng.uniform(0, 1), rng.uniform(-1, 1),
              rng.uniform(0, 2 * np.pi), np.log(rng.uniform(0.08, 1.5))]
        if Pfix is not None:
            q0 = q0[1:]
        try:
            f = least_squares(res, q0, max_nfev=3000)
        except Exception:
            continue
        c = np.sum(f.fun ** 2)
        if bb is None or c < bb[0]:
            bb = (c, f.x, f.fun)
    return bb, n



def run(args):
    """one task: (rid, M12, None) for the free best fit, or (rid, 1.6, P) for one point of the period profile"""
    rid, M12, Pf = args
    (c, q, fun), n = best(rid, M12, Pfix=Pf, starts=40 if Pf is None else 25)
    if Pf is not None:
        q = np.r_[np.log(Pf), q]
    return rid, M12, Pf, c, q, np.sum(fun[:n] ** 2), np.sum(fun[n:] ** 2), n


PGRID = (4, 6, 8, 11, 15, 20, 28, 40, 60, 90)


if __name__ == '__main__':
    from multiprocessing import Pool
    RIDS = ['R596', 'R1831', 'R423', 'R1259']
    JIT = {r: parabola_jitter(r) for r in RIDS}
    tasks = [(r, m, None) for r in RIDS for m in (1.2, 1.6, 2.0)] + [(r, 1.6, P) for r in RIDS for P in PGRID]
    with Pool(4) as pool:
        res = pool.map(run, tasks)
    L = []
    for rid in RIDS:
        r = g.loc[rid]
        asky = np.hypot(r.acceleration_ra, r.acceleration_dec); jsky = np.hypot(r.derivative_acceleration_ra, r.derivative_acceleration_dec)
        L.append(f"{rid} (DR4 {r.source_id}): acceleration {asky:.3f} mas/yr^2 (significance {asky / np.hypot(r.acceleration_ra_error, r.acceleration_dec_error) * np.sqrt(2):.0f}), "
                 f"{asky / r.parallax * KMS:.3f} km/s/yr on the sky at parallax {r.parallax:.3f} mas; jerk {jsky:.3f} mas/yr^3 "
                 f"(significance {jsky / np.hypot(r.derivative_acceleration_ra_error, r.derivative_acceleration_dec_error) * np.sqrt(2):.1f}); timing jitter {JIT[rid] * 86400:.0f} s")
        rows = [x for x in res if x[0] == rid]
        cmin = min(x[3] for x in rows if x[1] == 1.6)
        for _, M12, Pf, c, q, ct, cg, n in rows:
            if Pf is None:
                P, e, w, tp, inc, Om, m3 = unpack(q)
                L.append(f"  M12 {M12}: best joint chi2 {c:.1f} (timing {ct:.1f} for {n} times, Gaia {cg:.1f} for 4): P {P:.1f} yr, e {e:.2f}, "
                         f"i {np.degrees(inc):.0f} deg, m3 {m3:.2f} Msun, separation {((M12 + m3) * P ** 2) ** (1 / 3):.1f} au")
        prof = []
        for _, M12, Pf, c, q, ct, cg, n in rows:
            if Pf is not None:
                m3 = unpack(q)[6]
                prof.append(f"{Pf}: {c - cmin:+.1f} (Gaia {cg:.1f}) [m3 {m3:.2f}, {((M12 + m3) * Pf ** 2) ** (1 / 3):.1f} au]")
        L.append("  profile at M12 1.6, outer period (yr): delta chi2 from the best (Gaia's share) [m3, separation]: " + '; '.join(prof))
    txt = '\n'.join(L); print(txt); open(D + 'triples/dr4-jerk-timing-output.txt', 'w').write(txt + '\n')

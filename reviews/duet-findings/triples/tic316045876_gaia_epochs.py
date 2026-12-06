"""TIC 316045876: the three-body model's spread at the two Gaia-epoch eclipses (2015, 2018).

Runs the same REBOUND model as tic316045876_nbody.py (pair = the companion on Gaia DR4's
198.89-d orbit, 0.65/0.35 split, the pair's light time from its own line-of-sight position)
over RV-star mass, outer e, omega and periastron; fits each to the 26 TESS times in
tic316045876-times.csv (line plus model, as in tic316045876_nbody.py) and carries the
fitted model back to the Gaia DR4 epoch-photometry eclipses that Earthshine read.
Needs only the times file. Run from the repository root.
"""
import itertools, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import brentq

OUT = 'reviews/duet-findings/triples/'
G = 2.9591220828559115e-4; C_AU_D = 173.144632674; D2R = np.pi / 180
POUT, K1, IOUT, OOUT = 198.89, 27.8, 92.0, 68.0
P0, T0, G2 = 5.8543349, 3.52074, 0.4975          # TESS linear ephemeris (tic316045876-nbody-output.txt)
GAIA = [('2015', 296.2528, 2.0), ('2018', 1332.4725, 11.7)]   # BTJD, core error in min (Earthshine)

ev = pd.read_csv(OUT + 'tic316045876-times.csv')
tobs = ev.btjd.values; err = ev.err_min.values; cyc = ev.cycle.values.astype(float); pri = (ev.kind == 'pri').values
ocobs = (tobs - (T0 + (cyc + np.where(pri, 0, G2)) * P0)) * 1440


def mcomp(mS, e):
    fm = 1.0361e-7 * POUT * K1 ** 3 * (1 - e ** 2) ** 1.5
    return brentq(lambda m: (m * np.sin(np.radians(IOUT))) ** 3 / (mS + m) ** 2 - fm, 0.1, 10)


def nbody(mS, Tp, e, om, iin=92.13, dO=0.25, iout=93.0, t0=150.0, t1=3700.0):
    mC = mcomp(mS, e)
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = 1750.0
    ma, mb = .65 * mC, .35 * mC
    sim.add(m=ma); sim.add(m=mb, P=P0, inc=iin * D2R, Omega=(OOUT + dO) * D2R, l=0.0)
    sim.add(m=mS, P=POUT, e=e, inc=iout * D2R, Omega=OOUT * D2R, omega=om * D2R, M=2 * np.pi / POUT * (1750.0 - Tp))
    sim.move_to_com(); pa, pb, _ = sim.particles
    f = lambda: (pb.x - pa.x) * (pb.vx - pa.vx) + (pb.y - pa.y) * (pb.vy - pa.vy)
    Pr, Se = [], []
    for direction, tend in ((-1, t0), (+1, t1)):
        sim.integrate(1750.0)
        t, dt, f0 = 1750.0, direction * P0 / 40, f()
        while (t - tend) * direction < 0:
            t += dt; sim.integrate(t); f1 = f()
            if (f0 < 0 <= f1 and direction > 0) or (f1 < 0 <= f0 and direction < 0):
                lo, hi = sorted((t - dt, t))
                for _ in range(30):
                    mid = .5 * (lo + hi); sim.integrate(mid)
                    lo, hi = (mid, hi) if f() < 0 else (lo, mid)
                sim.integrate(hi)
                tob = hi + (ma * pa.z + mb * pb.z) / (ma + mb) / C_AU_D
                (Pr if pb.z < pa.z else Se).append(tob)
                sim.integrate(t)
            f0 = f1
    return np.unique(np.round(Pr, 6)), np.unique(np.round(Se, 6))


def job(a):
    mS, e, om, Tp = a
    p, s = nbody(mS, Tp, e, om)
    np_ = np.round((p - T0) / P0).astype(int); ns = np.round((s - T0) / P0 - G2).astype(int)
    mod = np.array([p[np_ == c][0] if k else s[ns == c][0] for c, k in zip(cyc.astype(int), pri)])
    # observed = model + a line for the primaries and its own line for the secondaries, as the separately detrended
    # primary and secondary model times in tic316045876_nbody.py allow (a small free inner eccentricity and apsidal phase)
    A = np.vstack([np.ones_like(cyc), cyc, (~pri).astype(float), cyc * ~pri]).T / err[:, None]
    y = (tobs - mod) * 1440 / err
    x, *_ = np.linalg.lstsq(A, y, rcond=None); chi2 = np.sum((y - A @ x) ** 2)
    out = [mS, e, om, Tp, chi2]
    for _, tg, _ in GAIA:
        c = int(round((tg - T0) / P0)); tm = p[np_ == c][0] + (x[0] + x[1] * c) / 1440
        out.append((tg - tm) * 1440)   # Gaia minus model, minutes
    return out


if __name__ == '__main__':
    grid = list(itertools.product([1.2, 1.4, 1.6], [0.13, 0.15, 0.17, 0.197, 0.23], np.arange(267.8, 318, 5.0),
                                  np.arange(2058, 2091, 1.5)))
    with mp.Pool(mp.cpu_count()) as pool:
        d = pd.DataFrame(pool.map(job, grid, chunksize=4), columns=['mS', 'e', 'om', 'Tp', 'chi2', 'd2015', 'd2018'])
    d.to_csv(OUT + 'tic316045876-gaia-epochs.csv', index=False, float_format='%.3f')
    n = len(tobs); sc = d.chi2.min() / (n - 4)
    d['dchi'] = (d.chi2 - d.chi2.min()) / sc
    print(f"{len(d)} models (RV star 1.2-1.6 Msun, e_out 0.13-0.23, omega 267.8-317.8, periastron BTJD 2058-2090), "
          f"26 TESS times; best chi2 {d.chi2.min():.1f} for {n - 4}, errors scaled by {np.sqrt(sc):.2f}")
    b = d.loc[d.chi2.idxmin()]
    print(f"best: RV star {b.mS}, e {b.e}, omega {b.om}, periastron {b.Tp:.1f}: Gaia - model 2015 {b.d2015:+.1f} min, 2018 {b.d2018:+.1f} min")
    w = np.exp(-d.dchi / 2); w /= w.sum()
    for lab, tg, eg in GAIA:
        col = f'd{lab}'; m = np.sum(w * d[col]); s = np.sqrt(np.sum(w * (d[col] - m) ** 2))
        ok = d[d.dchi < 4]
        print(f"Gaia {lab} (BTJD {tg}): Gaia - model {m:+.1f} +- {s:.1f} min (chi2-weighted over the grid); "
              f"models within dchi2 4: {ok[col].min():+.1f} to {ok[col].max():+.1f}; with Gaia's {eg} min: {m / np.hypot(s, eg):+.1f} sigma")
    print("by outer omega (best over mass, e, periastron; DR4 spectroscopic 277.8 +- 6.4, astrometric 136.2 +- 11.8 or 316.2 with the 180-deg ambiguity):")
    for om_, g in d.groupby('om'):
        r = g.loc[g.chi2.idxmin()]
        print(f"   omega {om_:.1f}: dchi2 {r.dchi:5.1f} (e {r.e}, periastron {r.Tp:.1f}, RV star {r.mS}); 2015 {r.d2015:+.1f}, 2018 {r.d2018:+.1f} min")
    print("by outer e (best over mass, omega, periastron):")
    for e_, g in d.groupby('e'):
        r = g.loc[g.chi2.idxmin()]
        print(f"   e {e_:.3f}: dchi2 {r.dchi:5.1f} (omega {r.om}, periastron {r.Tp:.1f}, RV star {r.mS}); 2015 {r.d2015:+.1f}, 2018 {r.d2018:+.1f} min")
    print("joint with the 2015 eclipse (core 2.0 min, errors not scaled) and the 2018 one (11.7 min):")
    d['tot'] = d.dchi + (d.d2015 / 2.0) ** 2 + (d.d2018 / 11.7) ** 2
    r = d.loc[d.tot.idxmin()]
    print(f"   best: RV star {r.mS}, e {r.e}, omega {r.om}, periastron {r.Tp:.1f}: TESS dchi2 {r.dchi:.1f}, 2015 {r.d2015:+.1f}, 2018 {r.d2018:+.1f}; "
          f"total {r.tot:.1f} against {d.loc[d.dchi.idxmin()].tot:.1f} at the TESS-only best")
    ok = d[d.tot < r.tot + 4]
    print(f"   within 4 of it: e {ok.e.min()}-{ok.e.max()}, omega {ok.om.min()}-{ok.om.max()}, periastron {ok.Tp.min():.0f}-{ok.Tp.max():.0f}")

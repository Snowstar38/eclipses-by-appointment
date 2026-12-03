"""TIC 316045876 (the CHECKCARD's withdrawn 197-d eclipser; Gaia DR3 448490316232971392): a 5.854-d eclipsing pair
that is the unseen companion on Gaia's 198.9-d orbit, with the RV star as the outer body.

Data: every TESS light curve of the star on MAST's public bucket (TESS-SPOC s18, s19, s59; QLP s18, s19, s59, s86;
tess-point lists no other sector through 134). QLP's detrended flux removes part of the 4.5-h eclipses in s86, so QLP
SAP flux is used there. Times from timing/ruwe_all_sectors.py (template fits, best product per sector). Outer orbit:
Gaia DR4 as read by Earthshine (SB1 P 198.89 d, K1 27.8 km/s, e 0.197, omega 277.8 deg; astrometric i 92.0 +- 1.0 deg,
Omega 68.0 deg, a0 0.761 mas at parallax 3.068 mas). DR4's periastron time is not in the repository, so it is fitted;
Gaia DR3's astrometric orbit (P 198.404 d, e 0.224, periastron BTJD 474.52) gives the check.

1. Times, and the eclipse shape per sector (batman, quadratic limb darkening 0.42/0.20, exposure-integrated): one radius
   ratio and a/R, the eclipsed star's share of the light per pipeline, the inner inclination per sector.
2. Light share from astrometry: the mass function fixes the companion's mass for a given RV-star mass; the photocentre's
   a0 against the relative orbit then gives the companion's share of the G light, a0 = a (m_C/M - beta).
3. Eclipse times against: a line; light travel alone on the DR4 orbit (amplitude free, signed: + means the pair moves
   with the RV star); a physical three-body model with no free amplitude (REBOUND, IAS15: the pair 0.65/0.35 of the
   companion's mass on a circular 5.854-d orbit, the RV star on DR4's outer orbit; eclipses are sky-plane conjunctions,
   delayed by the pair's line-of-sight position).
4. Mutual inclination: node and inner/outer inclinations scanned; the change of the inner inclination between the
   sectors is compared with the shape fits.
5. Outer eccentricity and omega: the timing chi2 over a small grid.
6. Forecast: eclipse times 2014-2028 and the impact parameter over a precession cycle for the best model.
Needs numpy, scipy, pandas, astropy, rebound, batman-package. Run from the repository root (network: stpubdata;
about 10 min on 4 cores):
  python3 reviews/duet-findings/triples/tic316045876_nbody.py > reviews/duet-findings/triples/tic316045876-nbody-output.txt
Writes triples/tic316045876-times.csv and triples/tic316045876-model-primaries.csv."""
import os, sys, io, contextlib, itertools, multiprocessing as mp
import numpy as np, pandas as pd, rebound, batman
from scipy.optimize import least_squares, brentq
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/triples/'
TIC = 316045876
R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'tic316045876')
_load = R.load
R.load = lambda k, raw=False: _load(k, raw=raw or (R.product(k) == 'qlp' and R.sector(k) == 86))
G = 2.9591220828559115e-4; C_AU_D = 173.144632674; D2R = np.pi / 180
POUT, K1, EOUT, OMS, IOUT, OOUT, A0, PLX = 198.89, 27.8, 0.197, 277.8, 92.0, 68.0, 0.761, 3.068

# ---------- 1. times
with contextlib.redirect_stdout(io.StringIO()):
    ev, eph = R.run('TIC316045876', TIC, 5.854343, sec_min=6)
ev = ev[ev.best].reset_index(drop=True)
ev[['sector', 'product', 'kind', 'cycle', 'btjd', 'err_d', 'oc_min', 'err_min']].to_csv(OUT + 'tic316045876-times.csv', index=False, float_format='%.6f')
P0, T0, G2 = eph['P'], eph['t0'], eph['sec_phase']
print(f"Linear ephemeris (primaries): P {P0:.7f} d, T0 BTJD {T0:.5f}; secondary at phase {G2:.4f} (SNR {eph['sec_snr']:.0f})")
print(f"{len(ev)} times ({(ev.kind == 'pri').sum()} primaries) in sectors {sorted(ev.sector.unique())}")
tobs = ev.btjd.values; err = ev.err_min.values; cyc = ev.cycle.values.astype(float); pri = (ev.kind == 'pri').values
ocobs = (tobs - (T0 + (cyc + np.where(pri, 0, G2)) * P0)) * 1440
for s, g in ev.groupby('sector'):
    print(f"   s{s}: " + '; '.join(f"{k} " + ', '.join(f"{o:+.1f}+-{e:.1f}" for o, e in zip(h.oc_min, h.err_min)) for k, h in g.groupby('kind')))

# eclipse shape per sector
def shape_sets():
    sets = []
    tcs = ev[pri]
    for k in R.keys(TIC):
        s, p = R.sector(k), R.product(k)
        if (p == 'qlp' and s in (18, 19)) or s not in tcs.sector.values:
            continue
        t, f = R.load(k, raw=(p == 'qlp'))[:2]
        tc = tcs[tcs.sector == s].btjd.values
        y = R.flatten(t, f, P0, tc[0], 0.33) + 1
        for c in tc:
            m = np.abs(t - c) < 0.32
            if m.sum() < 10 or np.abs(t[m] - c).min() > 0.05:
                continue
            x = t[m] - c; oot = np.abs(x) > 0.13
            sets.append(dict(sector=s, prod=p, x=x, y=y[m], cad=float(np.median(np.diff(t))),
                             sig=1.4826 * np.median(np.abs(y[m][oot] - np.median(y[m][oot])))))
    return sets
sets = shape_sets(); secs = sorted({d['sector'] for d in sets}); prods = sorted({d['prod'] for d in sets})
def lc(theta, d):
    pm = batman.TransitParams(); pm.t0 = 0; pm.per = P0; pm.rp = theta[0]; pm.a = theta[1]; pm.ecc = 0; pm.w = 90
    pm.inc = theta[2 + len(prods) + secs.index(d['sector'])]; pm.u = [0.42, 0.20]; pm.limb_dark = 'quadratic'
    mm = batman.TransitModel(pm, d['x'], supersample_factor=15 if d['cad'] > 0.01 else 3, exp_time=d['cad'])
    return 1 - theta[2 + prods.index(d['prod'])] * (1 - mm.light_curve(pm))
def sresid(theta):
    out = []
    for d in sets:
        m = lc(theta, d); c = np.polyfit(d['x'], d['y'] / m, 1); out.append((d['y'] - m * np.polyval(c, d['x'])) / d['sig'])
    return np.concatenate(out)
best = None
for i0 in (87.0, 88.5, 89.5):
    th0 = [0.45, 11.0] + [0.15] * len(prods) + [i0] * len(secs)
    L = least_squares(sresid, th0, bounds=([0.1, 4] + [0.01] * len(prods) + [80] * len(secs), [1.5, 30] + [1] * len(prods) + [90] * len(secs)), x_scale='jac')
    best = L if best is None or L.cost < best.cost else best
L = best; s2 = 2 * L.cost / (len(L.fun) - len(L.x)); cov = np.linalg.pinv(L.jac.T @ L.jac) * s2; er = np.sqrt(np.diag(cov))
print(f"\nEclipse shape, {len(sets)} primary eclipses (chi2/N {2 * L.cost / len(L.fun):.2f}): k = {L.x[0]:.3f} +- {er[0]:.3f}, a/R = {L.x[1]:.2f} +- {er[1]:.2f}")
for i, p in enumerate(prods):
    print(f"   eclipsed star's share of the light ({p}): {L.x[2 + i]:.3f} +- {er[2 + i]:.3f}")
J = 2 + len(prods); aR = L.x[1]
for i, s in enumerate(secs):
    print(f"   s{s}: i = {L.x[J + i]:.2f} +- {er[J + i]:.2f} deg, b = {aR * np.cos(np.radians(L.x[J + i])):.3f}")
OBS_DI = {}
for a, b in [(18, 59), (19, 59), (59, 86)]:
    ia, ib = J + secs.index(a), J + secs.index(b)
    OBS_DI[(a, b)] = (L.x[ia] - L.x[ib], np.sqrt(cov[ia, ia] + cov[ib, ib] - 2 * cov[ia, ib]))
    print(f"   |90 - i| from s{a} to s{b}: {OBS_DI[(a, b)][0]:+.3f} +- {OBS_DI[(a, b)][1]:.3f} deg")
def trap(q, x):
    d, T, t12, base = q; ax = np.abs(x); y = np.full_like(x, base)
    y[ax <= T / 2 - t12] -= d; ing = (ax > T / 2 - t12) & (ax < T / 2); y[ing] -= d * (T / 2 - ax[ing]) / t12; return y
print("   Trapezoid per sector and product (exposure-integrated): depth, T14")
for (s, p) in sorted({(d['sector'], d['prod']) for d in sets}):
    ds = [d for d in sets if d['sector'] == s and d['prod'] == p]
    X = np.concatenate([d['x'] for d in ds]) * 1440; Y = np.concatenate([d['y'] for d in ds]); cad = ds[0]['cad'] * 1440
    sub = np.linspace(-cad / 2, cad / 2, 15); mod = lambda q: np.mean([trap(q, X + u) for u in sub], axis=0)
    T = least_squares(lambda q: mod(q) - Y, [0.038, 270, 40, 1.0], bounds=([0, 100, 5, .9], [.2, 400, 150, 1.1]))
    e_ = np.sqrt(np.diag(np.linalg.pinv(T.jac.T @ T.jac)) * np.sum(T.fun ** 2) / (len(X) - 4))
    print(f"     s{s:2d} {p:9s}: {T.x[0] * 1000:5.1f} +- {e_[0] * 1000:.1f} ppt, T14 {T.x[1] / 60:.3f} +- {e_[1] / 60:.3f} h")

# ---------- 2. masses and light share from the astrometric orbit
fm = 1.0361e-7 * POUT * K1 ** 3 * (1 - EOUT ** 2) ** 1.5
print(f"\nDR4 SB1 mass function {fm:.3f} Msun. Companion mass, relative orbit and the companion's G light share from a0:")
MC = {}
for mS in (1.2, 1.4, 1.6, 1.8):
    mC = brentq(lambda m: (m * np.sin(np.radians(IOUT))) ** 3 / (mS + m) ** 2 - fm, 0.1, 10); MC[mS] = mC
    a = ((mS + mC) * (POUT / 365.25) ** 2) ** (1 / 3)
    print(f"   RV star {mS:.1f} Msun: companion {mC:.3f} Msun, a {a:.3f} au, companion's light share {mC / (mS + mC) - A0 / PLX / a:.3f}; "
          f"light-travel semi-amplitude of the companion {a * mS / (mS + mC) * 149597870.7 / 299792.458 / 60:.2f} min")

# ---------- 3. three-body model
def nbody(mS, mC, Tp, iin, Oin, iout=IOUT, e=EOUT, om=OMS, Pout=POUT, t1=3700, tinc=None):
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = 1750.0
    ma, mb = .65 * mC, .35 * mC
    sim.add(m=ma); sim.add(m=mb, P=P0, inc=iin * D2R, Omega=Oin * D2R, l=0.0)
    sim.add(m=mS, P=Pout, e=e, inc=iout * D2R, Omega=OOUT * D2R, omega=om * D2R, M=2 * np.pi / Pout * (1750.0 - Tp))
    sim.move_to_com(); pa, pb, _ = sim.particles
    f = lambda: (pb.x - pa.x) * (pb.vx - pa.vx) + (pb.y - pa.y) * (pb.vy - pa.vy)
    P_, S_, I_ = [], [], []
    tq = list(tinc) if tinc is not None else []
    t, dt, f0 = 1750.0, P0 / 40, f()
    while t < t1:
        t += dt; sim.integrate(t); f1 = f()
        if f0 < 0 <= f1:
            lo, hi = t - dt, t
            for _ in range(30):
                mid = .5 * (lo + hi); sim.integrate(mid)
                lo, hi = (mid, hi) if f() < 0 else (lo, mid)
            sim.integrate(hi)
            tob = hi + (ma * pa.z + mb * pb.z) / (ma + mb) / C_AU_D
            (P_ if pb.z < pa.z else S_).append(tob)
            if pb.z < pa.z and tq:
                I_.append(pb.orbit(primary=pa).inc / D2R)
            sim.integrate(t)
        f0 = f1
    return np.array(P_), np.array(S_), np.array(I_)
def model_oc(p, s):
    out = []
    for arr in (p, s):
        n = np.arange(len(arr)); c = np.polyfit(n, arr, 1); out.append((arr, (arr - np.polyval(c, n)) * 1440))
    return np.where(pri, np.interp(tobs, *out[0]), np.interp(tobs, *out[1]))
def fitlin(cols, y=None):
    y = ocobs if y is None else y
    A = np.vstack([np.ones_like(cyc), cyc] + list(cols)).T / err[:, None]
    x, *_ = np.linalg.lstsq(A, y / err, rcond=None); res = y - (A * err[:, None]) @ x
    return x, np.sqrt(np.diag(np.linalg.inv(A.T @ A))), np.sum((res / err) ** 2), res
def ltt_unit(t, Tp, e=EOUT, om=OMS, Pout=POUT):
    M = 2 * np.pi * (t - Tp) / Pout; E = M.copy()
    for _ in range(50):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e ** 2) / (1 + e * np.cos(nu)) * np.sin(nu + om * D2R)
def job_cop(a):
    mS, Tp = a; p, s, _ = nbody(mS, MC[mS], Tp, 92.13, OOUT)
    return mS, Tp, fitlin([], ocobs - model_oc(p, s))[2]
def job_inc(a):
    mS, Tp, iin, dO, iout = a
    tq = np.sort(tobs[pri])
    p, s, I = nbody(mS, MC[mS], Tp, iin, OOUT + dO, iout=iout, tinc=tq)
    chi = fitlin([], ocobs - model_oc(p, s))[2]
    tp_all = p[:len(I)]; off = np.abs(90 - I)
    sec_of = {18: (1790, 1815), 19: (1816, 1841), 59: (2910, 2936), 86: (3640, 3666)}
    mo = {k: off[(tp_all > v[0]) & (tp_all < v[1])].mean() for k, v in sec_of.items()}
    ci = np.cos(iout * D2R) * np.cos(iin * D2R) + np.sin(iout * D2R) * np.sin(iin * D2R) * np.cos(dO * D2R)
    return mS, Tp, iin, dO, iout, np.degrees(np.arccos(np.clip(ci, -1, 1))), chi, mo[59] - mo[18], mo[59] - mo[19], mo[86] - mo[59]
def job_eo(a):
    e, om, Tp = a; p, s, _ = nbody(1.4, MC[1.4], Tp, 92.13, OOUT + 0.25, iout=93.0, e=e, om=om)
    return e, om, Tp, fitlin([], ocobs - model_oc(p, s))[2]

if __name__ == '__main__':
    n = len(tobs)
    print(f"\nEclipse times ({n}): chi2 for")
    print(f"   a line: {fitlin([])[2]:.1f} for {n - 2}")
    for lab, tp in [("DR3's periastron carried on at DR3's period", 474.52 + 8 * 198.404), ("DR3's periastron carried on at DR4's period", 474.52 + 8 * POUT)]:
        x, s_, c, _ = fitlin([ltt_unit(tobs, tp)])
        print(f"   light travel alone on DR4's orbit, periastron at {lab} (BTJD {tp:.1f}): A = {x[2]:+.2f} +- {s_[2]:.2f} min, chi2 {c:.1f} for {n - 3}")
    with mp.Pool(4) as pool:
        cop = pd.DataFrame(pool.map(job_cop, list(itertools.product([1.2, 1.4, 1.6], np.arange(2056, 2078.1, 1.0)))), columns=['mS', 'Tp', 'chi2'])
    print("   three-body model, the pair as the companion, inner orbit 0.13 deg from the outer (no free amplitude), best periastron per RV-star mass:")
    for mS, g in cop.groupby('mS'):
        r = g.loc[g.chi2.idxmin()]; ok = g[g.chi2 < r.chi2 * (1 + 4 / (n - 3))]
        print(f"     RV star {mS:.1f} Msun (companion {MC[mS]:.2f}): chi2 {r.chi2:.1f} for {n - 3} at periastron BTJD {r.Tp:.0f} "
              f"(within 4 after scaling: {ok.Tp.min():.0f}-{ok.Tp.max():.0f})")
    Tpb = cop[cop.mS == 1.4].sort_values('chi2').Tp.iloc[0]
    p, s, _ = nbody(1.4, MC[1.4], Tpb, 92.13, OOUT); full = model_oc(p, s)
    a = ((1.4 + MC[1.4]) * (POUT / 365.25) ** 2) ** (1 / 3)
    ampEB = -a * 1.4 / (1.4 + MC[1.4]) * np.sin(IOUT * D2R) * 149597870.7 / 299792.458 / 60
    Lp = ampEB * ltt_unit(tobs, Tpb); dyn = full - Lp
    x, s_, c, _ = fitlin([full]); print(f"   the same model with a free scale (RV star 1.4 Msun): scale {x[2]:.2f} +- {s_[2]:.2f}, chi2 {c:.1f}")
    x, s_, c, _ = fitlin([dyn, ltt_unit(tobs, Tpb)])
    print(f"   its dynamical part (scale free) plus light travel (amplitude free): scale {x[2]:.2f} +- {s_[2]:.2f}, A = {x[3]:+.2f} +- {s_[3]:.2f} min "
          f"(the pair as the companion predicts {ampEB:+.2f}), chi2 {c:.1f}")
    _, _, c, res = fitlin([], ocobs - full)
    print(f"   residuals of the physical model (min): " + ', '.join(f"s{s} {k[0]} {r:+.1f}" for s, k, r in zip(ev.sector, ev.kind, res)))
    # 4. mutual inclination
    grid = list(itertools.product([1.4], np.arange(2060, 2077, 2.0), [87.87, 92.13], np.arange(-30, 30.1, 2.5), [91.0, 92.0, 93.0]))
    grid += list(itertools.product([1.4], np.arange(2064, 2071, 1.0), [92.13], np.arange(-1.5, 2.3, 0.25), [91.5, 92.0, 92.5, 93.0, 93.5]))
    with mp.Pool(4) as pool:
        d = pd.DataFrame(pool.map(job_inc, grid, chunksize=8), columns=['mS', 'Tp', 'iin', 'dO', 'iout', 'imut', 'chi2', 'd59_18', 'd59_19', 'd86_59'])
    sc = d.chi2.min() / (n - 3); d['chi2s'] = d.chi2 / sc + ((d.iout - IOUT) / 1.0) ** 2
    d['chi2i'] = sum(((d[c] - OBS_DI[k][0]) / OBS_DI[k][1]) ** 2 for c, k in [('d59_18', (18, 59)), ('d59_19', (19, 59)), ('d86_59', (59, 86))])
    d['drift'] = d.d59_18 + d.d86_59
    print(f"\nMutual inclination (timing chi2 scaled by {sc:.2f}, plus DR4's i_out prior; drift = change of |90 - i| from s18 to s86):")
    for lo_, hi_ in [(0, 3), (3, 6), (6, 10), (10, 15), (15, 20), (20, 31)]:
        g = d[(d.imut >= lo_) & (d.imut < hi_)]
        if len(g):
            r = g.loc[g.chi2s.idxmin()]
            print(f"   {lo_:2d}-{hi_:2d} deg: best timing chi2 {r.chi2s - d.chi2s.min():+6.1f}; its drift {r.drift:+.2f} deg; drift range among timing fits within 4: "
                  + (f"{g[g.chi2s < d.chi2s.min() + 4].drift.min():+.2f} to {g[g.chi2s < d.chi2s.min() + 4].drift.max():+.2f}" if (g.chi2s < d.chi2s.min() + 4).any() else "none"))
    d['tot'] = d.chi2s + d.chi2i; r = d.loc[d.tot.idxmin()]
    print(f"   timing and the shape fits' inclinations together: best at mutual inclination {r.imut:.2f} deg (i_in {r.iin}, i_out {r.iout}, node {r.dO:+.2f}), "
          f"periastron BTJD {r.Tp:.0f}; within 4: {d[d.tot < r.tot + 4].imut.min():.2f}-{d[d.tot < r.tot + 4].imut.max():.2f} deg, same side of 90 deg: "
          f"{sorted(set((d[d.tot < r.tot + 4].iin > 90) == (d[d.tot < r.tot + 4].iout > 90)))}")
    # 5. outer eccentricity and omega
    with mp.Pool(4) as pool:
        eo = pd.DataFrame(pool.map(job_eo, list(itertools.product([0.15, 0.17, 0.197, 0.23], [272.8, 277.8, 282.8], np.arange(2062, 2076, 1.0))), chunksize=6),
                          columns=['e', 'om', 'Tp', 'chi2'])
    print("\nOuter e and omega (DR4: 0.197, 277.8; best periastron for each):")
    for (e_, om_), g in eo.groupby(['e', 'om']):
        r = g.loc[g.chi2.idxmin()]; print(f"   e {e_:.3f} omega {om_:.1f}: chi2 {r.chi2:.1f} at BTJD {r.Tp:.0f}")
    # 6. forecast with the best model
    bm = dict(Tp=2067.0, iin=92.13, Oin=OOUT + 0.25, iout=93.0)
    pF, sF, _ = nbody(1.4, MC[1.4], bm['Tp'], bm['iin'], bm['Oin'], iout=bm['iout'], t1=4900)
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = 1750.0
    mC = MC[1.4]; sim.add(m=.65 * mC); sim.add(m=.35 * mC, P=P0, inc=bm['iin'] * D2R, Omega=bm['Oin'] * D2R, l=0.0)
    sim.add(m=1.4, P=POUT, e=EOUT, inc=bm['iout'] * D2R, Omega=OOUT * D2R, omega=OMS * D2R, M=2 * np.pi / POUT * (1750.0 - bm['Tp'])); sim.move_to_com()
    pa, pb, _ = sim.particles; fz = lambda: (pb.x - pa.x) * (pb.vx - pa.vx) + (pb.y - pa.y) * (pb.vy - pa.vy)
    back, t, dt, f0 = [], 1750.0, P0 / 40, fz()
    while t > -150:
        t -= dt; sim.integrate(t); f1 = fz()
        if f1 < 0 <= f0:
            lo, hi = t, t + dt
            for _ in range(30):
                mid = .5 * (lo + hi); sim.integrate(mid); lo, hi = (mid, hi) if fz() < 0 else (lo, mid)
            sim.integrate(hi)
            if pb.z < pa.z:
                back.append(hi + (.65 * pa.z + .35 * pb.z) / C_AU_D)
            sim.integrate(t)
        f0 = f1
    allp = np.unique(np.round(np.r_[np.sort(back), pF], 5)); nn = np.round((allp - T0) / P0).astype(int)
    cp = cyc[pri].astype(int); mt = np.array([allp[nn == c][0] for c in cp])
    A = np.vstack([np.ones_like(cp), cp]).T / err[pri][:, None]; xx = np.linalg.lstsq(A, (tobs[pri] - mt) / err[pri], rcond=None)[0]
    pred = allp + xx[0] + xx[1] * nn; oc = (pred - (T0 + nn * P0)) * 1440
    pd.DataFrame(dict(cycle=nn, btjd_model=pred, oc_min=oc)).to_csv(OUT + 'tic316045876-model-primaries.csv', index=False, float_format='%.5f')
    print(f"\nForecast (RV star 1.4 Msun, periastron BTJD {bm['Tp']:.0f}, i_in {bm['iin']}, i_out {bm['iout']}, node +0.25 deg; mutual inclination 0.9 deg), "
          f"primary O - C against the TESS line:")
    for lab, bt in [('2015.0', 24), ('2015.5', 206), ('2016.0', 389), ('2016.5', 572), ('2017.0', 754), ('2026.0', 4101), ('2026.5', 4283), ('2027.0', 4465), ('2027.5', 4647)]:
        i = np.argmin(np.abs(pred - bt)); print(f"   {lab}: BTJD {pred[i]:.3f}, O - C {oc[i]:+.1f} min")
    print(f"   range 2014-2028: {oc.min():+.1f} to {oc.max():+.1f} min (all model primaries in tic316045876-model-primaries.csv)")
    tg = np.arange(1750, 1750 + 365.25 * 60, 50.0); inc = []
    sim2 = rebound.Simulation(); sim2.G = G; sim2.integrator = 'ias15'; sim2.t = 1750.0
    sim2.add(m=.65 * mC); sim2.add(m=.35 * mC, P=P0, inc=bm['iin'] * D2R, Omega=bm['Oin'] * D2R, l=0.0)
    sim2.add(m=1.4, P=POUT, e=EOUT, inc=bm['iout'] * D2R, Omega=OOUT * D2R, omega=OMS * D2R, M=2 * np.pi / POUT * (1750.0 - bm['Tp'])); sim2.move_to_com()
    for t in tg:
        sim2.integrate(t); inc.append(sim2.particles[1].orbit(primary=sim2.particles[0]).inc / D2R)
    b = aR * np.abs(np.cos(np.radians(inc)))
    print(f"   impact parameter over 60 yr: {b.min():.2f}-{b.max():.2f} (eclipses need b < 1 + k = {1 + L.x[0]:.2f}); "
          + ', '.join(f"{2019.5 + (t - 1750) / 365.25:.0f} {bb:.2f}" for t, bb in zip(tg[::22], b[::22])))

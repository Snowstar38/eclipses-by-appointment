"""R1022 (TIC 100840080, Gaia DR3 4128616684277885696): its two TESS eclipses are the two conjunctions of one
eccentric 13.6336-d orbit, and Gaia DR4's epoch photometry of the target's own source falls inside them on the same clock.

1. TESS sector 91 SPOC 2-min SAP flux (timing/ruwe_all_sectors: the only TESS light of the star to sector 110):
   a trapezoid per eclipse (time, depth, width at mid-ingress, ingress, linear baseline) over +-0.6 d.
2. A two-sphere eclipse model on a Keplerian orbit fitted to the four eclipses (4-min bins, +-0.45 d, each divided by a
   line through its out-of-eclipse light): e cos w, e sin w, cos i, R1/a, k = R2/R1, surface-brightness ratio J;
   the period is the mean of the two primary-to-primary and secondary-to-secondary spacings and the time of
   periastron follows from putting star 1's occultation (w + f = 90 deg, star 1 behind) on the first primary.
   Linear limb darkening u on both stars, 0.5 for the fit and 0.3-0.7 as the systematic; a grid of starts in
   e (0.1-0.75) and w (0-330 deg), both conjunction assignments. w is star 1's, as Gaia's SB1 gives it.
3. Gaia DR4 G-band epoch photometry (reviews/2026-12-10-errata-run107-asks/ep/; BTJD = obs_time - 1802.5) against the
   model at the TESS shape, scanning the period with the conjunction held on the first primary; error per point
   5 mmag in quadrature with 15% of the model depth (G against TESS band).

Run from the repository root:
  python3 reviews/duet-findings/host-table/r1022_eccentric.py
Writes host-table/r1022-eccentric-output.txt and novelty/gaia-epoch-placement.csv. Needs numpy, pandas, scipy, astropy;
network (the SPOC light curve from MAST's public bucket). About three minutes."""
import sys, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load

D = 'reviews/duet-findings/'
OUT = D + 'host-table/r1022-eccentric-output.txt'
EP = 'reviews/2026-12-10-errata-run107-asks/ep/4128616684277885696.csv'
TIC = 100840080
GUESS = (3779.61, 3781.60, 3793.24, 3795.23)
DR4 = dict(P=13.63181, sP=0.00100, e=0.6300, se=0.0102, w=163.63, sw=2.17, K1=61.78, tp=930.83, stp=0.0694)
L = []
def p_(s=''): L.append(s); print(s)


def trap(p, x):
    tc, d, T, tau, a, b = p; u = np.abs(x - tc)
    y = np.where(u < T/2 - tau/2, 1.0, np.where(u < T/2 + tau/2, (T/2 + tau/2 - u)/max(tau, 1e-4), 0.0))
    return a + b*(x - tc) - d*y


def kepler(M, e):
    E = M.copy()
    for _ in range(30): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return E


def ovl(d, R, r):
    d = np.asarray(d, float); A = np.zeros_like(d)
    full = d <= np.abs(R - r); A[full] = np.pi*min(R, r)**2
    part = (d < R + r) & ~full; dd = d[part]
    a1 = r*r*np.arccos(np.clip((dd*dd + r*r - R*R)/(2*dd*r), -1, 1)); a2 = R*R*np.arccos(np.clip((dd*dd + R*R - r*r)/(2*dd*R), -1, 1))
    a3 = 0.5*np.sqrt(np.clip((-dd + r + R)*(dd + r - R)*(dd - r + R)*(dd + r + R), 0, None)); A[part] = a1 + a2 - a3
    return A


class Model:
    NA = 24
    def __init__(self, P, C0, u=0.5): self.P, self.C0, self.u = P, C0, u
    def blocked(self, d, R, r):
        ed = np.linspace(0, R, self.NA + 1); mu = np.sqrt(1 - ((ed[:-1] + ed[1:])/2/R)**2); I = 1 - self.u*(1 - mu)
        tot = np.sum(I*np.pi*(ed[1:]**2 - ed[:-1]**2)); prev = np.zeros_like(d); out = np.zeros_like(d)
        for j in range(self.NA):
            a = ovl(d, ed[j + 1], r); out += I[j]*(a - prev); prev = a
        return out/tot
    def tp(self, q, which=0):
        e = np.hypot(q[0], q[1]); w = np.arctan2(q[1], q[0]); fc = (np.pi/2 if which == 0 else 3*np.pi/2) - w
        Ea = 2*np.arctan2(np.sqrt(1 - e)*np.sin(fc/2), np.sqrt(1 + e)*np.cos(fc/2))
        return self.C0 - np.mod(Ea - e*np.sin(Ea), 2*np.pi)/(2*np.pi)*self.P
    def flux(self, q, t, which=0):
        ecw, esw, cosi, r1, k, J = q; e = np.hypot(ecw, esw); w = np.arctan2(esw, ecw)
        M = np.mod(2*np.pi*(t - self.tp(q, which))/self.P, 2*np.pi); Ea = kepler(M, e)
        f = 2*np.arctan2(np.sqrt(1 + e)*np.sin(Ea/2), np.sqrt(1 - e)*np.cos(Ea/2))
        rr = (1 - e*e)/(1 + e*np.cos(f)); si = np.sqrt(1 - cosi**2)
        d = rr*np.sqrt(1 - np.sin(w + f)**2*si**2); z = rr*np.sin(w + f)*si
        r2 = k*r1; L2 = J*k*k
        fl = np.where(z > 0, 1 - self.blocked(d, r1, r2) + L2, 1 + L2*(1 - self.blocked(d, r2, r1)))
        return fl/(1 + L2)


BOUNDS = ([-0.95, -0.95, 0, 0.005, 0.3, 0.05], [0.95, 0.95, 0.3, 0.2, 3, 3])


def main():
    k = [k for k in keys(TIC) if k.startswith('tess/')][0]
    t, f = load(k, raw=True); f = f/np.nanmedian(f)
    p_(f'R1022 (TIC {TIC}): TESS sector 91 SPOC SAP, {len(t)} points, BTJD {t.min():.2f}-{t.max():.2f}')
    p_('1. trapezoids (width = mid-ingress to mid-egress)')
    C = []
    for g in GUESS:
        m = np.abs(t - g) < 0.6; x, y = t[m], f[m]; best = None
        for d0 in (0.2, 0.33):
            r = least_squares(lambda p: trap(p, x) - y, [g, d0, 0.14, 0.04, 1, 0],
                              bounds=([g - 0.2, 0, 0.02, 0.002, 0.5, -1], [g + 0.2, 0.8, 0.5, 0.3, 1.5, 1]))
            if best is None or r.cost < best.cost: best = r
        s2 = 2*best.cost/(len(y) - 6); e = np.sqrt(np.diag(np.linalg.inv(best.jac.T@best.jac)*s2)); p = best.x
        C.append(p[0])
        p_(f'   BTJD {p[0]:.5f} +- {e[0]:.5f}  depth {p[1]*1e3:5.1f} +- {e[1]*1e3:.1f} ppt  width {p[2]*24:.3f} +- {e[2]*24:.3f} h  ingress {p[3]*24:.2f} h')
    P = ((C[2] - C[0]) + (C[3] - C[1]))/2
    p_(f'   spacings: primary {C[2]-C[0]:.5f} d, secondary {C[3]-C[1]:.5f} d -> P {P:.5f} d; primary to secondary {C[1]-C[0]:.5f} and {C[3]-C[2]:.5f} d (phase {(C[1]-C[0])/P:.5f})')
    p_(f'   Gaia DR4 SB1: P {DR4["P"]} +- {DR4["sP"]} d ({(P-DR4["P"])/DR4["sP"]:+.1f} sigma); the host table holds 6.82187 d (2P = 13.64374)')
    T, F = [], []
    for c in C:
        m = np.abs(t - c) < 0.45; x, y = t[m], f[m]; o = np.abs(x - c) > 0.17
        y = y/np.polyval(np.polyfit(x[o] - c, y[o], 1), x - c)
        b = np.floor((x - x[0])/(4/1440)).astype(int); nb = np.bincount(b); ok = nb > 0
        T += list(np.bincount(b, x)[ok]/nb[ok]); F += list(np.bincount(b, y)[ok]/nb[ok])
    T, F = np.array(T), np.array(F)
    mod = Model(P, C[0]); best = None
    for which in (0, 1):
        for w0 in np.radians(np.arange(0, 360, 30)):
            for e0 in (0.1, 0.3, 0.5, 0.63, 0.75):
                try:
                    r = least_squares(lambda q: mod.flux(q, T, which) - F, [e0*np.cos(w0), e0*np.sin(w0), 0.04, 0.04, 0.9, 0.7],
                                      bounds=BOUNDS, max_nfev=300)
                except Exception:
                    continue
                if best is None or r.cost < best.cost: best, bw = r, which
    q = best.x; s2 = 2*best.cost/(len(F) - 6); er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T@best.jac)*s2))
    p_(f'2. eclipse model, u 0.5: rms {np.sqrt(s2)*1e3:.2f} ppt per 4-min bin over {len(F)} bins; star 1 occulted at the '
       + ('deeper' if bw == 0 else 'shallower') + ' eclipse')
    for n, v, s in zip(['e cos w', 'e sin w', 'cos i', 'R1/a', 'R2/R1', 'J'], q, er): p_(f'   {n:8s} {v:+.5f} +- {s:.5f} (formal)')
    rows = []
    for u in (0.3, 0.4, 0.5, 0.6, 0.7):
        mod.u = u
        r = least_squares(lambda qq: mod.flux(qq, T, bw) - F, q, bounds=BOUNDS); qq = r.x
        e = np.hypot(qq[0], qq[1]); w = np.degrees(np.arctan2(qq[1], qq[0])) % 360
        rows.append((u, e, w, qq)); p_(f'   u {u}: e {e:.4f}  w {w:.2f}  i {np.degrees(np.arccos(qq[2])):.2f}  R1/a {qq[3]:.4f}  R2/R1 {qq[4]:.3f}  J {qq[5]:.3f}  rms {np.sqrt(2*r.cost/(len(F)-6))*1e3:.3f}')
    mod.u = 0.5
    es = [r[1] for r in rows]; ws = [r[2] for r in rows]; e5, w5 = rows[2][1], rows[2][2]
    p_(f'   e {e5:.4f} ({min(es):.4f}-{max(es):.4f} over u), w {w5:.2f} deg ({min(ws):.2f}-{max(ws):.2f})')
    p_(f'   Gaia DR4 SB1: e {DR4["e"]} +- {DR4["se"]} ({(e5-DR4["e"])/DR4["se"]:+.1f} sigma), w {DR4["w"]} +- {DR4["sw"]} ({(w5-DR4["w"])/DR4["sw"]:+.1f} sigma);'
       f' e cos w {q[0]:+.4f} against {DR4["e"]*np.cos(np.radians(DR4["w"])):+.4f}, e sin w {q[1]:+.4f} against {DR4["e"]*np.sin(np.radians(DR4["w"])):+.4f}')
    tp = mod.tp(q, bw); n = np.round((tp - DR4['tp'])/P)
    p_(f'   periastron BTJD {tp:.3f}; star 1 occulted {(C[0]-tp)%P:.3f} d and in front {(C[1]-tp)%P:.3f} d after it (Gaia DR4: 13.010 and 1.221 d);'
       f' carried back {n:.0f} cycles on P it is BTJD {tp - n*P:.3f} against DR4\'s {DR4["tp"]} +- {DR4["stp"]}')
    fm = 1.0361e-7*(1 - e5**2)**1.5*DR4['K1']**3*P
    p_(f'   mass function with DR4 K1 {DR4["K1"]} km/s and this e: {fm:.3f} Msun; a1 sin i {DR4["K1"]*P*86400*np.sqrt(1-e5**2)/(2*np.pi)/695700:.2f} Rsun')
    g = pd.read_csv(EP); ok = np.isfinite(g.g_flux.values); tg = g.g_obs_time.values[ok] - 1802.5
    dm = (g.g_mag.values[ok] - np.nanmedian(g.g_mag.values[ok]))*1e3
    def chi(PP):
        m2 = Model(PP, C[0]); pred = -2.5*np.log10(m2.flux(q, tg, bw))*1e3
        return np.sum((dm - pred)**2/(25 + (0.15*pred)**2)), pred
    Ps = np.arange(P - 0.0006, P + 0.0006, 0.000005); X = np.array([chi(x)[0] for x in Ps]); i = X.argmin()
    good = Ps[X < X[i] + 1]; c0, _ = chi(P)
    p_(f'3. Gaia DR4 G epochs: {len(tg)} transits, BTJD {tg.min():.1f}-{tg.max():.1f}')
    p_(f'   period scan +-0.0006 d with the TESS shape: best P {Ps[i]:.6f} d ({good.min():.6f}-{good.max():.6f} at chi2 + 1), chi2 {X[i]:.1f} for {len(tg)};'
       f' at the TESS-only P {P:.5f}: chi2 {c0:.1f}; at P +-0.0002 d: {chi(P-0.0002)[0]:.0f}, {chi(P+0.0002)[0]:.0f}')
    _, pred = chi(Ps[i])
    for a, b, c in zip(tg, dm, pred):
        if b > 50 or c > 20:
            ph = ((a - C[0])/Ps[i]) % 1
            p_(f'   BTJD {a:9.4f}  G {b:+6.1f} mmag  model {c:+6.1f}  ' + ('primary' if min(ph, 1-ph) < 0.05 else 'secondary') + f' (phase {ph:.4f})')
    out = (np.abs(dm) < 50) & (pred > 20)
    p_(f'   Gaia points the model puts in eclipse while the star reads within 50 mmag of median: {out.sum()}; points fainter than 50 mmag outside the model eclipses: {((dm > 50) & (pred < 20)).sum()}')
    pd.DataFrame([dict(row_id='R1022', source_id=4128616684277885696, n_in_eclipse=int(((dm > 50) & (pred > 20)).sum()),
                       basis=f'G dims 98-242 mmag at both conjunctions of the TESS-shaped eccentric orbit, P {Ps[i]:.6f} d',
                       evidence=OUT)]).to_csv(D + 'novelty/gaia-epoch-placement.csv', index=False)
    open(OUT, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()

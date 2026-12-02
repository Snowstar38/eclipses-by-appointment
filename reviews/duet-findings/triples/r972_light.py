"""R972 (TIC 468704546, 1.663-d eclipsing pair): how much of the light is the eclipsing pair's?
1. Out of eclipse: per sector, the phase-folded light curve (TESS-SPOC s16, s56, s76; QLP SAP s83, since QLP's
   detrended flux removes periodic signals) fitted with harmonics of the orbital frequency and a slow trend per
   TESS orbit. Ellipsoidal variation is the cos(4 pi phase) term (negative, minima at the eclipses); starspots on
   synchronised stars add terms of either sign that change from sector to sector.
2. Eclipses: both eclipses of s56 and s76 (TESS-SPOC 200 s) and s83 (QLP 200 s), each window divided by a quadratic
   baseline, shifted by its sector's measured offset, folded and binned to 0.0008 in phase; fitted with two
   limb-darkened spheres (quadratic 0.42, 0.20) on a circular orbit, radii r1 and r2 in units of the separation,
   inclination, surface-brightness ratio J and third light L3, on a grid of L3.
3. For each L3 solution, the ellipsoidal semi-amplitude the pair must show,
   (1 - L3) alpha sin^2 i [q r1^3 L1 + r2^3 L2 / q] (Morris & Naftilan 1993; alpha 1.0-1.3, q 0.6-1.0),
   against the measured cos(4 pi phase) terms.
Needs numpy, scipy, astropy. Run from the repository root (network on first run; light curves cached):
  python3 reviews/duet-findings/triples/r972_light.py > reviews/duet-findings/triples/r972-light-output.txt"""
import sys, os
sys.path.insert(0, 'reviews/duet-findings/timing')
import numpy as np, ruwe_all_sectors as R
from scipy.optimize import least_squares
P, T0 = 1.662929, 1739.462489
OFF = {16: 0.2, 56: -32.05, 76: -20.24, 83: -21.97}   # sector offsets (min) from the symmetric-fold times
LC = {}
for k in R.keys(468704546):
    s, p = R.sector(k), R.product(k)
    if (s, p) in {(16, 'tess-spoc'), (56, 'tess-spoc'), (76, 'tess-spoc')}: LC[s] = (R.load(k), R.load(k))
    if (s, p) == (83, 'qlp'): LC[s] = (R.load(k, raw=True), R.load(k))

print("1. out of eclipse (|phase| > 0.045 from both eclipses)")
c2 = []
for s in sorted(LC):
    t, f = LC[s][0]; ph = ((t - T0 - OFF[s] / 1440) / P) % 1
    m = (np.abs(ph - 0.5) > 0.045) & (ph > 0.045) & (ph < 0.955); tt, x, y = t[m], ph[m], f[m]
    cols = [np.ones_like(x)] + [fn(n * 2 * np.pi * x) for n in (1, 2) for fn in (np.cos, np.sin)]
    seg = np.concatenate([[0], np.cumsum(np.diff(tt) > 1.0)])
    for sg in np.unique(seg):
        w = (seg == sg).astype(float); u = (tt - tt[seg == sg].mean()) / 10
        cols += [w * u**d for d in (1, 2, 3)] + ([w] if sg else [])
    X = np.vstack(cols).T; c, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ c
    idx = np.floor((tt - tt.min()) / 0.2).astype(int); rb = np.array([r[idx == i].mean() for i in np.unique(idx)])
    infl = np.sqrt(max(1, np.var(rb) * len(r) / len(rb) / np.var(r)))
    e = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * np.var(r)) * infl
    c2.append(c[3] * 1e3)
    print(f"   s{s}: cos(4 pi phase) {c[3]*1e3:+.2f} +- {e[3]*1e3:.2f} ppt, sin(4 pi phase) {c[4]*1e3:+.2f}; "
          f"orbital-frequency amplitude {np.hypot(c[1], c[2])*1e3:.2f} ppt")
c2 = np.array(c2)
print(f"   mean cos(4 pi phase) {c2.mean():+.2f} ppt, sector scatter {c2.std(ddof=1):.2f} -> ellipsoidal semi-amplitude "
      f"{-c2.mean():.2f} +- {c2.std(ddof=1)/2:.2f} ppt; most negative sector {c2.min():+.2f}")

# 2. eclipses, binned
B = []
for s in (56, 76, 83):
    t, f = LC[s][1]
    for ecl, ctr in ((0, 0.0), (1, 0.5)):
        x = (t - T0 - OFF[s] / 1440) / P - ctr; n = np.round(x); d = x - n
        keep = np.zeros(len(t), bool); yy = np.full(len(t), np.nan)
        for cyc in np.unique(n[np.abs(d) < 0.075]):
            w = (n == cyc) & (np.abs(d) < 0.075); b = w & (np.abs(d) > 0.036)
            if (b & (d < 0)).sum() < 8 or (b & (d > 0)).sum() < 8: continue
            yy[w] = f[w] / np.polyval(np.polyfit(d[b], f[b], 2), d[w]); keep |= w
        edges = np.arange(-0.075, 0.0751, 0.0008); k = np.digitize(d[keep], edges)
        for j in np.unique(k):
            v = yy[keep][k == j]
            if len(v) >= 5: B.append((ecl, d[keep][k == j].mean(), v.mean(), v.std(ddof=1) / np.sqrt(len(v))))
B = np.array(B); E, X, Y, S = B.T
NR = 150; rho = (np.arange(NR) + 0.5) / NR; mu = np.sqrt(1 - rho**2); Ir = 1 - 0.42 * (1 - mu) - 0.20 * (1 - mu)**2
nrm = np.sum(Ir * 2 * rho) / NR
def blocked(ra, rb, d):
    d = d[:, None]; r = rho[None, :] * ra
    with np.errstate(invalid='ignore', divide='ignore'):
        q = (r * r + d * d - rb * rb) / (2 * r * d)
    fr = np.where(q <= -1, 1.0, np.where(q >= 1, 0.0, np.arccos(np.clip(q, -1, 1)) / np.pi))
    return np.sum(fr * Ir * 2 * rho, axis=1) / NR / nrm
def model(p, L3):
    r1, r2, ci, J = p; d = np.sqrt(np.sin(2*np.pi*X)**2 + ci**2 * np.cos(2*np.pi*X)**2)
    l2 = J * (r2 / r1)**2; L1, L2 = 1 / (1 + l2), l2 / (1 + l2); out = np.ones_like(X)
    out[E == 0] -= (1 - L3) * L1 * blocked(r1, r2, d[E == 0]); out[E == 1] -= (1 - L3) * L2 * blocked(r2, r1, d[E == 1])
    return out
print(f"\n2. eclipse fits ({len(X)} phase bins from s56, s76, s83) and 3. the ellipsoidal variation each implies")
prev = None; sol = []
for L3 in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.75, 0.78, 0.8, 0.82, 0.83, 0.84, 0.85, 0.86, 0.88, 0.9):
    best = None
    starts = [prev] if prev is not None else []
    starts += [[r1, r1 * k, ci, 0.55] for r1 in (0.09, 0.13, 0.17) for k in (0.65, 0.95) for ci in (0.05, 0.18)]
    for x0 in starts:
        try:
            r = least_squares(lambda p: (Y - model(p, L3)) / S, x0, bounds=([0.02, 0.02, 0, 0.05], [0.45, 0.45, 0.6, 1.5]))
        except ValueError:
            continue
        if best is None or r.cost < best.cost: best = r
    prev = list(best.x); chi = 2 * best.cost; r1, r2, ci, J = best.x
    l2 = J * (r2 / r1)**2; L1, L2 = 1 / (1 + l2), l2 / (1 + l2); s2 = 1 - ci**2
    ell = [(1 - L3) * al * s2 * (q * r1**3 * L1 + r2**3 * L2 / q) * 1e3 for al in (1.0, 1.3) for q in (0.6, 1.0)]
    sol.append((L3, chi))
    print(f"   L3 {L3:.2f}: chi2 {chi:7.1f} for {len(X)-4}  r1 {r1:.4f} r2 {r2:.4f} i {np.degrees(np.arccos(ci)):.2f} "
          f"J {J:.3f} | ellipsoidal {min(ell):.2f}-{max(ell):.2f} ppt")
sol = np.array(sol); j = np.argmin(sol[:, 1])
sc = sol[j, 1] / (len(X) - 4)
print(f"   eclipse shape alone: best L3 {sol[j,0]:.2f} (reduced chi2 {sc:.1f}: spots and sector-to-sector depth changes); "
      f"with errors scaled to it, chi2 - min: " + ", ".join(f"{a:.2f}: {(b-sol[j,1])/sc:+.0f}" for a, b in sol))
ok = sol[(sol[:, 1] - sol[j, 1]) / sc < 4, 0]
print(f"   L3 within scaled delta-chi2 4 of the best: {ok.min():.2f}-{ok.max():.2f} (grid)")

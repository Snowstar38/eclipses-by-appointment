"""R1633 (TIC 39135098): the eclipse times rule out one period near the tabled 5.5726 d; they are a primary and a
secondary on an 11.08-d orbit with the secondary at phase 0.51.
Run from the repository root:  python3 reviews/duet-findings/host-table/r1633_period.py
Print goes to r1633-period-output.txt next to this script.

Data: QLP sector 80 (the only TESS sector so far; tess-point lists 118 and 131 next), MAST's public AWS bucket via
timing/ruwe_all_sectors.py, and as a check sector 80 full-frame-image aperture photometry (timing/ffi_band_phot.py;
its depths are diluted, so only times and durations are compared). Each eclipse: trapezoid (centre, depth, T14, T23/T14) on a grid against a straight line
outside +-0.35 d; the time error is the delta chi2 = 1 half-width with the out-of-eclipse scatter, scaled up by the
square root of the reduced chi2 of the trapezoid fit. An eclipse is partial when a data gap of more than 0.05 d starts
or ends inside its T14; partial eclipses are listed but not used. Needs numpy, pandas, astropy."""
import os, sys
import numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load
import ffi_band_phot as FB
HERE = os.path.dirname(os.path.abspath(__file__))
P_TAB = 5.5726134

t, f = load(keys(39135098)[0])
gaps = [(t[i], t[i + 1]) for i in np.where(np.diff(t) > 0.05)[0]]
print(f"R1633 TIC 39135098, QLP s80: {t.min():.2f}-{t.max():.2f}, gaps " + ", ".join(f"{a:.2f}-{b:.2f}" for a, b in gaps if b - a > 0.15))
y0 = f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t]) - 1
low = np.where(y0 < -0.06)[0]
cands = [t[g][np.argmin(y0[g])] for g in np.split(low, np.where(np.diff(low) > 3)[0] + 1) if len(g) >= 3]


def fit(c, t=t, f=f):
    m = np.abs(t - c) < 0.7; tt, ff = t[m], f[m]
    out = np.abs(tt - c) > 0.35
    cc = np.polyfit(tt[out] - c, ff[out], 1); y = ff / np.polyval(cc, tt - c) - 1
    sig = np.std(y[out]); res = []
    for tc in c + np.arange(-0.05, 0.05, 0.0005):
        bb = (np.inf,)
        for T14 in np.arange(0.20, 0.42, 0.003):
            for f23 in (0.0, 0.2, 0.4, 0.6):
                x = np.abs(tt - tc); h14, h23 = T14 / 2, f23 * T14 / 2
                sh = -np.where(x <= h23, 1, np.where(x >= h14, 0, (h14 - x) / max(h14 - h23, 1e-6)))
                d = np.sum(sh * y) / np.sum(sh * sh); chi = np.sum((y - d * sh) ** 2)
                if chi < bb[0]: bb = (chi, d, T14, f23)
        res.append((tc,) + bb)
    r = np.array(res); k = np.argmin(r[:, 1])
    tc, chi, d, T14, f23 = r[k]
    red = chi / sig ** 2 / max(len(tt) - 4, 1)
    ok = r[(r[:, 1] - chi) / sig ** 2 < 1 * max(red, 1)]
    err = max((ok[:, 0].max() - ok[:, 0].min()) / 2, 0.0005)
    partial = any((a > tc - T14 / 2 and a < tc + T14 / 2) or (b > tc - T14 / 2 and b < tc + T14 / 2) for a, b in gaps) \
        or tc - T14 / 2 < t.min() or tc + T14 / 2 > t.max()
    return tc, err, d * 1e3, T14 * 24, f23, partial


ev = [fit(c) for c in cands]
print("\neclipses: centre (BTJD), error (min), depth (ppt), T14 (h), T23/T14, partial")
for e in ev: print(f"  {e[0]:.4f}  {e[1] * 1440:5.1f}  {e[2]:6.1f}  {e[3]:5.2f}  {e[4]:.1f}  {'partial' if e[5] else ''}")
full = [e for e in ev if not e[5]]
tc = np.array([e[0] for e in full]); er = np.array([e[1] for e in full])
print("\nintervals between the full eclipses (d):", np.round(np.diff(tc), 4).tolist())

# one period near the tabled one, every eclipse alike
best = (np.inf,)
for P in np.arange(5.3, 5.9, 0.0002):
    n = np.round((tc - tc[0]) / P)
    A = np.vstack([n, np.ones_like(n)]).T
    c, *_ = np.linalg.lstsq(A / er[:, None], tc / er, rcond=None)
    chi = np.sum(((tc - A @ c) / er) ** 2)
    if chi < best[0]: best = (chi, c, n)
chi, c, n = best
print(f"\none period, all eclipses alike: best P = {c[0]:.4f} d, residuals {np.round((tc - (c[0] * n + c[1])) * 1440, 1).tolist()} min, "
      f"chi2 {chi:.0f} for {len(tc) - 2} degrees of freedom")
# twice that: primary and secondary
P2 = 2 * c[0]
typ = np.round((tc - tc[0]) / c[0]) % 2
A_ = tc[typ == 0]; B_ = tc[typ == 1]
if len(A_) >= 2:
    PA = np.polyfit(np.round((A_ - A_[0]) / P2), A_, 1)[0]
else:
    PA = P2
ph = ((B_ - A_[0]) / PA) % 1
print(f"two eclipse types: type A at {np.round(A_, 4).tolist()} ({PA:.4f} d apart per cycle), type B at {np.round(B_, 4).tolist()}, "
      f"phase {np.round(ph, 4).tolist()} (e cos w about {(ph.mean() - 0.5) * np.pi / 2:+.3f}); "
      f"partial eclipses at {[round(e[0], 3) for e in ev if e[5]]} fall at type-A phase "
      f"{[round(((e[0] - A_[0]) / PA) % 1, 3) for e in ev if e[5]]}")

r = FB.ffi_lc(267.08058333, -0.25386111, 80, 1, 2, [(e[0] - 0.7, e[0] + 0.7) for e in ev])
ft, ff = np.array(r['t']), np.array(r['flux']); o = np.argsort(ft); ft, ff = ft[o], ff[o]
print("\nfull-frame-image check: centre, error (min), diluted depth (ppt), T14 (h), offset from QLP (min)")
for e in ev:
    g = fit(e[0], ft, ff)
    print(f"  {g[0]:.4f}  {g[1] * 1440:5.1f}  {g[2]:6.1f}  {g[3]:5.2f}  {(g[0] - e[0]) * 1440:+6.1f}  {'partial' if e[5] else ''}")
G = [fit(e[0], ft, ff) for e in ev if not e[5]]
gt = np.array([g[0] for g in G])
PA2 = gt[1] - gt[0]
print(f"full-frame times: intervals {np.round(np.diff(gt), 4).tolist()} d; one period would need the second to be half the first "
      f"(off by {(np.diff(gt)[1] - PA2 / 2) * 1440:.0f} min); type-B phase {((gt[2] - gt[1]) / PA2) % 1:.4f}")
print(f"period from the two photometries: {(PA + PA2) / 2:.4f} +- {abs(PA - PA2) / 2:.4f} d (type-A eclipses one cycle apart)")

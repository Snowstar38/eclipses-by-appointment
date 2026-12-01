"""R1497 (TIC 387460505): is the tabled 9.425934 d the period, or half of it?
Run from the repository root:  python3 reviews/duet-findings/host-table/r1497_period.py
Print goes to r1497-period-output.txt next to this script; per-event fits to r1497-events.csv.

Data: QLP light curves of sectors 55 and 82 (MAST's public AWS bucket, via timing/ruwe_all_sectors.py), and, as an
independent check of the one stretch that decides the question, sector 82 full-frame-image aperture photometry
(timing/ffi_band_phot.py). Each eclipse is fitted with a limb-darkening-free trapezoid (centre, depth, T14, T23/T14)
on a grid, with the local baseline a straight line outside +-0.15 d. Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load
HERE = os.path.dirname(os.path.abspath(__file__))
TIC, P_TAB, RA, DEC = 387460505, 9.425934, 318.72804167, 5.73027778


def trap(t, tc, d, T14, f23):
    x = np.abs(t - tc); h14, h23 = T14 / 2, f23 * T14 / 2
    y = np.where(x <= h23, 1.0, np.where(x >= h14, 0.0, (h14 - x) / max(h14 - h23, 1e-6)))
    return -d * y


def fit_event(t, f, tc0):
    m = np.abs(t - tc0) < 0.4
    t, f = t[m], f[m]
    out = np.abs(t - tc0) > 0.15
    c = np.polyfit(t[out] - tc0, f[out], 1); y = f / np.polyval(c, t - tc0) - 1
    sig = np.std(y[out])
    best = (np.inf,)
    for tc in tc0 + np.arange(-0.03, 0.03, 0.0005):
        for T14 in np.arange(0.06, 0.14, 0.001):
            for f23 in (0.0, 0.2, 0.4, 0.6):
                s = trap(t, tc, 1.0, T14, f23)
                d = np.sum(s * y) / np.sum(s * s)
                chi = np.sum((y - d * s) ** 2)
                if chi < best[0]: best = (chi, tc, d, T14, f23)
    chi, tc, d, T14, f23 = best
    # 1-sigma errors on tc and T14 from the chi-square scaled to the scatter (delta chi2 = 1 with sigma = rms out)
    def prof(par, grid):
        r = []
        for v in grid:
            p = dict(tc=tc, T14=T14); p[par] = v
            bb = np.inf
            for ff in (0.0, 0.2, 0.4, 0.6):
                s = trap(t, p['tc'], 1.0, p['T14'], ff); dd = np.sum(s * y) / np.sum(s * s)
                bb = min(bb, np.sum((y - dd * s) ** 2))
            r.append(bb)
        r = (np.array(r) - chi) / sig ** 2
        ok = grid[r < 1]
        return (ok.max() - ok.min()) / 2 if len(ok) > 1 else np.nan
    etc = prof('tc', tc + np.arange(-0.004, 0.004, 0.0001))
    eT = prof('T14', T14 + np.arange(-0.01, 0.01, 0.0002))
    return dict(tc=tc, tc_err=etc, depth_ppt=d * 1e3, T14_h=T14 * 24, T14_err_h=eT * 24, T23_over_T14=f23, n=len(t), rms_ppt=sig * 1e3)


T, F, S = [], [], []
for k in keys(TIC):
    t, f = load(k, raw=True); T.append(t); F.append(f); S.append(np.full(len(t), int(k.split('_s0')[1][:3])))
t, f, s = map(np.concatenate, (T, F, S))
print(f"R1497 TIC {TIC}: QLP sectors {sorted(set(s))}, {len(t)} points")

# find every eclipse: points more than 5% below a 1.5-d running median
y = np.empty_like(f)
for sec in set(s):
    m = s == sec
    y[m] = f[m] / np.array([np.median(f[m][np.abs(t[m] - x) < 0.75]) for x in t[m]]) - 1
low = np.where(y < -0.05)[0]
grp = np.split(low, np.where(np.diff(low) > 3)[0] + 1)
tcs = [t[g][np.argmin(y[g])] for g in grp if len(g) >= 3]
ev = pd.DataFrame([dict(sector=int(s[np.argmin(np.abs(t - c))]), **fit_event(t, f, c)) for c in tcs])
print("\nEvery eclipse in the two sectors (trapezoid fits):")
print(ev.round(5).to_string(index=False))
ev.round(6).to_csv(os.path.join(HERE, 'r1497-events.csv'), index=False)

gaps = np.diff(ev.tc.values)
print("\nIntervals between successive eclipses (d):", np.round(gaps, 4).tolist(),
      "  in units of the tabled period:", np.round(gaps / P_TAB, 3).tolist())

# what the tabled period predicts between them
print("\nWhere the tabled period puts an eclipse between the observed ones:")
for a, b in zip(ev.tc.values[:-1], ev.tc.values[1:]):
    n = int(round((b - a) / P_TAB))
    if n > 3: continue                     # different sectors
    for j in range(1, n):
        tc = a + j * (b - a) / n
        m = np.abs(t - tc) < 0.3
        inn = np.abs(t - tc) < 0.04
        if m.sum() == 0:
            print(f"  {tc:.4f}: no QLP data within 0.3 d")
            continue
        if inn.sum() == 0:
            print(f"  {tc:.4f}: in a data gap (QLP points within 0.3 d: {m.sum()}, none in the eclipse core)")
            continue
        d = -np.mean(y[inn]) * 1e3 if inn.sum() else np.nan
        e = np.std(y[m & ~inn]) / np.sqrt(max(inn.sum(), 1)) * 1e3
        print(f"  {tc:.4f}: QLP points within 0.3 d {m.sum()}, within the eclipse core (+-0.04 d) {inn.sum()}, "
              f"mean dip {d:.1f} +- {e:.1f} ppt (the observed eclipses are {ev.depth_ppt.mean():.0f} ppt deep)")
        try:
            import ffi_band_phot as FB
            r = FB.ffi_lc(RA, DEC, int(s[np.argmin(np.abs(t - tc))]), 1, 2, [(tc - 0.6, tc + 0.6)])
            ft, ff, cx = np.array(r['t']), np.array(r['flux']), np.array(r['cx'])
            good = np.abs(cx - np.median(cx)) < 0.1      # drops the pointing-settle frames after the data gap
            ft, ff = ft[good], ff[good] / np.median(ff[good])
            ci = np.abs(ft - tc) < 0.04
            print(f"      full-frame images: {len(ft)} frames within 0.6 d ({(~good).sum()} pointing-settle frames dropped), "
                  f"data from {ft.min() - tc:+.3f} d; core mean {(1 - ff[ci].mean()) * 1e3:.1f} +- "
                  f"{np.std(ff[~ci]) / np.sqrt(ci.sum()) * 1e3:.1f} ppt")
        except Exception as x:
            print("      full-frame check skipped:", x)

P2 = np.polyfit(np.round((ev.tc - ev.tc.iloc[0]) / (2 * P_TAB)), ev.tc, 1, w=1 / ev.tc_err)
n = np.round((ev.tc - ev.tc.iloc[0]) / (2 * P_TAB))
res = ev.tc - np.polyval(P2, n)
A = np.vstack([n, np.ones_like(n)]).T / ev.tc_err.values[:, None]
cov = np.linalg.inv(A.T @ A)
print(f"\nLinear ephemeris at twice the tabled period: P = {P2[0]:.5f} +- {np.sqrt(cov[0, 0]):.5f} d, "
      f"T0 = {P2[1]:.5f} BTJD; residuals {np.round(res.values * 1440, 2).tolist()} min")

# secondary search at the new period
P = P2[0]; t0 = P2[1]
ph = ((t - t0) / P) % 1
nb = 400
idx = (ph * nb).astype(int)
cov_b = np.bincount(idx, minlength=nb)
print(f"\nPhase coverage at P = {P:.4f} d: {np.mean(cov_b >= 3) * 100:.0f}% of {nb} phase bins (each {P / nb * 24:.2f} h) have data")
miss = np.where(cov_b < 3)[0]
if len(miss):
    rr = np.split(miss, np.where(np.diff(miss) > 1)[0] + 1)
    print("  uncovered phase ranges:", ", ".join(f"{r[0] / nb:.3f}-{(r[-1] + 1) / nb:.3f}" for r in rr))
T14 = ev.T14_h.median() / 24
best = []
for p0 in np.arange(0.05, 0.95, 0.002):
    dph = ((ph - p0 + 0.5) % 1) - 0.5
    inn = np.abs(dph * P) < T14 / 3
    ring = (np.abs(dph * P) > T14) & (np.abs(dph * P) < 3 * T14)
    if inn.sum() < 5 or ring.sum() < 10: continue
    best.append((p0, (np.median(y[ring]) - np.mean(y[inn])) * 1e3, np.std(y[ring]) / np.sqrt(inn.sum()) * 1e3, inn.sum()))
best = np.array(best)
k = np.argmax(best[:, 1] / best[:, 2])
print(f"  deepest box of the primary's core width away from the primary: phase {best[k, 0]:.3f}, {best[k, 1]:.1f} +- {best[k, 2]:.1f} ppt "
      f"({best[k, 1] / best[k, 2]:.1f} sigma); 3-sigma limit on a secondary in covered phases: median {np.median(3 * best[:, 2]):.1f} ppt")

"""R1253 (TIC 197366139, P 2.3546 d): its primary eclipses jump between seasons while its secondaries hold still.

Times: timing/ruwe_all_sectors.py on every TESS-SPOC and QLP light curve (2019-2024), secondary at the pipeline's
phase 0.195. For each season the primaries' and secondaries' median O-C on one linear ephemeris, per product.
The pair is a near-twin at 2P (catalogue, host table), so the even and odd eclipses at P are its two eclipses.
Shape: per sector, the folded primary (best product, flattened as the pipeline does) is described by
  (a) the time of minimum from a symmetric profile fit (as timing/ffi_times.py),
  (b) the flux-deficit centroid within +-0.6 of the eclipse half-width,
  (c) depth and the full width at half depth,
  (d) the ingress-minus-egress area asymmetry within the half-width.
A third body moves both eclipses (light travel equally; dynamical terms by comparable amounts); a change in the
primary eclipse's own shape moves only the primary.
Needs numpy, scipy, pandas, astropy. Run from the repository root (network: stpubdata):
  python3 reviews/duet-findings/triples/r1253_eclipses.py > reviews/duet-findings/triples/r1253-eclipses-output.txt
Writes triples/r1253-events.csv."""
import os, sys, io, contextlib
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'r1253')
with contextlib.redirect_stdout(io.StringIO()):
    ev, eph = R.run('R1253', 197366139, 2.354596, sec_min=8)
P, t0, D = eph['P'], eph['t0'], eph['D']; g2 = eph['sec_phase']
off = np.where(ev.kind == 'sec', g2, 0.0)
ev['oc'] = (ev.btjd - t0 - P * (np.round((ev.btjd - t0) / P - off) + off)) * 1440
ev[['sector', 'product', 'kind', 'btjd', 'err_d', 'oc']].to_csv('reviews/duet-findings/triples/r1253-events.csv', index=False, float_format='%.6f')
print(f"R1253: P {P:.7f} d, T0 {t0:.5f} BTJD; secondary at phase {g2:.3f} (pipeline SNR {eph['sec_snr']:.1f}); box width {D} d")
print("Median O-C per sector and product (min; sd of single events in brackets):")
for (s, k), g in ev.groupby(['sector', 'kind']):
    print(f"   s{s:3d} {k}: " + '; '.join(f"{p} {h.oc.median():+6.2f} ({h.oc.std():.2f}, n {len(h)})" for p, h in g.groupby('product')))
best = ev[ev.best]
pm = best[best.kind == 'pri'].groupby('sector').oc.median(); sm = best[best.kind == 'sec'].groupby('sector').oc.median()
print("\nBest product per sector, primary and secondary median O-C (min) and their difference:")
for s in pm.index:
    print(f"   s{s:3d} primary {pm[s]:+6.2f}  secondary {sm.get(s, np.nan):+6.2f}  primary - secondary {pm[s] - sm.get(s, np.nan):+6.2f}")
late = [s for s in pm.index if s >= 56]
print(f"   2022-2024 (s56-84): primaries span {np.ptp(pm[late]):.1f} min (sd {pm[late].std():.1f}); secondaries span {np.ptp(sm[late]):.1f} min (sd {sm[late].std():.2f})")

# shape of the folded primary per sector
prof = lambda q, x: q[3] * (1 - q[2] * (1 - (1 - np.exp(1 - np.cosh((x - q[0]) / q[1])))))
print("\nFolded primary per sector (best product): profile minimum and deficit centroid (min, against the ephemeris), depth, FWHM, asymmetry")
keys = R.keys(197366139)
for s in sorted(pm.index):
    prod = best[best.sector == s]['product'].iloc[0]
    k = [x for x in keys if R.sector(x) == s and R.product(x) == prod][0]
    tt, ff = R.load(k)[:2]
    y = R.flatten(tt, ff, P, t0, 2.2 * D)
    x = (((tt - t0) / P + 0.5) % 1 - 0.5) * P * 1440   # minutes from predicted primary
    m = np.abs(x) < 300; x, yy = x[m], 1 + y[m]
    L = least_squares(lambda q: prof(q, x) - yy, [0, 60, 1 - yy.min(), 1.0], x_scale='jac'); q = L.x
    J = L.jac; s2 = np.sum(L.fun**2) / (len(x) - 4); et = np.sqrt(np.linalg.pinv(J.T @ J)[0, 0] * s2)
    # FWHM from the fitted profile
    xs = np.linspace(-300, 300, 6001); pr = prof(q, xs); half = q[3] * (1 - q[2] / 2)
    inside = xs[pr < half]; fw = inside.max() - inside.min() if len(inside) else np.nan
    h = fw / 2; w_ = (np.abs(x - q[0]) < 0.6 * h)
    dfc = np.clip(q[3] - yy, 0, None)
    cen = np.sum(dfc[w_] * x[w_]) / np.sum(dfc[w_]) if w_.sum() > 5 else np.nan
    a_in = np.sum(dfc[(x > q[0] - h) & (x < q[0])]); a_out = np.sum(dfc[(x < q[0] + h) & (x > q[0])])
    asym = (a_in - a_out) / (a_in + a_out)
    print(f"   s{s:3d} {prod:9s} minimum {q[0]:+6.2f} +- {et:.2f}  centroid {cen:+6.2f}  depth {q[2] * 1000:5.1f} ppt  FWHM {fw:5.1f} min  asymmetry {asym:+.3f}")

# a secondary anywhere, and odd against even primaries
keysb = [k for k in keys if R.product(k) == 'tess-spoc' or R.sector(k) > 80]
Y, PH = [], []
for k in keysb:
    tt, ff = R.load(k)[:2]; Y.append(R.flatten(tt, ff, P, t0, 2.2 * D)); PH.append(((tt - t0) / P) % 1)
y, ph = np.concatenate(Y), np.concatenate(PH)
b = np.linspace(0, 1, 401); idx = np.digitize(ph, b) - 1
prof_ = np.array([np.nanmedian(y[idx == i]) for i in range(400)]) * 1000
rms = 1.4826 * np.nanmedian(np.abs(prof_ - np.nanmedian(prof_)))
outp = (b[:-1] > 0.06) & (b[:-1] < 0.94)
print(f"\nSecondary search on all TESS-SPOC/QLP data folded at P (0.0025-phase bins): binned rms {rms:.2f} ppt; deepest bin outside the primary "
      f"{-np.nanmin(prof_[outp]):.2f} ppt at phase {b[np.nanargmin(np.where(outp, prof_, np.inf))] + 0.00125:.3f}; at the pipeline's phase {g2:.3f} "
      f"{-prof_[int(g2 * 400)]:+.2f} ppt; phase 0.47-0.53 {-np.nanmedian(y[np.abs(ph - 0.5) < 0.03]) * 1000:+.2f} ppt")
pp = best[best.kind == 'pri'].copy(); pp['par'] = np.round((pp.btjd - t0) / P).astype(int) % 2
od = pp.groupby(['sector', 'par']).oc.median().unstack()
print("Even and odd eclipses at P (the two eclipses of the 2P orbit), median O-C (min): " + ', '.join(f"s{s} {r[0]:+.1f}/{r[1]:+.1f}" for s, r in od.iterrows()))
dep = []
for k in keysb:
    tt, ff = R.load(k)[:2]; yy = R.flatten(tt, ff, P, t0, 2.2 * D); n = np.round((tt - t0) / P).astype(int)
    m = np.abs(tt - t0 - n * P) < 0.25 * 162 / 1440
    dep.append((R.sector(k), -np.median(yy[m & (n % 2 == 0)]) * 1000, -np.median(yy[m & (n % 2 == 1)]) * 1000))
print("Even and odd eclipse depth in the central quarter-width (ppt): " + ', '.join(f"s{a} {b:.1f}/{c:.1f}" for a, b, c in dep))
dd = od[0] - od[1]; print(f"   even minus odd O-C per sector (min): " + ', '.join(f"{v:+.1f}" for v in dd) + f"; slope of odd on even sector medians "
      f"{np.polyfit(od[0].values, od[1].values, 1)[0]:+.2f}")

# light travel: circular orbits on a period grid, per-event errors with a 0.3-min floor
pp = pp.sort_values('btjd'); t = pp.btjd.values; yv = pp.oc.values; sv = np.hypot(pp.err_d.values * 1440, 0.3); wv = 1 / sv**2
X0 = np.array([np.ones_like(t), t - 2700]).T
c0, *_ = np.linalg.lstsq(X0 * np.sqrt(wv)[:, None], yv * np.sqrt(wv), rcond=None); chi_lin = np.sum((yv - X0 @ c0)**2 * wv)
print(f"\nLight travel, circular, on the primaries ({len(t)} eclipses, 0.3-min floor): linear ephemeris chi2 {chi_lin:.0f}")
res = []
for P3 in np.arange(60, 2400, 2.0):
    X = np.c_[X0, np.sin(2 * np.pi * t / P3), np.cos(2 * np.pi * t / P3)]
    c, *_ = np.linalg.lstsq(X * np.sqrt(wv)[:, None], yv * np.sqrt(wv), rcond=None); chi = np.sum((yv - X @ c)**2 * wv)
    res.append((chi, P3, np.hypot(c[2], c[3])))
arr = np.array(res); arr = arr[np.argsort(arr[:, 1])]
loc = [i for i in range(1, len(arr) - 1) if arr[i, 0] < arr[i - 1, 0] and arr[i, 0] < arr[i + 1, 0]]
loc = sorted(loc, key=lambda i: arr[i, 0])[:8]
print("   local minima of chi2 over P3 = 60-2400 d (best eight):")
for chi, P3, K in arr[loc]:
    a = K * 60 / 499.004784
    print(f"   P3 {P3:6.0f} d: chi2 {chi:7.1f} ({len(t) - 4} dof), K {K:5.1f} min, a12 sin i {a:.2f} au, f(m3) {a**3 / (P3 / 365.25)**2:.2f} Msun")

# Gaia DR3 Acceleration9 (reference epoch J2016.0 = BTJD 389): acceleration and its derivative are parallel, as for
# motion along a line (an edge-on orbit seen in projection). For a circular orbit with line-of-sight delay
# K sin(theta), theta = 2 pi t / P3 + phi, the sky offset along the node line goes as cos(theta), so
# jerk / acceleration = -omega tan(theta) at the reference epoch, and the photocentre semi-major axis is
# |acceleration| / (omega^2 |cos theta|).
import csv
x = next(r for r in csv.DictReader(open('reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv')) if r['review_id'] == 'R1253')
acc = np.array([float(x['accel_ra']), float(x['accel_dec'])]); jer = np.array([float(x['deriv_accel_ra']), float(x['deriv_accel_dec'])])
plx = float(x['parallax'])
ang = np.degrees(np.arccos(acc @ jer / np.linalg.norm(acc) / np.linalg.norm(jer)))
ratio = np.sign(acc @ jer) * np.linalg.norm(jer) / np.linalg.norm(acc)
print(f"\nGaia DR3 Acceleration9 (significance {float(x['significance']):.1f}): acceleration {np.linalg.norm(acc):.2f} mas/yr^2, its derivative "
      f"{np.linalg.norm(jer):.2f} mas/yr^3, {ang:.1f} deg apart; jerk/acceleration {ratio:+.2f} per yr")
for chi, P3, K in arr[loc][:2]:
    X = np.c_[X0, np.sin(2 * np.pi * t / P3), np.cos(2 * np.pi * t / P3)]
    c, *_ = np.linalg.lstsq(X * np.sqrt(wv)[:, None], yv * np.sqrt(wv), rcond=None)
    phi = np.arctan2(c[3], c[2]); th = 2 * np.pi * 389.0 / P3 + phi; om_ = 2 * np.pi / (P3 / 365.25)
    # phase uncertainty at 2016 from the width of the chi2 minimum (delta chi2 = 1 in P3, scaled by reduced chi2)
    near = arr[np.abs(arr[:, 1] - P3) < 80]; red = chi / (len(t) - 4)
    ok = near[near[:, 0] < chi + red]; dP = (ok[:, 1].max() - ok[:, 1].min()) / 2 + 1
    dth = 2 * np.pi * dP * (np.median(t) - 389.0) / P3**2
    th_needed = np.degrees(np.arctan(-ratio / om_))
    a_ph = np.linalg.norm(acc) / (om_**2 * abs(np.cos(th)))
    print(f"   P3 {P3:.0f} d (+-{dP:.0f} d): timing phase at 2016.0 gives theta {np.degrees(th) % 180:5.1f} deg (mod 180, +-{np.degrees(dth):.0f}); "
          f"Gaia's ratio needs {th_needed % 180:5.1f} deg; photocentre {a_ph:.2f} mas = {a_ph / plx:.3f} au against the pair's {K * 60 / 499.004784:.2f} au")

# Gaia's Acceleration9 model is a Taylor expansion about J2016.0; for an orbit about as long as DR3's span
# (2014.57-2017.40) it is fitted to a full arc, so simulate it: sample the sky offset along the node line,
# x(t) = cos(theta(t)) (circular, edge-on; scale and sign cancel in the ratio), at even epochs across DR3's span, fit
# x = x0 + v t + a t^2 / 2 + j t^3 / 6 with t in years from J2016.0, and compare j / a with Gaia's, over each alias's
# phase range at 2016.0 from the timing.
tg = np.linspace(2014.57, 2017.40, 300) - 2016.0
V = np.c_[np.ones_like(tg), tg, tg**2 / 2, tg**3 / 6]
rerr = abs(ratio) * np.hypot(np.hypot(float(x['deriv_accel_ra_error']), float(x['deriv_accel_dec_error'])) / np.linalg.norm(jer),
                              np.hypot(float(x['accel_ra_error']), float(x['accel_dec_error'])) / np.linalg.norm(acc))
print(f"\nSimulated Acceleration9 fit over DR3's span (circular, edge-on); Gaia's jerk/acceleration {ratio:+.2f} +- {rerr:.2f} per yr:")
for chi, P3, K in arr[loc][:2]:
    X = np.c_[X0, np.sin(2 * np.pi * t / P3), np.cos(2 * np.pi * t / P3)]
    c, *_ = np.linalg.lstsq(X * np.sqrt(wv)[:, None], yv * np.sqrt(wv), rcond=None)
    phi = np.arctan2(c[3], c[2]); best_r = []
    near = arr[np.abs(arr[:, 1] - P3) < 80]; red = chi / (len(t) - 4); ok = near[near[:, 0] < chi + red]
    for P3s in np.linspace(ok[:, 1].min(), ok[:, 1].max(), 7):
        Xs = np.c_[X0, np.sin(2 * np.pi * t / P3s), np.cos(2 * np.pi * t / P3s)]
        cs, *_ = np.linalg.lstsq(Xs * np.sqrt(wv)[:, None], yv * np.sqrt(wv), rcond=None); ph_s = np.arctan2(cs[3], cs[2])
        th = 2 * np.pi * (389.0 + tg * 365.25) / P3s + ph_s
        q, *_ = np.linalg.lstsq(V, np.cos(th), rcond=None); best_r.append(q[3] / q[2])
    th0 = 2 * np.pi * (389.0 + tg * 365.25) / P3 + phi
    q, *_ = np.linalg.lstsq(V, np.cos(th0), rcond=None)
    print(f"   P3 {P3:.0f} d: simulated jerk/acceleration {q[3] / q[2]:+.2f} per yr at the best fit, {min(best_r):+.2f} to {max(best_r):+.2f} across "
          f"P3 {ok[:, 1].min():.0f}-{ok[:, 1].max():.0f} d (delta chi2 < reduced chi2)")

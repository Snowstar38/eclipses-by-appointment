"""R1775 (TIC 290235809, P = 18.141 d, equal alternate eclipses): can its eclipses be those of circular twins at 2P?
Run from the repository root:  python3 reviews/duet-findings/host-table/r1775_duration.py
Print goes to r1775-duration-output.txt and the eclipse fits to r1775-events.csv next to this script.

Data: QLP sectors 27 and 67 (sector 94's eclipse falls in its data gap) from MAST's public AWS bucket, and sector 105
(no QLP yet) from full-frame-image aperture photometry (timing/ffi_band_phot.py; aperture depths are diluted, so
only times and durations are used from it). Each eclipse: trapezoid (centre, depth, T14, T23/T14) on a grid against a
straight-line baseline outside +-0.3 d, T14 error from delta chi2 = 1 with the out-of-eclipse scatter. The twin model
is host-table/twin_duration_2p.py's (two equal limb-darkened stars, impact from the depth, radius the smaller of the
TIC radius / sqrt 2 and the main-sequence radius at the TIC Teff, total mass twice the TIC mass), with its calibration.
Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
import ffi_band_phot as FB
HERE = os.path.dirname(os.path.abspath(__file__))
TIC, RA, DEC, P = 290235809, 304.63595833, -36.09488889, 18.141047
E = pd.read_csv(os.path.join(HERE, 'earthshine-pop-results-855.csv')).drop_duplicates('review_id').set_index('review_id').loc['R1775']


def fit(t, f, c, half=0.6):
    m = np.abs(t - c) < half; tt, ff = t[m], f[m]
    out = np.abs(tt - c) > 0.3
    cc = np.polyfit(tt[out] - c, ff[out], 1); y = ff / np.polyval(cc, tt - c) - 1
    sig = np.std(y[out]); grid = []
    for tc in c + np.arange(-0.04, 0.04, 0.001):
        for T14 in np.arange(0.08, 0.26, 0.002):
            bb = (np.inf,)
            for f23 in (0.0, 0.2, 0.4, 0.6, 0.8):
                x = np.abs(tt - tc); h14, h23 = T14 / 2, f23 * T14 / 2
                sh = -np.where(x <= h23, 1, np.where(x >= h14, 0, (h14 - x) / max(h14 - h23, 1e-6)))
                d = np.sum(sh * y) / np.sum(sh * sh); chi = np.sum((y - d * sh) ** 2)
                if chi < bb[0]: bb = (chi, d, f23)
            grid.append((tc, T14) + bb)
    g = np.array(grid); k = np.argmin(g[:, 2])
    tc, T14, chi, d, f23 = g[k]
    ok = g[(g[:, 2] - chi) / sig ** 2 < 1]
    return dict(tc=round(tc, 4), depth_ppt=round(d * 1e3, 1), T14_h=round(T14 * 24, 2),
                T14_err_h=round(max((ok[:, 1].max() - ok[:, 1].min()) / 2 * 24, 0.05), 2), T23_over_T14=f23, n=int(m.sum()),
                rms_ppt=round(sig * 1e3, 1))


rows = []
for k in keys(TIC):
    d = load(k)
    if d is None: continue
    t, f = d; s = sector(k)
    y = f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t]) - 1
    low = np.where(y < -0.03)[0]
    for g in np.split(low, np.where(np.diff(low) > 3)[0] + 1):
        if len(g) >= 3:
            rows.append(dict(sector=s, source='qlp', **fit(t, f, t[g][np.argmin(y[g])])))
t0 = 2036.655
pred = [t0 + n * P for n in range(118, 122)]
r = FB.ffi_lc(RA, DEC, 105, 1, 3, [(c - 0.6, c + 0.6) for c in pred if 4205.4 < c < 4233.0])
ft, ff = np.array(r['t']), np.array(r['flux']); o = np.argsort(ft); ft, ff = ft[o], ff[o]
for c in pred:
    if not (ft.min() + 0.4 < c < ft.max() - 0.4): continue
    rows.append(dict(sector=105, source='ffi', **fit(ft, ff, c)))
ev = pd.DataFrame(rows)
ev['cycle'] = np.round((ev.tc - t0) / P).astype(int)
print(f"R1775 TIC {TIC}: every eclipse (QLP; sector 105 full-frame images, diluted aperture)")
print(ev.to_string(index=False))
ev.to_csv(os.path.join(HERE, 'r1775-events.csv'), index=False)
c = np.polyfit(ev.cycle, ev.tc, 1)
print(f"\nlinear ephemeris: P = {c[0]:.6f} d, T0 = {c[1]:.4f}; residuals {np.round((ev.tc - np.polyval(c, ev.cycle)) * 1440, 1).tolist()} min")
odd, even = ev[ev.cycle % 2 == 1], ev[ev.cycle % 2 == 0]
w = lambda q: (np.sum(q.T14_h / q.T14_err_h ** 2) / np.sum(1 / q.T14_err_h ** 2), 1 / np.sqrt(np.sum(1 / q.T14_err_h ** 2)))
print(f"T14 at even cycles {w(even)[0]:.2f} +- {w(even)[1]:.2f} h, odd {w(odd)[0]:.2f} +- {w(odd)[1]:.2f} h; "
      f"QLP depths even {even[even.source == 'qlp'].depth_ppt.mean():.1f}, odd {odd[odd.source == 'qlp'].depth_ppt.mean():.1f} ppt")
T14, eT = w(ev)
print(f"all: T14 = {T14:.2f} +- {eT:.2f} h (Earthshine's fit {E.T14_fit_h} +- {E.T14_err_h} h)")

G, Msun, Rsun = 6.674e-11, 1.989e30, 6.957e8
u1, u2, n = 0.5, 0.2, 601
x = np.linspace(-1, 1, n); X, Y = np.meshgrid(x, x); r2 = X ** 2 + Y ** 2
mu = np.sqrt(np.clip(1 - r2, 0, 1)); I = (1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2) * (r2 <= 1); I /= I.sum()
ss = np.linspace(0, 2, 201); ffr = np.array([I[((X - s) ** 2 + Y ** 2) <= 1].sum() for s in ss])
MS = np.array([(0.39, 3410), (0.45, 3560), (0.50, 3680), (0.58, 3850), (0.63, 4050), (0.70, 4440), (0.76, 4830),
               (0.86, 5270), (0.90, 5490), (0.92, 5660), (1.00, 5770), (1.10, 5920), (1.18, 6100), (1.40, 6510),
               (1.50, 6810), (1.70, 7220), (1.80, 8180), (2.20, 9700), (3.0, 12000)])
depth = ev[ev.source == 'qlp'].depth_ppt.mean()
s = np.interp(-2 * depth / 1e3, -ffr, ss)
R = min(E.rad / np.sqrt(2), np.interp(E.teff, MS[:, 1], MS[:, 0]))
for fac, lab in ((2, '2P (circular twins)'), (1, 'P (circular)')):
    v = (2 * np.pi * G * 2 * E.mass * Msun / (fac * P * 86400)) ** (1 / 3)
    model = 2 * R * Rsun * np.sqrt(4 - s ** 2) / v / 3600
    print(f"at {lab}: model T14 {model:.2f} h (R = {R:.2f} Rsun each, impact {s:.2f}), ratio {T14 / model:.2f} "
          f"(+-{eT / model:.2f})")
print("calibration (twin_duration_2p.py): circular near-twins at P 0.86-1.99, of these P > 8 d 0.86-1.37; 2P rows 0.92-1.62; "
      "2P excluded at ratio <= 0.6, disfavoured 0.6-0.7")

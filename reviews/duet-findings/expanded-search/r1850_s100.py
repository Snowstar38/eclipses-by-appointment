"""Sealed forecast test of R1850's light-travel orbit with its sector-100 eclipses (2026, full-frame images only).
The circular light-travel orbit is fitted to the light-curve times in expanded-search/r1850-all-sectors-times.csv
(sectors 11-93; primaries and secondaries, with a free secondary offset and errors scaled to reduced chi2 1), at
the timing's best outer period (913.6 d) and at Gaia's 910.1 d, and over a scan of 150-8,000 d; a linear and a
quadratic ephemeris are fitted to the same times. Each predicts the sector-100 primaries, timed on SPOC
full-frame images by timing/ffi_times.py (timing/ffi-times.csv). The FFI fit (a symmetric profile) and the
empirical template behind r1850-all-sectors-times.csv centre the eclipse differently by a constant: the sector-93
eclipses timed both ways fix it, and it is taken off the sector-100 times before the comparison. Then all
times are refitted. Run from the repository root."""
import numpy as np, pandas as pd
E = 'reviews/duet-findings/expanded-search/'
a = pd.read_csv(E + 'r1850-all-sectors-times.csv')
ffi = pd.read_csv('reviews/duet-findings/timing/ffi-times.csv'); ffi = ffi[ffi.rid == 'R1850']
v = ffi[ffi.sector == 93].merge(a[(a.sector == 93) & (a.kind == 'pri')], on='cycle')
d = (v.t_mid_btjd - v.btjd) * 86400
print(f'sector 93 check, FFI minus light-curve primary times ({len(v)} eclipses, {a[a.sector == 93]["product"].iloc[0]}): '
      f'mean {d.mean():+.1f} +- {d.std(ddof=1) / np.sqrt(len(d)):.1f} s, rms {d.std(ddof=1):.0f} s (FFI errors {v.err_s.median():.0f} s)')
off = d.mean() / 86400
new = ffi[ffi.sector == 100].copy(); new['t_mid_btjd'] -= off
print(f'sector-100 FFI times shifted by {-off * 86400:+.1f} s onto the light-curve times\' zero point')


def design(t, cyc, sec, P3, quad=False, tref=3000.0):
    cols = [np.ones_like(t), cyc, sec.astype(float)] + ([cyc ** 2] if quad else [])
    if P3:
        ph = 2 * np.pi * (t - tref) / P3; cols += [np.sin(ph), np.cos(ph)]
    return np.vstack(cols).T


def fit(t, cyc, sec, s, P3, quad=False):
    A = design(t, cyc, sec, P3, quad); W = 1 / s
    c = np.linalg.lstsq(A * W[:, None], t * W, rcond=None)[0]; r = t - A @ c
    return np.sum((r * W) ** 2), c


t = a.btjd.values; cyc = a.cycle.values - 2000.0; sec = (a.kind == 'sec').values; s = a.err_d.values
tn = new.t_mid_btjd.values; cn = new.cycle.values - 2000.0; zn = np.zeros(len(tn), bool)
scan = np.exp(np.linspace(np.log(150), np.log(8000), 3000))
c2s = np.array([fit(t, cyc, sec, s, P3)[0] for P3 in scan]); best = scan[np.argmin(c2s)]
red = c2s.min() / (len(t) - 6); ss = s * np.sqrt(red)
print(f'pre-2026 fit: {len(t)} times, best circular outer period {best:.1f} d, chi2 {c2s.min():.0f} for {len(t) - 6}; errors scaled by {np.sqrt(red):.2f}')
for name, P3, quad in (('linear', 0, False), ('quadratic', 0, True), (f'light travel {best:.1f} d', best, False), ('light travel 910.1 d (Gaia)', 910.1, False)):
    c2, c = fit(t, cyc, sec, ss, P3, quad); pr = design(tn, cn, zn, P3, quad) @ c
    dd = (tn - pr) * 86400
    amp = f', semi-amplitude {np.hypot(c[-2], c[-1]) * 86400:.0f} s' if P3 else ''
    print(f'   forecast {name}: measured minus predicted {dd.mean():+.0f} +- {new.err_s.median() / np.sqrt(len(dd)):.0f} s (rms {dd.std(ddof=1):.0f} s over {len(dd)} eclipses){amp}')
ok = scan[c2s / red < c2s.min() / red + 4]
spread = []
for P3 in ok:
    c2, c = fit(t, cyc, sec, ss, P3); spread.append(np.mean(tn - design(tn, cn, zn, P3) @ c) * 86400)
print(f'   over the outer periods allowed before (scaled delta-chi2 < 4: {ok.min():.0f}-{ok.max():.0f} d) the forecast misses by {min(spread):+.0f} to {max(spread):+.0f} s')
# refit with sector 100
T = np.r_[t, tn]; C = np.r_[cyc, cn]; Z = np.r_[sec, zn]; S = np.r_[s, new.err_s.values / 86400]
c2a = np.array([fit(T, C, Z, S, P3)[0] for P3 in scan]); ba = scan[np.argmin(c2a)]; ra = c2a.min() / (len(T) - 6)
oka = scan[c2a / ra < c2a.min() / ra + 4]
c2, c = fit(T, C, Z, S * np.sqrt(ra), ba)
print(f'refit with sector 100: best outer period {ba:.1f} d (scaled delta-chi2 < 4: {oka.min():.1f}-{oka.max():.1f} d), semi-amplitude {np.hypot(c[-2], c[-1]) * 86400:.0f} s; '
      f'chi2 {c2a.min():.0f} for {len(T) - 6}; linear {fit(T, C, Z, S, 0)[0]:.0f}, quadratic {fit(T, C, Z, S, 0, True)[0]:.0f}')

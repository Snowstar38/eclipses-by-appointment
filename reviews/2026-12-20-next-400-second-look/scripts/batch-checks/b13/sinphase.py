"""Fit sinusoids at given frequencies (c/d) per sector, eclipses masked: amplitude and phase (time of max mod period, in cycles from T0).
python3 -I sinphase.py batch tic P T0 mask [sec_phase] -- f1 f2 ...  (f given as multiples of 1/P if prefixed with x)"""
import sys, math
import numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b13')
import tool
a = sys.argv[1:]
i = a.index('--')
batch, tic = a[0], a[1]; P, T0, mw = float(a[2]), float(a[3]), float(a[4])
sp = float(a[5]) if i > 5 else None
freqs = [float(v[1:]) / P if v.startswith('x') else float(v) for v in a[i + 1:]]
t, f, s, g = tool.load(batch, tic)
seg = s * 100 + g
ph = (t - T0) / P
msk = np.abs(tool.wrap(ph)) < mw
if sp is not None:
    msk |= np.abs(tool.wrap(ph - sp)) < mw
y = np.empty_like(f)
for sid in np.unique(seg):
    k = seg == sid
    j = k & ~msk
    if j.sum() < 10:
        y[k] = np.nan; continue
    y[k] = (f[k] / np.nanmedian(f[j]) - 1) * 1e3
    c = np.polyfit(t[j] - t[j].mean(), y[j], 2 if j.sum() > 300 else 1)
    y[k] -= np.polyval(c, t[k] - t[j].mean())
for sec in [int(v) for v in sorted(set(s))]:
    m = (s == sec) & ~msk & np.isfinite(y)
    if m.sum() < 100:
        continue
    cols = [np.ones(m.sum())]
    for v in freqs:
        cols += [np.cos(2 * np.pi * v * (t[m] - T0)), np.sin(2 * np.pi * v * (t[m] - T0))]
    A = np.vstack(cols).T
    cf, *_ = np.linalg.lstsq(A, y[m], rcond=None)
    r = y[m] - A @ cf
    err = tool.mad(r) * math.sqrt(2 / m.sum())
    out = []
    for q, v in enumerate(freqs):
        amp = math.hypot(cf[1 + 2 * q], cf[2 + 2 * q]); p = (math.atan2(cf[2 + 2 * q], cf[1 + 2 * q]) / (2 * np.pi)) % 1
        out.append(f'f={v:.5f}: {amp:.2f}+-{err:.2f} ppt, phase of max {p:.3f}+-{err/max(amp,1e-9)/(2*np.pi):.3f}')
    print(f's{sec} n={m.sum()}: ' + ' | '.join(out))

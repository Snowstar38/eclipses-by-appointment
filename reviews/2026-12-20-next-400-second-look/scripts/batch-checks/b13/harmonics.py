"""Amplitude/phase of orbital harmonics k=1..K per sector, eclipses masked. python3 -I harmonics.py batch tic P T0 K mask_phase_halfwidth [sec_phase sec_halfwidth]"""
import sys, math
import numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b13')
import tool
batch, tic = sys.argv[1], sys.argv[2]
P, T0, K, mw = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
sp = float(sys.argv[7]) if len(sys.argv) > 7 else None
sw = float(sys.argv[8]) if len(sys.argv) > 8 else mw
t, f, s, g = tool.load(batch, tic)
seg = s * 100 + g
y = (f / tool.runmed(t, f, seg, 3.0, np.abs(tool.wrap((t - T0) / P)) < mw) - 1) * 1e3
ph = (t - T0) / P
msk = np.abs(tool.wrap(ph)) < mw
if sp is not None:
    msk |= np.abs(tool.wrap(ph - sp)) < sw
res = {}
for grp in [[int(v)] for v in sorted(set(s))] + [[int(v) for v in sorted(set(s))]]:
    m = np.isin(s, grp) & ~msk
    cols = [np.ones(m.sum())]
    for k in range(1, K + 1):
        cols += [np.cos(2 * np.pi * k * ph[m]), np.sin(2 * np.pi * k * ph[m])]
    A = np.vstack(cols).T
    cf, *_ = np.linalg.lstsq(A, y[m], rcond=None)
    r = y[m] - A @ cf
    sig = tool.mad(r); err = sig * math.sqrt(2 / m.sum())
    res[tuple(grp)] = (cf, err)
    out = []
    for k in range(1, K + 1):
        a = math.hypot(cf[2 * k - 1], cf[2 * k]); p = (math.atan2(cf[2 * k], cf[2 * k - 1]) / (2 * np.pi)) % 1
        if a > 4 * err:
            out.append(f'k{k}:{a:.2f}@{p:.2f}')
    print(f's{grp}: n={m.sum()} err {err:.2f} ppt, resid {sig:.2f}; harmonics > 4 sigma (amp ppt @ phase of max/k): ' + ' '.join(out))

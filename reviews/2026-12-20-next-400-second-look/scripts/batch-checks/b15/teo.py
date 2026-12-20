import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); wd = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
t, f, s, g = lc.load(tic)
seg = s * 100 + g
y = f / lc.runmed(t, f, seg, wd) - 1
sig = lc.mad(y)
ok = np.abs(y) < 8 * sig
t, y, s = t[ok], y[ok], s[ok]
print('scatter ppt', sig * 1e3, 'n', len(t))
# amplitude spectrum at fine frequency grid 0.5..6 c/d
fr = np.arange(0.3, 8, 0.0005)
def amp_spec(tt, yy, fr):
    out = np.empty(len(fr))
    for i, v in enumerate(fr):
        a = 2 * np.pi * v * tt
        c = np.cos(a); sn = np.sin(a)
        out[i] = 2 * np.hypot((yy * c).mean(), (yy * sn).mean())
    return out
A = amp_spec(t - t.mean(), y - y.mean(), fr)
idx = np.argsort(A)[::-1]
picked = []
for i in idx:
    if all(abs(fr[i] - p) > 0.02 for p in picked):
        picked.append(fr[i])
        print(f'  f={fr[i]:.4f} c/d  P={24/fr[i]:.3f} h  amp={A[i]*1e3:.3f} ppt  N=f*Porb={fr[i]*P:.3f}')
    if len(picked) >= 10:
        break
# per sector peak near strongest
f0 = picked[0]
for sec in sorted(set(s)):
    m = s == sec
    ff = np.arange(f0 - 0.15, f0 + 0.15, 0.001)
    a = amp_spec(t[m] - t[m].mean(), y[m] - y[m].mean(), ff)
    j = a.argmax()
    # phase at orbital harmonic N=round
    N = round(f0 * P)
    arg = 2 * np.pi * N * (t[m] - T0) / P
    M = np.vstack([np.cos(arg), np.sin(arg), np.ones(m.sum())]).T
    cf = np.linalg.lstsq(M, y[m], rcond=None)[0]
    print(f'  s{sec}: peak f={ff[j]:.4f} (N={ff[j]*P:.3f}) amp={a[j]*1e3:.2f} ppt; fit at N={N}: amp={np.hypot(cf[0],cf[1])*1e3:.2f} ppt phase={np.degrees(np.arctan2(cf[1],cf[0])):.0f} deg')

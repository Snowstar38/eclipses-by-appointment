"""prewhiten pulsations per sector then box-search near the Gaia period. usage: prewh.py tic Pgaia ePg fmin fmax npeaks"""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; Pg = float(sys.argv[2]); ePg = float(sys.argv[3]); fmin = float(sys.argv[4]); fmax = float(sys.argv[5]); npk = int(sys.argv[6])
t, f, s, g = lc.load(tic)
seg = s * 100 + g
y = f / lc.runmed(t, f, seg, 1.0) - 1
out = y.copy()
fr = np.arange(fmin, fmax, 0.004)
for sec in sorted(set(s)):
    m = s == sec
    tt = t[m] - t[m].mean(); yy = y[m] - np.median(y[m])
    for k in range(npk):
        A = np.array([np.hypot((yy * np.cos(2*np.pi*v*tt)).mean(), (yy * np.sin(2*np.pi*v*tt)).mean()) for v in fr])
        v0 = fr[A.argmax()]
        # refine
        fine = np.arange(v0 - 0.006, v0 + 0.006, 0.0003)
        A2 = np.array([np.hypot((yy * np.cos(2*np.pi*v*tt)).mean(), (yy * np.sin(2*np.pi*v*tt)).mean()) for v in fine])
        v0 = fine[A2.argmax()]
        M = np.vstack([np.cos(2*np.pi*v0*tt), np.sin(2*np.pi*v0*tt), np.ones_like(tt)]).T
        cf = np.linalg.lstsq(M, yy, rcond=None)[0]
        yy = yy - M @ cf
    out[m] = yy
sig = lc.mad(out)
print('scatter before/after ppt', round(lc.mad(y)*1e3, 2), round(sig*1e3, 2))
ok = np.abs(out) < 6 * sig
t2, y2 = t[ok], out[ok]
def box(P, durs):
    best = (-9,)
    for d in durs:
        nb = int(max(40, round(P / (d / 3))))
        idx = ((t2 / P) % 1 * nb).astype(int) % nb
        S = np.bincount(idx, y2, nb); C = np.bincount(idx, minlength=nb).astype(float)
        w = 3
        Sw = sum(np.roll(S, -k) for k in range(w)); Cw = sum(np.roll(C, -k) for k in range(w))
        with np.errstate(all='ignore'):
            z = -(Sw / Cw) / (sig / np.sqrt(Cw))
        z[Cw < 6] = -9
        j = int(np.argmax(z))
        if z[j] > best[0]:
            best = (float(z[j]), P, d * 24, float(-(Sw[j] / Cw[j]) * 1e3), ((j + 1.5) / nb) % 1)
    return best
durs = [1/24, 2/24, 4/24, 8/24]
half = max(0.003 * Pg, 6 * ePg); base = np.ptp(t2)
dP = durs[0] * Pg / (3 * base)
res = [box(P, durs) for P in np.arange(Pg - half, Pg + half, dP)]
b = max(res)
print('best near orbit: z=%.1f P=%.5f dur=%.1fh depth=%.2f ppt phase=%.3f' % b)
ctr = [max(box(P, durs) for P in np.arange(Pg*fac - half, Pg*fac + half, dP))[0] for fac in (0.7391, 0.8173, 0.9127, 1.0931, 1.1873, 1.3147)]
print('controls (same number of trials):', ' '.join(f'{c:.1f}' for c in ctr))

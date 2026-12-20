"""mask a contaminating eclipse series (P2,T2, half-width hours at phases 0 and 0.5) then box-search near Pg."""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15'); import lc
tic = sys.argv[1]; Pg = float(sys.argv[2]); ePg = float(sys.argv[3]); P2 = float(sys.argv[4]); T2 = float(sys.argv[5]); hw = float(sys.argv[6]) / 24
t, f, s, g = lc.load(tic); seg = s * 100 + g
ph2 = lc.wrap((t - T2) / P2)
mask = (np.abs(ph2) * P2 < hw) | (np.abs(lc.wrap(ph2 - 0.5)) * P2 < hw)
y = f / lc.runmed(t, f, seg, 1.5, mask) - 1
sig = lc.mad(y[~mask]); ok = ~mask & (np.abs(y) < 6 * sig)
t2, y2 = t[ok], y[ok]
print('masked fraction', mask.mean().round(3), 'scatter', round(sig * 1e3, 2))
def box(P, durs):
    best = (-9,)
    for d in durs:
        nb = int(max(40, round(P / (d / 3))))
        idx = ((t2 / P) % 1 * nb).astype(int) % nb
        S = np.bincount(idx, y2, nb); C = np.bincount(idx, minlength=nb).astype(float)
        Sw = sum(np.roll(S, -k) for k in range(3)); Cw = sum(np.roll(C, -k) for k in range(3))
        with np.errstate(all='ignore'):
            z = -(Sw / Cw) / (sig / np.sqrt(Cw))
        z[Cw < 8] = -9
        j = int(np.argmax(z))
        if z[j] > best[0]:
            best = (float(z[j]), P, d * 24, float(-(Sw[j] / Cw[j]) * 1e3), ((j + 1.5) / nb) % 1)
    return best
durs = [2/24, 4/24, 8/24]
half = max(0.003 * Pg, 6 * ePg); dP = durs[0] * Pg / (3 * np.ptp(t2))
b = max(box(P, durs) for P in np.arange(Pg - half, Pg + half, dP))
print('best near orbit: z=%.1f P=%.5f dur=%.1fh depth=%.2f ppt phase=%.3f' % b)
print('controls:', ' '.join('%.1f' % max(box(P, durs) for P in np.arange(Pg*fac - half, Pg*fac + half, dP))[0] for fac in (0.7391, 0.8173, 0.9127, 1.0931, 1.1873, 1.3147)))

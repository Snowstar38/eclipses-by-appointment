"""per-sector raw folds and local-shoulder depths. usage: persec.py tic P T0 T14h [phase_sec]"""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); T14 = float(sys.argv[4]) / 24
psec = float(sys.argv[5]) if len(sys.argv) > 5 else None
nb = int(sys.argv[6]) if len(sys.argv) > 6 else 50
t, f, s, g = lc.load(tic)
print('sectors', sorted(set(s)), 'n', len(t))

def local_depth(tc, half=None):
    half = T14 / 2 if half is None else half
    x = t - tc
    a = half * 1.15; w = max(T14 * 0.8, 0.08)
    sh = ((np.abs(x) > a) & (np.abs(x) < a + w))
    inn = np.abs(x) < half * 0.45
    L = (x < 0) & sh; R = (x > 0) & sh
    if L.sum() < 4 or R.sum() < 4 or inn.sum() < 3:
        return None
    c = np.polyfit(x[sh], f[sh], 1)
    base = np.polyval(c, x[inn])
    res = f[sh] - np.polyval(c, x[sh])
    sig = np.std(res)
    d = np.mean(base - f[inn])
    return d * 1e3, sig / np.sqrt(inn.sum()) * 1e3 * 1.3, np.mean(np.polyval(c, 0.0))

for label, ph0 in (('PRIMARY', 0.0), ('SECONDARY', psec)):
    if ph0 is None:
        continue
    print(label)
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    bysec = {}
    for n in range(n0, n1 + 1):
        tc = T0 + (n + ph0) * P
        r = local_depth(tc)
        if r is None:
            continue
        sec = int(np.bincount(s[np.abs(t - tc) < T14]).argmax())
        bysec.setdefault(sec, []).append((n, r[0], r[1]))
    for sec, L in sorted(bysec.items()):
        d = np.array([v[1] for v in L]); e = np.array([v[2] for v in L])
        print(f'  s{sec}: n={len(L)} mean {d.mean():.2f} +- {d.std(ddof=1)/np.sqrt(len(d)) if len(d)>1 else e[0]:.2f}  median {np.median(d):.2f} | ' + ' '.join(f'{v[0]}:{v[1]:.1f}' for v in L))
print('FULL FOLD per sector (raw segment-normalised flux, ppt rel. median), %d bins' % nb)
ph = ((t - T0) / P) % 1
for sec in sorted(set(s)):
    m = s == sec
    b, c = lc.binned(ph[m], f[m], 0, 1, nb)
    print(f'  s{sec}:', lc.fmt((b - np.nanmedian(f[m])) * 1e3))

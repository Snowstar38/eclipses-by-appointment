"""TIC 273812442 (Gaia DR3 6074286832739051904; SB1, P = 42.0473 +- 0.0083 d, e = 0.421 +- 0.015, omega = 207.3 +- 2.1 deg,
K1 = 25.1 km/s; a 4,550 K, 4.7 Rsun giant): dips at conjunction B only, where the companion passes behind the giant
at the closer of the two conjunctions.
QLP SAP_FLUX on 30-min bins (sectors 10, 11, 37, 38, 64; MAST's public AWS bucket, cached in ~/.cache/eba-tess). Each
conjunction the faint-band search windowed is fitted with a box of free centre (+-1.5 d) and duration (4-32 h) on a
quadratic baseline over +-3 d (the fitting of yield/tic195525295_events.py); the null is the same fit at every whole
day at least 3 d from both conjunctions. A model of two uniform discs (giant R1, companion R2 at the main-sequence
radius and a blackbody surface brightness for its mass) on Gaia's orbit gives, for each inclination, the occultation
at B and the transit at A, to compare with the dips. Needs numpy, astropy. Run from the repository root; prints to
yield/tic273812442-events-output.txt."""
import os, sys, urllib.request, numpy as np
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E

TIC = 273812442; SECT = {10: 'v01', 11: 'v01', 37: 'v01', 38: 'v01', 64: 'v01'}
P, PE, EC, EE, W, WE = 42.047334, 0.008256, 0.42139, 0.01504, 207.262, 2.129
TA, TB, SA, SB = 1590.443, 1601.511, 0.48, 0.362
R1, M1, TEFF, K1 = 4.73, 1.4, 4551.0, 25.1266


def load(s):
    f = f'hlsp_qlp_tess_ffi_s{s:04d}-{TIC:016d}_tess_{SECT[s]}_llc.fits'; p = os.path.join(E.CACHE, f)
    if not os.path.exists(p):
        os.makedirs(E.CACHE, exist_ok=True); urllib.request.urlretrieve(f'{E.B}s{s:04d}/0000/0002/7381/2442/{f}', p)
    E.TIC, E.SECT = TIC, SECT
    return E.load(s)


def overlap(d, r1, r2):
    """area of two discs with centres d apart"""
    d = np.asarray(d, float); out = np.zeros_like(d)
    full = d <= abs(r1 - r2); out[full] = np.pi * min(r1, r2) ** 2
    p = (d > abs(r1 - r2)) & (d < r1 + r2); dp = d[p]
    a1 = r1 * r1 * np.arccos((dp * dp + r1 * r1 - r2 * r2) / (2 * dp * r1)); a2 = r2 * r2 * np.arccos((dp * dp + r2 * r2 - r1 * r1) / (2 * dp * r2))
    out[p] = a1 + a2 - 0.5 * np.sqrt((-dp + r1 + r2) * (dp + r1 - r2) * (dp - r1 + r2) * (dp + r1 + r2))
    return out


def main():
    lcs = [load(s) for s in SECT]
    rows = []
    print('conjunction fits (free centre within 1.5 d, duration 4-32 h):')
    for kind, T0, sg in (('A', TA, SA), ('B', TB, SB)):
        for L in lcs:
            t = L['t']
            for n in range(-2, 40):
                tc = T0 + n * P
                if not (t.min() + 1 < tc < t.max() - 1) or np.sum(np.abs(t - tc) < 1.5) < 30: continue
                r = E.best(t, L['SAP_FLUX'], tc, Ds=np.arange(4 / 24, 32 / 24 + 1e-9, 1 / 24))
                if r is None: continue
                sel = np.abs(t - r[5]) < 3
                bk = E.boxfit(t[sel], L['SAP_BKG'][sel], r[5], r[6])[0]
                rows.append((kind, L['s'], n, tc, r[5], r[6] * 24, r[0] * 1e3, r[1] * 1e3, r[2], bk))
                print('  %s s%d n %d  pred %.3f  fit %.3f (%+.2f d)  %.1f h  %.2f +- %.2f ppt  gain %.0f  bkg %+.0f' % (kind, L['s'], n, tc, r[5], r[5] - tc, r[6] * 24, r[0] * 1e3, r[1] * 1e3, r[2], bk))
    B = [r for r in rows if r[0] == 'B']
    n = np.array([r[2] for r in B], float); tt = np.array([r[4] for r in B])
    c = np.polyfit(n, tt, 1); res = tt - np.polyval(c, n)
    print('B dips on a linear ephemeris: P %.4f d (Gaia %.4f +- %.4f), residuals (h)' % (c[0], P, PE), np.round(res * 24, 1).tolist())
    print('B dips sit %.2f d after Gaia\'s conjunction B on average (sigma %.2f d)' % (np.mean([r[4] - r[3] for r in B]), SB))
    null = []
    for L in lcs:
        t = L['t']
        for tc in np.arange(t.min() + 2.5, t.max() - 2.5, 1.0):
            dA = ((tc - TA + P / 2) % P) - P / 2; dB = ((tc - TB + P / 2) % P) - P / 2
            if abs(dA) < 3 or abs(dB) < 3 or np.sum(np.abs(t - tc) < 1.5) < 60: continue
            r = E.best(t, L['SAP_FLUX'], tc, half=0.5, Ds=np.arange(4 / 24, 32 / 24 + 1e-9, 2 / 24))
            if r: null.append(r[0] * 1e3)
    null = np.array(null)
    print('null: %d boxes, depth 50/90/99%% %.2f / %.2f / %.2f ppt, max %.2f' % (len(null), *np.percentile(null, [50, 90, 99]), null.max()))
    # geometry
    G = 6.674e-11; MS = 1.989e30; RS = 6.957e8; D = 86400.0
    f = P * D * (K1 * 1e3) ** 3 * (1 - EC ** 2) ** 1.5 / (2 * np.pi * G) / MS; M2 = 0.1
    for _ in range(80): M2 = (f * (M1 + M2) ** 2) ** (1 / 3)
    R2 = M2 ** 0.8; a = ((G * (M1 + M2) * MS * (P * D) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RS
    MS_T = np.array([(0.39, 3410), (0.50, 3680), (0.63, 4050), (0.76, 4830)]); T2 = np.interp(M2, MS_T[:, 0], MS_T[:, 1])
    sb = (np.exp(17990 / TEFF) - 1) / (np.exp(17990 / T2) - 1); L2 = R2 ** 2 * sb / (R1 ** 2 + R2 ** 2 * sb)
    w = np.radians(W); rA = a * (1 - EC ** 2) / (1 + EC * np.sin(w)); rB = a * (1 - EC ** 2) / (1 - EC * np.sin(w))
    vB = 2 * np.pi * a / P * (1 - EC * np.sin(w)) / np.sqrt(1 - EC ** 2)          # Rsun per day at B
    print('\nmodel: M2 %.2f Msun (minimum, M1 %.1f), R2 %.2f Rsun, T2 %.0f K, companion light %.1f ppt; a %.1f Rsun, separation at A %.1f and at B %.1f Rsun' % (M2, M1, R2, T2, L2 * 1e3, a, rA, rB))
    print('  cos i window where B eclipses and A does not: %.3f - %.3f' % ((R1 + R2) / rA, (R1 + R2) / rB))
    for ci in np.linspace((R1 + R2) / rA, (R1 + R2) / rB, 9):
        y = rB * ci; x = np.linspace(-3 * (R1 + R2), 3 * (R1 + R2), 4001); dd = np.hypot(x, y)
        dep = L2 * overlap(dd, R1, R2) / (np.pi * R2 ** 2); inn = x[dep > 0]
        dur = (inn.max() - inn.min()) / vB * 24 if len(inn) else 0
        half = x[dep > dep.max() / 2] if dep.max() > 0 else x[:0]
        print('  cos i %.3f (b_B %.2f): occultation %.2f ppt, total %.1f h, above half depth %.1f h' % (ci, y / (R1 + R2), dep.max() * 1e3, dur, (half.max() - half.min()) / vB * 24 if len(half) else 0))


if __name__ == '__main__':
    main()


def shape_fit():
    """Fit the three B dips with the occultation model: free time offset, giant radius R1 and impact parameter b_B;
    the companion's radius and light follow M2 (minimum mass), as above. Compared with the best box on the same data."""
    from scipy.optimize import least_squares
    lcs = {s: load(s) for s in SECT}
    ev = [(11, 0), (37, 17), (38, 18)]
    G = 6.674e-11; MS = 1.989e30; RS = 6.957e8; D = 86400.0
    f = P * D * (K1 * 1e3) ** 3 * (1 - EC ** 2) ** 1.5 / (2 * np.pi * G) / MS; M2 = 0.1
    for _ in range(80): M2 = (f * (M1 + M2) ** 2) ** (1 / 3)
    R2 = M2 ** 0.8; a = ((G * (M1 + M2) * MS * (P * D) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RS
    T2 = np.interp(M2, [0.39, 0.50, 0.63, 0.76], [3410, 3680, 4050, 4830])
    w = np.radians(W); vB = 2 * np.pi * a / P * (1 - EC * np.sin(w)) / np.sqrt(1 - EC ** 2)
    data = [(lcs[s]['t'], lcs[s]['SAP_FLUX'], TB + n * 42.0457) for s, n in ev]

    def model(p, t, tc):
        dt, r1, b = p[:3]
        sb = (np.exp(17990 / TEFF) - 1) / (np.exp(17990 / T2) - 1); L2 = R2 ** 2 * sb / (r1 ** 2 + R2 ** 2 * sb)
        if len(p) > 3: L2 = p[3]                  # companion light free
        x = (t - tc - dt) * vB; d = np.hypot(x, b * (r1 + R2))
        return -L2 * overlap(d, r1, R2) / (np.pi * R2 ** 2)

    def res(p, out=False):
        rr = []
        for t, y, tc in data:
            m = np.abs(t - tc) < 3; tt, yy = t[m], y[m]; mod = model(p, tt, tc)
            X = tt - tc; A = np.vstack([np.ones_like(X), X, X * X]).T
            c, *_ = np.linalg.lstsq(A, yy - mod, rcond=None); rr.append(yy - mod - A @ c)
        return np.concatenate(rr)
    best = min((least_squares(res, [0.15, r0, b0], bounds=([-0.5, 2, 0], [0.8, 15, 1.2])) for r0 in (4.7, 7, 10) for b0 in (0.7, 0.9)), key=lambda z: z.cost)
    s2 = np.sum(best.fun ** 2) / (len(best.fun) - 3)
    # box on the same windows
    bx = 0.0
    for t, y, tc in data:
        m = np.abs(t - tc) < 3
        r = E.best(t[m], y[m], tc + 0.14, half=0.3, Ds=np.arange(4 / 24, 32 / 24 + 1e-9, 1 / 24)); bx += r[2]
    base = sum(np.sum((y[np.abs(t - tc) < 3] - np.polyval(np.polyfit(t[np.abs(t - tc) < 3] - tc, y[np.abs(t - tc) < 3], 2), t[np.abs(t - tc) < 3] - tc)) ** 2) for t, y, tc in data)
    print('\noccultation-model fit of the three B dips (M2 %.2f, R2 %.2f, T2 %.0f K): offset %+.3f d, R1 %.2f Rsun, b_B %.2f; chi2 gain %.0f against %.0f for three free boxes' % (
        M2, R2, T2, best.x[0], best.x[1], best.x[2], (base - np.sum(best.fun ** 2)) / s2, bx))
    tt = np.linspace(-1, 1, 2001); mod = model(best.x, tt + data[0][2] + best.x[0], data[0][2]); inn = tt[mod < 0]
    print('  model depth %.2f ppt, total duration %.1f h; the implied inclination %.2f deg' % (-mod.min() * 1e3, (inn.max() - inn.min()) * 24, np.degrees(np.arccos(best.x[2] * (best.x[1] + R2) / (a * (1 - EC ** 2) / (1 - EC * np.sin(w)))))))
    print('  transit at A for that inclination: impact parameter %.2f (no transit when > 1)' % (best.x[2] * (a * (1 - EC ** 2) / (1 + EC * np.sin(w))) / (a * (1 - EC ** 2) / (1 - EC * np.sin(w)))))
    rat = (1 + EC * np.sin(w)) / (1 - EC * np.sin(w))      # b_A / b_B
    for r1 in (R1, 6.0):
        g = lambda q: res([q[0], r1, q[1], q[2]])
        fb = min((least_squares(g, [0.15, b0, 3e-3], bounds=([-0.5, 0, 1e-4], [0.8, 1.2, 0.05])) for b0 in (0.3, 0.6, 0.85)), key=lambda z: z.cost)
        print('  companion light free, R1 fixed at %.2f: offset %+.3f d, b_B %.2f, companion light %.2f ppt; chi2 - occultation fit above %+.1f; b_A %.2f' % (
            r1, fb.x[0], fb.x[1], fb.x[2] * 1e3, (np.sum(fb.fun ** 2) - np.sum(best.fun ** 2)) / s2, fb.x[1] / rat * (1 / 1)))


if __name__ == '__main__' and len(sys.argv) == 1:
    shape_fit()

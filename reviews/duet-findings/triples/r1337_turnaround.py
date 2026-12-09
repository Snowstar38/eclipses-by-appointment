r"""R1337 (TIC 366409032): its pair's orbit turned around at the edge of the eclipse band in 2023
instead of crossing edge-on, so the eclipses that came on in 2021 and went in 2025 stay off for
decades, sector 112 (January 2027) included.

1. Fits the QLP primary eclipses of sectors 44-46 (2021, 7 events), 61 (2023.1, 3), 72 (2023.9, 2) and
   88 (2025.1, 2 windows on the mean line BTJD 1492.4863 + 9.559676 E) with one k, one a/R1 and a held
   third light l3 (0, 0.5, 0.8: the shallow eclipses do not fix it), one impact parameter per epoch and
   a free mid-time per event (+-1 h). SAP flux, quadratic baseline over +-0.6 d, limb darkening 0.40/0.20.
2. Compares two shapes for b(t) through the four epochs: a turning point |b| = b0 + c (t - t0)^2,
   and a straight line through edge-on |b0 + r (t - t0)|, which is what a pair crossing the band does.
3. Gives each shape's |b| and model depth at sector 112's two eclipses (2027-01-02 and 2027-01-12).

Inputs: switch-events-R1337.csv; QLP light curves from MAST's public bucket. Network; numpy, pandas,
scipy, astropy, batman. Run from the repository root.

    python reviews/duet-findings/triples/r1337_turnaround.py
"""
import os, io, urllib.request
import numpy as np, pandas as pd, batman
from astropy.io import fits
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
P, T0 = 9.559676, 1492.4863
QLP = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/0000/0003/6640/9032/hlsp_qlp_tess_ffi_s{s:04d}-0000000366409032_tess_v01_llc.fits'
GRP = {44: 0, 45: 0, 46: 0, 61: 1, 72: 2, 88: 3}
lc = {s: fits.open(io.BytesIO(urllib.request.urlopen(QLP.format(s=s)).read()))[1].data for s in GRP}
ev = pd.read_csv(os.path.join(HERE, 'switch-events-R1337.csv'))
rows = [(int(r.sector), float(r.tc)) for r in ev.itertuples()]
t88 = lc[88]['TIME'][np.isfinite(lc[88]['TIME'])]
rows += [(88, T0 + e * P) for e in np.arange(np.ceil((t88.min() - T0) / P), np.floor((t88.max() - T0) / P) + 1)]
segs = []
for s, tc in rows:
    d = lc[s]
    m = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX'])
    t = np.asarray(d['TIME'][m], float); f = np.asarray(d['SAP_FLUX'][m], float)
    w = np.abs(t - tc) < 0.6; t, f = t[w], f[w]
    oot = np.abs(t - tc) > 0.12
    if oot.sum() < 20 or (~oot).sum() < 10: continue
    f = f / np.polyval(np.polyfit(t[oot] - tc, f[oot], 2), t - tc)
    segs.append(dict(s=s, tc=tc, t=t, f=f, sig=np.std(f[oot]), exp=0.006945 if s < 56 else 0.002315, g=GRP[s]))
n = len(segs)
EPOCH = np.array([np.mean([sg['tc'] for sg in segs if sg['g'] == g]) for g in range(4)])


def model(k, ar, b, l3, dt, seg):
    pm = batman.TransitParams(); pm.t0 = seg['tc'] + dt; pm.per = P; pm.rp = k; pm.a = ar
    pm.inc = np.degrees(np.arccos(np.clip(b / ar, -1, 1))); pm.ecc = 0; pm.w = 90
    pm.u = [0.40, 0.20]; pm.limb_dark = 'quadratic'
    return (batman.TransitModel(pm, seg['t'], supersample_factor=5, exp_time=seg['exp']).light_curve(pm) - 1) * (1 - l3) + 1


def res(p, l3):
    k, ar = p[:2]; bs = p[2:6]; dts = p[6:]
    return np.concatenate([(model(k, ar, bs[sg['g']], l3, dts[i], sg) - sg['f']) / sg['sig'] for i, sg in enumerate(segs)])


def year(btjd):
    return 2014.0 + (btjd + 341.5) / 365.25


print('events: ' + ', '.join('s%d' % sg['s'] for sg in segs))
print('epochs (yr): ' + ', '.join('%.2f' % year(e) for e in EPOCH))
E112 = np.round((np.array([4407.2, 4416.7]) - T0) / P)  # sector 112's two eclipses, 2027-01-02 and 2027-01-12
S112 = T0 + E112 * P
print('sector 112 eclipses on the mean line: BTJD ' + ', '.join('%.2f (%.3f)' % (t, year(t)) for t in S112))
for l3 in (0.0, 0.5, 0.8):
    best = None
    for k0 in (0.2, 0.35, 0.5):
        for ar0 in (15, 25, 40):
            for b0 in ((0.9, 0.3, 0.6, 1.1), (0.9, 0.5, 0.2, 1.1), (1.0, 0.1, 0.4, 1.2)):
                r = least_squares(res, [k0, ar0, *b0] + [0] * n, args=(l3,), max_nfev=300,
                                  bounds=([0.03, 3, 0, 0, 0, 0] + [-0.04] * n, [1.5, 80, 2.5, 2.5, 2.5, 2.5] + [0.04] * n))
                if best is None or r.cost < best.cost: best = r
    x = best.x
    Jc = best.jac[:, 2:]  # errors on b with k and a/R1 held at the fit: the epochs' differences, which is what the shape test needs
    cov = np.linalg.pinv(Jc.T @ Jc) * max(1, 2 * best.cost / (len(best.fun) - len(x)))
    eb = np.sqrt(np.diag(cov))[:4]
    ebs = np.hypot(eb, 0.03)  # floor for sector-to-sector calibration (3% of a depth, Timing)
    b = x[2:6]
    print('\nl3 %.1f: k %.3f, a/R1 %.2f, chi2 %.0f for %d points' % (l3, x[0], x[1], 2 * best.cost, len(best.fun)))
    print('   |b| by epoch (errors with k, a/R1 held): ' + ', '.join('%.3f +- %.3f' % (v, e) for v, e in zip(b, eb)))
    ty = year(EPOCH)
    tp = lambda q, t: q[0] + q[1] * (t - q[2])**2
    ln = lambda q, t: np.abs(q[0] + q[1] * (t - q[2]))
    fits_ = {}
    for name, f, starts in (('turning point', tp, [(1.0, 0.1, 2023.4), (0.6, 0.3, 2023.0)]),
                            ('line through edge-on', ln, [(0.0, 0.8, 2023.4), (0.0, -0.8, 2023.4), (0.0, 0.5, 2022.8)])):
        bb = None
        for q0 in starts:
            r = least_squares(lambda q: (f(q, ty) - b) / ebs, q0)
            if bb is None or r.cost < bb.cost: bb = r
        fits_[name] = bb
        q = bb.x
        bp = f(q, year(S112))
        dep = [1e3 * (1 - model(x[0], x[1], v, l3, 0, dict(tc=0.0, t=np.array([0.0]), exp=0.0014))[0]) for v in bp]
        print('   %-21s chi2 %.1f for 1 dof (0.03 floor on |b|); |b| at 2027-01-02/12 %.2f, %.2f -> model depth %.1f, %.1f ppt'
              % (name, 2 * bb.cost, *bp, *dep))
    b0, c, t0 = fits_['turning point'].x
    print('   turning point at %.2f with |b| %.2f; curvature %.3f per yr^2; |b| < 1.4 from %.1f to %.1f'
          % (t0, b0, c, t0 - np.sqrt(max(0, 1.4 - b0) / c), t0 + np.sqrt(max(0, 1.4 - b0) / c)))
    # near the extreme, |b| = aR |cos i_out cos j + sin i_out sin j cos phi| ~ b0 + aR sin i_out sin j phi^2 / 2,
    # with i_out - j the extreme inclination: so c fixes 2 pi / T_node, and T_node fixes P_out (quadrupole, e_out 0)
    th = np.degrees(np.arccos(b0 / x[1]))
    print('   extreme inclination %.2f deg; for mutual inclination j and m3/m123 q3:' % th)
    print('      j   T_node (yr)   P_out (d) at q3 0.2 / 0.33 / 0.5   timing term (min) at q3 0.33')
    for j in (10, 20, 30, 45, 60):
        J = np.radians(j); io = np.radians(th + j)
        w = np.sqrt(2 * c / (x[1] * np.sin(io) * np.sin(J)))
        T = 2 * np.pi / w * 365.25
        po = [np.sqrt(T * P * np.cos(J) * q3 * 0.75) for q3 in (0.2, 1 / 3, 0.5)]
        A = 1 / (2 * np.pi) * (1 / 3) * P**2 / po[1] * 1440
        print('     %2d   %5.0f         %4.0f / %4.0f / %4.0f                       %4.0f' % (j, T / 365.25, *po, A))
    for bv in (1.3, 1.4, 1.5):
        print('   model depth at |b| %.1f: %.1f ppt' % (bv, 1e3 * (1 - model(x[0], x[1], bv, l3, 0, dict(tc=0.0, t=np.array([0.0]), exp=0.0014))[0])))

"""A104 (BD+42 3880, TIC 353453805): its eclipses against Gaia's double-lined orbit, and its periastron rise.
(1) Eclipses only: every primary and secondary eclipse in the TESS-SPOC PDCSAP light curves of sectors 41, 55,
    56, 75 and 76 (MAST's public AWS bucket), each with its own linear baseline, fitted with two spheres on a
    Keplerian orbit (timing/a55_apsidal.py's model; quadratic limb darkening 0.2, 0.2): e cos w, e sin w, i,
    R1/a, R2/a and star 2's light share, from a grid of starts (the eclipses are partial, so e sin w trades
    against i and the radii); then the same with Gaia DR3's SB2 e and w held.
(2) Out of eclipse, light binned to 20 min with a quadratic baseline per TESS orbit: the mean residual by phase
    around periastron, and the equilibrium-tide term the release fits for its heartbeat stars,
    S (1 - 3 sin^2 i sin^2(nu + w)) (a/r)^3, on the eclipse orbit, against alpha q (R/a)^3 / 1.5 per star
    (heartbeats/tide_scale.py) weighted by light, with Gaia's SB2 masses. QLP's detrended flux removes the rise.
Needs numpy, scipy, astropy. Run from the repository root:
    python3 reviews/duet-findings/gaia-errors/a104_eclipse_orbit.py > reviews/duet-findings/gaia-errors/a104-eclipse-orbit-output.txt
"""
import os, sys, urllib.request, numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
import a55_apsidal as M
ALPHA = 0.15 * (15 + 0.30) * (1 + 0.25) / (3 - 0.30)   # as heartbeats/tide_scale.py

B = 'https://stpubdata.s3.amazonaws.com/'; CACHE = os.path.expanduser('~/.cache/eba-tess')
P = 14.3509487; T0 = 3309.02608          # Table A1b; the deeper eclipse is Gaia's conjunction A
G = dict(e=0.475363, w=24.056, K1=86.601, K2=75.639, M1s3=2.0161, M2s3=2.3083, asini=40.4758)   # Gaia DR3 SB2
SECT = [41, 55, 56, 75, 76]


def key(s):
    return f'mast/hlsp/tess-spoc/s{s:04d}/target/0000/0003/5345/3805/hlsp_tess-spoc_tess_phot_0000000353453805-s{s:04d}_tess_v1_lc.fits'


def load(s):
    k = key(s); f = os.path.join(CACHE, k.split('/')[-1]); os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(f): urllib.request.urlretrieve(B + k, f + '.part'); os.rename(f + '.part', f)
    d = fits.open(f)[1].data
    t, y, q = np.array(d['TIME'], float), np.array(d['PDCSAP_FLUX'], float), np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(y) & (q == 0); t, y = t[m], y[m] / np.nanmedian(y[m])
    return t, y, np.median(np.diff(t))


def anomaly(t, tA, e, w):
    nuA = np.pi / 2 - w; EA = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nuA / 2), np.sqrt(1 + e) * np.cos(nuA / 2))
    Mm = np.mod(2 * np.pi * (t - tA) / P + EA - e * np.sin(EA), 2 * np.pi); E = Mm.copy()
    for _ in range(40): E = E - (E - e * np.sin(E) - Mm) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def data():
    T, Y, CH = [], [], []
    for s in SECT:
        t, y, cad = load(s); gap = np.where(np.diff(t) > 0.5)[0]; edges = np.r_[0, gap + 1, len(t)]
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a > 200: T.append(t[a:b]); Y.append(y[a:b]); CH.append(np.full(b - a, len(CH)))
        print(f'  sector {s}: {len(t)} cadences, {cad * 1440:.1f}-min')
    return np.concatenate(T), np.concatenate(Y), np.concatenate(CH)


def main():
    print(__doc__.split('\n')[0])
    t0, y0, ch0 = data()
    ph0 = np.mod((t0 - T0) / P + 0.5, 1) - 0.5
    ecl = (np.abs(ph0) < 0.025) | (np.abs(ph0 + 0.240) < 0.02)
    t, y, ph = t0[ecl], y0[ecl], ph0[ecl]
    cyc = np.round((t - T0) / P) * 2 + (np.abs(ph) > 0.1)          # one id per eclipse event
    ev = [np.where(cyc == k)[0] for k in np.unique(cyc)]
    print(f'  {len(ev)} eclipse events, {len(t)} cadences')

    def ecl_model(p):
        f = M.lc(t, *p, P=P, u=(0.2, 0.2)); out = np.empty_like(t)
        for q in ev:
            x = t[q] - t[q].mean(); A = np.vstack([f[q], f[q] * x]).T; out[q] = A @ np.linalg.lstsq(A, y[q], rcond=None)[0]
        return out
    sc = [1e-3, 1e-3, 1e-3, 0.2, 1e-3, 1e-3, 1e-2]
    lo = [T0 - 0.06, 0, -0.5, 75, 0.01, 0.005, 0.01]; hi = [T0 + 0.06, 0.8, 0.8, 90, 0.3, 0.3, 0.95]
    fits_ = []
    for esw in (0.06, 0.19):
        for inc in (81, 86, 89):
            for r1 in (0.06, 0.09):
                for L2 in (0.25, 0.5):
                    s = least_squares(lambda p: ecl_model(p) - y, [T0 + 0.01, 0.42, esw, inc, r1, 0.05, L2], x_scale=sc, bounds=(lo, hi))
                    fits_.append(s)
    best = min(fits_, key=lambda s: s.cost); sig = np.sqrt(2 * best.cost / (len(t) - 7))
    print(f'\n(1) Eclipses only: best rms {sig * 1e3:.2f} ppt. Minima within chi2 + 25 of the best (of {len(fits_)} starts):')
    print('    e cos w   e sin w     e    omega     i     R1/a    R2/a    L2    dchi2')
    good = sorted([s for s in fits_ if 2 * (s.cost - best.cost) / sig ** 2 < 25], key=lambda s: s.cost)
    seen = []
    for s in good:
        k = tuple(np.round(s.x[1:], 3))
        if k in seen: continue
        seen.append(k); x = s.x
        print(f'    {x[1]:.4f}   {x[2]:.4f}   {np.hypot(x[1], x[2]):.4f}  {np.degrees(np.arctan2(x[2], x[1])):5.1f}  {x[3]:5.2f}  {x[4]:.4f}  {x[5]:.4f}  {x[6]:.3f}  {2 * (s.cost - best.cost) / sig ** 2:5.1f}')
    ge, gw = G['e'], np.radians(G['w'])
    g = least_squares(lambda q: ecl_model([q[0], ge * np.cos(gw), ge * np.sin(gw)] + list(q[1:])) - y, [T0 + 0.01, 86, 0.08, 0.05, 0.3],
                      x_scale=[1e-3, 0.2, 1e-3, 1e-3, 1e-2], bounds=([T0 - 0.06, 75, 0.01, 0.005, 0.01], [T0 + 0.06, 90, 0.3, 0.3, 0.95]))
    print(f'  Gaia SB2 held (e {ge:.4f} ± 0.0084, w {G["w"]:.2f} ± 0.91, so e cos w {ge * np.cos(gw):.4f}, e sin w {ge * np.sin(gw):.4f}): '
          f'rms {np.sqrt(2 * g.cost / (len(t) - 5)) * 1e3:.2f} ppt, chi2 {2 * (g.cost - best.cost) / sig ** 2:+.0f}')

    # (2) out of eclipse
    xo = best.x; e = np.hypot(xo[1], xo[2]); w = np.arctan2(xo[2], xo[1])
    nuA = np.pi / 2 - w; EA = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nuA / 2), np.sqrt(1 + e) * np.cos(nuA / 2)); php = -(EA - e * np.sin(EA)) / (2 * np.pi)
    out = ~ecl; tb, yb, cb, nb = [], [], [], []
    for c in np.unique(ch0):
        m = out & (ch0 == c); idx = np.floor((t0[m] - t0[m].min()) / (20 / 1440)).astype(int)
        for k in np.unique(idx):
            mm = idx == k
            if mm.sum() >= 3: tb.append(t0[m][mm].mean()); yb.append(y0[m][mm].mean()); cb.append(c); nb.append(mm.sum())
    tb, yb, cb, wt = np.array(tb), np.array(yb), np.array(cb), np.sqrt(np.array(nb))
    i_ = np.radians(xo[3]); nu = anomaly(tb, xo[0], e, w)
    shape = (1 - 3 * np.sin(i_) ** 2 * np.sin(nu + w) ** 2) * ((1 + e * np.cos(nu)) / (1 - e * e)) ** 3
    def base_fit(S):
        r = np.empty_like(tb)
        for c in np.unique(cb):
            m = cb == c; x = tb[m] - tb[m].mean(); s_ = 1 + S * shape[m]; A = np.vstack([s_, s_ * x, s_ * x * x]).T
            r[m] = yb[m] - A @ np.linalg.lstsq(A * wt[m, None], yb[m] * wt[m], rcond=None)[0]
        return r
    r0 = base_fit(0.0); phb = np.mod((tb - xo[0]) / P + 0.5, 1) - 0.5
    print(f'\n(2) Out of eclipse ({len(tb)} 20-min bins). Periastron of the eclipse orbit at phase {php:+.4f} from the primary (conjunction A).')
    print('  mean residual with no tide term, by phase from the primary (ppt), and by sector:')
    for a_, b_ in ((-0.20, -0.14), (-0.14, -0.12), (-0.12, -0.10), (-0.10, -0.08), (-0.08, -0.06), (-0.06, -0.03), (0.03, 0.08), (0.08, 0.20), (0.3, 0.5)):
        m = (phb > a_) & (phb < b_)
        print(f'    {a_:+.2f} to {b_:+.2f}: {np.average(r0[m], weights=wt[m] ** 2) * 1e3:+.2f}')
    sec_of_bin = np.zeros(len(tb), int)
    for c in np.unique(cb): sec_of_bin[cb == c] = SECT[np.argmin([abs(np.median(tb[cb == c]) - np.median(load(s)[0])) for s in SECT])]
    m = (phb > -0.13) & (phb < -0.09)
    print('  rise at -0.13 to -0.09 by sector: ' + ', '.join(f's{s} {np.average(r0[m & (sec_of_bin == s)], weights=wt[m & (sec_of_bin == s)] ** 2) * 1e3:+.2f}' for s in SECT if (m & (sec_of_bin == s)).any()))
    Ss = np.linspace(-2e-4, 1.5e-3, 171); chi = [np.sum((base_fit(S) * wt) ** 2) for S in Ss]; Sb = Ss[int(np.argmin(chi))]
    s0 = np.sqrt(min(chi) / len(tb))
    print(f'  equilibrium-tide term on the eclipse orbit: S = {Sb:.2e} (chi2 falls by {(chi[np.argmin(np.abs(Ss))] - min(chi)) / s0 ** 2:.0f}); '
          f'residual at -0.12 to -0.10 after it {np.average(base_fit(Sb)[(phb > -0.12) & (phb < -0.10)], weights=wt[(phb > -0.12) & (phb < -0.10)] ** 2) * 1e3:+.2f} ppt')
    si3 = np.sin(i_) ** 3; M1, M2 = G['M1s3'] / si3, G['M2s3'] / si3; a = M.a_rsun(P, M1 + M2)
    S1 = ALPHA * (M2 / M1) * xo[4] ** 3 / 1.5; S2 = ALPHA * (M1 / M2) * xo[5] ** 3 / 1.5; Sexp = (1 - xo[6]) * S1 + xo[6] * S2
    print(f'  expected S {Sexp:.2e} (M1 {M1:.2f}, M2 {M2:.2f} Msun, a {a:.1f} Rsun, R1 {xo[4] * a:.2f}, R2 {xo[5] * a:.2f} Rsun); fitted / expected {Sb / Sexp:.2f}')


if __name__ == '__main__':
    main()

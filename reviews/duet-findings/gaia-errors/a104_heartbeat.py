"""A104 (TIC 353453805): what orbit the periastron brightening itself asks for.
The out-of-eclipse light (TESS-SPOC PDCSAP, sectors 41, 55, 56, 75, 76, and QLP's SAP flux in 82-83; eclipses masked; 20-min bins; a quadratic
baseline per TESS orbit fitted together with the model, as a104_eclipse_orbit.py) is fitted with
  1 + S (1 - 3 sin^2 i sin^2(nu + w)) (a/r)^3            equilibrium tide (both stars; the release's heartbeat form)
    + A_r (a/r)^2 cos(nu + w + pi/2) sin i                irradiation of the facing hemispheres (one net term)
    + B sin(nu + w) + e cos w term                        Doppler beaming, prop. to the radial velocity
with i = 81.5 deg (eclipses) and three orbits: (a) the eclipses' e and w (0.419, 11.4 deg) with periastron at
their phase; (b) Gaia DR3's SB2 e and w (0.4754, 24.06 deg) with periastron placed by Gaia's w and the observed
primary; (c) e and w free; then along the eclipses' e cos w with the beaming free, held at its physical size or zero.
Last, the amplitude spectrum of what the eclipse orbit leaves, each strong orbital harmonic fitted to all the residual,
to the part away from periastron and to each sector, and the free frequency of the line near 8 f_orb. 20-min bins
need 2 cadences, so the 10-min sectors 41 and 55 count. The tide-only fit is a104_eclipse_orbit.py's.
Needs numpy, scipy, astropy. Run from the repository root:
    python3 reviews/duet-findings/gaia-errors/a104_heartbeat.py > reviews/duet-findings/gaia-errors/a104-heartbeat-output.txt
"""
import sys, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/gaia-errors'); sys.path.insert(0, 'reviews/duet-findings/timing')
import a104_eclipse_orbit as E

P = E.P
QLP_SECT = [82, 83]
ECL = dict(e=0.4189, w=np.radians(11.4), i=np.radians(81.47), tA=None)


def nu_of(t, tA, e, w):
    return E.anomaly(t, tA, e, w)


def qlp_sap(s):
    """QLP's SAP flux for sectors with no TESS-SPOC light curve (its detrended flux removes the 1.8-d line)"""
    import ruwe_all_sectors as R
    k = f'mast/hlsp/qlp/s{s:04d}/0000/0003/5345/3805/hlsp_qlp_tess_ffi_s{s:04d}-0000000353453805_tess_v01_llc.fits'
    t, y = R.load(k, raw=True); return t, y


def bins():
    t0, y0, ch0 = E.data()
    for s in QLP_SECT:                                   # QLP SAP sectors, one baseline chunk per TESS orbit
        t, y = qlp_sap(s); gap = np.where(np.diff(t) > 0.5)[0]; edges = np.r_[0, gap + 1, len(t)]
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a > 100:
                t0 = np.r_[t0, t[a:b]]; y0 = np.r_[y0, y[a:b]]; ch0 = np.r_[ch0, np.full(b - a, ch0.max() + 1)]
        print(f'  sector {s}: {len(t)} cadences, QLP SAP flux')
    ph0 = np.mod((t0 - E.T0) / P + 0.5, 1) - 0.5
    ecl = (np.abs(ph0) < 0.025) | (np.abs(ph0 + 0.240) < 0.02)
    out = ~ecl; tb, yb, cb, nb = [], [], [], []
    for c in np.unique(ch0):
        m = out & (ch0 == c); idx = np.floor((t0[m] - t0[m].min()) / (20 / 1440)).astype(int)
        for k in np.unique(idx):
            mm = idx == k
            if mm.sum() >= 2: tb.append(t0[m][mm].mean()); yb.append(y0[m][mm].mean()); cb.append(c); nb.append(mm.sum())
    return np.array(tb), np.array(yb), np.array(cb), np.sqrt(np.array(nb))


def main():
    print(__doc__.split('\n')[0])
    tb, yb, cb, wt = bins(); i_ = ECL['i']
    tA = E.T0                   # the primary (conjunction A) is the reference for every orbit
    def shapes(e, w, tA_):
        nu = nu_of(tb, tA_, e, w); ar = (1 + e * np.cos(nu)) / (1 - e * e)
        tide = (1 - 3 * np.sin(i_) ** 2 * np.sin(nu + w) ** 2) * ar ** 3
        refl = -np.cos(nu + w + np.pi / 2) * np.sin(i_) * ar ** 2   # >0 when the conjunction-B side faces us
        beam = np.cos(nu + w) + e * np.cos(w)
        return tide, refl, beam
    def resid(lin, sh):
        tide, refl, beam = sh; mod = lin[0] * tide + lin[1] * refl + lin[2] * beam
        r = np.empty_like(tb)
        for c in np.unique(cb):
            m = cb == c; x = tb[m] - tb[m].mean(); s_ = 1 + mod[m]; A = np.vstack([s_, s_ * x, s_ * x * x]).T
            r[m] = yb[m] - A @ np.linalg.lstsq(A * wt[m, None], yb[m] * wt[m], rcond=None)[0]
        return r * wt
    def fit_orbit(e, w, tA_, terms=(1, 1, 1), fixb=None):
        sh = shapes(e, w, tA_); sh = tuple(s * k for s, k in zip(sh, terms))
        if fixb is not None:                     # beaming held at a given amplitude
            s = least_squares(lambda p: resid([p[0], p[1], fixb], sh), [4e-4, 0], x_scale=[1e-4, 1e-4])
            s.x = np.r_[s.x, fixb]; return s
        s = least_squares(lambda p: resid(p, sh), [4e-4, 0, 0], x_scale=[1e-4, 1e-4, 1e-4])
        return s
    s0 = np.sqrt(np.sum(resid([0, 0, 0], shapes(0.42, 0.2, tA)) ** 2) / len(tb))
    phb = np.mod((tb - tA) / P + 0.5, 1) - 0.5
    print(f'  {len(tb)} out-of-eclipse 20-min bins; rms with no orbit term {s0 * 1e3:.2f} ppt (weighted)')

    def report(lab, e, w, tA_, terms=(1, 1, 1), fixb=None):
        s = fit_orbit(e, w, tA_, terms, fixb); chi = np.sum(s.fun ** 2) / s0 ** 2
        r = s.fun / wt; nu0 = 0; EA = 2 * np.arctan2(np.sqrt(1 - e) * np.sin((np.pi / 2 - w) / 2), np.sqrt(1 + e) * np.cos((np.pi / 2 - w) / 2))
        php = -(EA - e * np.sin(EA)) / (2 * np.pi)
        pk = (phb > -0.12) & (phb < -0.10)
        print(f'  {lab}: e {e:.4f}, w {np.degrees(w):6.2f}, periastron at phase {php:+.4f}; S {s.x[0]:.2e}, irradiation {s.x[1]:.2e}, '
              f'beaming {s.x[2]:.2e}; chi2 {chi:.0f}; residual at -0.12 to -0.10 {np.average(r[pk], weights=wt[pk] ** 2) * 1e3:+.2f} ppt')
        return chi, s
    print('\nFixed orbits (tide + irradiation + beaming; tide only in brackets):')
    c_ecl, _ = report('eclipse orbit', ECL['e'], ECL['w'], tA)
    report('  [tide only]', ECL['e'], ECL['w'], tA, (1, 0, 0))
    c_gaia, _ = report('Gaia SB2 orbit', 0.4754, np.radians(24.06), tA)
    report('  [tide only]', 0.4754, np.radians(24.06), tA, (1, 0, 0))

    # free e, w (conjunction A held at the primary, which fixes periastron given e and w)
    best = None
    for e in np.arange(0.30, 0.66, 0.01):
        for wd in np.arange(-40, 61, 2.0):
            s = fit_orbit(e, np.radians(wd), tA); c = np.sum(s.fun ** 2) / s0 ** 2
            if best is None or c < best[0]: best = (c, e, wd)
    c, eb, wb = best
    grid = []
    for e in np.arange(eb - 0.06, eb + 0.0601, 0.005):
        for wd in np.arange(wb - 8, wb + 8.01, 0.5):
            s = fit_orbit(e, np.radians(wd), tA); grid.append((np.sum(s.fun ** 2) / s0 ** 2, e, wd))
    grid = np.array(grid); k = np.argmin(grid[:, 0]); cmin, eb, wb = grid[k]
    print(f'\nFree e and w (primary held at conjunction A): best e {eb:.3f}, w {wb:.1f} deg, chi2 {cmin:.0f}')
    for lev in (1, 4, 9):
        g = grid[grid[:, 0] - cmin < lev]
        print(f'  dchi2 < {lev}: e {g[:, 1].min():.3f}-{g[:, 1].max():.3f}, w {g[:, 2].min():.1f}-{g[:, 2].max():.1f} deg '
              f'(e cos w {np.min(g[:, 1] * np.cos(np.radians(g[:, 2]))):.3f}-{np.max(g[:, 1] * np.cos(np.radians(g[:, 2]))):.3f})')
    report('best free orbit', eb, np.radians(wb), tA)
    print(f'  eclipse orbit sits dchi2 {c_ecl - cmin:+.0f} above the best, Gaia\'s {c_gaia - cmin:+.0f}')
    # the light curve's own e cos w is the eclipses' 0.4105; along that line
    print('\nAlong the eclipses\' e cos w = 0.4105 (e sin w free):')
    for esw in (0.0, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.1938, 0.25):
        e = np.hypot(0.4105, esw); w = np.arctan2(esw, 0.4105); s = fit_orbit(e, w, tA)
        print(f'  e sin w {esw:.3f} (e {e:.3f}, w {np.degrees(w):5.1f}): chi2 {np.sum(s.fun ** 2) / s0 ** 2 - cmin:+.1f}, S {s.x[0]:.2e}')
    # beaming the stars can give: B ~ 1.6 per star in the TESS band near 9,000 K, light shares from the eclipse fit
    # (L2 0.15), Gaia's K1, K2 / sin i; the stars move in opposite directions, so the net is the difference
    si = np.sin(i_); K1, K2 = 86.601 / si, 75.639 / si; L2 = 0.154
    Bphys = 1.6 * ((1 - L2) * K1 - L2 * K2) / 299792.458
    print(f'\nPhysical beaming about {Bphys:.1e} (B 1.6; up to {2 * Bphys:.1e} for B 3.2); the free fits above take 1.5e-3 or more, '
          f'so the free term absorbs something else (spots, the baseline). Same line with beaming held at +-{Bphys:.1e}, 0 and none of irradiation:')
    rows = []
    for lab, fb, terms in (('beaming +phys', Bphys, (1, 1, 1)), ('beaming -phys', -Bphys, (1, 1, 1)), ('no beaming', 0.0, (1, 1, 1)),
                           ('tide only', 0.0, (1, 0, 1))):
        cs = []
        for esw in (0.0, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.1938):
            e = np.hypot(0.4105, esw); w = np.arctan2(esw, 0.4105); s = fit_orbit(e, w, tA, terms, fixb=fb)
            cs.append((esw, np.sum(s.fun ** 2) / s0 ** 2, s.x[0]))
        c0 = min(c for _, c, _ in cs)
        print(f'  {lab:14s}: ' + ', '.join(f'{a:.2f}: {c - c0:+.0f}' for a, c, _ in cs) + f'  (S at 0.06: {cs[2][2]:.2e}; Gaia minus best {cs[-1][1] - c0:+.0f})')
    print('\nThe eclipse orbit with physical beaming:')
    report('eclipse orbit, beaming +phys', ECL['e'], ECL['w'], tA, fixb=Bphys)
    report('eclipse orbit, beaming -phys', ECL['e'], ECL['w'], tA, fixb=-Bphys)
    # tidally excited oscillations sit at exact orbital harmonics: amplitude spectrum of what the eclipse orbit leaves
    from astropy.timeseries import LombScargle
    r = fit_orbit(ECL['e'], ECL['w'], tA, fixb=Bphys).fun / wt
    f = np.arange(0.15, 6.0, 0.0005); pw = LombScargle(tb, r, normalization='psd').power(f)
    amp = np.sqrt(4 * pw / len(tb)) * 1e3; forb = 1 / P
    print(f'\nResidual amplitude spectrum, 0.15-6 c/d (ppt; orbital frequency {forb:.5f} c/d):')
    bg = np.median(amp); print(f'  median amplitude {bg:.3f} ppt; strongest peaks:')
    from scipy.signal import find_peaks
    pk, _ = find_peaks(amp, distance=40); top = pk[np.argsort(amp[pk])[::-1][:8]]
    for k in sorted(top, key=lambda k: -amp[k]):
        n = f[k] / forb
        print(f'    {f[k]:.4f} c/d  {amp[k]:.3f} ppt  ({amp[k] / bg:.1f} x median)  f/f_orb {n:.2f}{"  harmonic" if abs(n - round(n)) < 0.05 else ""}')
    hs = []
    for n in range(3, 80):
        m = np.abs(f - n * forb) < 0.003; hs.append((n, amp[m].max()))
    hs = sorted(hs, key=lambda x: -x[1])[:5]
    print('  largest at exact harmonics (n f_orb +- 0.003 c/d): ' + ', '.join(f'n={n} {a:.3f} ppt ({a / bg:.1f} x)' for n, a in hs))
    # a pulse left at periastron also puts power at every harmonic; a tidally excited oscillation runs all orbit long.
    # fit each strong harmonic to the residual away from periastron only, and by sector
    php = -0.0988; dphi = np.mod((tb - tA) / P - php + 0.5, 1) - 0.5
    sec = np.zeros(len(tb), int)
    for s_ in E.SECT + QLP_SECT:
        tt = E.load(s_)[0] if s_ in E.SECT else qlp_sap(s_)[0]; sec[(tb >= tt.min()) & (tb <= tt.max())] = s_
    def harm(n, m):
        A = np.vstack([np.cos(2 * np.pi * n * tb[m] / P), np.sin(2 * np.pi * n * tb[m] / P), np.ones(m.sum())]).T
        c, *_ = np.linalg.lstsq(A, r[m], rcond=None); res_ = r[m] - A @ c
        cov = np.linalg.inv(A.T @ A) * np.var(res_); a = np.hypot(c[0], c[1])
        return a * 1e3, np.sqrt((c[0] ** 2 * cov[0, 0] + c[1] ** 2 * cov[1, 1]) / a ** 2) * 1e3, np.degrees(np.arctan2(c[1], c[0])) % 360
    print('  harmonics fitted to all the residual / away from periastron (|phase - periastron| > 0.1) / by sector (ppt, phase deg):')
    for n in (3, 4, 5, 6, 7, 8, 9, 12):
        a_all = harm(n, np.ones(len(tb), bool)); a_far = harm(n, np.abs(dphi) > 0.1)
        bys = ', '.join(f's{s_} {harm(n, sec == s_)[0]:.2f}/{harm(n, sec == s_)[2]:.0f}' for s_ in E.SECT + QLP_SECT if (sec == s_).sum() > 100)
        print(f'    n={n:2d}: all {a_all[0]:.3f} ± {a_all[1]:.3f} at {a_all[2]:.0f}; far {a_far[0]:.3f} ± {a_far[1]:.3f} at {a_far[2]:.0f}; {bys}')
    # the frequency of the strongest far-from-periastron term, free: does it sit on 8 f_orb?
    m = np.abs(dphi) > 0.1; best = None
    for fq in np.arange(8 * forb - 0.002, 8 * forb + 0.002, 2e-6):
        A = np.vstack([np.cos(2 * np.pi * fq * tb[m]), np.sin(2 * np.pi * fq * tb[m]), np.ones(m.sum())]).T
        c, rr, *_ = np.linalg.lstsq(A, r[m], rcond=None); ch = np.sum((r[m] - A @ c) ** 2)
        if best is None or ch < best[0]: best = (ch, fq)
    ch0, fb = best; sig2 = ch0 / (m.sum() - 3); fs = np.arange(fb - 3e-4, fb + 3e-4, 1e-6); cs = []
    for fq in fs:
        A = np.vstack([np.cos(2 * np.pi * fq * tb[m]), np.sin(2 * np.pi * fq * tb[m]), np.ones(m.sum())]).T
        c, *_ = np.linalg.lstsq(A, r[m], rcond=None); cs.append(np.sum((r[m] - A @ c) ** 2) / sig2)
    cs = np.array(cs); ok = fs[cs - cs.min() < 1]
    print(f'  free frequency near 8 f_orb (away from periastron): {fb:.6f} c/d (1-sigma {ok.min():.6f}-{ok.max():.6f}); '
          f'8 f_orb = {8 * forb:.6f}; ratio {fb / forb:.4f}; data span {np.ptp(tb[m]):.0f} d over sectors {sorted(set(sec[sec > 0]))}')


if __name__ == '__main__':
    main()

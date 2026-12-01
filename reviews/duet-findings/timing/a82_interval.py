"""A82 (TIC 317250623, 19.605 d, Gaia e 0.186, omega 36 deg): the primary-to-secondary interval in every TESS
sector on MAST's public bucket, what it does to e cos w and omega, what a third body would need to drive it, and
whether the eclipse depths change (a non-coplanar third body tilts the orbit). Timing machinery of
ruwe_all_sectors.py (one product per sector, the best available); depths are box depths of the flattened light at
each eclipse's centre over half its duration, per sector. Needs numpy, pandas, astropy. Run from the repository root;
prints to timing/a82-interval-output.txt and writes timing/a82-sectors.csv."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R

TIC, P0, E, W = 317250623, 19.605278, 0.186, np.radians(36.0)
L = []


def say(s=''):
    L.append(s); print(s, flush=True)


def wfit(x, y, e, deg):
    A = np.vander(x, deg + 1, increasing=True); w = 1 / e ** 2
    C = np.linalg.inv(A.T @ (A * w[:, None])); c = C @ (A.T @ (w * y)); chi = float(np.sum(w * (y - A @ c) ** 2))
    return c, np.sqrt(np.diag(C)), chi


def main():
    say(__doc__.split('\n')[0])
    ev, eph = R.run('A82', TIC, P0, sec_min=30, durs=(0.1, 0.15, 0.22, 0.3))
    P, t0, D, g2 = eph['P'], eph['t0'], eph['D'], eph['sec_phase']
    say(f"ephemeris P {P:.7f} d, primary T0 {t0:.5f} BTJD, box duration {D * 24:.1f} h, secondary at phase {g2:.4f} (S/N {eph['sec_snr']:.0f})")
    sm = R.sector_means(ev)
    pr = sm[sm.kind == 'pri'].set_index('sector'); se = sm[sm.kind == 'sec'].set_index('sector')
    # depths per sector from the best product
    lcs = {}
    for k in R.keys(TIC):
        s, p = R.sector(k), R.product(k)
        if s not in lcs or ['spoc', 'tess-spoc', 'qlp'].index(p) < ['spoc', 'tess-spoc', 'qlp'].index(lcs[s][0]):
            lcs[s] = (p, k)
    rows = []
    for s in sorted(lcs):
        p, k = lcs[s]; r = R.load(k)
        if r is None: continue
        t, f = r; y = R.flatten(t, f, P, t0, 2.2 * D)
        out = {}
        for kind, off in (('pri', 0.0), ('sec', g2)):
            oc = (pr if kind == 'pri' else se)
            shift = (oc.loc[s, 'oc_min'] / 1440) if s in oc.index else 0.0
            ph = (((t - t0 - shift) / P - off) + 0.5) % 1 - 0.5
            inn = np.abs(ph) * P < 0.25 * D; ring = (np.abs(ph) * P > 0.9 * D) & (np.abs(ph) * P < 1.6 * D)
            out[kind] = (np.mean(y[ring]) - np.mean(y[inn]), np.std(y[ring]) / np.sqrt(max(inn.sum(), 1))) if inn.sum() > 5 and ring.sum() > 10 else (np.nan, np.nan)
        rows.append(dict(sector=s, product=p, btjd=np.median(t), pri_depth_ppt=out['pri'][0] * 1e3, pri_depth_err=out['pri'][1] * 1e3,
                         sec_depth_ppt=out['sec'][0] * 1e3, sec_depth_err=out['sec'][1] * 1e3,
                         pri_oc_min=pr.oc_min.get(s, np.nan), pri_err_min=pr.err_min.get(s, np.nan),
                         sec_oc_min=se.oc_min.get(s, np.nan), sec_err_min=se.err_min.get(s, np.nan)))
    d = pd.DataFrame(rows); d['year'] = 2000 + (d.btjd + 2457000 - 2451544.5) / 365.25
    d.round(4).to_csv('reviews/duet-findings/timing/a82-sectors.csv', index=False)
    say('\nsector  year     primary O-C (min)   secondary O-C     interval shift    primary depth    secondary depth (ppt)')
    for _, r in d.iterrows():
        iv = r.sec_oc_min - r.pri_oc_min; ie = np.hypot(r.sec_err_min, r.pri_err_min)
        say(f"  s{int(r.sector):<3d} {r.year:7.2f}  {r.pri_oc_min:+8.2f} ± {r.pri_err_min:4.2f}   {r.sec_oc_min:+8.2f} ± {r.sec_err_min:4.2f}   "
            f"{iv:+8.2f} ± {ie:4.2f}   {r.pri_depth_ppt:7.1f} ± {r.pri_depth_err:4.1f}   {r.sec_depth_ppt:7.1f} ± {r.sec_depth_err:4.1f}  ({r['product']})")
    b = d.dropna(subset=['pri_oc_min', 'sec_oc_min']).copy()
    x = b.year.values - 2022; iv = (b.sec_oc_min - b.pri_oc_min).values; ie = np.hypot(b.sec_err_min, b.pri_err_min).values
    say(f'\nInterval (secondary minus primary O-C), {len(b)} sectors with both eclipses, {np.ptp(b.year):.2f} yr:')
    for deg in (1, 2):
        c, ce, chi = wfit(x, iv, ie, deg)
        say(f"  degree {deg}: slope at 2022 {c[1]:+.2f} ± {ce[1]:.2f} min/yr" + (f", curvature {2 * c[2]:+.2f} ± {2 * ce[2]:.2f} min/yr^2" if deg == 2 else '') +
            f"; chi2 {chi:.1f} for {len(x) - deg - 1}" + (f" (slope error scaled by the scatter: ± {ce[1] * np.sqrt(chi / (len(x) - 2)):.2f})" if deg == 1 else ''))
    c1, ce1, _ = wfit(x, iv, ie, 1)
    # interval: T2 - T1 = P/2 + (2P/pi) e cos w (first order): d/dt = -(2P/pi) e sin w dw/dt. Fix Gaia's w to the eclipse
    # convention by the sign of e cos w from the secondary phase
    ecw = (g2 - 0.5) * np.pi / 2; w = W if np.sign(np.cos(W)) == np.sign(ecw) else W + np.pi
    k = (2 * P / np.pi) * 1440 * E * np.sin(w)          # min per radian of omega
    wdot = -c1[1] / k; wdot_e = ce1[1] / abs(k)
    say(f"  e cos w from the secondary phase {ecw:+.4f} (Gaia {E * np.cos(W):+.4f}); with Gaia's e sin w {E * np.sin(w):+.3f}, "
        f"d(omega)/dt = {np.degrees(wdot):+.3f} ± {np.degrees(wdot_e):.3f} deg/yr (apsidal period {360 / abs(np.degrees(wdot)):.0f} yr); "
        f"relativity plus tides give -0.095 min/yr (timing/apsidal-forecast.csv), {abs(c1[1] / 0.095):.0f} times less")
    say(f"  the change of e cos w over the TESS span: {c1[1] * np.ptp(b.year) / ((2 * P / np.pi) * 1440):+.4f}")
    # a third body driving it (coplanar, quadrupole): U = (4/3) (Pout^2 / P) (M123 / m3) (1 - eout^2)^1.5 / sqrt(1 - e^2)
    U = 2 * np.pi / abs(wdot) * 365.25
    say('  coplanar third body making that rate (quadrupole order), outer period for m3/(m1+m2+m3) and e_out:')
    for q in (0.1, 0.2, 0.33, 0.5):
        for eo in (0.0, 0.5):
            Po = np.sqrt(0.75 * U * P * q * np.sqrt(1 - E ** 2) / (1 - eo ** 2) ** 1.5)
            say(f"    m3 fraction {q:.2f}, e_out {eo:.1f}: P_out {Po:6.0f} d ({Po / 365.25:4.1f} yr)")
    # light travel: the mean of the two eclipses' O-C
    mo = 0.5 * (b.pri_oc_min + b.sec_oc_min).values; me = 0.5 * ie
    for deg in (1, 2):
        c, ce, chi = wfit(x, mo, me, deg)
        say(f"  mean of the two eclipses' O-C, degree {deg}: " + ', '.join(f'{v:+.2f} ± {u:.2f}' for v, u in zip(c, ce)) + f"; chi2 {chi:.1f} for {len(x) - deg - 1}")
    say(f"  mean O-C by sector (min): " + ', '.join(f's{int(s)} {v:+.2f}' for s, v in zip(b.sector, mo)))
    # primaries alone scatter by minutes between sectors: a circular light-travel orbit in both eclipses' times,
    # each eclipse with its own linear ephemeris, the secondary's period free (that is the interval drift)
    from scipy.optimize import least_squares
    q = ev[ev.best].copy()
    q = q[np.abs(q.oc_min - q.groupby(['sector', 'kind']).oc_min.transform('median')) < 5 * q.groupby(['sector', 'kind']).err_min.transform('median').clip(lower=0.3)]
    tt = q.btjd.values; oc = q.oc_min.values; er = q.err_min.values; isec = (q.kind == 'sec').values; yr = (tt - 2700) / 365.25
    def model(p, Po):
        lt = p[0] * np.sin(2 * np.pi * (tt - 2700) / Po) + p[1] * np.cos(2 * np.pi * (tt - 2700) / Po)
        return lt + np.where(isec, p[2] + p[3] * yr + p[6] * yr ** 2, p[4] + p[5] * yr)
    def fitP(Po, jit=0.0):
        r = least_squares(lambda p: (oc - model(p, Po)) / np.hypot(er, jit), np.zeros(7)); return r
    base = least_squares(lambda p: (oc - np.where(isec, p[0] + p[1] * yr + p[4] * yr ** 2, p[2] + p[3] * yr)) / er, np.zeros(5))
    say(f"\n{len(q)} individual eclipse times ({(~isec).sum()} primaries, {isec.sum()} secondaries). No light travel: chi2 {np.sum(base.fun ** 2):.0f} for {len(q) - 5}")
    grid = np.exp(np.linspace(np.log(150), np.log(6000), 1200)); ch = np.array([np.sum(fitP(Po).fun ** 2) for Po in grid])
    i = int(np.argmin(ch)); Pb = grid[i]; r = fitP(Pb); A = np.hypot(r.x[0], r.x[1])
    say(f"  circular light travel, best P_out {Pb:.0f} d, semi-amplitude {A:.2f} min (a sin i {A * 60 * 299792.458 / 1.495979e8:.2f} au), chi2 {ch[i]:.0f} for {len(q) - 7}")
    loc = [(g, c) for g, c in zip(grid, ch) if c < ch[i] * 1.25]
    say('  other minima within 25% of the best chi2: ' + ', '.join(f'{g:.0f} d ({c:.0f})' for g, c in zip(grid[1:-1], ch[1:-1])
        if c < ch[i] * 1.25 and c <= ch[list(grid).index(g) - 1] and c <= ch[list(grid).index(g) + 1]))
    lo, hi = 0.0, 20.0
    for _ in range(50):
        jit = 0.5 * (lo + hi); lo, hi = (jit, hi) if np.sum(fitP(Pb, jit).fun ** 2) > len(q) - 7 else (lo, jit)
    b2 = least_squares(lambda p: (oc - np.where(isec, p[0] + p[1] * yr + p[4] * yr ** 2, p[2] + p[3] * yr)) / np.hypot(er, jit), np.zeros(5))
    chj = np.array([np.sum(fitP(Po, jit).fun ** 2) for Po in grid]); ok = grid[chj - chj.min() < 4]
    say(f"  with a {jit:.2f}-min scatter term (reduced chi2 1 for the light-travel fit): no light travel chi2 {np.sum(b2.fun ** 2):.1f}, "
        f"light travel {chj.min():.1f} (2 more parameters and the period searched); P_out within dchi2 4: {ok.min():.0f}-{ok.max():.0f} d"
        + (' (not one range)' if np.any(np.diff(np.where(chj - chj.min() < 4)[0]) > 1) else ''))
    for Po in (365.25, 730.5):
        say(f"  at P_out {Po:.0f} d (TESS year aliases): chi2 {np.sum(fitP(Po).fun ** 2):.0f}")
    # depths
    for kind in ('pri', 'sec'):
        dd = d.dropna(subset=[f'{kind}_depth_ppt']); dd = dd[dd[f'{kind}_depth_err'] > 0]
        c, ce, chi = wfit(dd.year.values - 2022, dd[f'{kind}_depth_ppt'].values, dd[f'{kind}_depth_err'].values, 1)
        say(f"  {kind} depth: {c[0]:.1f} ppt at 2022, slope {c[1]:+.2f} ± {ce[1]:.2f} ppt/yr; chi2 {chi:.1f} for {len(dd) - 2} "
            f"(products differ in dilution; same-product pairs below)")
    for p in sorted(d['product'].unique()):
        dd = d[d['product'] == p]
        if len(dd) > 1:
            say(f"    {p}: " + ', '.join(f"s{int(r.sector)} {r.pri_depth_ppt:.1f}/{r.sec_depth_ppt:.1f}" for _, r in dd.iterrows()))
    g = pd.read_csv('reviews/duet-findings/gaia-errors/fable51-nss-appointments.csv'); a = g[g.review_id == 'A82'].iloc[0]
    say(f"Gaia DR3 SB2 ({int(a.source_id)}): P {a.period:.4f} ± {a.period_error:.4f} d, goodness of fit {a.goodness_of_fit:.2f}, "
        f"worse than {(g.goodness_of_fit < a.goodness_of_fit).mean() * 100:.0f}% of the {g.goodness_of_fit.notna().sum()} appointment orbits in fable51-nss-appointments.csv")
    open('reviews/duet-findings/timing/a82-interval-output.txt', 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()

"""R1533 (TIC 160134482, P = 0.673651 d, 4,200 K dwarfs, flat-bottomed 148 ppt primary, 47 ppt secondary): do both
eclipses move together across 2019-2025, and what can a third star's light travel do with the times?
Run from the repository root:  python3 reviews/duet-findings/timing/r1533_timing.py
Print goes to timing/r1533-timing-output.txt; event times to timing/r1533-events.csv.

Data: every SPOC, TESS-SPOC and QLP light curve on MAST's public bucket (sectors 12, 39, 66, 91-93; ruwe_all_sectors's
fetcher and cache). Two independent timings per sector and eclipse:
 (1) per event: an empirical template (SPOC 2-min fold of sector 66, primary and secondary separately) integrated over
     each product's cadence, fitted for a time shift, depth scale and linear baseline; errors from the chi-square
     curvature scaled by the event's residuals; sector means weighted, error floored at the scatter of the mean;
 (2) per sector: one cadence-integrated trapezoid (shift, depth, T14, ingress) fitted to all events at once, after
     a linear baseline per event; no template.
Then, on (1) with the best product per sector and a 0.5 min floor: line, parabola and circular light-travel orbits
(outer period grid, amplitude and phase solved linearly), the smallest tertiary mass each allows for a 1.32 Msun pair
(two 0.66 Msun stars, TIC mass), and forecasts for TESS sectors 115-116 (2027; tess-point). Needs numpy, pandas, SciPy,
astropy, tess-point. Network on first run."""
import os, sys, io, contextlib
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
from tess_stars2px import tess_stars2px_function_entry as T2P
HERE = os.path.dirname(os.path.abspath(__file__))
TIC, RA, DEC, P, T0 = 160134482, 261.757992, -30.936014, 0.673651, 3116.223446
out = io.StringIO()
def pr(*a):
    print(*a); print(*a, file=out)

D = {}
for k in R.keys(TIC):
    d = R.load(k)
    if d is None: continue
    prod = 'spoc' if 'tess/public' in k else ('tess-spoc' if 'tess-spoc' in k else 'qlp')
    t, f = d; D[(R.sector(k), prod)] = (t, f / np.nanmedian(f))

t, f = D[(66, 'spoc')]; ph = ((t - T0) / P) % 1
def template(c):
    p = ((ph - c + 0.5) % 1) - 0.5; m = np.abs(p) < 0.12
    b = np.arange(-0.12, 0.1201, 0.002); i = np.digitize(p[m], b)
    y = np.array([np.median(f[m][i == j]) for j in range(1, len(b))]); x = (b[1:] + b[:-1]) / 2
    return x, y / np.median(y[np.abs(x) > 0.09])
TP = {0.0: template(0.0), 0.5: template(0.5)}
def model(dt, c, cad):
    x, y = TP[c]
    return np.mean([np.interp((dt + s) / P, x, y) for s in np.linspace(-cad / 2, cad / 2, 7)], axis=0)
def fitev(tt, ff, tc, c, cad, sh):
    mod = model(tt - tc - sh, c, cad); X = np.vstack([mod - 1, np.ones_like(mod), tt - tc]).T
    co = np.linalg.lstsq(X, ff, rcond=None)[0]; return np.sum((ff - X @ co) ** 2), co[0]

rows = []
for (s, prod), (t, f) in sorted(D.items()):
    cad = np.median(np.diff(t))
    for n in range(int(np.floor((t.min() - T0) / P)), int(np.ceil((t.max() - T0) / P)) + 1):
        for c in (0.0, 0.5):
            tc = T0 + (n + c) * P; m = np.abs(t - tc) < 0.08
            if m.sum() < max(5, 0.06 / cad) or np.sum(np.abs(t[m] - tc) < 0.02) < 1: continue
            tt, ff = t[m], f[m]
            g = [(fitev(tt, ff, tc, c, cad, sh), sh) for sh in np.arange(-0.03, 0.03, 0.0002)]
            (chi, sc), sh = min(g, key=lambda q: q[0][0]); s2 = chi / (m.sum() - 4)
            cm, cp = fitev(tt, ff, tc, c, cad, sh - 4e-4)[0], fitev(tt, ff, tc, c, cad, sh + 4e-4)[0]
            curv = (cm + cp - 2 * chi) / 4e-4 ** 2 / s2
            if curv > 0 and 0.5 < sc < 1.5 and abs(sh) < 0.029:
                rows.append(dict(sector=s, product=prod, cycle=n, eclipse='pri' if c == 0 else 'sec', btjd=round(tc + sh, 6),
                                 oc_min=round(sh * 1440, 3), err_min=round(np.sqrt(2 / curv) * 1440, 3), depth_scale=round(sc, 3)))
ev = pd.DataFrame(rows); ev.to_csv(os.path.join(HERE, 'r1533-events.csv'), index=False)
pr(f"R1533 TIC {TIC}: O - C against P = {P} d, T0 = BTJD {T0} (sector 66 SPOC primary)")
pr("(1) template per event, sector means (min):")
S = []
for (s, prod, e), d in ev.groupby(['sector', 'product', 'eclipse']):
    d = d[d.err_min < 5]; w = 1 / np.maximum(d.err_min, 0.3) ** 2
    m = np.sum(w * d.oc_min) / w.sum(); er = max(1 / np.sqrt(w.sum()), d.oc_min.std() / np.sqrt(len(d)))
    S.append(dict(sector=s, product=prod, eclipse=e, n=len(d), btjd=d.btjd.mean(), E=(d.cycle + (e == 'sec') * 0.5).mean(), oc=m, err=er))
S = pd.DataFrame(S)
pr(S.pivot_table(index=['sector', 'product'], columns='eclipse', values=['oc', 'err', 'n']).round(2).to_string())

def trap(x, dep, T14, T12):
    h = T14 / 2; return 1 - dep * np.clip((h - np.abs(x)) / min(T12, h), 0, 1)
pr("(2) one trapezoid per sector and eclipse, no template (min):")
for (s, prod), (t, f) in sorted(D.items()):
    cad = np.median(np.diff(t)); sub = (np.arange(9) - 4) / 9 * cad; line = f"  s{s} {prod:9s}"
    for c in (0.0, 0.5):
        q = ((t - T0) / P - c + 0.5) % 1 - 0.5; m = np.abs(q) < 0.1; x = q[m] * P; y = f[m].copy()
        n = np.round((t[m] - T0) / P - c)
        for e in np.unique(n):
            k = n == e; o = k & (np.abs(x) > 0.035)
            y[k] = y[k] / np.polyval(np.polyfit(x[o], y[o], 1 if o.sum() > 3 else 0), x[k]) if o.sum() >= 2 else np.nan
        g = np.isfinite(y); x, y = x[g], y[g]
        r = least_squares(lambda p: np.mean([trap(x + b - p[0], *p[1:]) for b in sub], axis=0) - y,
                          [0, 0.15 if c == 0 else 0.05, 0.044, 0.008], bounds=([-0.02, 0, 0.02, 0.001], [0.02, 0.5, 0.08, 0.04]))
        cov = np.linalg.inv(r.jac.T @ r.jac) * np.sum(r.fun ** 2) / (len(y) - 4)
        line += f"  {'pri' if c == 0 else 'sec'} {r.x[0] * 1440:+6.2f} +- {np.sqrt(cov[0, 0]) * 1440:.2f} (T14 {r.x[2] * 24:.2f} h)"
    pr(line)

best = {12: 'tess-spoc', 39: 'tess-spoc', 66: 'spoc', 91: 'qlp', 92: 'qlp', 93: 'qlp'}
B = S[[best[s] == p for s, p in zip(S.sector, S['product'])]].copy()
dif = B.pivot(index='sector', columns='eclipse', values='oc'); de = B.pivot(index='sector', columns='eclipse', values='err')
dd = dif.sec - dif.pri; ee = np.hypot(de.sec, de.pri)
pr(f"secondary minus primary, best product per sector (min): {dd.round(2).to_dict()}; chi2 about zero {np.sum((dd / np.hypot(ee, 0.5)) ** 2):.1f} for {len(dd)}"
   f"; about their mean {np.sum(((dd - dd.mean()) / np.hypot(ee, 0.5)) ** 2):.1f} for {len(dd) - 1}")
pr(f"common motion (mean of the two) range {(dif.mean(axis=1).max() - dif.mean(axis=1).min()):.1f} min")

ev2 = ev[np.array([best[s] == p for s, p in zip(ev.sector, ev['product'])]) & (ev.err_min < 5).values]
G = []
for s, d in ev2.groupby('sector'):
    w = 1 / np.maximum(d.err_min, 0.3) ** 2; m = np.sum(w * d.oc_min) / w.sum()
    G.append((s, d.btjd.mean(), (d.cycle + (d.eclipse == 'sec') * 0.5).mean(), m, np.hypot(max(1 / np.sqrt(w.sum()), d.oc_min.std() / np.sqrt(len(d))), 0.5)))
G = pd.DataFrame(G, columns=['sector', 't', 'E', 'oc', 'err'])
def lsq(X, y, e):
    c = np.linalg.lstsq(X / e[:, None], y / e, rcond=None)[0]; return c, np.sum(((y - X @ c) / e) ** 2)
y, e, E, tt = G.oc.values, G.err.values, G.E.values, G.t.values
c1, ch1 = lsq(np.vstack([np.ones_like(E), E]).T, y, e)
c2, ch2 = lsq(np.vstack([np.ones_like(E), E, E ** 2]).T, y, e)
pr(f"both eclipses, sector means (0.5 min floor): line chi2 {ch1:.0f} for {len(y) - 2}; parabola chi2 {ch2:.1f} for {len(y) - 3}, "
   f"dP/dt = {2 * c2[2] / 1440 / P:.2e} d/d ({2 * c2[2] / 1440 / P * 86400 * 365.25:+.2f} s per year)")
rng = np.random.default_rng(1); bs = []
for _ in range(2000):
    pick = rng.choice(G.sector.values, len(G))
    if len(set(pick)) < 4: continue
    d = pd.concat([ev2[ev2.sector == s] for s in pick]); EE = d.cycle + (d.eclipse == 'sec') * 0.5
    bs.append(2 * np.polyfit(EE, d.oc_min, 2, w=1 / np.maximum(d.err_min, 0.3))[0] / 1440 / P * 86400 * 365.25)
pr(f"  sector bootstrap: {np.median(bs):+.2f} s per year (68%: {np.percentile(bs, 16):+.2f} to {np.percentile(bs, 84):+.2f})")

tess = T2P(TIC, RA, DEC); later = sorted(set(int(s) for s in tess[3] if s > 110))
pr(f"tess-point sectors after 110: {later}")
tf = np.array([4500.0, 4560.0])   # sectors 115-116, about March-April 2027 (BTJD)
yr, cau = 365.25, 60 / 499.005; M12 = 1.32; m3g = np.linspace(0.01, 20, 20000)
grid = []
for Po in np.concatenate([np.arange(0.3, 3, 0.002), np.arange(3, 30, 0.02)]):
    w = 2 * np.pi / (Po * yr); X = np.vstack([np.ones_like(E), E, np.sin(w * tt), np.cos(w * tt)]).T
    c, ch = lsq(X, y, e); A = np.hypot(c[2], c[3]); fm = (A * cau) ** 3 / Po ** 2
    Ef = (tf - T0) / P; fc = c[0] + c[1] * Ef + c[2] * np.sin(w * tf) + c[3] * np.cos(w * tf)
    grid.append((Po, ch, A, A * cau, m3g[np.argmin(np.abs(m3g ** 3 / (M12 + m3g) ** 2 - fm))], fc.min(), fc.max()))
Gr = pd.DataFrame(grid, columns=['Pout_yr', 'chi2', 'A_min', 'a12sini_au', 'm3min', 'f_lo', 'f_hi'])
pr(f"circular light-travel orbits (5 parameters, 6 sector means): best chi2 {Gr.chi2.min():.2f}; with chi2 < 4:")
for lo, hi in ((0.3, 1), (1, 2), (2, 3), (3, 6), (6, 10), (10, 17), (17, 30)):
    q = Gr[(Gr.Pout_yr >= lo) & (Gr.Pout_yr < hi) & (Gr.chi2 < 4)]
    if len(q): pr(f"  P_out {lo:>4}-{hi:<3} yr: A {q.A_min.min():5.1f}-{q.A_min.max():5.1f} min, a12 sin i {q.a12sini_au.min():.2f}-{q.a12sini_au.max():.2f} au, "
                  f"m3 >= {q.m3min.min():.2f}-{q.m3min.max():.2f} Msun; 2027 O - C {q.f_lo.min():+.0f} to {q.f_hi.max():+.0f} min")
q = Gr[Gr.chi2 < 4]
pr(f"  smallest amplitude {q.A_min.min():.1f} min (a12 sin i {q.a12sini_au.min():.2f} au); smallest tertiary {q.m3min.min():.2f} Msun (at P_out {q.loc[q.m3min.idxmin(), 'Pout_yr']:.1f} yr)")
Ef = (tf - T0) / P
pr(f"parabola forecast for 2027 (BTJD 4500-4560): {np.polyval(c2[::-1], Ef).round(1).tolist()} min")
open(os.path.join(HERE, 'r1533-timing-output.txt'), 'w').write(out.getvalue())
q = Gr[(Gr.chi2 < 4) & (Gr.m3min <= 0.66)]
pr(f"tertiary no heavier than one of the pair's 0.66 Msun stars (a heavier main-sequence star would outshine them and "
   f"warm the 3,900-4,200 K colour): P_out {q.Pout_yr.min():.1f}-{q.Pout_yr.max():.1f} yr, 2027 O - C {q.f_lo.min():+.0f} to {q.f_hi.max():+.0f} min")
open(os.path.join(HERE, 'r1533-timing-output.txt'), 'w').write(out.getvalue())

# Sector 12's clock on camera 1 (R1533's camera): other accepted eclipsers there, P < 8 d, depth > 20 ppt, Tmag < 13.5,
# with two or more later sectors; symmetric-fold primary time per sector, sector 12 against a line through the rest.
pr("sector-12 clock check, camera 1 (fold symmetry, min; residual of s12 about the line through later sectors):")
tab = pd.read_csv('catalogue/systems-table.csv')
for c in ('eclipse_period_d', 'primary_depth_ppt', 'tess_mag', 'ra_deg', 'dec_deg'): tab[c] = pd.to_numeric(tab[c], errors='coerce')
tab = tab[(tab.eclipse_period_d < 8) & (tab.primary_depth_ppt > 20) & (tab.tess_mag < 13.5) & (tab.row_id != 'R1533')]
def fold_min(tt, ff, Tc, Pp):
    bb = None
    for d in np.arange(-0.03, 0.03, 0.0003):
        p = ((tt - Tc - d) / Pp + 0.5) % 1 - 0.5; m = np.abs(p) < 0.06
        if m.sum() < 6: continue
        o = np.argsort(p[m]); pp, fq = p[m][o], ff[m][o]; cc = np.mean((fq - np.interp(-pp, pp, fq)) ** 2)
        if bb is None or cc < bb[0]: bb = (cc, d)
    return None if bb is None else Tc + bb[1]
for _, x in tab.iterrows():
    r = T2P(int(x.tic), x.ra_deg, x.dec_deg); ss = set(zip((int(a) for a in r[3]), (int(b) for b in r[4])))
    if (12, 1) not in ss or len(ss) < 3: continue
    Dx = {}
    for k in R.keys(int(x.tic)):
        if R.sector(k) >= 100: continue
        d = R.load(k)
        if d is not None: Dx.setdefault(R.sector(k), d)
    if 12 not in Dx or len(Dx) < 3: continue
    Pp = x.eclipse_period_d; tt, ff = Dx[max(Dx)]; ff = ff / np.nanmedian(ff); Tr = fold_min(tt, ff, tt[np.nanargmin(ff)], Pp)
    oc = {}
    for s, (tt, ff) in Dx.items():
        n = np.round((np.median(tt) - Tr) / Pp); Tm = fold_min(tt, ff / np.nanmedian(ff), Tr + n * Pp, Pp)
        if Tm is not None: oc[s] = (n, (Tm - Tr - n * Pp) * 1440)
    ns = sorted(oc); Ex = np.array([oc[s][0] for s in ns]); yx = np.array([oc[s][1] for s in ns]); o = [i for i, s in enumerate(ns) if s != 12]
    if 12 in ns and len(o) >= 2:
        pr(f"  {x.row_id} ({Pp:.3f} d, sectors {ns}): {yx[ns.index(12)] - np.polyval(np.polyfit(Ex[o], yx[o], 1), Ex[ns.index(12)]):+.1f}")
open(os.path.join(HERE, 'r1533-timing-output.txt'), 'w').write(out.getvalue())

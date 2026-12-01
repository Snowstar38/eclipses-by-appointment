"""Both eclipses of R1125, R364 and R269 retimed with a template from each star's own finest light curve, integrated
over each product's cadence (the method of r1533_timing.py), and a template-free check: the time that makes each
sector's eclipse fold most symmetric. Sector means of primaries and secondaries, their difference (a third star moves
both alike; spots and apsidal motion move them apart), and for R1125, light-travel orbits on the sector means.
Run from the repository root:  python3 reviews/duet-findings/timing/both_eclipses_retime.py
Print goes to timing/both-eclipses-retime-output.txt; events to timing/both-eclipses-retime-events.csv.
Light curves: every SPOC, TESS-SPOC and QLP product on MAST's public bucket before sector 100 (QLP's clock is not
barycentric from 100 on and in 14-15; time_offsets.py), via ruwe_all_sectors's fetcher. O - C is against each star's
tabled period and an epoch from its template sector; that zero point and period differ from ruwe_all_sectors.run's,
so compare shapes, not absolute values. Sector means use a 0.3 min floor added in quadrature for the fits.
Helpers in two_eclipse_tools.py. Needs numpy, pandas, astropy. Network on first run."""
import os, sys, io
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_eclipse_tools import load_all, sym_min, retime, means, setup, BEST
HERE = os.path.dirname(os.path.abspath(__file__))
out = io.StringIO()
def pr(*a):
    print(*a); print(*a, file=out)
SYS = {'R1125': (341571622, 2.4687, 0.017), 'R364': (160258534, 7.70498639, 0.012), 'R269': (443911710, 8.34083548, 0.012)}


ALL, SECT = [], {}
for rid, (tic, P, half) in SYS.items():
    D, k, T0, sec = setup(tic, P, half)
    ev = retime(P, D, k, T0, sec, half); ev.insert(0, 'review_id', rid); ALL.append(ev)
    S = means(ev)
    pr(f"\n{rid} TIC {tic}: P {P} d, T0 BTJD {T0:.5f} (template {k[1]} s{k[0]}), secondary at phase {sec}")
    pr("template times, sector means (min):")
    pr(S.pivot_table(index=['sector', 'product'], columns='eclipse', values=['oc', 'err', 'n']).round(2).to_string())
    line = "symmetric-fold primary times (no template, min):"
    for key in sorted(D):
        tt, ff = D[key]; n = np.round((np.median(tt) - T0) / P); Tm = sym_min(tt, ff, T0 + n * P, P, 0.03 if P > 2 else 0.06)
        if Tm is not None: line += f" s{key[0]} {key[1]} {(Tm - T0 - n * P) * 1440:+.1f};"
    pr(line)
    b = S.assign(r=S['product'].map(BEST.index)).sort_values('r').groupby(['sector', 'eclipse']).head(1)
    a = b.pivot(index='sector', columns='eclipse', values='oc'); e = b.pivot(index='sector', columns='eclipse', values='err')
    if 'sec' in a:
        d = (a.sec - a.pri).dropna(); de = np.hypot(e.sec, e.pri)[d.index]
        pr(f"secondary minus primary, best product (min): {d.round(2).to_dict()} (errors {de.round(2).to_dict()}); "
           f"chi2 about the mean {np.sum(((d - d.mean()) / np.hypot(de, 0.3)) ** 2):.1f} for {len(d) - 1}; primary range {a.pri.max() - a.pri.min():.1f} min")
    SECT[rid] = (b, P, T0, sec)
pd.concat(ALL).to_csv(os.path.join(HERE, 'both-eclipses-retime-events.csv'), index=False)

# R1125: both eclipses per sector combined, then light-travel orbits
yr, cau = 365.25, 60 / 499.005
ev = ALL[0]; b, P, T0, sec = SECT['R1125']
bestp = b.groupby('sector')['product'].first().to_dict()
ev = ev[np.array([bestp.get(s) == p for s, p in zip(ev.sector, ev['product'])]) & (ev.err_min < 10).values]
G = []
for s, d in ev.groupby('sector'):
    w = 1 / np.maximum(d.err_min, 0.2) ** 2
    G.append((s, d.btjd.mean(), np.mean(d.cycle + (d.eclipse == 'sec') * sec), np.sum(w * d.oc_min) / w.sum(),
              np.hypot(max(1 / np.sqrt(w.sum()), d.oc_min.std() / np.sqrt(len(d))), 0.3)))
G = pd.DataFrame(G, columns=['sector', 't', 'E', 'oc', 'err'])
pr("\nR1125, both eclipses per sector (best product; error with 0.3 min floor):")
pr(G.round(2).to_string(index=False))
t, E, y, s = G.t.values, G.E.values, G.oc.values, G.err.values
def lsq(X):
    c = np.linalg.lstsq(X / s[:, None], y / s, rcond=None)[0]; return c, np.sum(((y - X @ c) / s) ** 2)
for deg in (1, 2):
    pr(f"polynomial of degree {deg}: chi2 {lsq(np.vstack([E ** k for k in range(deg + 1)]).T)[1]:.1f} for {len(y) - deg - 1}")
M12 = 1.12 + 0.65; m3g = np.linspace(0.01, 20, 20000); rows = []
for Po in np.concatenate([np.arange(0.3, 3, 0.002), np.arange(3, 25, 0.02)]):
    om = 2 * np.pi / (Po * yr); c, ch = lsq(np.vstack([np.ones_like(E), E, np.sin(om * t), np.cos(om * t)]).T)
    A = np.hypot(c[2], c[3]); fm = (A * cau) ** 3 / Po ** 2
    rows.append((Po, ch, A, m3g[np.argmin(np.abs(m3g ** 3 / (M12 + m3g) ** 2 - fm))]))
Gr = pd.DataFrame(rows, columns=['Po', 'chi2', 'A', 'm3'])
pr(f"circular light-travel orbits (5 parameters, {len(y)} sector means): best chi2 {Gr.chi2.min():.2f} at P_out {Gr.loc[Gr.chi2.idxmin(), 'Po']:.1f} yr")
for lo, hi in ((0.3, 1), (1, 2), (2, 4), (4, 8), (8, 15), (15, 25)):
    q = Gr[(Gr.Po >= lo) & (Gr.Po < hi)]; j = q.chi2.idxmin()
    pr(f"  P_out {lo}-{hi} yr: best chi2 {q.chi2.min():.1f} (P_out {q.Po[j]:.2f} yr, A {q.A[j]:.1f} min, m3 >= {q.m3[j]:.2f} Msun for a {M12:.2f} Msun pair)")
q = Gr[Gr.chi2 < Gr.chi2.min() + 4]
pr(f"  within delta chi2 4 of the best: P_out {q.Po.min():.1f}-{q.Po.max():.1f} yr, A >= {q.A.min():.1f} min, m3 >= {q.m3.min():.2f} Msun")
q = q[q.m3 <= 1.12]
if len(q): pr(f"  and with the tertiary no heavier than the 1.12 Msun primary: P_out {q.Po.min():.1f}-{q.Po.max():.1f} yr, A {q.A.min():.1f}-{q.A.max():.1f} min")
open(os.path.join(HERE, 'both-eclipses-retime-output.txt'), 'w').write(out.getvalue())

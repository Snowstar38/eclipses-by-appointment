"""Both eclipses of the shallow-band sweep's smooth timing candidates (etv_sweep_shallow.py), timed separately with a
template from each star's own finest light curve integrated over each product's cadence (two_eclipse_tools.py).
For each: sector means of primaries and secondaries (best product per sector), their difference (a third star moves
both alike; spots and apsidal motion move them apart), a line and a parabola through both eclipses' sector means,
and circular light-travel orbits (outer period grid 0.5-30 yr, amplitude and phase solved linearly) with the smallest
semi-amplitude, a12 sin i and mass function they allow, and the smallest tertiary for a pair of twice the TIC mass.
Errors: sector means with a 0.3 min floor in quadrature. Run from the repository root:
  python3 reviews/duet-findings/timing/shallow_sweep_both_eclipses.py
Print goes to timing/shallow-sweep-both-eclipses-output.txt; events to shallow-sweep-both-eclipses-events.csv.
Needs numpy, pandas, astropy. Network on first run."""
import os, sys, io, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_eclipse_tools import retime, means, setup, BEST
HERE = os.path.dirname(os.path.abspath(__file__))
out = io.StringIO()
def pr(*a):
    print(*a); print(*a, file=out)
# review id: (TIC, tabled period, half-width of the eclipse window in phase, TIC mass of the primary or None)
SYS = {'R972': (468704546, 1.662929, 0.0208, 1.003), 'R1262': (212960551, 4.223217, 0.0122, 1.10),
       'R1389': (444038472, 2.888901, 0.0124, 0.421), 'R1318': (333541804, 2.41596, 0.0225, 1.37),
       'R1314': (328546841, 8.384635, 0.0135, None), 'R1616': (407048386, 1.613636, 0.0229, 0.96),
       'R1840': (199715197, 0.45069282, 0.07, None),
       # the other short-period candidates of etv-sweep-shallow-output.txt (reduced chi2 about a line > 5)
       'R1156': (422113795, 2.776574, 0.0202, 1.066), 'R1601': (302425253, 0.56708, 0.08, None),
       'R1364': (404355030, 1.435608, 0.0316, 1.06), 'R1523': (89626082, 0.966064, 0.0674, 1.11),
       'R1222': (102846080, 5.942154, 0.0111, 1.04), 'R1256': (198487336, 2.496916, 0.0178, None),
       'R1150': (406731362, 5.431204, 0.0053, None), 'R1166': (468276746, 0.535038, 0.039, 0.744),
       'R1230': (137210043, 0.798516, 0.0359, 0.94), 'R967': (284661054, 2.314527, 0.0182, 1.03),
       'R1213': (88994061, 10.790608, 0.0072, 1.07), 'R1239': (155670119, 0.921279, 0.04, 0.91)}
yr, cau = 365.25, 60 / 499.005; m3g = np.linspace(0.01, 30, 30000)


def analyze(rid):
    tic, P, half, m1 = SYS[rid]; buf = io.StringIO()
    def pr(*a):
        print(*a, file=buf)
    D, k, T0, sec = setup(tic, P, half)
    ev = retime(P, D, k, T0, sec, half); ev.insert(0, 'review_id', rid)
    S = means(ev).assign(r=lambda x: x['product'].map(BEST.index)).sort_values('r').groupby(['sector', 'eclipse']).head(1)
    a = S.pivot(index='sector', columns='eclipse', values='oc'); e = S.pivot(index='sector', columns='eclipse', values='err')
    pr(f"\n{rid} TIC {tic}: P {P} d, T0 BTJD {T0:.5f} (template {k[1]} s{k[0]}), secondary at phase {sec}")
    line = "  sector means, best product (min):"
    for s in a.index:
        line += f" s{s} {a.pri.get(s, np.nan):+.1f}" + (f"/{a.sec[s]:+.1f}" if 'sec' in a and np.isfinite(a.sec.get(s, np.nan)) else "")
    pr(line + "  (primary/secondary)")
    usesec = 'sec' in a and (e.sec.median() < 2.0)
    if usesec:
        d = (a.sec - a.pri).dropna(); de = np.hypot(e.sec, e.pri)[d.index]
        pr(f"  secondary minus primary: range {d.min():+.2f} to {d.max():+.2f} min, chi2 about the mean {np.sum(((d - d.mean()) / np.hypot(de, 0.3)) ** 2):.1f} "
           f"for {len(d) - 1}; primary range {a.pri.max() - a.pri.min():.1f} min")
    else:
        pr(f"  secondary too weak to time (median sector error {e.sec.median() if 'sec' in e else np.nan:.1f} min); primaries only")
    bestp = S.groupby('sector')['product'].first().to_dict()
    q = ev[np.array([bestp.get(s) == p for s, p in zip(ev.sector, ev['product'])]) & (ev.err_min < 10).values]
    if not usesec: q = q[q.eclipse == 'pri']
    G = []
    for s, dd in q.groupby('sector'):
        w = 1 / np.maximum(dd.err_min, 0.2) ** 2
        G.append((dd.btjd.mean(), np.mean(dd.cycle + (dd.eclipse == 'sec') * sec), np.sum(w * dd.oc_min) / w.sum(),
                  np.hypot(max(1 / np.sqrt(w.sum()), dd.oc_min.std() / np.sqrt(len(dd))), 0.3)))
    t, E, y, sg = map(np.array, zip(*G))
    def lsq(X):
        c = np.linalg.lstsq(X / sg[:, None], y / sg, rcond=None)[0]; return c, np.sum(((y - X @ c) / sg) ** 2)
    c1, ch1 = lsq(np.vstack([np.ones_like(E), E]).T); c2, ch2 = lsq(np.vstack([np.ones_like(E), E, E ** 2]).T)
    pr(f"  {len(y)} sector means: line chi2 {ch1:.0f} for {len(y) - 2}; parabola chi2 {ch2:.1f} for {len(y) - 3} "
       f"(dP/dt {2 * c2[2] / 1440 / P * 86400 * yr:+.3f} s per year)")
    rows = []
    for Po in np.concatenate([np.arange(0.5, 3, 0.002), np.arange(3, 30, 0.02)]):
        om = 2 * np.pi / (Po * yr); c, ch = lsq(np.vstack([np.ones_like(E), E, np.sin(om * t), np.cos(om * t)]).T)
        A = np.hypot(c[2], c[3]); fm = (A * cau) ** 3 / Po ** 2
        m3 = m3g[np.argmin(np.abs(m3g ** 3 / (2 * m1 + m3g) ** 2 - fm))] if m1 else np.nan
        rows.append((Po, ch, A, A * cau, fm, m3))
    Gr = pd.DataFrame(rows, columns=['Po', 'chi2', 'A', 'a12', 'fm', 'm3'])
    ok = Gr[Gr.chi2 < max(Gr.chi2.min() + 4, len(y) - 5 + 4)]
    pr(f"  circular light-travel: best chi2 {Gr.chi2.min():.1f} for {len(y) - 5} at P_out {Gr.loc[Gr.chi2.idxmin(), 'Po']:.2f} yr; accepted "
       f"(chi2 < max(best + 4, dof + 4)): P_out {ok.Po.min():.1f}-{ok.Po.max():.1f} yr, A >= {ok.A.min():.1f} min, a12 sin i >= {ok.a12.min():.2f} au, "
       f"f(m) >= {ok.fm.min():.3f} Msun" + (f", m3 >= {ok.m3.min():.2f} Msun for a {2 * m1:.2f} Msun pair (at P_out {ok.loc[ok.m3.idxmin(), 'Po']:.1f} yr)" if m1 else ""))
    if m1:
        lt = ok[ok.m3 <= m1]
        if len(lt): pr(f"    with the tertiary no heavier than the {m1} Msun primary: P_out {lt.Po.min():.1f}-{lt.Po.max():.1f} yr, A {lt.A.min():.1f}-{lt.A.max():.1f} min")
        else: pr(f"    no accepted orbit has a tertiary lighter than the {m1} Msun primary")

    return buf.getvalue(), ev


ALL = []
with cf.ProcessPoolExecutor(4) as ex:
    for txt, ev in ex.map(analyze, list(SYS)):
        print(txt, end=''); out.write(txt); ALL.append(ev)
pd.concat(ALL).to_csv(os.path.join(HERE, 'shallow-sweep-both-eclipses-events.csv'), index=False)
open(os.path.join(HERE, 'shallow-sweep-both-eclipses-output.txt'), 'w').write(out.getvalue())

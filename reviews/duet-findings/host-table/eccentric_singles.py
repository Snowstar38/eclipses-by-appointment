"""How many single-eclipse rows do the double-eclipse rows' eccentricities predict?
Run from the repository root:  python3 reviews/duet-findings/host-table/eccentric_singles.py
Writes eccentric-singles.csv next to this script; print goes to eccentric-singles-output.txt.

On an orbit with eccentricity e and periastron angle w, the impact parameter at each conjunction is
(a cos i / (R1+R2)) (1 - e^2) / (1 +- e sin w). With cos i uniform, the chance that at least one
conjunction eclipses is proportional to (1 + e|sin w|)/(1 - e^2), both (1 - e|sin w|)/(1 - e^2), and
exactly one 2e|sin w|/(1 - e^2), whatever a/R. So a population of eclipsers with random w contains a
fixed ratio of single-eclipse to double-eclipse systems for each e, and the doubles' own e decide how
many singles there should be. Only the secondary phases are used (e cos w is precise; Earthshine's
duration-ratio e sin w is not, see the noise check): the intrinsic distribution of e on a 0-0.8 grid
is fitted by EM to the doubles' |e cos w|, with w isotropic and the double-eclipse weight built in.
A single eclipses at the conjunction nearer periastron, where the sky speed is higher by
F = (1 + e|sin w|)/sqrt(1 - e^2), so its duration against circular twins at 2P is predicted as
2^(-1/3) c / F, with c drawn from the circular near-twins at P that calibrate twin_duration_2p.py.
Doubles: Earthshine secondaries marked real. Singles observed: equal-dip rows in twin-duration-2p.csv.
"""
import os
import numpy as np
import pandas as pd

D = 'reviews/duet-findings/host-table/'
HERE = os.path.dirname(os.path.abspath(__file__))
E = pd.read_csv(D + 'earthshine-pop-results-855.csv').drop_duplicates('review_id').set_index('review_id')
T = pd.read_csv(D + 'twin-duration-2p.csv').set_index('review_id')
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')

# calibration c: circular near-twins at P (same selection and model as twin_duration_2p.py)
G, Msun, Rsun = 6.674e-11, 1.989e30, 6.957e8
u1, u2, n = 0.5, 0.2, 401
x = np.linspace(-1, 1, n); X, Y = np.meshgrid(x, x); r2 = X**2 + Y**2
mu = np.sqrt(np.clip(1 - r2, 0, 1)); I = (1 - u1 * (1 - mu) - u2 * (1 - mu)**2) * (r2 <= 1); I /= I.sum()
ss = np.linspace(0, 2, 201); ff = np.array([I[((X - s)**2 + Y**2) <= 1].sum() for s in ss])
MS = np.array([(0.39, 3410), (0.45, 3560), (0.50, 3680), (0.58, 3850), (0.63, 4050), (0.70, 4440), (0.76, 4830),
               (0.86, 5270), (0.90, 5490), (0.92, 5660), (1.00, 5770), (1.10, 5920), (1.18, 6100), (1.40, 6510),
               (1.50, 6810), (1.70, 7220), (1.80, 8180), (2.20, 9700), (3.0, 12000)])
cal = E[(E.period_check == 'P: secondary at 0.5') & (E.sec_depth_ppt / E.depth_fit_ppt > 0.8) & (E.depth_fit_ppt < 500)
        & (E.logg > 3.5) & E.T14_fit_h.notna()]
cal = cal[(cal.sec_T14_h / cal.T14_fit_h).between(0.8, 1.25)]
s_ = np.interp(-2 * cal.depth_fit_ppt / 1e3, -ff, ss)
R_ = np.minimum(cal.rad / np.sqrt(2), np.interp(cal.teff, MS[:, 1], MS[:, 0]))
v_ = (2 * np.pi * G * 2 * cal.mass * Msun / (cal.P_d * 86400))**(1 / 3)
C = (cal.T14_fit_h / (2 * R_ * Rsun * np.sqrt(4 - s_**2) / v_ / 3600)).values
print(f"calibration: {len(C)} circular near-twins at P, c median {np.median(C):.2f} (range {C.min():.2f}-{C.max():.2f})")

eg = np.linspace(0.0125, 0.7875, 32)
om = np.linspace(0, 2 * np.pi, 721)[:-1]; co = np.abs(np.cos(om)); si = np.abs(np.sin(om))
WD = np.array([((1 - e * si) / (1 - e**2)).mean() for e in eg])
SIG = 0.004                                         # |e cos w| measurement error


def fit(c, iters=3000):
    K = np.zeros((len(c), len(eg)))
    for k, e in enumerate(eg):
        K[:, k] = (((1 - e * si) / (1 - e**2))[None, :] * np.exp(-0.5 * ((c[:, None] - e * co[None, :]) / SIG)**2)).mean(1)
    w = np.ones(len(eg)) / len(eg)
    for _ in range(iters):
        p = K * w; p /= p.sum(1, keepdims=True); w = p.mean(0) / WD; w /= w.sum()
    return w


def singles(w, rng, ndraw=4):
    """singles per double, and the predicted duration ratios of the singles (weighted samples)."""
    per_double = (w * np.array([(2 * e * si / (1 - e**2)).mean() for e in eg])).sum() / (w * WD).sum()
    rat, wt = [], []
    for k, e in enumerate(eg):
        F = (1 + e * si) / np.sqrt(1 - e**2)
        for _ in range(ndraw):
            rat.append(2**(-1 / 3) * rng.choice(C, len(si)) / F); wt.append(w[k] * 2 * e * si / (1 - e**2))
    rat, wt = np.concatenate(rat), np.concatenate(wt); wt /= wt.sum()
    frac = [wt[rat <= 0.6].sum(), wt[(rat > 0.6) & (rat < 0.7)].sum(), wt[rat >= 0.7].sum()]
    return per_double, np.array(frac)


rng = np.random.default_rng(11)
rows = []
print("\nperiod bin: doubles | predicted singles (16-84%) and their duration classes"
      " (excluded / disfavoured / consistent) | no-secondary rows | tested equal-dip rows by class")
for lo, hi in [(2, 5), (5, 10), (10, 15), (15, 21), (10, 21), (21, 60)]:
    d = E[(E.sec_real == True) & (E.P_d >= lo) & (E.P_d < hi)]
    c = d.ecosw.abs().values
    pd_, fr = singles(fit(c), rng)
    bs = np.array([singles(fit(rng.choice(c, len(c)), 800), rng, 1)[0] for _ in range(40)]) * len(d)
    ns = E[(E.sec_real != True) & (E.P_d >= lo) & (E.P_d < hi)]
    tab2 = ns.index[H.reindex(ns.index).secondary_phase.notna() | H.reindex(ns.index).period_resolution.astype(str).str.startswith('2P')]
    tt = T[(T.P_d >= lo) & (T.P_d < hi) & T.ratio.notna()]
    ob = [(tt.ratio <= 0.6).sum(), ((tt.ratio > 0.6) & (tt.ratio < 0.7)).sum(), (tt.ratio >= 0.7).sum()]
    S = pd_ * len(d)
    rows.append(dict(P_lo=lo, P_hi=hi, doubles=len(d), median_abs_ecosw=round(np.median(c), 3), pred_singles=round(S, 1),
                     pred_singles_16=round(np.percentile(bs, 16), 1), pred_singles_84=round(np.percentile(bs, 84), 1),
                     pred_frac_excluded=round(fr[0], 2), pred_frac_disfavoured=round(fr[1], 2), pred_frac_consistent=round(fr[2], 2),
                     nosec_rows=len(ns), nosec_with_tabled_secondary_or_2P=len(tab2), tested=len(tt),
                     obs_excluded=ob[0], obs_disfavoured=ob[1], obs_consistent=ob[2]))
    print(f"  {lo}-{hi} d: {len(d)} | {S:.1f} ({np.percentile(bs, 16):.1f}-{np.percentile(bs, 84):.1f}); "
          f"{fr[0]:.2f} / {fr[1]:.2f} / {fr[2]:.2f} | {len(ns)} ({len(ns) - len(tab2)} without a tabled secondary or 2P) | "
          f"{len(tt)}: {ob[0]} / {ob[1]} / {ob[2]}")
out = pd.DataFrame(rows)
out.to_csv(os.path.join(HERE, 'eccentric-singles.csv'), index=False)

r = out.set_index(['P_lo', 'P_hi'])
a = r.loc[(10, 21)]
clean = a.nosec_rows - a.nosec_with_tabled_secondary_or_2P
print(f"\n10-21 d: {clean} no-secondary rows without a tabled secondary or 2P against {a.pred_singles} predicted singles"
      f" ({a.pred_singles_16}-{a.pred_singles_84}): observed/predicted {clean / a.pred_singles:.2f}"
      f" ({clean / a.pred_singles_84:.2f}-{clean / a.pred_singles_16:.2f})")
exp = np.array([a.pred_frac_excluded, a.pred_frac_disfavoured, a.pred_frac_consistent]) * a.tested
obs = np.array([a.obs_excluded, a.obs_disfavoured, a.obs_consistent]).astype(int)
print(f"  tested rows if all are singles: {exp.round(1).tolist()} expected against {obs.tolist()}")
from math import factorial
p = exp / exp.sum(); N = int(obs.sum())
def mpmf(k): return factorial(N) / np.prod([factorial(int(i)) for i in k]) * np.prod(p**np.array(k))
pobs = mpmf(obs)
tot = sum(mpmf([i, j, N - i - j]) for i in range(N + 1) for j in range(N + 1 - i) if mpmf([i, j, N - i - j]) <= pobs * (1 + 1e-9))
print(f"  exact multinomial p = {tot:.2f}")
from math import exp as mexp
def pois_cdf(k, m): return sum(mexp(-m) * m**i / factorial(i) for i in range(k + 1))
Tup = next(T_ for T_ in np.arange(0, 20, 0.05) if pois_cdf(int(a.obs_consistent), exp[2] + T_) < 0.1)
print(f"  twins at 2P among the tested rows (consistent class, Poisson, singles expected {exp[2]:.1f}): at most {Tup:.1f} at 90%")
for lo, hi in [(2, 5), (5, 10)]:
    b = r.loc[(lo, hi)]
    print(f"control {lo}-{hi} d: predicted excluded among {b.tested} tested rows if every no-secondary row were a single:"
          f" {b.pred_singles * b.pred_frac_excluded * b.tested / b.nosec_rows:.1f} (upper bound); observed {b.obs_excluded}")
b = r.loc[(21, 60)]
print(f"21-60 d: {b.pred_singles} predicted singles against {b.nosec_rows} no-secondary rows of any kind")

# by input channel: ground-survey binaries were chosen by spectroscopy, threshold-crossing events by TESS's own
# transit search, which needs repeated events and so may treat singles and doubles differently
print("\nby channel: doubles | predicted singles (16-84%) | no-secondary rows without a tabled secondary or 2P | tested classes against expected")
E2 = E.join(H[['search']])
for name, m in [('ground surveys', E2.search.str.startswith('Spectroscopic')), ('threshold-crossing events', ~E2.search.str.startswith('Spectroscopic'))]:
    for lo, hi in [(5, 10), (10, 21), (21, 60)]:
        q = E2[m & (E2.P_d >= lo) & (E2.P_d < hi)]
        d = q[q.sec_real == True]; ns = q[q.sec_real != True]
        hh = H.reindex(ns.index)
        clean = ns[hh.secondary_phase.isna() & ~hh.period_resolution.astype(str).str.startswith('2P')]
        c = d.ecosw.abs().values
        pdb, fr = singles(fit(c), rng)
        bs = [singles(fit(rng.choice(c, len(c)), 800), rng, 1)[0] * len(d) for _ in range(30)]
        tt = T.loc[T.index.intersection(clean.index)]; tt = tt[tt.ratio.notna()]
        ob = [int((tt.ratio <= 0.6).sum()), int(((tt.ratio > 0.6) & (tt.ratio < 0.7)).sum()), int((tt.ratio >= 0.7).sum())]
        print(f"  {name}, {lo}-{hi} d: {len(d)} | {pdb * len(d):.1f} ({np.percentile(bs, 16):.1f}-{np.percentile(bs, 84):.1f}) | {len(clean)} |"
              f" {len(tt)}: {ob} against {(fr * len(tt)).round(1).tolist()}")

# noise check on Earthshine's duration-ratio e sin w
q = E[(E.sec_real == True) & (E.P_d < 3)]
print(f"\ne sin w from durations below 3 d (where e cos w is under 0.004 for 90%): |e sin w| > 0.1 for {(q.esinw.abs() > 0.1).mean():.0%}"
      f" of {len(q)}, up to {q.esinw.abs().max():.2f}, so it is not used")

# the same fit, read as the eccentricity distribution of all eclipsing rows (singles included)
print("\nEccentricity among all eclipsing rows (weight (1 + e|sin w|)/(1 - e^2)), against the doubles alone")
rng = np.random.default_rng(5)
WA = np.array([((1 + e * si) / (1 - e**2)).mean() for e in eg])
for lo, hi in [(0, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 21), (21, 60)]:
    c = E[(E.sec_real == True) & (E.P_d >= lo) & (E.P_d < hi)].ecosw.abs().values
    wa = fit(c) * WA; wa /= wa.sum()
    bs = []
    for _ in range(30):
        wb = fit(rng.choice(c, len(c)), 600) * WA; wb /= wb.sum(); bs.append(wb[eg > 0.1].sum())
    print(f"  {lo}-{hi} d: {len(c)} doubles, |e cos w| > 0.031 for {np.mean(c > 0.031):.2f}; all eclipsers e > 0.1 for {wa[eg > 0.1].sum():.2f}"
          f" ({np.percentile(bs, 16):.2f}-{np.percentile(bs, 84):.2f}), median e {eg[np.searchsorted(np.cumsum(wa), 0.5)]:.2f}")

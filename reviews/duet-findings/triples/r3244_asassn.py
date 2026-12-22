"""R3244 (TIC 234331676): ASAS-SN eclipse timing against the flat 142-d solution. Earthshine's sealed test (prediction
fixed before the light curve was fetched), ported here to run from repository files, with one addition (section 5).

Data: r3244-asassn-sp3.csv (ASAS-SN Sky Patrol V3, V 2014-2018 and g 2017-2026, detected points, pulled by the house);
r3244-asassn-predict.csv (Earthshine's per-cycle primary times n, t0-t4 in BTJD and O - C oc0-oc4 in minutes against
T = 2865.00699 + 8.419008 n, from five fits of the flat 142-d solution, light travel of the pair included; the five agree
to a median 0.7 min); QLP SAP primaries of sectors 1-2, 28-29, 68-69, 95-96 for the template (public bucket, as
r3241_model.py, clock corrections of timing/time_offsets.py applied).
1. Template: a trapezoid (depth, T14, ingress, common shift) fitted to the stacked QLP SAP primaries, each window
   (+-0.5 d) normalised by a straight line through its out-of-eclipse ends, centred on the model times (solution 0).
2. ASAS-SN: quality & 0x617 == 0, flux relative to each camera x band out-of-eclipse median, 5-sigma clipped out of
   eclipse, each group's error its out-of-eclipse robust scatter.
3. Eclipse times t_n = T0 + P n + dt + A * OC(n) / 1440; depths per band solved linearly; profile chi2 over (dt, A).
   Then dt, A_long, A_142 with OC split into its 365-d running mean and the rest (dt and A_long trade off).
4. Errors by injection: the best-fit model at A_inj = 1 and 0 plus the residuals cyclically shifted along the
   time-ordered series, refitted (24 each way; --ninj N).
5. Added here: dt held at 0 (the model times pass through TESS's own, so an ASAS-SN clock on BJD_TDB needs no offset),
   which separates A_long, the apsidal long-term part (+54 min in 2014 to +4 in 2022 and +23 in 2026), from the
   zero point; A_long and A_142 fitted together, and the profile in A_long at A_142 = 1; injections as in 4.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_asassn.py > reviews/duet-findings/triples/r3244-asassn-output.txt
Writes r3244-asassn.json. Needs numpy, scipy, pandas, astropy; network for QLP (cached)."""
import json, os, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3244_model as RM
M = RM.M
ASN = os.path.join(HERE, 'r3244-asassn-sp3.csv')
T0, P = 2865.00699, 8.419008
P2, T2 = 142.64494038073315, 2794.1440180985496     # Earthshine's refine.json, solution 0
YEARNORM = '--year-norm' in sys.argv
TAG = ''
rng = np.random.default_rng(20261221)
out = []


def say(s=''):
    print(s); out.append(s)


pr = pd.read_csv(os.path.join(HERE, 'r3244-asassn-predict.csv'))
NS = pr.n.values; OC = pr.oc0.values
TM = pr.t0.values


def trap(u, dur, ing):
    """unit-depth trapezoid, u from mid-eclipse (d)"""
    a = np.abs(u); h = dur / 2
    return np.clip((h - a) / max(ing, 1e-4), 0, 1)


# 1. TESS template
segs = []
for sec in (1, 2, 28, 29, 68, 69, 95, 96):
    t, f, _ = M.load_sector(sec)
    for tc in TM[(TM > t.min() - 0.3) & (TM < t.max() + 0.3)]:
        w = np.abs(t - tc) < 0.5
        oot = w & (np.abs(t - tc) > 0.17)
        if w.sum() < 20 or (oot & (t < tc)).sum() < 3 or (oot & (t > tc)).sum() < 3: continue
        c = np.polyfit(t[oot] - tc, f[oot], 1)
        segs.append((t[w] - tc, f[w] / np.polyval(c, t[w] - tc)))
u = np.concatenate([s[0] for s in segs]); fl = np.concatenate([s[1] for s in segs])
r = least_squares(lambda p: fl - (1 - p[0] * trap(u - p[3], p[1], p[2])), [0.033, 0.237, 0.03, 0.0],
                  bounds=([0, 0.1, 0.001, -0.05], [0.1, 0.4, 0.12, 0.05]))
DEP, DUR, ING, SH = r.x
say(f'TESS template from {len(segs)} QLP primaries: depth {DEP * 1e3:.1f} ppt, T14 {DUR * 24:.3f} h, ingress {ING * 24:.3f} h, '
    f'shift from model {SH * 1440:+.2f} min, rms {np.std(r.fun) * 1e3:.2f} ppt')

# 2. ASAS-SN
d = pd.read_csv(ASN, comment='#')
d = d[((d.quality & 0x617) == 0)].copy()
d['btjd'] = d.bjd - 2457000.0
n = np.round((d.btjd.values - T0) / P).astype(int)
idx = np.searchsorted(NS, n); ok = (idx < len(NS)) & (NS[np.clip(idx, 0, len(NS) - 1)] == n)
d = d[ok].copy(); n = n[ok]; idx = idx[ok]
d['n'] = n; d['oc'] = OC[idx]; d['u0'] = d.btjd.values - (T0 + P * n)
d['grp'] = d.camera + '_' + d.band + (('_' + np.floor(2000 + (d.bjd - 2451544.5) / 365.25).astype(int).astype(str)) if YEARNORM else '')
mag = d.mag.values
d['f'] = np.nan; d['e'] = np.nan
inecl = np.abs(d.u0.values - d.oc.values / 1440) < 0.20
keep = np.ones(len(d), bool)
for g, ix in d.groupby('grp').indices.items():
    o = ix[~inecl[ix]]
    if len(o) < 20: keep[ix] = False; continue
    med = np.median(mag[o]); f = 10 ** (-0.4 * (mag[ix] - med))
    s = 1.4826 * np.median(np.abs(f[~inecl[ix]] - 1))
    bad = (~inecl[ix]) & (np.abs(f - 1) > 5 * s)
    keep[ix[bad]] = False
    d.iloc[ix, d.columns.get_loc('f')] = f; d.iloc[ix, d.columns.get_loc('e')] = s
d = d[keep & np.isfinite(d.f.values)].reset_index(drop=True)
say(f'ASAS-SN: {len(d)} points after cuts ({(d.band == "V").sum()} V, {(d.band == "g").sum()} g), '
    f'{d.grp.nunique()} normalisation groups, median error {np.median(d.e) * 1e3:.1f} ppt; '
    f'BTJD {d.btjd.min():.0f} to {d.btjd.max():.0f}')

U0, F, E, OCd = d.u0.values, d.f.values, d.e.values, d.oc.values / 1440
BV = (d.band == 'V').values
yrs = 2000 + (d.bjd.values - 2451544.5) / 365.25
# OC split: 365-d running mean of the model O - C over cycles (in time) and the rest
tm = T0 + P * NS
OCL = np.array([OC[np.abs(tm - x) <= 182.6].mean() for x in tm])
d['ocl'] = OCL[np.searchsorted(NS, d.n.values)] / 1440; OCLd = d.ocl.values
OC1d = OCd - OCLd


def chi2_at(shift, F_=F):
    """shift (d) per point -> chi2 with per-band depths solved linearly, and the depths"""
    s = trap(U0 - shift, DUR, ING)
    c2 = 0.0; deps = []
    for b in (BV, ~BV):
        w = 1 / E[b] ** 2; sb = s[b]; y = 1 - F_[b]
        den = np.sum(w * sb * sb); dep = np.sum(w * sb * y) / den if den > 0 else 0.0
        c2 += np.sum(w * (y - dep * sb) ** 2); deps.append(dep)
    return c2, deps


def fit(F_=F, grid=True):
    def f2(p): return chi2_at(p[0] / 1440 + p[1] * OCd, F_)[0]
    best = (np.inf, None)
    for a in np.arange(-1.0, 3.01, 0.1):
        for dt in np.arange(-40, 40.1, 2.0):
            c = f2((dt, a))
            if c < best[0]: best = (c, (dt, a))
    from scipy.optimize import minimize
    x0 = np.array(best[1], float)
    m = minimize(f2, x0, method='Nelder-Mead', options={'xatol': 1e-3, 'fatol': 1e-3, 'maxiter': 2000,
                 'initial_simplex': [x0, x0 + [3.0, 0], x0 + [0, 0.15]]})
    return m.x, m.fun


x, c2min = fit()
c2, deps = chi2_at(x[0] / 1440 + x[1] * OCd)
nin = int(np.sum(trap(U0 - x[0] / 1440 - x[1] * OCd, DUR, ING) > 0))
dof = len(F) - 4; red = c2min / dof
say(f'best: dt {x[0]:+.2f} min, A {x[1]:.3f}; depths V {deps[0] * 1e3:.1f}, g {deps[1] * 1e3:.1f} ppt; '
    f'chi2 {c2min:.1f} / {dof} (red {red:.3f}); {nin} points inside the eclipse')
# profile in A (dt re-minimised) for the formal error and the nulls
from scipy.optimize import minimize_scalar
def prof_A(a, F_=F):
    return minimize_scalar(lambda dt: chi2_at(dt / 1440 + a * OCd, F_)[0], bounds=(-60, 60), method='bounded').fun
pa = {a: prof_A(a) for a in (0.0, 0.5, 1.0, x[1])}
# formal sigma from curvature
h = 0.05; cA = (prof_A(x[1] + h) + prof_A(x[1] - h) - 2 * prof_A(x[1])) / h ** 2
sA = np.sqrt(2 / cA) if cA > 0 else np.nan
say(f'profile chi2 - min: A=0 {pa[0.0] - c2min:+.1f}, A=0.5 {pa[0.5] - c2min:+.1f}, A=1 {pa[1.0] - c2min:+.1f}; '
    f'formal sigma_A {sA:.3f}, scaled {sA * np.sqrt(max(red, 1)):.3f}')
# linear ephemeris fit for comparison (A = 0, free period too)
def lin(p): return chi2_at(p[0] / 1440 + p[1] / 1440 * (d.n.values / 100.0))[0]
ml = minimize(lambda p: lin(p), [0, 0], method='Nelder-Mead') if False else None

# 3. A_long and A_142
from scipy.optimize import minimize
def f3(p, F_=F): return chi2_at(p[0] / 1440 + p[1] * OCLd + p[2] * OC1d, F_)[0]
def fit3(F_=F, x0=None):
    x0 = np.array([x[0], x[1], x[1]] if x0 is None else x0, float)
    return minimize(lambda p: f3(p, F_), x0, method='Nelder-Mead', options={'xatol': 1e-3, 'fatol': 1e-3, 'maxiter': 4000,
                    'initial_simplex': [x0, x0 + [3.0, 0, 0], x0 + [0, 0.15, 0], x0 + [0, 0, 0.15]]})
m3 = fit3()
Hs = []
for k in (1, 2):
    e = np.zeros(3); e[k] = 0.05
    Hs.append((f3(m3.x + e) + f3(m3.x - e) - 2 * m3.fun) / 0.05 ** 2)
# full 3x3 Hessian for marginal errors
H = np.zeros((3, 3)); st = np.array([0.5, 0.05, 0.05])
for i in range(3):
    for j in range(3):
        ei = np.zeros(3); ej = np.zeros(3); ei[i] = st[i]; ej[j] = st[j]
        H[i, j] = (f3(m3.x + ei + ej) - f3(m3.x + ei - ej) - f3(m3.x - ei + ej) + f3(m3.x - ei - ej)) / (4 * st[i] * st[j])
cov = np.linalg.inv(H / 2) * max(red, 1)
se = np.sqrt(np.diag(cov))
say(f'split: dt {m3.x[0]:+.2f} +- {se[0]:.2f} min, A_long {m3.x[1]:.3f} +- {se[1]:.3f}, A_142 {m3.x[2]:.3f} +- {se[2]:.3f} '
    f'(chi2 {m3.fun:.1f}; scaled by sqrt(chi2_red) if > 1)')

# per-bin timing: a free shift per calendar year and per outer-phase bin, against a reference shift per point
def bin_shift(sel, ref, F_=F, lo=-150, hi=150):
    """best shift (min) of the points in sel against ref (d per point), with the grid's delta-chi2 < 1 interval"""
    def c(g):
        ss = trap(U0[sel] - g / 1440 - ref[sel], DUR, ING); out_ = 0
        for b in (BV[sel], ~BV[sel]):
            if b.sum() == 0: continue
            w = 1 / E[sel][b] ** 2; sb = ss[b]; yv = 1 - F_[sel][b]
            den = np.sum(w * sb * sb); dep = np.sum(w * sb * yv) / den if den > 0 else 0
            out_ += np.sum(w * (yv - dep * sb) ** 2)
        return out_
    gr = np.arange(lo, hi + 0.1, 1.0); cs = np.array([c(g) for g in gr]); j = int(np.argmin(cs))
    m_ = minimize_scalar(c, bounds=(gr[max(j - 2, 0)], gr[min(j + 2, len(gr) - 1)]), method='bounded')
    inside = gr[cs - m_.fun < 1.0]
    return m_.x, inside.min(), inside.max(), j in (0, len(gr) - 1)


yy = np.floor(yrs).astype(int)
YB = [(f'{y}', yy == y) for y in sorted(set(yy)) if np.sum(trap(U0[yy == y] - OCd[yy == y], DUR, ING) > 0) >= 4]
ph = ((d.btjd.values - T2) / P2) % 1
PB = [(f'{k / 8:.3f}-{(k + 1) / 8:.3f}', (ph >= k / 8) & (ph < (k + 1) / 8)) for k in range(8)]
REF_Y = x[0] / 1440 + OCd                # per year: against the model (A = 1)
REF_P = x[0] / 1440 + OCLd               # per phase: against dt + the long-term part, so the shift is the 142-d part
obs_bins = {}
for name, bins, ref in (('year', YB, REF_Y), ('phase', PB, REF_P)):
    obs_bins[name] = []
    for lab, sel in bins:
        w_in = trap(U0[sel] - OCd[sel], DUR, ING) > 0
        v, lo_, hi_, edge = bin_shift(sel, ref)
        mod = 0.0 if name == 'year' else (np.mean(OC1d[sel][w_in]) * 1440 if w_in.any() else np.nan)
        obs_bins[name].append([lab, v, lo_, hi_, edge, mod, int(w_in.sum())])

# 4. injection
say('')
NINJ = int(sys.argv[sys.argv.index('--ninj') + 1]) if '--ninj' in sys.argv else 24
best_model = {}
inj_bins = {}
shift_best = x[0] / 1440 + x[1] * OCd
s_best = trap(U0 - shift_best, DUR, ING)
resid = F - (1 - np.where(BV, deps[0], deps[1]) * s_best)
order = np.argsort(d.btjd.values)
for a_inj in (1.0, 0.0):
    sh = x[0] / 1440 + a_inj * OCd
    base = 1 - np.where(BV, deps[0], deps[1]) * trap(U0 - sh, DUR, ING)
    got = []
    for k in range(NINJ):
        kk = int(rng.integers(len(F) // 10, len(F) - len(F) // 10))
        r_ = np.empty_like(resid); r_[order] = np.roll(resid[order], kk)
        xi, _ = fit(base + r_)
        x3 = fit3(base + r_, [xi[0], xi[1], xi[1]]).x
        got.append([xi[0], xi[1], x3[1], x3[2]])
        if a_inj == 1.0:
            for name, bins, ref in (('year', YB, REF_Y), ('phase', PB, REF_P)):
                inj_bins.setdefault(name, []).append([bin_shift(sel, ref + (0 if name == 'year' else 0), base + r_)[0] for _, sel in bins])
    got = np.array(got)
    if a_inj == 0.0:
        say(f'null: {np.sum(got[:, 1] >= x[1])} of {NINJ} A_inj = 0 injections recover A >= the observed {x[1]:.3f}')
    else:
        say(f'A_inj = 1: {np.sum(got[:, 1] <= 0)} of {NINJ} recover A <= 0')
    say(f'injection A_inj {a_inj:.0f} ({NINJ} shifts): recovered A mean {got[:, 1].mean():.3f}, sd {got[:, 1].std(ddof=1):.3f}, '
        f'range {got[:, 1].min():.3f} to {got[:, 1].max():.3f}; dt sd {got[:, 0].std(ddof=1):.2f} min; '
        f'A_long mean {got[:, 2].mean():.3f} sd {got[:, 2].std(ddof=1):.3f}; A_142 mean {got[:, 3].mean():.3f} sd {got[:, 3].std(ddof=1):.3f}')
    best_model[a_inj] = got.tolist()

say('')
say('bins, with the spread of the same bin over the A_inj = 1 injections (sd, and the injections\' mean as bias):')
for name, head in (('year', 'per year: shift against the model (A = 1); the model predicts 0'),
                   ('phase', 'per outer phase (142.6 d, refine.json T2): shift against dt + the model\'s long-term part; '
                             'the model predicts its 142-d part')):
    say('  ' + head)
    ib = np.array(inj_bins[name]); c2 = 0; nb = 0
    for k, (lab, v, lo_, hi_, edge, mod, nin_) in enumerate(obs_bins[name]):
        # the injections carry the model at A = 1, so for phase bins their expected shift is the bin's 142-d part
        sd = np.std(ib[:, k], ddof=1); bias = np.mean(ib[:, k]) - mod
        z = (v - mod - bias) / sd
        if not edge and sd < 40: c2 += z * z; nb += 1
        say(f'    {lab:>11}: {v:+6.1f} min (dchi2<1: {lo_:+.0f} to {hi_:+.0f}){" EDGE" if edge else ""}   model {mod:+6.1f}   '
            f'injection sd {sd:5.1f}, bias {bias:+5.1f}   z {z:+5.2f}   n_in {nin_}')
    say(f'    chi2 of the bins against the model with injection errors: {c2:.1f} for {nb} bins (sd < 40 min, not at the grid edge)')


# 5. dt held at 0: the long-term (apsidal) part against the zero point TESS fixes
say('')
def f5(p, F_=F): return chi2_at(p[0] * OCLd + p[1] * OC1d, F_)[0]
from scipy.optimize import minimize
def fit5(F_=F, x0=(1.0, 1.0)):
    x0 = np.array(x0, float)
    return minimize(lambda p: f5(p, F_), x0, method='Nelder-Mead', options={'xatol': 1e-3, 'fatol': 1e-3, 'maxiter': 3000,
                    'initial_simplex': [x0, x0 + [0.2, 0], x0 + [0, 0.2]]})
m5 = fit5()
H5 = np.zeros((2, 2)); st5 = np.array([0.05, 0.05])
for i in range(2):
    for j in range(2):
        ei = np.zeros(2); ej = np.zeros(2); ei[i] = st5[i]; ej[j] = st5[j]
        H5[i, j] = (f5(m5.x + ei + ej) - f5(m5.x + ei - ej) - f5(m5.x - ei + ej) + f5(m5.x - ei - ej)) / (4 * st5[i] * st5[j])
se5 = np.sqrt(np.diag(np.linalg.inv(H5 / 2) * max(red, 1)))
c_l0 = minimize_scalar(lambda b: f5((0.0, b)), bounds=(-2, 5), method='bounded').fun
c_l1 = minimize_scalar(lambda b: f5((1.0, b)), bounds=(-2, 5), method='bounded').fun
c_s1 = minimize_scalar(lambda a: f5((a, 1.0)), bounds=(-2, 5), method='bounded')
c_00 = f5((0.0, 0.0)); c_11 = f5((1.0, 1.0))
say(f'dt held at 0: A_long {m5.x[0]:.3f} +- {se5[0]:.3f}, A_142 {m5.x[1]:.3f} +- {se5[1]:.3f} (chi2 {m5.fun:.1f}); '
    f'chi2 - min: A_long 0 (A_142 free) {c_l0 - m5.fun:+.1f}, A_long 1 {c_l1 - m5.fun:+.1f}, both 1 {c_11 - m5.fun:+.1f}, both 0 {c_00 - m5.fun:+.1f}; '
    f'A_long at A_142 = 1: {c_s1.x:.3f}')
pre = yrs < 2018.5
say(f'  points before 2018.5 (the long-term part +54 to +14 min, no TESS): {pre.sum()}, '
    f'{int(np.sum(trap(U0[pre] - OCd[pre], DUR, ING) > 0))} inside the eclipse')
inj5 = {}
for a_inj in (1.0, 0.0):
    sh = a_inj * OCLd + OC1d
    base = 1 - np.where(BV, deps[0], deps[1]) * trap(U0 - sh, DUR, ING)
    got = []
    for k in range(NINJ):
        kk = int(rng.integers(len(F) // 10, len(F) - len(F) // 10))
        r_ = np.empty_like(resid); r_[order] = np.roll(resid[order], kk)
        got.append(list(fit5(base + r_, (a_inj, 1.0)).x))
    got = np.array(got); inj5[a_inj] = got.tolist()
    say(f'  injection A_long {a_inj:.0f} (A_142 1, dt 0; {NINJ} shifts): recovered A_long mean {got[:, 0].mean():.3f} sd {got[:, 0].std(ddof=1):.3f}, '
        f'A_142 mean {got[:, 1].mean():.3f} sd {got[:, 1].std(ddof=1):.3f}')

json.dump({'template': dict(depth=DEP, T14_h=DUR * 24, ingress_h=ING * 24, shift_min=SH * 1440),
           'best': dict(dt=x[0], A=x[1], chi2=c2min, dof=dof, depths=deps, sigma_A_formal=sA),
           'profile': {str(k): v - c2min for k, v in pa.items()},
           'split': dict(x=m3.x.tolist(), se=se.tolist()),
           'bins': obs_bins, 'injection': best_model, 'inj_bins': inj_bins,
           'dt0': dict(x=m5.x.tolist(), se=se5.tolist(), chi2=m5.fun, injection=inj5)},
          open(os.path.join(HERE, 'r3244-asassn.json'), 'w'), indent=1, default=float)

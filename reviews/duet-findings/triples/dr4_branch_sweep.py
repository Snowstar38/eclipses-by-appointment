"""Sweep: the December 19 additions whose Gaia DR4 source carries an astrometric outer orbit (`Orbital` or
`OrbitalPoorlyConstrained` at a period other than the eclipse period; triples/dr4-additions-outer-orbits.csv, 45 rows
from the house's December 20 pull of DR4's full two-body table, which lists 49) against their eclipse times. Astrometry
cannot tell (omega, Omega) from (omega + 180, Omega + 180), and DR4 reports every such orbit with Omega in [0, 180), so the
light-travel delay of the photocentre orbit, (a0 sin i / c)(1 - e^2) sin(nu + omega)/(1 + e cos nu), is tried with both
signs. For each row: chi2 of the per-event primaries (the fold review's phot.json, events used by the review; QLP times
put on the clock model of timing/time_offsets.py) about a line; about a line after subtracting the delay on each
branch with nothing else fitted; the scale s with DR4's elements held (s = +1 the published branch, -1 the other; 1 for
a dark tertiary); and a control: the share of 500 periastron times scrambled over the period that fit as well as the
better branch. Rows with a delay range under 1 min over the data are listed only. Needs numpy, pandas.
Run from the repository root:
  python3 reviews/duet-findings/triples/dr4_branch_sweep.py > reviews/duet-findings/triples/dr4-branch-sweep-output.txt"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing'); import time_offsets as TO
D = 'reviews/duet-findings/'; FR = 'reviews/2026-12-19-dr4-fold-review/stars/'
orb = pd.read_csv(D+'triples/dr4-additions-outer-orbits.csv')
cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
AU_MIN = 499.004784/60
def nu(t, P, Tp, e):
    M = 2*np.pi*(t-Tp)/P; E = M.copy()
    for _ in range(80): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2), np.sqrt(1-e)*np.cos(E/2))
def delay(t, o, Tp=None):
    a0 = o.semi_major_axis/o.parallax; Tp = o.t_periastron + 936.875 if Tp is None else Tp
    n = nu(t, o.period, Tp, o.eccentricity); w = np.radians(o.arg_periastron)
    return a0*np.sin(np.radians(o.inclination))*AU_MIN*(1-o.eccentricity**2)*np.sin(n+w)/(1+o.eccentricity*np.cos(n))
def wls(X, y, w):
    c, *_ = np.linalg.lstsq(X*np.sqrt(w)[:,None], y*np.sqrt(w), rcond=None); r = y - X@c
    return np.sum(w*r*r), c, r
rng = np.random.default_rng(3); out = []
for _, o in orb.sort_values('row_id').iterrows():
    rid = o.row_id; tic = str(cat.loc[rid, 'tic']); f = FR + tic + '/phot.json'
    a0c = o.semi_major_axis/o.parallax*abs(np.sin(np.radians(o.inclination)))*AU_MIN
    if not os.path.exists(f): print(f'{rid} TIC {tic}: no fold-review times'); continue
    d = json.load(open(f)); ev = [e for e in d['events'] if e[5]]
    if len(ev) < 6: print(f'{rid} TIC {tic}: {len(ev)} times'); continue
    cyc = np.array([e[0] for e in ev], float); t = np.array([e[1] for e in ev]); er = np.array([e[2] for e in ev])*1440
    sec = np.array([e[4] for e in ev]); qlp = np.array([e[6] == 'qlp' for e in ev])
    ra, dec = cat.loc[rid, 'ra_deg'], cat.loc[rid, 'dec_deg']
    corr = np.where(qlp, TO.correction_min(sec, t, ra, dec, tic=tic), 0.0)
    er = np.hypot(er, np.where(qlp, TO.extra_err_min(sec, tic=tic, btjd=t), 0.0))
    y = (t - (d['T0'] + d['P']*cyc))*1440 - corr; w = 1/er**2
    X = np.column_stack([np.ones_like(cyc), cyc]); L = delay(t, o)
    rng_d = L.max() - L.min(); yrs = sorted(set(np.round(2018 + (t - 1325)/365.25).astype(int)))
    c0, _, r0 = wls(X, y, w); cp = wls(X, y - L, w)[0]; cm = wls(X, y + L, w)[0]
    X3 = np.column_stack([X, L]); c3, cc3, r3 = wls(X3, y, w); dof = len(y) - 3
    cov = np.linalg.inv((X3*w[:,None]).T@X3); s_err = np.sqrt(cov[2,2]*max(c3/dof, 1))
    best = min(cp, cm)
    ctrl = np.mean([min(wls(X, y - sg*delay(t, o, Tp=o.t_periastron + 936.875 + u*o.period), w)[0] for sg in (1, -1)) <= best
                    for u in rng.uniform(0, 1, 500)]) if rng_d >= 1 else np.nan
    row = dict(row_id=rid, tic=tic, solution_type=o.solution_type, P_out=round(o.period), e=round(o.eccentricity, 2),
               significance=round(o.significance, 1), a0sini_c_min=round(a0c, 2), delay_range_min=round(rng_d, 2), n=len(y),
               epochs=len(yrs), chi2_line=round(c0, 1), chi2_plus=round(cp, 1), chi2_minus=round(cm, 1), s=round(cc3[2], 2),
               s_err=round(s_err, 2), chi2_free=round(c3, 1), dof=dof, ctrl=round(ctrl, 3) if rng_d >= 1 else '')
    out.append(row)
    tag = '' if rng_d >= 1 else '  (delay range < 1 min: listed only)'
    print(f"{rid} TIC {tic} {o.solution_type[:9]} P {o.period:.0f} e {o.eccentricity:.2f} sig {o.significance:.1f}: a0 sin i/c {a0c:.2f} min, "
          f"range {rng_d:.2f}; {len(y)} times, {len(yrs)} seasons; chi2 line {c0:.1f}, +branch {cp:.1f}, -branch {cm:.1f} for {len(y)-2}; "
          f"s {cc3[2]:+.2f} +- {s_err:.2f}" + (f"; control {ctrl:.3f}" if rng_d >= 1 else '') + tag)
T = pd.DataFrame(out); T.to_csv(D+'triples/dr4-branch-sweep.csv', index=False)
t1 = T[T.delay_range_min >= 1]
pick = t1[(np.minimum(t1.chi2_plus, t1.chi2_minus) < t1.chi2_line - 9) & (np.abs(t1.chi2_plus - t1.chi2_minus) > 9)]
print(f"\n{len(T)} timed, {len(t1)} with a delay range of 1 min or more over the data.")
print(f"{len(pick)} where one branch beats the line and the other branch by more than 9 in chi2: "
      + ', '.join(f"{r.row_id} ({'published' if r.chi2_plus < r.chi2_minus else 'flipped'}, s {r.s:+.2f} +- {r.s_err:.2f})" for r in pick.itertuples()))
ok = t1[np.abs(t1.s_err) < 0.5]
print(f"scale measured to +-0.5 or better in {len(ok)}: published-branch sign (s > 0) in {(ok.s > 0).sum()}, flipped (s < 0) in {(ok.s < 0).sum()}; "
      f"|s| within 2 sigma of 1 in {(np.abs(np.abs(ok.s) - 1) < 2*ok.s_err).sum()}")
# ensemble control: how often do scrambled periastra give a scale measured to +-0.3 with |s| within 2 sigma of 1?
def scale_fit(rid, Tp_shift):
    o = orb.set_index('row_id').loc[rid]; tic = str(cat.loc[rid, 'tic']); d = json.load(open(FR + tic + '/phot.json'))
    ev = [e for e in d['events'] if e[5]]; cyc = np.array([e[0] for e in ev], float); t = np.array([e[1] for e in ev])
    er = np.array([e[2] for e in ev])*1440; sec = np.array([e[4] for e in ev]); qlp = np.array([e[6] == 'qlp' for e in ev])
    ra, dec = cat.loc[rid, 'ra_deg'], cat.loc[rid, 'dec_deg']
    corr = np.where(qlp, TO.correction_min(sec, t, ra, dec, tic=tic), 0.0)
    er = np.hypot(er, np.where(qlp, TO.extra_err_min(sec, tic=tic, btjd=t), 0.0))
    y = (t - (d['T0'] + d['P']*cyc))*1440 - corr; w = 1/er**2
    L = delay(t, o, Tp=o.t_periastron + 936.875 + Tp_shift)
    X3 = np.column_stack([np.ones_like(cyc), cyc, L]); c3, cc3, _ = wls(X3, y, w)
    cov = np.linalg.inv((X3*w[:,None]).T@X3); return cc3[2], np.sqrt(cov[2,2]*max(c3/(len(y)-3), 1))
good = lambda s, e: (e < 0.3) & (np.abs(np.abs(s) - 1) < 2*e)
obs = int(good(t1.s.values, t1.s_err.values).sum())
names = list(t1.row_id); cnt = []
for k in range(200):
    v = [scale_fit(r, rng.uniform(0.15, 0.85)*orb.set_index('row_id').loc[r, 'period']) for r in names]
    cnt.append(sum(good(s, e) for s, e in v))
cnt = np.array(cnt)
print(f"ensemble: rows with the scale measured to +-0.3 and |s| within 2 sigma of 1: {obs} "
      f"({', '.join(t1.row_id[good(t1.s.values, t1.s_err.values)])}); with periastra scrambled by 0.15-0.85 of the period "
      f"(200 draws): mean {cnt.mean():.2f}, {np.mean(cnt >= obs):.3f} of draws reach {obs}")

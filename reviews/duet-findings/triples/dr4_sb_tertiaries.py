"""Gaia DR4's spectroscopic tertiary orbits (NssMultipleOrbits, solution types SB1SB1 and SB2SB1: an inner Keplerian at
the eclipse period plus a second Keplerian for the pair's centre of mass) put into the eclipse times with nothing fitted.
The ten rows come from the house's December 20 pull of the full DR4 non-single-star tables (`Duet\\from-house-dec20e-asks\\
outer-multiple.csv`), copied to triples/dr4-sb-tertiary-orbits.csv. A spectroscopic orbit carries its own sign: the
pair's line-of-sight position z(t) = (K2 P2 sqrt(1 - e2^2) / 2 pi) (1 - e2^2) sin(nu + omega2) / (1 + e2 cos nu), positive
away from us, and the eclipses come late by z/c. t_periastron2 counts from J2017.5 = BTJD 936.875.

Eclipse times are the house's existing sector or per-event O-C tables (listed in SOURCES); QLP times get the clock model
of timing/time_offsets.py. Each system is fitted with a linear ephemeris (one offset per eclipse kind), then with the
DR4 delay added at scale 1, then with the scale A free (1 for light travel alone). The worst time more than 5 sigma off the
straight line is dropped, one at a time while more than 8 remain,, before any comparison. A control slides the DR4 periastron over the outer period (2000
draws) and counts how often a scrambled delay fits as well as DR4's own. A110's 48.2-d second orbit (e 0.94 beside a
22.04-d pair) cannot be a stable tertiary and is listed only. Needs numpy, pandas. Run from the repository root:
  python3 reviews/duet-findings/triples/dr4_sb_tertiaries.py > reviews/duet-findings/triples/dr4-sb-tertiaries-output.txt"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing'); import time_offsets as TO
D = 'reviews/duet-findings/'
SOURCES = {'R012': D+'timing/etv-sweep-nodepth-sectors.csv', 'A119': D+'timing/etv-sweep-band05-sectors.csv',
           'R752': D+'timing/etv-sweep-untimed-sectors.csv', 'R1520': D+'triples/gaia-accel-sweep/R1520-sector-means.csv',
           'R812': D+'timing/etv-sweep-nodepth-sectors.csv', 'R952': D+'triples/orbital-timing-events.csv',
           'R692': D+'triples/orbital-timing-events.csv', 'C33': D+'timing/etv-sweep-nodepth-sectors.csv',
           'A110': D+'timing/etv-sweep-nodepth-sectors.csv'}
for extra in ('R467',):
    f = D+f'triples/dr4-sb-tertiary-{extra}-times.csv'
    if os.path.exists(f): SOURCES[extra] = f
orb = pd.read_csv(D+'triples/dr4-sb-tertiary-orbits.csv').set_index('row_id')
cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
DAY_MIN = 1440.0; C_KM_MIN = 299792.458*60
def nu(t, P, Tp, e):
    M = 2*np.pi*(t-Tp)/P; E = M.copy()
    for _ in range(80): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2), np.sqrt(1-e)*np.cos(E/2))
def delay(t, o, Tp=None):
    P, K, e, w = o.period2, o.semi_amplitude_primary2, o.eccentricity2, np.radians(o.arg_periastron2)
    Tp = o.t_periastron2 + 936.875 if Tp is None else Tp
    a = K*P*86400*np.sqrt(1-e*e)/(2*np.pi)            # km, a1 sin i of the pair's centre of mass
    n = nu(t, P, Tp, e); return a*(1-e*e)*np.sin(n+w)/(1+e*np.cos(n))/C_KM_MIN
def design(df, kinds=None, t0=None):
    kinds = sorted(df.kind.unique()) if kinds is None else kinds; t0 = df.btjd.mean() if t0 is None else t0
    X = [(df.kind == k).values.astype(float) for k in kinds]
    return np.vstack(X + [df.btjd.values - t0]).T
def wls(X, y, w):
    c, *_ = np.linalg.lstsq(X*np.sqrt(w)[:,None], y*np.sqrt(w), rcond=None); r = y - X@c
    return c, r, np.sum(w*r*r)
rng = np.random.default_rng(7)
rows = []
for rid, o in orb.iterrows():
    a_min = o.semi_amplitude_primary2*o.period2*86400*np.sqrt(1-o.eccentricity2**2)/(2*np.pi)/C_KM_MIN
    head = (f"{rid} (TIC {cat.loc[rid,'tic']}, P {o.eclipse_period_d:.4f} d) DR4 {o.solution_type}: P2 {o.period2:.1f} +- {o.period2_error:.1f} d, "
            f"e2 {o.eccentricity2:.3f}, K2 {o.semi_amplitude_primary2:.2f} +- {o.semi_amplitude_primary2_error:.2f} km/s; a sin i / c = {a_min:.2f} min")
    dyn = o.eclipse_period_d**2/o.period2/(2*np.pi)*(1-o.eccentricity2**2)**-1.5*DAY_MIN
    head += f"; dynamical scale (P1^2/P2)(1-e2^2)^-1.5/2pi = {dyn:.1f} min per unit m3/M"
    print(head)
    if rid not in SOURCES: print("  no eclipse times in the repository"); continue
    if rid == 'A110': print("  48.2-d orbit with e 0.94 beside a 22.04-d pair: not a stable tertiary; listed only"); continue
    df = pd.read_csv(SOURCES[rid])
    df = (df[df.review_id == rid] if 'review_id' in df else df).copy()
    if 'kind' not in df: df['kind'] = 'pri'
    df = df[np.isfinite(df.oc_min) & np.isfinite(df.err_min) & (df.err_min > 0)]
    ra, dec, tic = cat.loc[rid, 'ra_deg'], cat.loc[rid, 'dec_deg'], cat.loc[rid, 'tic']
    spoc = df['product'].astype(str).str.contains('spoc').values
    df['oc_min'] = df.oc_min - TO.correction_min(df.sector.values, df.btjd.values, ra, dec, tic=tic, spoc=spoc)
    df['err_min'] = np.hypot(df.err_min, TO.extra_err_min(df.sector.values, tic=tic, spoc=spoc, btjd=df.btjd.values))
    # O-C tables use each source's own reference period; the linear terms absorb it
    keep = np.ones(len(df), bool)
    for _ in range(5):
        KK = sorted(df.kind.unique()); T0m = df.btjd.mean()
        X = design(df[keep], KK, T0m); w = 1/df.err_min.values[keep]**2
        c, r, _c = wls(X, df.oc_min.values[keep], w)
        rr = df.oc_min.values - design(df, KK, T0m)@c
        z = np.where(keep, np.abs(rr/df.err_min.values), 0)
        if z.max() < 5 or keep.sum() <= 8: break
        keep = keep & (z < z.max())
    d = df[keep]; X = design(d); w = 1/d.err_min.values**2; y = d.oc_min.values; t = d.btjd.values
    span = (t.max()-t.min())/365.25
    c0, r0, chi0 = wls(X, y, w)
    L = delay(t, o)
    c1, r1, chi1 = wls(X, y - L, w)
    X2 = np.column_stack([X, L]); c2, r2, chi2 = wls(X2, y, w)
    cov = np.linalg.inv((X2*w[:,None]).T@X2); dof2 = len(y) - X2.shape[1]
    sA = np.sqrt(cov[-1,-1]*max(chi2/max(dof2,1), 1))
    ctrl = np.array([wls(X, y - delay(t, o, Tp=o.t_periastron2 + 936.875 + u*o.period2), w)[2] for u in rng.uniform(0, 1, 2000)])
    print(f"  {len(d)} times ({(~keep).sum()} dropped at 5 sigma), {d.sector.nunique()} sectors over {span:.1f} yr, kinds {','.join(sorted(d.kind.unique()))}")
    print(f"  chi2: line {chi0:.1f} / {len(y)-X.shape[1]}; DR4 delay at scale 1 {chi1:.1f}; scale free A = {c2[-1]:+.2f} +- {sA:.2f} (chi2 {chi2:.1f} / {dof2})")
    print(f"  control (periastron scrambled): chi2 <= {chi1:.1f} in {np.mean(ctrl <= chi1):.3f}; median {np.median(ctrl):.1f}; "
          f"delay range over the data {L.max()-L.min():.2f} min")
    rows.append(dict(row_id=rid, tic=tic, dyn_scale_min=round(dyn, 1), n=len(d), sectors=d.sector.nunique(), span_yr=round(span, 1), a_sini_c_min=round(a_min, 2),
                     delay_range_min=round(L.max()-L.min(), 2), chi2_line=round(chi0, 1), chi2_dr4=round(chi1, 1), dof_line=len(y)-X.shape[1],
                     A=round(c2[-1], 2), A_err=round(sA, 2), chi2_free=round(chi2, 1), ctrl_frac=round(float(np.mean(ctrl <= chi1)), 3)))
    for s in sorted(d.sector.unique()):
        m = d.sector.values == s
        print(f"    s{s:>3} BTJD {t[m].mean():7.1f}: O-C {np.average(r0[m], weights=w[m]):+6.2f} +- {np.sqrt(1/w[m].sum()):.2f} | line+DR4 resid "
              f"{np.average(r1[m], weights=w[m]):+6.2f} | DR4 delay {L[m].mean():+5.2f}")
pd.DataFrame(rows).to_csv(D+'triples/dr4-sb-tertiaries.csv', index=False)

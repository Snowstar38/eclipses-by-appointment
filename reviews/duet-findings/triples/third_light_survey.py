"""Third light in the eclipsing pairs whose two eclipses move together (a third star by timing): how much light does
the tertiary give, and does that fit the mass the timing asks for?
Method as triples/r972_light.py, per system: every SPOC 2-min, TESS-SPOC or QLP light curve with cadence <= 600 s
(the finest product per sector; QLP's SAP for the out-of-eclipse terms); each sector's primary and secondary centred
on their own symmetric-fold times; eclipse half-width from the folded profile; each eclipse window divided by a
quadratic baseline, folded and binned; two limb-darkened spheres on a circular orbit (r1, r2, i, J) on a grid of third
light L3; reduced chi2 of the best fit scales the errors. Out of eclipse, the cos(4 pi phase) term per sector gives the
ellipsoidal semi-amplitude (mean +- sector scatter / sqrt(n)), compared with what each L3 solution implies
((1 - L3) alpha sin^2 i [q r1^3 L1 + r2^3 L2 / q], alpha 1.0-1.3, q 0.6-1.0).
Only near-circular pairs (secondary within 0.01 of phase 0.5) with P <= 7 d whose eclipses are not near contact.
Needs numpy, scipy, astropy. Run from the repository root (network on first run):
  python3 reviews/duet-findings/triples/third_light_survey.py [RID ...] > reviews/duet-findings/triples/third-light-survey-output.txt
Writes triples/third-light-survey.csv."""
import sys, os, csv
sys.path.insert(0, 'reviews/duet-findings/timing')
import numpy as np, ruwe_all_sectors as R
from two_eclipse_tools import sym_min
from scipy.optimize import least_squares
# rid: (TIC, period, secondary phase)  periods from the host table or the timing entries
SYS = {'R972': (468704546, 1.662929, 0.504), 'R1262': (212960551, 4.223217, 0.5003), 'R1389': (444038472, 2.888901, 0.4987),
       'R1318': (333541804, 2.41596, 0.5032), 'R1608': (358409326, 6.076846, 0.4968), 'R1125': (341571622, 2.4687, 0.4992),
       'R1259': (206536257, 6.379875, 0.5011), 'R1616': (407048386, 1.613636, 0.4985), 'R1230': (137210043, 0.798516, 0.4995),
       'R1523': (89626082, 0.966064, 0.4896), 'R1533': (160134482, 0.673651, 0.4935),
       # eccentric pairs: e cos w from the secondary's phase (pi/2 (phase - 0.5)), e sin w fitted with the radii (Kepler's equation for the separation)
       'R968': (288407480, 4.082394, 0.5456), 'R1314': (328546841, 8.384635, 0.4916)}
ECC = {'R968', 'R1314'}
EP = {'R972': 3370.77902, 'R1262': 2454.65184, 'R1389': 2565.94292, 'R1318': 2486.37527, 'R1608': 3056.36972, 'R1125': 2687.49318,
      'R1259': 3491.75248, 'R1616': 2544.97989, 'R1230': 3318.98128, 'R1523': 2987.48395, 'R1533': 3781.11401,
      'R968': 2663.31231, 'R1314': 3372.63566}   # host-table epochs
RANK = {'spoc': 0, 'tess-spoc': 1, 'qlp': 2}
NR = 150; rho = (np.arange(NR) + 0.5) / NR; mu = np.sqrt(1 - rho**2); Ir = 1 - 0.42 * (1 - mu) - 0.20 * (1 - mu)**2
nrm = np.sum(Ir * 2 * rho) / NR


def blocked(ra, rb, d):
    d = d[:, None]; r = rho[None, :] * ra
    with np.errstate(invalid='ignore', divide='ignore'):
        q = (r * r + d * d - rb * rb) / (2 * r * d)
    fr = np.where(q <= -1, 1.0, np.where(q >= 1, 0.0, np.arccos(np.clip(q, -1, 1)) / np.pi))
    return np.sum(fr * Ir * 2 * rho, axis=1) / NR / nrm


def gaia_rv(rid, tic, P):
    """epoch-RV scatter sqrt((eps^2 - 0.11^2) 2N/pi) from DR3 radial_velocity_error (bright stars); files in the repo"""
    T = {r['tic']: r for r in csv.DictReader(open('reviews/duet-findings/circularisation/duet-teff-secondaries.csv'))}
    if str(tic) not in T: return None
    src, m1 = T[str(tic)]['gaia_dr3'], float(T[str(tic)]['tic_mass'] or 1.0)
    row = None
    for fn, key in (('reviews/duet-findings/triples/run59-dr3-rv.csv', 'source_id'), ('reviews/2026-12-01-fable51-gaia-ruwe-galah/aip_ruwe.csv', 'datalinkID')):
        for r in csv.DictReader(open(fn)):
            if r[key] == src and r['radial_velocity_error']: row = r
    if row is None: return None
    if float(row['phot_g_mean_mag']) - 0.65 * float(row['bp_rp']) - 0.05 > 11.9: return None   # G_RVS > 12: no epoch-RV scatter
    eps, N = float(row['radial_velocity_error']), int(row['rv_nb_transits'])
    K = 212.9 * 0.8 * m1 / ((1.8 * m1) ** (2 / 3) * P ** (1 / 3))
    return np.sqrt(max(eps**2 - 0.11**2, 0) * 2 * N / np.pi), N, float(row['phot_g_mean_mag']), m1, K / np.sqrt(2)


def run(rid):
    tic, P, sph = SYS[rid]
    best = {}
    for k in R.keys(tic):
        s, p = R.sector(k), R.product(k)
        if s >= 100: continue
        d = R.load(k)
        if d is None or np.median(np.diff(d[0])) * 1440 > 11: continue
        if s not in best or RANK[p] < RANK[best[s][0]]: best[s] = (p, k)
    if not best: print(f"\n{rid}: no light curve at <= 10-min cadence"); return None
    LC = {s: (R.load(k), R.load(k, raw=True) if p == 'qlp' else R.load(k)) for s, (p, k) in best.items()}
    # reference epoch and eclipse half-width from the longest sector
    s0 = max(LC, key=lambda s: len(LC[s][0][0])); t, f = LC[s0][0]
    f = f / np.array([np.median(f[np.abs(t - x) < 0.5]) for x in t])   # running 1-d median takes spots out of the profile
    ph = ((t - EP[rid]) / P + 0.5) % 1 - 0.5; edges = np.linspace(-0.5, 0.5, 1001)
    k_ = np.digitize(ph, edges); prof = np.array([np.median(f[k_ == j]) if (k_ == j).sum() > 2 else np.nan for j in range(1, 1001)])
    T0 = EP[rid] + (edges[np.nanargmin(np.where(np.abs(edges[:-1]) < 0.1, prof, np.nan))] + 0.0005) * P
    T0 = sym_min(t, f, T0, P, 0.03) or T0
    ph = ((t - T0) / P + 0.5) % 1 - 0.5; edges = np.linspace(-0.15, 0.15, 301)
    k_ = np.digitize(ph, edges); prof = np.array([np.median(f[k_ == j]) if (k_ == j).sum() > 2 else np.nan for j in range(1, 301)])
    base = np.nanmedian(prof[np.abs(edges[:-1]) > 0.12]); dep = base - np.nanmin(prof)
    cen = np.abs(edges[:-1] + 0.0005); inside = cen[((base - prof) > 0.10 * dep) & (cen < 0.12)]
    hw = min(max(1.2 * inside.max() + 0.002, 0.01), 0.12)
    if hw > 0.11: print(f"\n{rid}: eclipses too wide for this method (half-width {hw:.3f} in phase)"); return None
    # per sector: offsets, out-of-eclipse harmonics, eclipse windows
    B, c2, sects = [], [], []
    for s in sorted(LC):
        t, f = LC[s][0]; n0 = np.round((np.median(t) - T0) / P)
        off = {}
        for e, ctr in ((0, 0.0), (1, sph)):
            Tc = T0 + (n0 + ctr) * P; tm = sym_min(t, f, Tc, P, hw)
            off[e] = (tm - Tc) if tm is not None else None
        if off[0] is None: continue
        if off[1] is None: off[1] = off[0]
        sects.append(s)
        tr, fr = LC[s][1]; x = ((tr - T0 - off[0]) / P) % 1
        m = (np.abs(x - sph) > 1.3 * hw) & (x > 1.3 * hw) & (x < 1 - 1.3 * hw)
        if m.sum() > 200:
            tt, xx, yy = tr[m], x[m], fr[m]
            cols = [np.ones_like(xx)] + [fn(nn * 2 * np.pi * xx) for nn in (1, 2) for fn in (np.cos, np.sin)]
            seg = np.concatenate([[0], np.cumsum(np.diff(tt) > 1.0)])
            for sg in np.unique(seg):
                w = (seg == sg).astype(float); u = (tt - tt[seg == sg].mean()) / 10
                cols += [w * u**dd for dd in (1, 2, 3)] + ([w] if sg else [])
            X = np.vstack(cols).T; c, *_ = np.linalg.lstsq(X, yy, rcond=None); c2.append(c[3] * 1e3)
        for e, ctr in ((0, 0.0), (1, sph)):
            xe = (t - T0 - off[e]) / P - ctr; n = np.round(xe); dd = xe - n
            win = np.abs(dd) < 2.2 * hw
            for cyc in np.unique(n[win]):
                w = (n == cyc) & win; b = w & (np.abs(dd) > 1.15 * hw)
                if (b & (dd < 0)).sum() < 5 or (b & (dd > 0)).sum() < 5 or (w & (np.abs(dd) < 0.5 * hw)).sum() < 3: continue
                y = f[w] / np.polyval(np.polyfit(dd[b], f[b], 2), dd[w])
                B += [(e, a, v) for a, v in zip(dd[w], y)]
    ecc = rid in ECC; ec0 = np.pi / 2 * (sph - 0.5)
    B = np.array(B)
    if len(B) < 100: print(f"\n{rid}: too few eclipse points"); return None
    E, X0, Y0 = B.T; edges = np.arange(-2.2 * hw, 2.2 * hw + 1e-9, hw / 25); Bn = []
    for e in (0, 1):
        m = E == e; kk = np.digitize(X0[m], edges)
        for j in np.unique(kk):
            v = Y0[m][kk == j]
            if len(v) >= 4: Bn.append((e, X0[m][kk == j].mean(), v.mean(), v.std(ddof=1) / np.sqrt(len(v))))
    E, X, Y, S = np.array(Bn).T; S = np.maximum(S, 1e-5)
    dprim = 1 - Y[(E == 0) & (np.abs(X) < 0.1 * hw)].mean(); dsec = 1 - Y[(E == 1) & (np.abs(X) < 0.1 * hw)].mean()
    def sep(ci, ec, es):
        e = np.hypot(ec, es); w = np.arctan2(es, ec); si2 = 1 - ci**2; d = np.empty_like(X)
        for k, nu_c in ((0, np.pi / 2 - w), (1, 3 * np.pi / 2 - w)):
            m = E == k; Ec = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu_c / 2)); Mc = Ec - e * np.sin(Ec)
            M = Mc + 2 * np.pi * X[m]; EE = M.copy()
            for _ in range(30): EE = EE - (EE - e * np.sin(EE) - M) / (1 - e * np.cos(EE))
            nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(EE / 2), np.sqrt(1 - e) * np.cos(EE / 2))
            rr = (1 - e * e) / (1 + e * np.cos(nu)); d[m] = rr * np.sqrt(1 - np.sin(nu + w)**2 * si2)
        return d
    def model(p, L3):
        r1, r2, ci, J = p[:4]
        d = sep(ci, ec0, p[4]) if ecc else np.sqrt(np.sin(2*np.pi*X)**2 + ci**2 * np.cos(2*np.pi*X)**2)
        l2 = J * (r2 / r1)**2; L1, L2 = 1 / (1 + l2), l2 / (1 + l2); out = np.ones_like(X)
        out[E == 0] -= (1 - L3) * L1 * blocked(r1, r2, d[E == 0]); out[E == 1] -= (1 - L3) * L2 * blocked(r2, r1, d[E == 1])
        return out
    r0 = np.pi * hw  # rough (r1 + r2)
    grid = [0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.93, 0.95]
    sol = []; prev = None
    for L3 in grid:
        bb = None
        starts = ([prev] if prev is not None else []) + [[r0 * a, r0 * a * kq, ci, max(min(dsec / max(dprim, 1e-4), 1.4), 0.06)]
                                                         for a in (0.45, 0.6) for kq in (0.6, 0.95) for ci in (0.03, 0.15, 0.3)]
        for x0 in starts:
            x0 = list(np.clip(x0[:4], [0.011, 0.011, 0, 0.051], [0.59, 0.59, 0.69, 1.49])) + (list(x0[4:5]) if len(x0) > 4 else ([0.0] if ecc else []))
            lo, hi = [0.01, 0.01, 0, 0.05] + ([-0.7] if ecc else []), [0.6, 0.6, 0.7, 1.5] + ([0.7] if ecc else [])
            try:
                r = least_squares(lambda p: (Y - model(p, L3)) / S, x0, bounds=(lo, hi))
            except ValueError:
                continue
            if bb is None or r.cost < bb.cost: bb = r
        prev = list(bb.x); sol.append((L3, 2 * bb.cost, *bb.x))
    sol = np.array(sol, dtype=float); j = np.argmin(sol[:, 1]); sc = sol[j, 1] / (len(X) - 4)
    dch = (sol[:, 1] - sol[j, 1]) / sc
    ok = sol[dch < 4, 0]
    def ell(row):
        L3, _, r1, r2, ci, J = row[:6]; l2 = J * (r2 / r1)**2; L1, L2 = 1 / (1 + l2), l2 / (1 + l2)
        v = [(1 - L3) * al * (1 - ci**2) * (q * r1**3 * L1 + r2**3 * L2 / q) * 1e3 for al in (1.0, 1.3) for q in (0.6, 1.0)]
        return min(v), max(v)
    c2 = np.array(c2); A = -c2.mean() if len(c2) else np.nan; eA = (c2.std(ddof=1) / np.sqrt(len(c2))) if len(c2) > 1 else np.nan
    print(f"\n{rid} (TIC {tic}, P {P} d): sectors {sects}; eclipse half-width {hw:.4f} in phase; binned depths {dprim*1e3:.0f} / {dsec*1e3:.0f} ppt; {len(X)} bins")
    print(f"   out of eclipse cos(4 pi phase) per sector (ppt): {np.round(c2, 2).tolist()} -> ellipsoidal {A:.2f} +- {eA:.2f} ppt")
    for row, dc in zip(sol, dch):
        lo, hi = ell(row)
        print(f"   L3 {row[0]:.2f}: scaled dchi2 {dc:8.0f}  r1 {row[2]:.4f} r2 {row[3]:.4f} i {np.degrees(np.arccos(row[4])):.2f} J {row[5]:.3f}"
              + (f" e sin w {row[6]:+.4f}" if len(row) > 6 else "") + f" | ellipsoidal {lo:.2f}-{hi:.2f} ppt")
    lo0, hi0 = ell(sol[0])
    allowed_ell = [row[0] for row in sol if ell(row)[0] <= max(A, 0) + 2 * eA] if np.isfinite(eA) else []
    print(f"   best L3 {sol[j,0]:.2f} (reduced chi2 {sc:.1f}); within scaled dchi2 4: {ok.min():.2f}-{ok.max():.2f}; "
          f"ellipsoidal allows L3 >= {min(allowed_ell) if allowed_ell else float('nan'):.2f} (2 sigma)")
    rv = gaia_rv(rid, tic, P)
    if rv: print(f"   Gaia DR3 epoch-RV scatter {rv[0]:.1f} km/s ({rv[1]} transits, G {rv[2]:.1f}); a {rv[3]:.2f} Msun primary with a 0.8x companion "
                 f"would scatter by {rv[4]:.0f} km/s if its spectrum dominated")
    return dict(review_id=rid, tic=tic, period_d=P, sectors=' '.join(map(str, sects)), depth_pri_ppt=round(dprim*1e3, 1),
                depth_sec_ppt=round(dsec*1e3, 1), L3_best=sol[j, 0], L3_lo=ok.min(), L3_hi=ok.max(), reduced_chi2=round(sc, 1),
                ell_ppt=round(A, 2), ell_err_ppt=round(eA, 2), ell_undiluted_lo=round(lo0, 2), ell_undiluted_hi=round(hi0, 2),
                L3_min_ellipsoidal=min(allowed_ell) if allowed_ell else '', rv_scatter_kms=round(rv[0], 1) if rv else '',
                rv_scatter_if_pair_dominates=round(rv[4]) if rv else '')


if __name__ == '__main__':
    out = [r for r in (run(x) for x in (sys.argv[1:] or SYS)) if r]
    if len(sys.argv) == 1:
        with open('reviews/duet-findings/triples/third-light-survey.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

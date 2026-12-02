"""R1842 (TIC 240075581, 0.366 d): sector 20 (Dec 2019-Jan 2020) and the outer period.

Sector 20's TESS-SPOC and QLP light curves have 30-min cadence, too coarse for one time per eclipse, so
r1842_all_sectors.py leaves them out. Here every sector and product gets one primary and one secondary time from
a sector-level fit: all eclipses folded on the 2021-23 linear ephemeris, one template (from the 200-s sectors)
averaged over each light curve's cadence and shifted; errors from the curvature and a 10-group jackknife by
cycle. Then the 765 single-eclipse times of r1842-all-sectors-times.csv plus the two sector-20 times are fitted
with an eccentric light-travel orbit, a fixed secondary offset, and a slow term (none, quadratic or cubic in cycle),
and the outer period is profiled. Gaia DR4's astrometric orbit on this source: P = 280.140 +- 0.178 d.
Needs numpy, pandas, astropy, scipy. Run from the repository root; writes expanded-search/r1842-sector-times.csv
and expanded-search/r1842-sector20-output.txt."""
import os, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/expanded-search/'
TIC = 240075581
P0, T0, G2, W = 0.36586145760901495, 0.1375863752658793, 0.4975, 0.088   # 2021-23 ephemeris, secondary phase, window
DR4_P3, DR4_P3_ERR, DR4_E = 280.140, 0.178, 0.098

# ---- sector-level times, every sector and product -------------------------------------------------------------
lcs = {}
for k in R.keys(TIC):
    r = R.load(k)
    if r is not None:
        lcs[(R.sector(k), R.product(k))] = r
data = {kk: (v[0], R.flatten(v[0], v[1], P0, T0, W)) for kk, v in lcs.items()}
cad = {kk: float(np.median(np.diff(v[0]))) for kk, v in data.items()}
fine = [kk for kk in data if cad[kk] < 0.0025]
ft = np.concatenate([data[k][0] for k in fine]); fy = np.concatenate([data[k][1] for k in fine])
tmpl = {kind: R.template((((ft - T0) / P0 - off + 0.5) % 1 - 0.5) * P0, fy, W, nb=90) for kind, off in (('pri', 0), ('sec', G2))}
SH = np.linspace(-0.012, 0.012, 1201)


def shift_chi(x, y, kern, tx, ty, sh):
    out = []
    for s in sh:
        mod = np.mean([np.interp(x - s + u, tx, ty, left=0, right=0) for u in kern * np.linspace(-0.5, 0.5, 15)], axis=0)
        A = np.vstack([mod, np.ones_like(x)]).T; c, *_ = np.linalg.lstsq(A, y, rcond=None); out.append(np.sum((y - A @ c) ** 2))
    return np.array(out)


rows = []
for (sec, prod), (tt, yy) in sorted(data.items()):
    kern = cad[(sec, prod)]
    for kind, off in (('pri', 0.0), ('sec', G2)):
        tx, ty = tmpl[kind]
        n = np.round((tt - T0) / P0 - off); dt = tt - (T0 + (n + off) * P0); m = np.abs(dt) < 1.5 * W
        x, y, nn = dt[m], yy[m], n[m]
        chi = shift_chi(x, y, kern, tx, ty, SH); j = int(np.argmin(chi))
        a, b, _ = np.polyfit(SH[j - 3:j + 4], chi[j - 3:j + 4], 2); s0 = -b / (2 * a); err = np.sqrt(chi[j] / (len(x) - 3) / a)
        cyc = np.unique(nn); jk = []
        for grp in np.array_split(cyc, 10):
            mm = ~np.isin(nn, grp); sub = SH[max(j - 40, 0):j + 41]
            jk.append(sub[int(np.argmin(shift_chi(x[mm], y[mm], kern, tx, ty, sub)))])
        jk = np.array(jk); ejk = np.sqrt((len(jk) - 1) / len(jk) * np.sum((jk - jk.mean()) ** 2))
        rows.append(dict(sector=sec, product=prod, kind=kind, cadence_min=round(kern * 1440, 1), n_eclipses=len(cyc),
                         first_cycle=int(cyc.min()), last_cycle=int(cyc.max()), oc_s=round(s0 * 86400, 1),
                         err_s=round(max(err, ejk) * 86400, 1)))
st = pd.DataFrame(rows); st.to_csv(OUT + 'r1842-sector-times.csv', index=False)

L = ["Sector-level times on the 2021-23 linear ephemeris (O-C in s; error = larger of curvature and jackknife):"]
for (sec, kind), g in st.groupby(['sector', 'kind']):
    L.append(f"  s{sec} {kind} ({g.cadence_min.iloc[0]:.0f}-min): " + ', '.join(f"{r['product']} {r.oc_s:+.0f} +- {r.err_s:.0f}" for _, r in g.iterrows()))
pr = st.pivot_table(index=['sector', 'kind'], columns='product', values='oc_s')
d = (pr['qlp'] - pr['tess-spoc']).abs()
L.append(f"QLP minus TESS-SPOC: at most {d.max():.0f} s, median {d.median():.0f} s over {len(d)} sector-eclipse pairs (same epochs, independent pipelines)")

# ---- fits: single-eclipse times 2021-23 + sector-20 times ------------------------------------------------------
b = pd.read_csv(OUT + 'r1842-all-sectors-times.csv')
t = b.btjd.values; n = b.cycle.values + np.where(b.kind == 'sec', 0.5, 0); s = b.err_d.values * 86400
g = (b.kind == 'sec').values.astype(float)
s20 = st[(st.sector == 20) & (st['product'] == 'tess-spoc')].set_index('kind')
c20 = np.arange(s20.first_cycle.min(), s20.last_cycle.max() + 1)


def kepE(M, e):
    E = M.copy()
    for _ in range(30):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def ltt(tt, P3, e, w, tp, A):
    E = kepE(2 * np.pi * (tt - tp) / P3, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return A * ((1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w))


def model(p, tt, nn, gg, mode):
    Pin, T, dsec, P3, sq, cq, tp, A, Q, C = p
    e = min(sq * sq + cq * cq, 0.9); x = (nn - 8000) / 1000
    m = (T + nn * Pin) * 86400 + dsec * gg + ltt(tt, P3, e, np.arctan2(sq, cq), tp, A)
    if mode in ('quad', 'cubic'):
        m = m + Q * x ** 2
    if mode == 'cubic':
        m = m + C * x ** 3
    return m


def s20_pred(q, kind, mode):
    off = 0.5 if kind == 'sec' else 0.0; nn = c20 + off; tt = T0 + nn * P0
    lin = (T0 + (c20 + (G2 if kind == 'sec' else 0)) * P0) * 86400
    return np.mean(model(q, tt, nn, np.full_like(nn, 1.0 if kind == 'sec' else 0.0), mode) - lin)


def fit(P3fix=None, mode=None, use20=True, kinds=('pri', 'sec')):
    k = np.isin(b.kind.values, kinds)

    def res(p):
        q = p.copy()
        if P3fix is not None:
            q[3] = P3fix
        if mode is None:
            q[8] = 0
        if mode != 'cubic':
            q[9] = 0
        if kinds != ('pri', 'sec'):
            q[2] = 0 if kinds == ('pri',) else q[2]
        r = ((t * 86400 - model(q, t, n, g, mode)) / s)[k]
        if use20:
            r = np.append(r, [(s20.loc[kd, 'oc_s'] - s20_pred(q, kd, mode)) / s20.loc[kd, 'err_s'] for kd in kinds])
        return r
    best = None
    for P3s in ([P3fix] if P3fix else [274, 276, 278, 280]):
        for tp in np.linspace(2400, 2400 + P3s, 6, endpoint=False):
            for A0 in (250, -250):
                p0 = np.array([P0, T0, 79, P3s, 0.1, 0.1, tp, A0, 0, 0])
                f = least_squares(res, p0, x_scale=[1e-8, 1e-4, 10, 1, 0.1, 0.1, 10, 10, 10, 10])
                c = np.sum(f.fun ** 2)
                if best is None or c < best[0]:
                    best = (c, f.x.copy(), f.fun[-len(kinds):] if use20 else None)
    return best


def describe(lab, mode, use20, kinds=('pri', 'sec')):
    c, x, r = fit(mode=mode, use20=use20, kinds=kinds)
    cd, xd, rd = fit(P3fix=DR4_P3, mode=mode, use20=use20, kinds=kinds)
    line = (f"{lab}: best outer period {x[3]:.2f} d (chi2 {c:.1f}), e {x[4]**2 + x[5]**2:.3f}, |A| {abs(x[7]):.0f} s; "
            f"at DR4's {DR4_P3} d delta chi2 {cd - c:+.1f}")
    if use20:
        line += "; sector-20 pulls " + ', '.join(f"{v:+.1f}" for v in (rd if rd is not None else []))
    else:
        line += "; predicts sector 20 " + ', '.join(f"{kd} {s20_pred(np.r_[x[:3], x[3], x[4:]], kd, mode):+.0f} s (P3 free) / "
                                                   f"{s20_pred(np.r_[xd[:3], DR4_P3, xd[4:]], kd, mode):+.0f} s (DR4)" for kd in kinds)
    return line, c, x


L.append("Fits (765 single-eclipse times from 2021-23; sector 20 added as its two sector-level times):")
for lab, mode, use20 in (('2021-23, no slow term', None, False), ('2021-23 + quadratic', 'quad', False),
                         ('+ sector 20, no slow term', None, True), ('+ sector 20 + quadratic', 'quad', True),
                         ('+ sector 20 + cubic', 'cubic', True)):
    L.append('  ' + describe(lab, mode, use20)[0])
for kd in ('pri', 'sec'):
    L.append(f"  {kd} only, + sector 20 + cubic: " + describe('', 'cubic', True, kinds=(kd,))[0].lstrip(': '))
prof = []
c0 = fit(mode='cubic')[0]
for P3 in np.arange(272.0, 286.01, 1.0):
    prof.append(f"{P3:.0f} {fit(P3fix=P3, mode='cubic')[0] - c0:+.1f}")
L.append("  cubic profile, outer period (d) and delta chi2: " + ', '.join(prof))
c, x, r = fit(P3fix=DR4_P3, mode='cubic')
cyc = np.linspace(c20.min(), 9100, 400); xx = (cyc - 8000) / 1000; slow = x[8] * xx ** 2 + x[9] * xx ** 3
dev = slow - np.polyval(np.polyfit(cyc, slow, 1), cyc)
lam = (np.degrees(np.arctan2(x[4], x[5])) + (180 if x[7] < 0 else 0) + 360 * (2714.61 - x[6]) / DR4_P3) % 360
L.append(f"  slow term at DR4's period, about its best line over 2020-23: {dev.min():+.0f} to {dev.max():+.0f} s; "
         f"local dP/dt {(2 * x[8] + 6 * x[9] * (c20.mean() - 8000) / 1000) / 1e6 / 86400 / P0 * 365.25:+.1e} d/yr in 2020, "
         f"{(2 * x[8] + 6 * x[9] * 1.0) / 1e6 / 86400 / P0 * 365.25:+.1e} d/yr in 2023")
L.append(f"  eclipsing pair's mean longitude at BTJD 2714.61 (a DR4 periastron) with A > 0: {lam:.1f} deg; DR4 photocentre omega 89.7 deg "
         f"(180 deg apart: the pair moves opposite the photocentre, so the light is the tertiary's)")
txt = '\n'.join(L); print(txt); open(OUT + 'r1842-sector20-output.txt', 'w').write(txt + '\n')

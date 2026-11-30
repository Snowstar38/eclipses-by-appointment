"""Light-travel orbits from the tilt of the eclipse times inside each sector alone.

A light-travel orbit changes the observed period by P_in * (dtau/dt) = P_in * v_r / c, so the local period in each
sector (a line through that sector's times, its error scaled by the scatter about the line when above 1) is a
radial-velocity measurement of the eclipsing pair's barycentre, up to a constant. It owes nothing to offsets
between sectors or between products (clock faults, QLP against SPOC, template changes), which move a sector's times
together and do not tilt them. For a circular outer orbit: local period - P0 = (2 pi P_in A / P3) cos(2 pi t / P3 + phi);
scanned over P3 (100-5000 d) with P0, A cos(phi) and A sin(phi) linear at each step. Compared with the light-travel
orbits that the times themselves give (README entries; R1842 275 d, R1850 913.6 d; R623 eccentric, 2,000 d or more).
usage (from the repository root): python3 reviews/duet-findings/timing/insector_ltte.py
"""
import math
import numpy as np
import pandas as pd

D = 'reviews/duet-findings/'


def local_periods(sec, cyc, t, err):
    out = []
    for s in np.unique(sec):
        m = sec == s
        if m.sum() < 4:
            continue
        E = cyc[m].astype(float); y = t[m] * 86400; w = 1 / err[m] ** 2
        B = np.column_stack([np.ones_like(E), E - E.mean()]); C = np.linalg.inv(B.T @ (B * w[:, None])); c = C @ B.T @ (w * y)
        f = max(1.0, math.sqrt(((y - B @ c) ** 2 * w).sum() / (m.sum() - 2)))
        out.append((int(s), float(np.mean(t[m])), c[1], math.sqrt(C[1, 1]) * f, int(m.sum())))
    return out


def scan(lp, Pin):
    t = np.array([x[1] for x in lp]); y = np.array([x[2] for x in lp]); e = np.array([x[3] for x in lp]); w = 1 / e ** 2
    res = []
    for P3 in np.exp(np.linspace(np.log(100), np.log(5000), 4000)):
        B = np.column_stack([np.ones_like(t), np.cos(2 * np.pi * t / P3), np.sin(2 * np.pi * t / P3)])
        C = np.linalg.inv(B.T @ (B * w[:, None])); c = C @ B.T @ (w * y); chi = float(((y - B @ c) ** 2 * w).sum())
        amp = math.hypot(c[1], c[2]); A = amp * P3 / (2 * np.pi * Pin)          # light-travel semi-amplitude, s
        res.append((P3, chi, A, amp))
    B0 = np.ones((len(t), 1)); c0 = (y * w).sum() / w.sum(); chi0 = float(((y - c0) ** 2 * w).sum())
    return res, chi0


SETS = [('R1842', 'expanded-search/r1842-all-sectors-times.csv', 'cycle', 'btjd', 'err_d', 'kind', 0.36588),
        ('R1850', 'expanded-search/r1850-all-sectors-times.csv', 'cycle', 'btjd', 'err_d', 'kind', 1.3127),
        ('R623', 'timing/r623-events-earthshine.csv', 'epoch', 't_btjd', 'sigma_d', 'family', None)]
for rid, fn, cc, tc, ec, kc, Pin in SETS:
    x = pd.read_csv(D + fn)
    lps = []
    for k, g in x.groupby(kc):
        lps += [(s, tm, v, er, n, k) for s, tm, v, er, n in local_periods(g.sector.values, g[cc].values, g[tc].values, g[ec].values * 86400)]
    if Pin is None:
        g = x[x[kc] == x[kc].iloc[0]]; Pin = np.polyfit(g[cc], g[tc], 1)[0]
    else:
        g = x[x[kc] == x[kc].iloc[0]]; Pin = np.polyfit(g[cc], g[tc], 1)[0]
    # primaries and secondaries share the barycentre's motion: put both on one scale (local period minus each kind's mean)
    df = pd.DataFrame(lps, columns=['sector', 't', 'lp', 'err', 'n', 'kind'])
    for k in df.kind.unique():
        m = df.kind == k; w = 1 / df.err[m] ** 2; df.loc[m, 'lp'] -= (df.lp[m] * w).sum() / w.sum()
    lp = [tuple(r) for r in df[['sector', 't', 'lp', 'err', 'n']].values]
    res, chi0 = scan(lp, Pin)
    best = min(res, key=lambda r: r[1]); ok = [r for r in res if r[1] < best[1] + 4]
    vel = 299792.458 / (Pin * 86400)
    print(f"{rid}: P_in {Pin:.6f} d; {len(lp)} sector-and-eclipse local periods (s per cycle, minus each eclipse's mean; as velocity x {vel:.2f} km/s):")
    print('   ' + '  '.join(f"s{int(r.sector)}{str(r.kind)[0]} {r.lp:+.2f}+-{r.err:.2f}" for r in df.itertuples()))
    print(f"   constant: chi2 {chi0:.1f} for {len(lp) - 1}; best circular orbit P3 {best[0]:.0f} d, chi2 {best[1]:.1f} for {len(lp) - 3}, "
          f"light-travel semi-amplitude {best[2]:.0f} s (velocity semi-amplitude {best[3] * vel:.1f} km/s); "
          f"P3 within chi2 + 4: {min(r[0] for r in ok):.0f}-{max(r[0] for r in ok):.0f} d" + (' (in pieces)' if len(ok) and (max(r[0] for r in ok) - min(r[0] for r in ok)) > 0.5 * best[0] else ''))
    for P3 in {'R1842': (275.0, 281.1), 'R1850': (910.1, 913.6), 'R623': (2000.0, 2500.0, 3500.0, 5000.0)}[rid]:
        r = min(res, key=lambda q: abs(q[0] - P3)); print(f"      at P3 {P3:.1f} d: chi2 {r[1]:.1f}, semi-amplitude {r[2]:.0f} s")

print('\nthe times\' own circular orbit (each eclipse kind its own T0, one period; errors as given) against the local periods:')
for rid, fn, cc, tc, ec, kc, _ in SETS[:2]:
    x = pd.read_csv(D + fn); x = x.assign(k=(x[kc] == x[kc].iloc[0]).astype(float))
    Pin = np.polyfit(x[x.k == 1][cc], x[x.k == 1][tc], 1)[0]
    t = x[tc].values; E = x[cc].values.astype(float); w = 1 / (x[ec].values) ** 2; k = x.k.values
    lp = []
    for kk, g in x.groupby('k'):
        lp += [(s, tm, v, er, kk) for s, tm, v, er, n in local_periods(g.sector.values, g[cc].values, g[tc].values, g[ec].values * 86400)]
    df = pd.DataFrame(lp, columns=['sector', 't', 'lp', 'err', 'k'])
    for P3 in {'R1842': (275.0, 278.0, 281.1), 'R1850': (910.1, 913.6, 1097.0)}[rid]:
        B = np.column_stack([k, 1 - k, E, np.cos(2 * np.pi * t / P3), np.sin(2 * np.pi * t / P3)])
        c = np.linalg.lstsq(B * np.sqrt(w)[:, None], t * np.sqrt(w), rcond=None)[0]; chit = float((((t - B @ c) ** 2) * w).sum())
        A = math.hypot(c[3], c[4]) * 86400
        pred = Pin * 86400 * (2 * np.pi / P3) * (-c[3] * np.sin(2 * np.pi * df.t / P3) + c[4] * np.cos(2 * np.pi * df.t / P3))   # s per cycle
        ww = 1 / df.err ** 2; off = ((df.lp - pred) * ww).sum() / ww.sum(); chis = float((((df.lp - pred - off) ** 2) * ww).sum())
        mp = df.k == 1; offp = ((df.lp - pred)[mp] * ww[mp]).sum() / ww[mp].sum(); chip = float((((df.lp - pred - offp)[mp] ** 2) * ww[mp]).sum())
        print(f'   {rid} P3 {P3:.1f} d: times chi2 {chit:.0f} for {len(t) - 5}, semi-amplitude {A:.0f} s; its predicted local periods against the measured: chi2 {chis:.1f} for {len(df) - 1}, primaries alone {chip:.1f} for {int(mp.sum()) - 1} '
              f'(primaries, measured/predicted: ' + ' '.join(f's{int(r.sector)} {r.lp - offp:+.2f}/{p:+.2f}' for r, p in zip(df.itertuples(), pred) if r.k == 1) + ')')

# R1850: an eccentric outer orbit fitted to the times (design from timing/etv_orbits.py), and the local periods it predicts
src = open(D + 'timing/etv_orbits.py').read(); i, j = src.index('def kepler_E'), src.index('def wls'); exec(src[i:j])
x = pd.read_csv(D + 'expanded-search/r1850-all-sectors-times.csv'); x['k'] = (x.kind == 'pri').astype(float)
t = x.btjd.values; E = x.cycle.values.astype(float); w = 1 / x.err_d.values ** 2; k = x.k.values
Pin = np.polyfit(x[x.k == 1].cycle, x[x.k == 1].btjd, 1)[0]
lp = []
for kk, g in x.groupby('k'):
    lp += [(s, tm, v, er, kk) for s, tm, v, er, n in local_periods(g.sector.values, g.cycle.values, g.btjd.values, g.err_d.values * 86400)]
df = pd.DataFrame(lp, columns=['sector', 't', 'lp', 'err', 'k']); ww = 1 / df.err.values ** 2
rows = []
for P3 in np.arange(860, 1010.1, 5.0):
    for e in np.arange(0.0, 0.81, 0.05):
        for tp in t.min() + P3 * np.arange(0, 1, 1 / 48 if e > 0 else 1):
            B = np.column_stack([k, 1 - k, E - E.mean(), design(t, E - E.mean(), P3, e, tp)[:, 2:]])
            c = np.linalg.lstsq(B * np.sqrt(w)[:, None], t * np.sqrt(w), rcond=None)[0]; chit = float(((t - B @ c) ** 2 * w).sum())
            ltt = lambda tq: design(tq, np.zeros_like(tq), P3, e, tp)[:, 2:] @ c[3:]
            pred = (ltt(df.t.values + 0.5) - ltt(df.t.values - 0.5)) * Pin * 86400
            off = ((df.lp.values - pred) * ww).sum() / ww.sum(); chis = float(((df.lp.values - pred - off) ** 2 * ww).sum())
            K = math.hypot(c[3], c[4]); om = math.atan2(c[4], c[3])
            rows.append((P3, e, tp, chit, chis, K * math.sqrt(1 - e ** 2 * math.cos(om) ** 2) * 86400, math.degrees(om) % 360))
R = pd.DataFrame(rows, columns=['P3', 'e', 'tp', 'chi_times', 'chi_local', 'A_s', 'w_deg'])
b = R.loc[R.chi_times.idxmin()]; red = b.chi_times / (len(t) - 8)
ok = R[R.chi_times < b.chi_times + 4 * red]
print(f'\nR1850 eccentric light-travel orbit on the {len(t)} times: best P3 {b.P3:.0f} d, e {b.e:.2f}, omega {b.w_deg:.0f} deg, semi-amplitude {b.A_s:.0f} s, '
      f'chi2 {b.chi_times:.1f} for {len(t) - 8} (reduced {red:.2f}); within scaled delta chi2 < 4: P3 {ok.P3.min():.0f}-{ok.P3.max():.0f} d, e {ok.e.min():.2f}-{ok.e.max():.2f}')
print(f'   its predicted local periods against the measured: chi2 {b.chi_local:.1f} for {len(df) - 1}')
for e in (0.0, 0.2, 0.4, 0.6):
    q = R[np.isclose(R.e, e)]; q = q.loc[q.chi_times.idxmin()]
    print(f'   best with e = {e:.1f}: P3 {q.P3:.0f} d, times chi2 {q.chi_times:.1f}, local periods chi2 {q.chi_local:.1f}')
Kls = b.A_s / math.sqrt(1 - b.e ** 2 * math.cos(math.radians(b.w_deg)) ** 2); a12 = Kls / 499.005; fm = a12 ** 3 / (b.P3 / 365.25) ** 2
def m3min(M12):
    lo, hi = 1e-3, 50.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if m ** 3 / (M12 + m) ** 2 < fm else (lo, m)
    return lo
print(f'   a12 sin i {a12:.2f} au, f(m3) {fm:.3f} Msun; m3 >= ' + ', '.join(f'{m3min(M):.2f} ({M:.1f} Msun pair)' for M in (1.0, 1.5, 2.0)))

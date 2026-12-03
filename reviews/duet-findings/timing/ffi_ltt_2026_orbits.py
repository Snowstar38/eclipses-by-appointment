"""Light-travel orbits for R069 and R167 on their eclipse times with 2026 included (timing/ffi-ltt-2026.csv, from
timing/ffi_ltt_2026.py). Model: linear ephemeris, one secondary offset, and a light-travel term; circular orbits
scanned over P3 = 200-6000 d, eccentric ones (Irwin 1952) fitted from a grid of starts. Errors are the per-eclipse
ones with a jitter added in quadrature so that the best circular orbit reaches a reduced chi2 of 1 (reported).
Also the fits to the times before 2026 alone and their forecast for 2026 (the held-out test).
Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/timing/ffi_ltt_2026_orbits.py > reviews/duet-findings/timing/ffi-ltt-2026-orbits-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

E = pd.read_csv('reviews/duet-findings/timing/ffi-ltt-2026.csv'); AU = 499.005 / 60; FIRST_2026 = 4040.0


def design(d):
    n = d.cycle.values; return np.column_stack([np.ones(len(d)), n - n.mean(), (d.kind == 'secondary').values * 1.0])


def ltt(t, P3, ec, w, Tp, A):
    M = 2 * np.pi * (t - Tp) / P3; Ea = M.copy()
    for _ in range(50):
        Ea = Ea - (Ea - ec * np.sin(Ea) - M) / (1 - ec * np.cos(Ea))
    nu = 2 * np.arctan2(np.sqrt(1 + ec) * np.sin(Ea / 2), np.sqrt(1 - ec) * np.cos(Ea / 2))
    return A * AU / 1440 * ((1 - ec ** 2) / (1 + ec * np.cos(nu)) * np.sin(nu + w) + ec * np.sin(w))


def linfit(d, y, s):
    B = design(d); c, *_ = np.linalg.lstsq(B / s[:, None], y / s, rcond=None); return B, c


def circ_scan(d, s, Ps):
    t = d.t_mid_btjd.values; out = []
    for P3 in Ps:
        n = 2 * np.pi / P3; B = np.column_stack([design(d), np.cos(n * t), np.sin(n * t)])
        c, *_ = np.linalg.lstsq(B / s[:, None], t / s, rcond=None); r = (t - B @ c) / s
        out.append((P3, float(r @ r), np.hypot(c[3], c[4]) * 1440))
    return np.array(out)


def ecc_fit(d, s, P3s):
    t = d.t_mid_btjd.values; best = []
    def res(p):
        y = t - ltt(t, *p); B, c = linfit(d, y, s); return (y - B @ c) / s
    for P3 in P3s:
        for ec in (0.1, 0.4, 0.7):
            for w in (0.5, 2.0, 3.6, 5.2):
                for f in (0.0, 0.33, 0.66):
                    try:
                        r = least_squares(res, [P3, ec, w, 2500 + f * P3, 0.3], bounds=([0.7 * P3, 0, -7, 0, 0], [1.4 * P3, 0.9, 14, 9000, 20]), max_nfev=300)
                        best.append((2 * r.cost, *r.x))
                    except Exception:
                        pass
    R = pd.DataFrame(best, columns=['chi2', 'P3', 'e', 'w', 'Tp', 'A']); R['fm'] = R.A ** 3 / (R.P3 / 365.25) ** 2
    return R.sort_values('chi2')


for rid in ('R069', 'R167'):
    d = E[E.review_id == rid].reset_index(drop=True); t = d.t_mid_btjd.values; e = d.err_min.values / 1440
    B, c = linfit(d, t, e); r = (t - B @ c) / e
    print(f'\n{rid}: {len(d)} eclipses ({(d.kind == "primary").sum()} primaries) in sectors {sorted(d.sector.unique())}; '
          f'linear ephemeris chi2 {r @ r:.0f} for {len(d) - 3}')
    Ps = np.exp(np.linspace(np.log(200), np.log(6000), 4000))
    sc0 = circ_scan(d, e, Ps); i0 = int(np.argmin(sc0[:, 1]))
    jit = 0.0
    if sc0[i0, 1] > len(d) - 5:
        for jit in np.arange(0.01, 3, 0.01):
            s = np.hypot(e, jit / 1440)
            if circ_scan(d, s, [sc0[i0, 0]])[0, 1] <= len(d) - 5:
                break
    s = np.hypot(e, jit / 1440); sc = circ_scan(d, s, Ps)
    B, c = linfit(d, t, s); r = (t - B @ c) / s
    print(f'  jitter {jit * 60:.0f} s; with it a line gives chi2 {r @ r:.0f} for {len(d) - 3}')
    loc = [i for i in range(1, len(Ps) - 1) if sc[i, 1] < sc[i - 1, 1] and sc[i, 1] < sc[i + 1, 1]]
    print('  circular light travel, lowest minima:')
    for i in sorted(loc, key=lambda i: sc[i, 1])[:6]:
        a = sc[i, 2] / AU; print(f'    P3 {sc[i, 0]:7.0f} d: chi2 {sc[i, 1]:6.1f} for {len(d) - 5}, semi-amplitude {sc[i, 2]:5.2f} min, mass function {a ** 3 / (sc[i, 0] / 365.25) ** 2:.4f} Msun')
    ok = sc[sc[:, 1] < sc[:, 1].min() + 4, 0]
    print(f'  circular P3 within chi2 + 4 of the best: ' + ', '.join(f'{a:.0f}-{b:.0f}' for a, b in
          [(g.min(), g.max()) for g in np.split(ok, np.where(np.diff(np.log(ok)) > 0.01)[0] + 1)]) + ' d')
    R = ecc_fit(d, s, (300, 500, 800, 1200, 1800, 2700, 4000))
    print('  eccentric light travel, best fits:')
    for _, q in R.assign(k=R.P3.round(-1).astype(str) + R.e.round(1).astype(str)).drop_duplicates('k').head(5).iterrows():
        print(f'    chi2 {q.chi2:6.1f} for {len(d) - 8}: P3 {q.P3:6.0f} d, e {q.e:.2f}, a12 sin i {q.A:.2f} au, mass function {q.fm:.4f} Msun')
    # held-out: orbits fitted before 2026, forecast for 2026
    pre = d[d.t_mid_btjd < FIRST_2026].reset_index(drop=True); post = d[d.t_mid_btjd >= FIRST_2026]
    sp = np.hypot(pre.err_min.values, jit) / 1440
    Bp, cp = linfit(pre, pre.t_mid_btjd.values, sp)
    npre = pre.cycle.values.mean()
    pred_lin = cp[0] + cp[1] * (post.cycle.values - npre) + cp[2] * (post.kind == 'secondary').values
    print(f'  2026 against the linear ephemeris before 2026: {np.mean((post.t_mid_btjd.values - pred_lin) * 1440):+.2f} min')
    scp = circ_scan(pre, sp, Ps); ok = scp[:, 1] < scp[:, 1].min() + 4; fc = []
    for P3 in scp[ok, 0][::5]:
        n = 2 * np.pi / P3; tp = pre.t_mid_btjd.values
        Bq = np.column_stack([design(pre), np.cos(n * tp), np.sin(n * tp)]); cq, *_ = np.linalg.lstsq(Bq / sp[:, None], tp / sp, rcond=None)
        tq = post.t_mid_btjd.values; nq = post.cycle.values - npre
        m = cq[0] + cq[1] * nq + cq[2] * (post.kind == 'secondary').values + cq[3] * np.cos(n * tq) + cq[4] * np.sin(n * tq)
        fc.append((P3, np.mean((tq - m) * 1440)))
    fc = np.array(fc)
    if len(fc):
        print(f'  circular orbits allowed before 2026 (chi2 + 4, {ok.sum()} periods): 2026 residual {fc[:, 1].min():+.1f} to {fc[:, 1].max():+.1f} min')

"""R1842: what a fourth body behind the slow timing term would do to Gaia DR4's epoch velocities.

The eclipse times (765 single times 2021-23 in r1842-all-sectors-times.csv, sector 20's two sector-level TESS-SPOC
times in r1842-sector-times.csv) are fitted with a linear ephemeris, a secondary offset, Gaia DR4's 280.14-d outer
orbit as a light-travel term (e, omega, periastron and amplitude free) and, in place of the cubic slow term of
r1842_sector20.py, a second, circular light-travel orbit of period P4 (amplitude and phase free) on a grid of P4.
A fourth body moves the whole triple, the star whose spectrum Gaia measures included, so each accepted P4 fixes the
systemic-velocity curve gamma(t) = c d(delta4)/dt over DR4's epoch-RV span (2014 July 25 to 2020 January 20,
BTJD -136 to 1869). Printed and written to r1842-fourth-body-rv.csv: chi2 per P4, the light-travel semi-amplitude, K4, the
minimum fourth-body mass, the sine and cosine coefficients a4, b4 of the delay (delay = a4 sin 2 pi t/P4 + b4 cos 2 pi t/P4, t in BTJD), and gamma's range, slope and scatter about a straight line over that span. A magnetic cycle in the contact pair moves no velocity, so the epoch velocities tell
the two apart. Needs numpy, pandas, scipy. Run from the repository root; prints what is kept in
expanded-search/r1842-fourth-body-rv-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

D = 'reviews/duet-findings/expanded-search/'
C_KMS = 299792.458
M_TRIPLE = 2.2   # M_sun: the 1.13 M_sun pair plus a tertiary of about its mass (catalogue entry on DR4's orbits)
b = pd.read_csv(D + 'r1842-all-sectors-times.csv')
st = pd.read_csv(D + 'r1842-sector-times.csv')
P0, T0, G2 = 0.36586145760901495, 0.1375863752658793, 0.4975
DR4_P3 = 280.140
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


def model(p, tt, nn, gg, P4, mode):
    Pin, T, dsec, sq, cq, tp, A, a4, b4, Q, Cc = p
    e = min(sq * sq + cq * cq, 0.9)
    m = (T + nn * Pin) * 86400 + dsec * gg + ltt(tt, DR4_P3, e, np.arctan2(sq, cq), tp, A)
    if mode == 'body':
        ph = 2 * np.pi * tt / P4
        m = m + a4 * np.sin(ph) + b4 * np.cos(ph)
    elif mode == 'cubic':
        x = (nn - 8000) / 1000
        m = m + Q * x ** 2 + Cc * x ** 3
    return m


def s20_pred(q, kind, P4, mode):
    nn = c20 + (0.5 if kind == 'sec' else 0.0); tt = T0 + nn * P0
    lin = (T0 + (c20 + (G2 if kind == 'sec' else 0)) * P0) * 86400
    return np.mean(model(q, tt, nn, np.full_like(nn, 1.0 if kind == 'sec' else 0.0), P4, mode) - lin)


def fit(P4, mode, seed=None):
    """mode 'body': free a4, b4 (Q, C fixed at 0); mode 'cubic': free Q, C (a4, b4 fixed at 0).
    With seed (the cubic's best parameters), the body fit also starts from the cubic's orbit, with a4, b4 from a
    linear fit of sin and cos to the cubic's slow term over the observed cycles."""
    def full(p):
        return np.r_[p[:7], p[7:9], 0, 0] if mode == 'body' else np.r_[p[:7], 0, 0, p[7:9]]

    def res(p):
        q = full(p)
        r = (t * 86400 - model(q, t, n, g, P4, mode)) / s
        return np.append(r, [(s20.loc[kd, 'oc_s'] - s20_pred(q, kd, P4, mode)) / s20.loc[kd, 'err_s'] for kd in ('pri', 'sec')])
    best = None
    starts = ((200, 0), (0, 200), (-200, 0), (0, -200)) if mode == 'body' else ((0, 0),)
    p0s = [np.array([P0, T0, 79, 0.1, 0.1, tp, A0, u0, v0]) for tp in np.linspace(2400, 2400 + DR4_P3, 6, endpoint=False)
           for A0 in (250, -250) for u0, v0 in starts]
    if seed is not None and mode == 'body':
        cyc = np.r_[c20, np.unique(np.round(n))]; tt = T0 + cyc * P0; x = (cyc - 8000) / 1000
        slow = seed[9] * x ** 2 + seed[10] * x ** 3
        X = np.vstack([np.ones_like(cyc), cyc, np.sin(2 * np.pi * tt / P4), np.cos(2 * np.pi * tt / P4)]).T
        k, *_ = np.linalg.lstsq(X, slow, rcond=None)
        p0s.insert(0, np.r_[seed[0] + k[1] / 86400, seed[1] + k[0] / 86400, seed[2:7], k[2], k[3]])
    for p0 in p0s:
        f = least_squares(res, p0, x_scale=[1e-8, 1e-4, 10, 0.1, 0.1, 10, 10, 50, 50])
        c = np.sum(f.fun ** 2)
        if best is None or c < best[0]:
            best = (c, full(f.x))
    return best


def m4min(amp_s, P4_d):
    """minimum fourth-body mass (sin i = 1) from the triple's light-travel semi-amplitude and period"""
    fm = (amp_s / 499.005) ** 3 / (P4_d / 365.25) ** 2
    m = 0.01
    for _ in range(200):
        m = (fm * (M_TRIPLE + m) ** 2) ** (1 / 3)
    return m


ccub, pcub = fit(None, 'cubic')
print(f"Cubic slow term (r1842_sector20.py's model at DR4's period): chi2 {ccub:.1f} for 767 times")
tg = np.linspace(-136, 1869, 400)
rows = []
for yr in (2.0, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8, 10, 12, 15, 20, 30):
    P4 = yr * 365.25
    c, p = fit(P4, 'body', seed=pcub)
    a4, b4 = p[7], p[8]; amp = np.hypot(a4, b4)
    w = 2 * np.pi / P4
    gam = C_KMS * (a4 * w * np.cos(w * tg) - b4 * w * np.sin(w * tg)) / 86400   # km/s: d(delay)/dt, delay in s, t in d
    lin = np.polyval(np.polyfit(tg, gam, 1), tg)
    rows.append(dict(P4_yr=yr, chi2=c, dchi2_vs_cubic=c - ccub, amp_s=amp, a4_s=a4, b4_s=b4, K4_kms=C_KMS * amp * w / 86400,
                     gamma_range_kms=np.ptp(gam), gamma_rms_about_line_kms=np.std(gam - lin),
                     gamma_slope_kms_yr=np.polyfit(tg, gam, 1)[0] * 365.25, m4_min=m4min(amp, P4)))
R = pd.DataFrame(rows)
print("Circular fourth-body light-travel orbit in place of the cubic (DR4's 280.14-d orbit kept, its e, omega, T, A free):")
print(R.drop(columns=['a4_s', 'b4_s']).round(2).to_string(index=False))
ok = R[(R.dchi2_vs_cubic <= 4) & (R.m4_min <= 1.0)]
print(f"\nP4 fitting as well as the cubic (delta chi2 <= 4) with a fourth body of at most 1 M_sun (sin i = 1, triple "
      f"{M_TRIPLE} M_sun): {ok.P4_yr.min():g}-{ok.P4_yr.max():g} yr. Over DR4's RV span (BTJD -136 to 1869) gamma then "
      f"changes by {ok.gamma_range_kms.min():.1f}-{ok.gamma_range_kms.max():.1f} km/s, with slopes "
      f"{ok.gamma_slope_kms_yr.abs().min():.2f}-{ok.gamma_slope_kms_yr.abs().max():.2f} km/s/yr and "
      f"{ok.gamma_rms_about_line_kms.min():.1f}-{ok.gamma_rms_about_line_kms.max():.1f} km/s rms about a straight line; "
      f"a magnetic cycle changes nothing.")
R.to_csv('reviews/duet-findings/expanded-search/r1842-fourth-body-rv.csv', index=False, float_format='%.6g')

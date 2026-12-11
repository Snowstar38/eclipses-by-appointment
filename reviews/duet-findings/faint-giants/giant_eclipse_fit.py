"""Physical eclipse fits of the faint giants that ZTF sees eclipse at Gaia DR4's conjunctions (giant-eclipsers.csv).
Light curves: ZTF DR23 g and r within 1.5" (ztf/ztf_lc.py), relative flux less a running median over
+-max(10 d, 3 durations) with both eclipse windows masked, less the first two orbital harmonics per band fitted
outside the windows (ellipsoidal, reflection, beaming).
Model: the Gaia star (the giant, radius R1, quadratic limb darkening fixed at u = (0.80, 0.05) in g and (0.60, 0.15)
in r) and a uniform companion disc of radius k R1 and surface brightness J times the giant's mean, in each band.
Conjunction A (companion in front) is a limb-darkened transit (annulus integral); conjunction B (giant in front) hides the
overlap of the two discs. Orbit: DR4's e and omega fixed; the sky separation at each conjunction follows from a/R1
and b0 = (a/R1) cos i, the speed from a/R1 and P; the two mid-times are free (their DR4 prediction only seeds them).
Free: a/R1, b0, k, J_g, J_r, t_A, t_B. Least squares with per-band errors rescaled to reduced chi2 = 1, errors from
the Jacobian; each fit is also run with b0 started at 0.2, 0.5 and 0.8 and the best kept.
Derived: R2 = k R1 with R1 from the parallax (giant-targets.csv, no extinction); the companion's temperature from
J_g and J_r against the giant's (blackbody at 477 and 623 nm; from each band and from their ratio); the total mass
from Kepler's law with a = (a/R1) R1, and the two masses from it and DR4's K1 (a1 sin i).
Run from the repository root: python3 reviews/duet-findings/faint-giants/giant_eclipse_fit.py
Writes giant-eclipse-fits.csv and giant-eclipse-fits-output.txt here. With EBA_MASK_T14=1 the eclipse windows that the
detrending leaves out (and the fit's +-3 windows) are widened to at least 0.75 T14 + 0.1 d of the giant-eclipse-fits.csv
fit, and the result goes to giant-eclipse-fits-mask.csv."""
import os, importlib.util, numpy as np, pandas as pd, warnings
from types import SimpleNamespace
from scipy.optimize import least_squares, brentq
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/faint-giants/'
spec = importlib.util.spec_from_file_location('ga', HERE + 'giant_appointments.py')
ga = importlib.util.module_from_spec(spec); spec.loader.exec_module(ga)
DU = float(os.environ.get('EBA_LD_DU', 0)); MASK = os.environ.get('EBA_MASK_T14') == '1'; U = {'g': (0.80 + DU, 0.05), 'r': (0.60 + DU, 0.15)}
RSUN, AU, G, MSUN, DAY = 6.957e8, 1.496e11, 6.674e-11, 1.989e30, 86400.0


def overlap(z, k):
    """Area of the companion disc (radius k) covered by the unit disc, as a fraction of the companion's area."""
    z = np.atleast_1d(np.abs(z)).astype(float); out = np.zeros_like(z)
    full = z <= 1 - k; out[full] = 1.0
    if k > 1: out[z <= k - 1] = 1.0 / k ** 2
    part = (z > abs(1 - k)) & (z < 1 + k)
    zz = z[part]
    a1 = np.arccos(np.clip((zz ** 2 + k ** 2 - 1) / (2 * zz * k), -1, 1))
    a2 = np.arccos(np.clip((zz ** 2 + 1 - k ** 2) / (2 * zz), -1, 1))
    A = k ** 2 * a1 + a2 - 0.5 * np.sqrt(np.clip(4 * zz ** 2 - (zz ** 2 + 1 - k ** 2) ** 2, 0, None))
    out[part] = A / (np.pi * k ** 2)
    return out


def ld_depth(z, k, u, n=400):
    """Fraction of a quadratically limb-darkened unit disc's light hidden by a disc of radius k at separation z
    (integrated over n annuli of the giant's disc)."""
    z = np.atleast_1d(np.abs(z)).astype(float)
    r = (np.arange(n) + 0.5) / n; dr = 1.0 / n
    mu = np.sqrt(1 - r ** 2); I = 1 - u[0] * (1 - mu) - u[1] * (1 - mu) ** 2
    tot = np.sum(I * 2 * np.pi * r * dr)
    Z = z[:, None]; R = r[None, :]
    with np.errstate(invalid='ignore', divide='ignore'):
        c = (R ** 2 + Z ** 2 - k ** 2) / (2 * R * Z)
    frac = np.where(np.abs(c) <= 1, np.arccos(np.clip(c, -1, 1)) / np.pi, np.where(c < -1, 1.0, 0.0))
    frac = np.where(Z < 1e-12, (R < k).astype(float), frac)
    return (frac * I * 2 * np.pi * R * dr).sum(1) / tot


def geometry(aR, b0, e, w, kind):
    nu = (np.pi / 2 if kind == 'A' else 1.5 * np.pi) - np.radians(w)
    rr = (1 - e ** 2) / (1 + e * np.cos(nu))       # separation over a
    vfac = (1 + e * np.cos(nu)) / np.sqrt(1 - e ** 2)  # transverse speed over 2 pi a / P
    return b0 * rr, aR * rr, vfac


def model(par, t, band, P, e, w):
    aR, b0, k, Jg, Jr, tA, tB = par
    f = np.zeros_like(t)
    for kind, tc in (('A', tA), ('B', tB)):
        b, rsep, vfac = geometry(aR, b0, e, w, kind)
        v = 2 * np.pi * aR * vfac / P                 # R1 per day
        dt = ((t - tc + P / 2) % P) - P / 2
        z = np.hypot(b, v * dt)
        near = z < 1 + k + 1e-9
        for bd, J in (('g', Jg), ('r', Jr)):
            m = near & (band == bd)
            if not m.any(): continue
            L2 = J * k ** 2                            # companion over giant, by mean surface brightness
            if kind == 'A':
                f[m] = -ld_depth(z[m], k, U[bd]) / (1 + L2)
            else:
                f[m] = -L2 * overlap(z[m], k) / (1 + L2)
    return f


def lightcurve(r, tA, tB, hw):
    rows = ga.zl.lightcurves(r.ra, r.dec, 2.0); t_, f_, b_, s_ = [], [], [], []
    for x in rows:
        if x['filter'] not in 'gr' or x['sep'] > 1.5 or len(x['t']) < 30: continue
        t = np.asarray(x['t']); f = 10 ** (-0.4 * (x['mag'] - np.median(x['mag']))) - 1
        o = np.argsort(t); t, f = t[o], f[o]
        P = r.period
        ine = np.zeros(len(t), bool)
        for tc in (tA, tB): ine |= np.abs(((t - tc + P / 2) % P) - P / 2) < hw
        W = max(10., 3 * hw)
        lo = np.searchsorted(t, t - W); hi = np.searchsorted(t, t + W)
        trend = np.array([np.median(f[a:b][~ine[a:b]]) if (~ine[a:b]).sum() > 3 else np.median(f[a:b]) for a, b in zip(lo, hi)])
        f = f - trend
        ph = 2 * np.pi * (t - tA) / P
        X = np.column_stack([np.ones(len(t))] + [fn(k * ph) for k in (1, 2) for fn in (np.sin, np.cos)])
        c, *_ = np.linalg.lstsq(X[~ine], f[~ine], rcond=None); f = f - X @ c
        s = 1.4826 * np.median(np.abs(f[~ine]))
        t_.append(t); f_.append(f); b_.append(np.full(len(t), x['filter'])); s_.append(np.full(len(t), s))
    if not t_: return None
    return np.concatenate(t_), np.concatenate(f_), np.concatenate(b_), np.concatenate(s_)


def bb(lam, T): return 1 / np.expm1(6.626e-34 * 2.998e8 / (lam * 1.381e-23 * T))


def t2_from(J, T1, lam):
    try: return brentq(lambda T: bb(lam, T) / bb(lam, T1) - J, 1500, 80000)
    except Exception: return np.nan


def t14(f, r):
    """Total eclipse duration (d) at conjunction B of an earlier fit (giant-eclipse-fits.csv row f)."""
    e = f.e; w = r.arg_periastron if np.isfinite(r.arg_periastron) else 90.0
    b, rsep, vfac = geometry(f.aR, f.b0, e, w, 'B')
    v = 2 * np.pi * f.aR * vfac / f.P
    return 2 * np.sqrt(max((1 + f.k) ** 2 - b ** 2, 0.01)) / v


def fit_one(r, ecl, hw=None):
    P = r.period; e = r.eccentricity if np.isfinite(r.eccentricity) else 0.0
    w = r.arg_periastron if np.isfinite(r.arg_periastron) else 90.0
    tA0, tB0 = ecl.A_time_btjd, ecl.B_time_btjd
    hw = max(1.5 * r.durA_h / 24, 0.5) if hw is None else hw
    lc = lightcurve(r, tA0, tB0, hw)
    if lc is None: return None
    t, f, band, s = lc
    keep = np.zeros(len(t), bool)
    for tc in (tA0, tB0): keep |= np.abs(((t - tc + P / 2) % P) - P / 2) < 3 * hw
    t, f, band, s = t[keep], f[keep], band[keep], s[keep]
    aR0 = 2 * np.pi * (215.03 * (1.4 + 1.2) ** (1 / 3) * (P / 365.25) ** (2 / 3)) / (2 * np.pi * r.R1)  # a/R1 from Kepler
    k0 = 0.25; best = None
    for bstart in (0.2, 0.5, 0.8):
        x0 = [aR0, bstart, k0, 2.0, 1.5, tA0, tB0]
        lo = [1.2, 0, 0.02, 0, 0, tA0 - 0.15 * P, tB0 - 0.15 * P]; hi = [200, 1.5, 1.5, 50, 50, tA0 + 0.15 * P, tB0 + 0.15 * P]
        sc = s.copy()
        for it in range(3):
            res = least_squares(lambda p: (f - model(p, t, band, P, e, w)) / sc, x0, bounds=(lo, hi), x_scale='jac')
            rr = (f - model(res.x, t, band, P, e, w)) / sc
            for bd in 'gr':
                m = band == bd
                if m.sum() > 8: sc[m] *= max(np.sqrt(np.mean(rr[m] ** 2)), 0.3)
            x0 = res.x
        chi = np.sum(((f - model(res.x, t, band, P, e, w)) / sc) ** 2)
        if best is None or chi < best[0]: best = (chi, res, sc)
    chi, res, sc = best
    J = res.jac; dof = max(len(t) - len(res.x), 1)
    try: cov = np.linalg.pinv(J.T @ J); err = np.sqrt(np.diag(cov))
    except Exception: err = np.full(len(res.x), np.nan)
    aR, b0, k, Jg, Jr, tA, tB = res.x
    nA = int((np.abs(((t - tA + P / 2) % P) - P / 2) < 0.5 * P * np.arcsin(min(1, (1 + k) / aR)) / np.pi).sum())
    nB = int((np.abs(((t - tB + P / 2) % P) - P / 2) < 0.5 * P * np.arcsin(min(1, (1 + k) / aR)) / np.pi).sum())
    inc = np.degrees(np.arccos(min(b0 / aR, 1)))
    a_au = aR * r.R1 * RSUN / AU
    Mtot = a_au ** 3 / (P / 365.25) ** 2
    a1sini = r.k1 * 1e3 * P * DAY * np.sqrt(1 - e ** 2) / (2 * np.pi) / AU
    a1 = a1sini / np.sin(np.radians(inc))
    M2 = Mtot * a1 / a_au; M1 = Mtot - M2
    return dict(source_id=r.source_id, P=P, e=e, n=len(t), nA_in=nA, nB_in=nB, chi2r=chi / dof,
                aR=aR, aR_err=err[0], b0=b0, b0_err=err[1], k=k, k_err=err[2], J_g=Jg, J_g_err=err[3], J_r=Jr, J_r_err=err[4],
                tA=tA, tA_err=err[5], tB=tB, tB_err=err[6], inc=inc, R1=r.R1, T1=r.T, R2=k * r.R1,
                T2_g=t2_from(Jg, r.T, 477e-9), T2_r=t2_from(Jr, r.T, 623e-9),
                L2_g=Jg * k ** 2 / (1 + Jg * k ** 2), L2_r=Jr * k ** 2 / (1 + Jr * k ** 2),
                Mtot=Mtot, M1=M1, M2=M2, m2_min=r.M2, k1=r.k1)


def main():
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
    E = pd.read_csv(HERE + 'giant-eclipsers.csv')
    out = []
    F0 = pd.read_csv(HERE + 'giant-eclipse-fits.csv').set_index('source_id') if MASK else None
    for ecl in E.itertuples():
        r = SimpleNamespace(source_id=ecl.source_id, **T.loc[ecl.source_id].to_dict())
        hw = None
        if MASK and ecl.source_id in F0.index and np.isfinite(F0.loc[ecl.source_id, 'aR']):
            hw = max(1.5 * r.durA_h / 24, 0.5, 0.75 * t14(F0.loc[ecl.source_id], r) + 0.1)
        try: d = fit_one(r, ecl, hw)
        except Exception as ex: d = dict(source_id=ecl.source_id, err=str(ex)[:80])
        if d: out.append(d); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()}, flush=True)
    D = pd.DataFrame(out); D.to_csv(HERE + ('giant-eclipse-fits-mask.csv' if MASK else 'giant-eclipse-fits.csv' if not DU else f'giant-eclipse-fits-ld{DU:+.1f}.csv'), index=False, float_format='%.6g')


if __name__ == '__main__':
    main()

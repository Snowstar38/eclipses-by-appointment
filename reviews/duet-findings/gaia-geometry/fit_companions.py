"""Fit the primary eclipses of Gaia SB1 systems with a low-mass companion (kind-0 conjunction,
TIC dwarf host) from the house raw-SAP eclipse windows, and derive the companion's radius and mass.
Usage: python fit_companions.py <repo root> companion-fits.csv   (numpy, scipy, pandas; about 5 min on 4 cores)
Environment: NPROC (workers), LD_SHIFT (added to u1, for the limb-darkening test), ONLY (comma-separated review ids)."""
import sys, os, glob, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(__file__)); import transit
root, outp = sys.argv[1], sys.argv[2]
G = 2.959122083e-4      # AU^3 / (Msun day^2)
AU_RSUN = 215.032
cs = pd.read_csv(f'{root}/reviews/duet-findings/gaia-geometry/companion-size.csv')
tic = pd.read_csv(f'{root}/reviews/duet-findings/masses/tic-records.csv').set_index('ID')
win = {}
for f in glob.glob(f'{root}/reviews/**/*raw-windows.csv', recursive=True):
    win.setdefault(f.split('/')[-2], f)
sel = cs[(cs.r1 < 1.6) & (cs.m2 < 0.8)].copy()
if os.environ.get('ONLY'): sel = sel[sel.review_id.isin(os.environ['ONLY'].split(','))]
def ld(teff):        # TESS quadratic, dwarfs (approximate Claret 2017 trend)
    du = float(os.environ.get('LD_SHIFT', 0))
    return float(np.clip(0.38 - (teff - 5500) * 1.0e-4 + du, 0.05, 0.65)), 0.22
def m2_from_fm(fm, m1, sini):
    m2 = 0.3
    for _ in range(60): m2 = (fm * (m1 + m2)**2)**(1/3) / sini
    return m2
def fit_one(r):
    key = r.review_id if r.review_id in win else str(r.tic)
    if key not in win: return None
    d = pd.read_csv(win[key]); mfile = glob.glob(os.path.dirname(win[key]) + '/*measurements.json')
    g = json.load(open(f'{root}/{r.source}')).get(str(r.tic), {})
    om = np.radians(g.get('omega_deg', 0.0)); e = float(r.e); P = float(r.P)
    if not mfile: return None
    evs = json.load(open(mfile[0])).get('events')
    if not evs: return None
    ev = {(x.get('sector'), x.get('cycle')): x for x in evs if 'mid_btjd' in x}
    t_all, f_all, cyc, texp = [], [], [], []
    for (s, c), gg in d.groupby(['sector', 'cycle']):
        x = ev.get((s, c))
        if x is None or len(gg) < 15: continue
        t_all.append(gg.btjd.values - x['mid_btjd']); f_all.append(gg.normalized_raw_sap.values)
        cyc.append(np.full(len(gg), len(texp))); texp.append(np.median(np.diff(gg.btjd.values)))
    if not t_all: return None
    t = np.concatenate(t_all); f = np.concatenate(f_all); ci = np.concatenate(cyc)
    te = np.array(texp)[ci]
    ok = np.isfinite(f); t, f, ci, te = t[ok], f[ok], ci[ok], te[ok]
    T = tic.loc[r.tic]; u1, u2 = ld(T.Teff if np.isfinite(T.Teff) else 5800)
    depth = 1 - np.percentile(f[np.abs(t) < 0.02], 50) if (np.abs(t) < 0.02).sum() > 2 else 1 - f.min()
    dur = g.get('observed_duration_hours', 4) / 24
    def model(p, ret=False):
        dt, k, b, lw = p; w = np.exp(lw)
        m = transit.lightcurve(t, dt, k, b, w, u1, u2, te)
        res = np.empty_like(f); coefs = []
        for j in np.unique(ci):
            s_ = ci == j; A = np.vstack([m[s_], m[s_] * t[s_]]).T
            c, *_ = np.linalg.lstsq(A, f[s_], rcond=None); res[s_] = f[s_] - A @ c
        return res
    best = None
    for b0 in (0.1, 0.5, 0.8):
        k0 = np.sqrt(max(depth, 1e-4)); w0 = 2 * np.sqrt(max((1 + k0)**2 - b0**2, 0.05)) / max(dur, 0.02)
        try:
            sol = least_squares(model, [0.0, k0, b0, np.log(w0)], bounds=([-0.05, 0.005, 0, -3], [0.05, 0.8, 1.5, 6]), x_scale=[0.005, 0.02, 0.1, 0.1])
        except Exception as ex:
            pass
        else:
            if best is None or sol.cost < best.cost: best = sol
        continue
    if best is None: return None
    dt, k, b, lw = best.x; w = np.exp(lw)
    J = best.jac; res = best.fun; s2 = (res**2).sum() / max(len(res) - 4 - 2 * len(texp), 1)
    try: cov = np.linalg.inv(J.T @ J) * s2; perr = np.sqrt(np.diag(cov))
    except Exception: perr = np.full(4, np.nan)
    gfac = (1 + e * np.sin(om)) / np.sqrt(1 - e**2)          # speed factor at the kind-0 conjunction
    aR = w * P / (2 * np.pi * gfac)                         # a / R1
    rsep = aR * (1 - e**2) / (1 + e * np.sin(om))           # separation at conjunction / R1
    cosi = min(b / rsep, 1); sini = np.sqrt(1 - cosi**2)
    m1 = float(T['mass']) if np.isfinite(T['mass']) else float(r.m1)
    contr = float(T.contratio) if np.isfinite(T.contratio) else 0.0
    m2 = m2_from_fm(float(r.fm), m1, sini)
    a_rsun = (G * (m1 + m2) * P**2 / (4 * np.pi**2))**(1/3) * AU_RSUN
    R1dyn = a_rsun / aR
    kc = k * np.sqrt(1 + contr)                             # undo TIC-ratio dilution of the raw SAP
    out = (dict(review_id=r.review_id, tic=r.tic, tier=r.tier, P=P, e=e, omega_deg=np.degrees(om), fm=r.fm,
        teff=T.Teff, logg=T.logg, m1_tic=m1, r1_tic=T.rad, contratio=contr, n_cycles=len(texp), n_pts=len(t),
        k=k, k_err=perr[1], b=b, b_err=perr[2], aR=aR, aR_err=aR * perr[3], inc_deg=np.degrees(np.arccos(cosi)),
        rms_ppt=1e3 * np.sqrt(s2), m2=m2, R1_dyn=R1dyn, R1_ratio=R1dyn / T.rad if np.isfinite(T.rad) else np.nan,
        R2_dyn=kc * R1dyn, R2_tic=kc * T.rad, k_corr=kc))
    print(r.review_id, f"k={k:.4f}±{perr[1]:.4f} b={b:.2f} a/R={aR:.1f} m2={m2:.3f} R2dyn={kc*R1dyn:.3f} R2tic={kc*T.rad:.3f} R1dyn/tic={R1dyn/T.rad:.2f}", flush=True)
    return out
def safe_fit(r):
    try: return fit_one(r)
    except Exception as ex:
        print(r.review_id, 'skipped:', type(ex).__name__, ex, flush=True); return None
if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(int(os.environ.get('NPROC', 4))) as pool:
        rows = [x for x in pool.imap_unordered(safe_fit, [r for _, r in sel.iterrows()], chunksize=1) if x]
    pd.DataFrame(rows).to_csv(outp, index=False); print('fitted', len(rows))

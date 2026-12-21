"""Shared tools for the Gaia-disagreement stars: light-curve sources per sector, empirical eclipse template, per-event
template timing, Gaia DR4 G epoch photometry, Gaia SB orbit conjunctions.
Timing method: each event is cut to +-3 widths, divided by a straight line fitted to the light outside +-0.7 widths
(clipped), and fitted with an empirical template (median fold of all <= 10-min-cadence events of the star, rebuilt once
on the fitted times; boxcar-averaged to the event's cadence) for a time shift, a depth scale and a linear baseline.
Errors: delta chi2 = 1 with chi2 scaled to the event's residual scatter. Second method: the same fit on a second
product (cube 3 x 3 aperture, TESS-SPOC SAP, QLP SAP with the clock of duet-findings/timing/time_offsets.py).
Imported by the per-star scripts; nothing to run here."""
import os, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lcs
STAGE = os.path.join(lcs.REV, '2026-12-20-next-400')
SCREEN = os.path.join(lcs.REV, '2026-12-20-second-look-screen')
T_REF = 936.875            # Gaia DR4 reference epoch J2017.5 as BTJD (TCB/TDB difference ignored: 20 s)


def source(tic, s, kind):
    """(t, f, clean) for kind in cube3, cube5, tspoc, qlp; all finite frames, clean = no quality flag."""
    ra, dec = lcs.STARS[tic]
    if kind.startswith('cube'):
        d = lcs.load_cube(tic, s); m = d['fin']; f = d['ap3' if kind == 'cube3' else 'ap5']
        return d['t'][m], f[m]/np.median(f[d['good']]), d['good'][m]
    p = lcs.load_prod(tic, s, 'tess-spoc' if kind == 'tspoc' else 'qlp')
    if p is None: return None
    m = np.isfinite(p['t']) & np.isfinite(p['sap']) & (p['sap'] > 0); t = p['t'][m]
    if kind == 'qlp':
        import time_offsets as TO
        t = t - TO.correction_min(np.full(len(t), s), t, ra, dec, tic=str(tic))/1440.0
    return t, p['sap'][m]/np.median(p['sap'][m & (p['q'] == 0)]), (p['q'][m] == 0)


def kinds(tic, s):
    k = []
    if s in lcs.LOC[tic]: k += ['cube3', 'cube5']
    for a, b in (('tess-spoc', 'tspoc'), ('qlp', 'qlp')):
        if a in lcs.PROD[tic].get(s, ()): k.append(b)
    return k


def window(t, f, tc, w, span=3.0, deg=1):
    m = np.abs(t - tc) < span*w
    x, y = t[m] - tc, f[m].copy()
    o = np.abs(x) > 0.75*w
    if o.sum() < 8 or (x[o] < 0).sum() < 3 or (x[o] > 0).sum() < 3: return None
    for _ in range(3):
        c = np.polyfit(x[o], y[o], deg); r = y[o] - np.polyval(c, x[o]); sd = 1.4826*np.median(np.abs(r - np.median(r))) + 1e-9
        keep = np.abs(r) < 4*sd
        if keep.all(): break
        xo, yo = x[o][keep], y[o][keep]; o = np.isin(x, xo) & o
    return x, y/np.polyval(c, x), sd


class Template:
    def __init__(self, w, nb=61):
        self.w = w; self.g = np.linspace(-0.8*w, 0.8*w, nb); self.v = np.zeros(nb)

    def build(self, xs, ys):
        x = np.concatenate(xs); y = np.concatenate(ys); h = (self.g[1] - self.g[0])
        v = np.array([np.median(1 - y[np.abs(x - g) < h]) if (np.abs(x - g) < h).sum() > 2 else np.nan for g in self.g])
        v = np.interp(self.g, self.g[np.isfinite(v)], v[np.isfinite(v)])
        v = np.convolve(np.pad(v, 2, mode='edge'), np.ones(3)/3, 'same')[2:-2]
        taper = np.clip((0.8*self.w - np.abs(self.g))/(0.15*self.w), 0, 1); self.v = v*taper; self.depth = self.v.max()

    def __call__(self, x, cad=0.0):
        if cad <= 0.003: return np.interp(x, self.g, self.v, left=0, right=0)
        k = np.linspace(-0.5, 0.5, 7)*cad
        return np.mean([np.interp(x + a, self.g, self.v, left=0, right=0) for a in k], axis=0)


def fit_event(x, y, tpl, cad, half=None, step=0.5/1440):
    """shift (d), err (d), depth scale, depth-scale err, rms"""
    half = half or 0.3*tpl.w; sh = np.arange(-half, half + step, step); c2 = np.empty(len(sh)); A = np.empty(len(sh))
    for i, s in enumerate(sh):
        M = np.vstack([np.ones_like(x), x, -tpl(x - s, cad)]).T; c, *_ = np.linalg.lstsq(M, y, rcond=None)
        c2[i] = np.sum((y - M @ c)**2); A[i] = c[2]
    i = int(np.argmin(c2)); s2 = c2[i]/max(len(x) - 4, 1)
    ok = sh[(c2 - c2[i])/s2 < 1]; err = max(0.5*(ok.max() - ok.min()), step)
    if 0 < i < len(sh) - 1:
        a, b, c = c2[i - 1], c2[i], c2[i + 1]; d = 0.5*(a - c)/(a - 2*b + c) if (a - 2*b + c) > 0 else 0
        best = sh[i] + d*step; curv = (a - 2*b + c)/step**2/s2
        if curv > 0: err = max(math.sqrt(2/curv), step/2)
    else: best = sh[i]
    M = np.vstack([np.ones_like(x), x, -tpl(x - sh[i], cad)]).T; cov = np.linalg.inv(M.T @ M)*s2
    return best, err, A[i], math.sqrt(cov[2, 2]), math.sqrt(s2), (i == 0 or i == len(sh) - 1)


def time_star(tic, P, T, w, sectors, prefer=('tspoc', 'cube3', 'qlp'), phase=0.0, passes=2, log=print):
    """Template timing of every event at T + (n + phase) P in every product. Returns DataFrame of all (event, product)
    fits and the template."""
    wins = {}
    for s in sectors:
        for k in kinds(tic, s):
            src = source(tic, s, k)
            if src is None: continue
            t, f, clean = src
            if len(t) < 50: continue
            cad = float(np.median(np.diff(t)))
            for n in range(int(np.floor((t.min() - T)/P - phase)) - 1, int(np.ceil((t.max() - T)/P - phase)) + 2):
                tc = T + (n + phase)*P
                inn = np.abs(t - tc) < 0.5*w
                if inn.sum() < max(3, 0.5*w/cad*0.4): continue
                wd = window(t, f, tc, w)
                if wd is None: continue
                x, y, sd = wd
                if (np.abs(x) < 0.5*w).sum() < 3 or ((x < -0.3*w) & (x > -0.9*w)).sum() < 1 or ((x > 0.3*w) & (x < 0.9*w)).sum() < 1: continue
                cl = clean[np.abs(t - tc) < 3*w]
                wins[(s, n, k)] = dict(x=x, y=y, cad=cad, tc=tc, flagged=float(np.mean(~cl[np.abs(x) < 0.6*w])))
    tpl = Template(w); shifts = {key: 0.0 for key in wins}
    for it in range(passes + 1):
        xs, ys = [], []
        for (s, n, k), v in wins.items():
            if v['cad'] > 0.008 or v['flagged'] > 0.5 or k not in prefer[:2]: continue
            xs.append(v['x'] - shifts[(s, n, k)]); ys.append(v['y'])
        if not xs:
            for (s, n, k), v in wins.items():
                xs.append(v['x'] - shifts[(s, n, k)]); ys.append(v['y'])
        tpl.build(xs, ys); rows = []
        for (s, n, k), v in wins.items():
            b, e, A, eA, rms, edge = fit_event(v['x'], v['y'], tpl, v['cad'])
            shifts[(s, n, k)] = b
            rows.append(dict(sector=s, product=k, cycle=n, t_mid=v['tc'] + b, t_err_min=e*1440, depth_ppt=1e3*A*tpl.depth, depth_err=1e3*eA*tpl.depth,
                             rms_ppt=1e3*rms, cadence_min=v['cad']*1440, flagged_frac=round(v['flagged'], 2), edge=edge, n_in=int((np.abs(v['x']) < 0.5*w).sum())))
    return pd.DataFrame(rows).sort_values(['cycle', 'product']).reset_index(drop=True), tpl, wins


def linfit(n, t, e):
    """weighted line t = T + n P about the weighted mean cycle; returns P, eP, T at cycle 0, chi2, T at pivot, eT pivot, pivot"""
    n = np.asarray(n, float); t = np.asarray(t, float); w = 1/np.asarray(e, float)**2
    nb = np.sum(w*n)/np.sum(w); S = np.sum(w*(n - nb)**2)
    if S <= 0: return None
    P = np.sum(w*(n - nb)*t)/S; Tp = np.sum(w*t)/np.sum(w)
    chi = np.sum(w*(t - Tp - P*(n - nb))**2)
    return dict(P=P, eP=1/math.sqrt(S), T0=Tp - P*nb, chi2=chi, Tpiv=Tp, eTpiv=1/math.sqrt(np.sum(w)), npiv=nb, dof=len(n) - 2)


def gaia_visits(tic=None, source_id=None, neighbours=False):
    """Gaia DR4 G epoch photometry: BTJD (TDB), relative flux, CCD count; visits with >= 5 CCDs."""
    from astropy.time import Time
    if neighbours:
        v = pd.read_csv(os.path.join(SCREEN, 'followup', 'neighbour-visits.csv'), dtype={'source_id': str, 'dr3_source_id': str}); v = v[v.source_id == str(source_id)]
    else:
        v = pd.read_csv(os.path.join(STAGE, 'trial', 'visits.csv'), dtype={'tic': str}); v = v[v.tic == str(tic)]
    v = v[(v.g_n_obs >= 5) & np.isfinite(v.g_mag) & np.isfinite(v.g_obs_time)]
    t = Time(v.g_obs_time.values + 2455197.5, format='jd', scale='tcb').tdb.jd - 2457000.0
    return t, 10**(-0.4*(v.g_mag.values - np.median(v.g_mag.values))), v.g_n_obs.values, np.median(v.g_mag.values)


def gaia_chi(t, f, tpl, T, P, phase2=None, tpl2=None):
    a = -tpl(((t - T + P/2) % P) - P/2); cols = [np.ones_like(t), a]
    if phase2 is not None: cols.append(-(tpl2 or tpl)(((t - T - phase2*P + P/2) % P) - P/2))
    M = np.vstack(cols).T; c, *_ = np.linalg.lstsq(M, f, rcond=None); r = f - M @ c
    return float(np.sum(r**2)), c, r


def orbit(tic):
    o = pd.read_csv(os.path.join(STAGE, 'orbits', 'orbit-inputs.csv'), dtype={'tic': str}); o = o[o.tic == str(tic)].iloc[0]
    q = np.array([o.period, o.eccentricity, math.radians(o.arg_periastron), o.t_periastron + T_REF])
    er = np.array([o.period_error, o.eccentricity_error, math.radians(o.arg_periastron_error), o.t_periastron_error])
    C = np.eye(4)
    for b in range(1, 4):
        for a in range(b): C[a, b] = C[b, a] = o[f'corr_{a}{b}']
    return q, er, C, o.solution


def draws(q, er, C, n=20000, seed=7):
    vals, vecs = np.linalg.eigh(C); z = np.random.default_rng(seed).normal(size=(4, n))
    d = q[:, None] + er[:, None]*((vecs*np.sqrt(np.maximum(vals, 0))) @ z); d[1] = np.clip(d[1], 0, 0.99)
    return d


def mean_anom(nu, e):
    E = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2)); return E - e*np.sin(E)


def conj(q, side):
    """time of conjunction: A = the SB1 (primary) star behind (nu = pi/2 - omega), B = in front (nu = 3 pi/2 - omega)"""
    P, e, w, Tp = q; nu = (np.pi/2 if side == 'A' else 3*np.pi/2) - w
    nu = (nu + np.pi) % (2*np.pi) - np.pi
    return Tp + mean_anom(nu, e)/(2*np.pi)*P


def sep(q, side):
    """star separation at conjunction in units of a"""
    P, e, w, Tp = q; nu = (np.pi/2 if side == 'A' else 3*np.pi/2) - w
    return (1 - e**2)/(1 + e*np.cos(nu))


def diff_centroid(tic, s, tc, w):
    """Difference image (out-of-eclipse minus in-eclipse mean frames) from the cube cutout: centroid of the lost light
    against the star's own centroid, both flux-weighted over the 5 x 5 pixels on the star. Returns offsets in arcsec
    (21 arcsec per pixel), the summed loss / summed star flux (ppt) and the S/N of the loss."""
    d = lcs.load_cube(tic, s, pixels=True); t = d['t']; cb = d['cube']; py, px = d['py'], d['px']
    fin = d['fin']; i = fin & (np.abs(t - tc) < 0.25*w); o = fin & (np.abs(t - tc) > 0.75*w) & (np.abs(t - tc) < 2.0*w)
    if i.sum() < 3 or o.sum() < 6: return None
    sub = cb[py - 2:py + 3, px - 2:px + 3]; im = sub[:, :, o].mean(axis=2); df = im - sub[:, :, i].mean(axis=2)
    yy, xx = np.mgrid[-2:3, -2:3]
    cs = (np.sum(im*xx)/im.sum(), np.sum(im*yy)/im.sum()); dfc = np.clip(df, 0, None); cd = (np.sum(dfc*xx)/dfc.sum(), np.sum(dfc*yy)/dfc.sum())
    noise = np.std(sub[:, :, o].sum(axis=(0, 1)))/math.sqrt(i.sum())
    return 21*(cd[0] - cs[0]), 21*(cd[1] - cs[1]), 1e3*df.sum()/im.sum(), df.sum()/noise

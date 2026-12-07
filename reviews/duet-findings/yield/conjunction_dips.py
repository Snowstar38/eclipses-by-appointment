"""A scan of the ellipsoidal giants for eclipses hidden in their tides: for every main-search target of the ellipsoidal
test (R1 > 2.5 Rsun, P <= 28 d, significance >= 20), a quartic is fitted to each cycle's light curve on either side of a
trial centre and the mean residual inside the centre is the dip; the dips are stacked over cycles at 200 trial centres
spanning the orbit, and the dip at Gaia's conjunctions A and B is compared with the spread of dips at all other phases.
Widths scale with the expected eclipse duration, R1/a/pi of the orbit in phase (R1 photometric, a from the yield model's
masses): w_in = max(0.012, 0.5 R1/a/pi), the fit uses w_in*1.5 to w_in*4.5 (capped at 0.2). A target is flagged when the
dip at A or at B (the most negative within +-max(0.01, sigma_T/P) of the conjunction) lies more than 5 robust sigma
below the median of the phases away from both conjunctions, and below every one of them.
Light curves: QLP SAP_FLUX at their standard bucket paths (sectors <= 98, quality 0, 30-min bins, each sector normalised).
Run from the repository root: python3 reviews/duet-findings/yield/conjunction_dips.py  (QLP files are cached under
$TMPDIR/qlp-ellipsoidal-main, the same cache as ellipsoidal_main.py; writes conjunction-dips.csv and
conjunction-dips-output.txt)."""
import os, glob, urllib.request, numpy as np, pandas as pd, concurrent.futures as cf
from astropy.io import fits
HERE = 'reviews/duet-findings/yield'
LCD = os.environ.get('LCD', os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-ellipsoidal-main')); os.makedirs(LCD, exist_ok=True)
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def files(tic, ra, dec):
    from tess_stars2px import tess_stars2px_function_entry as s2p
    out = []
    for s in sorted(set(int(x) for x in s2p(tic, ra, dec)[3] if int(x) <= 98)):
        t = f'{tic:016d}'; p = f'{LCD}/{tic}_s{s:03d}.fits'
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits', p)
            except Exception: continue
        out.append(p)
    return out

def load(paths):
    T, F, S = [], [], []
    for p in paths:
        try: x = fits.open(p)[1].data
        except Exception: continue
        t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
        if len(t) < 200: continue
        k = np.floor((t - t[0])*48).astype(int); _, inv, c = np.unique(k, return_inverse=True, return_counts=True)
        tb, fb = np.bincount(inv, t)/c, np.bincount(inv, f)/c
        T.append(tb); F.append(fb/np.median(fb)); S.append(np.full(len(tb), int(p[-8:-5])))
    if not T: return None
    T, F, S = map(np.concatenate, (T, F, S)); o = np.argsort(T); return T[o], F[o], S[o]

def stacked(T, F, S, c0, P, w_in, deg=4):
    w_mask, w_out = 1.5*w_in, min(0.2, 4.5*w_in); d, ww = [], []
    for n in range(int(np.floor((T.min() - c0)/P)) - 1, int(np.ceil((T.max() - c0)/P)) + 1):
        tc = c0 + n*P; x = (T - tc)/P; m = np.abs(x) < w_out
        if m.sum() < 0.5*2*w_out*P*48: continue
        if len(np.unique(S[m])) > 1: continue
        xx, ff = x[m], F[m]; o = np.abs(xx) > w_mask; i = np.abs(xx) < w_in
        if (xx < -w_mask).sum() < 15 or (xx > w_mask).sum() < 15 or i.sum() < 0.5*2*w_in*P*48: continue
        c = np.polyfit(xx[o], ff[o], deg); r = ff[o] - np.polyval(c, xx[o]); s = np.std(r)
        d.append(np.mean(ff[i] - np.polyval(c, xx[i]))); ww.append(1/(s**2/i.sum() + 1e-12))
    if len(d) < 2: return np.nan, 0
    d, ww = np.array(d), np.array(ww)
    return np.median(d), len(d)

def percycle(T, F, S, c0, P, w_in, deg=4):
    w_mask, w_out = 1.5*w_in, min(0.2, 4.5*w_in); out = []
    for n in range(int(np.floor((T.min() - c0)/P)) - 1, int(np.ceil((T.max() - c0)/P)) + 1):
        tc = c0 + n*P; x = (T - tc)/P; m = np.abs(x) < w_out
        if m.sum() < 0.5*2*w_out*P*48 or len(np.unique(S[m])) > 1: continue
        xx, ff = x[m], F[m]; o = np.abs(xx) > w_mask; i = np.abs(xx) < w_in
        if (xx < -w_mask).sum() < 15 or (xx > w_mask).sum() < 15 or i.sum() < 0.5*2*w_in*P*48: continue
        c = np.polyfit(xx[o], ff[o], deg); out.append(np.mean(ff[i] - np.polyval(c, xx[i])))
    return np.array(out)

def conjA(r):
    e = float(r.eccentricity); w = np.radians(float(r.arg_periastron)); nu = np.pi/2 - w
    E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); M = E - e*np.sin(E)
    return r.t_periastron + 389.0 + M/(2*np.pi)*r.period

def conjB_offset(r):  # phase of conjunction B after A (true anomaly 270 deg - omega)
    e = float(r.eccentricity); w = np.radians(float(r.arg_periastron))
    def M(nu): E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); return E - e*np.sin(E)
    return ((M(3*np.pi/2 - w) - M(np.pi/2 - w))/(2*np.pi)) % 1

def one(r):
    from types import SimpleNamespace
    r = SimpleNamespace(**r) if isinstance(r, dict) else r
    lc = load(files(int(r.tic), float(r.ra), float(r.dec)))
    if lc is None: return None
    T, F, S = lc; P = float(r.period); a = (r.M1 + r.M2)**(1/3)*(P/365.25)**(2/3)*215.03
    w_in = max(0.012, 0.5*r.R1/a/np.pi); tA = conjA(r); fB = conjB_offset(r)
    ph = (np.arange(200) + 0.5)/200; dd = np.array([stacked(T, F, S, tA + p*P, P, w_in)[0] for p in ph])
    nA = stacked(T, F, S, tA, P, w_in)[1]
    tol = max(0.01, float(r.sigma_T)/P)
    near = lambda c: np.abs(((ph - c + 0.5) % 1) - 0.5) <= tol
    away = ~near(0) & ~near(fB) & (np.abs(((ph + 0.5) % 1) - 0.5) > 2*w_in) & (np.abs(((ph - fB + 0.5) % 1) - 0.5) > 2*w_in)
    if np.isfinite(dd[away]).sum() < 20 or not np.isfinite(dd[near(0)]).any() or not np.isfinite(dd[near(fB)]).any(): return None
    med = np.nanmedian(dd[away]); mad = 1.4826*np.nanmedian(np.abs(dd[away] - med))
    dA = np.nanmin(dd[near(0)]); dB = np.nanmin(dd[near(fB)])
    pA = ph[near(0)][np.nanargmin(dd[near(0)])]; pB = ph[near(fB)][np.nanargmin(dd[near(fB)])]
    cons = {}
    for nm, p0 in (('A', pA), ('B', pB)):
        v = percycle(T, F, S, tA + p0*P, P, w_in)
        ctl = np.concatenate([percycle(T, F, S, tA + (p0 + q)*P, P, w_in) for q in (0.25, 0.75)])
        cons[nm] = (len(v), int(np.sum(v < 0)), np.median(v)*1e3 if len(v) else np.nan,
                    np.median(np.abs(ctl))*1e3 if len(ctl) else np.nan)
    return dict(tic=int(r.tic), P=P, R1_over_a=r.R1/a, w_in=w_in, sigma_T_phase=tol, cycles=nA, n_sectors=len(np.unique(S)),
                A_inphase=r.A_inphase, A_pred=r.A_pred, dip_A_ppt=dA*1e3, dip_B_ppt=dB*1e3, away_median_ppt=med*1e3,
                away_rsigma_ppt=mad*1e3, away_min_ppt=np.nanmin(dd[away])*1e3, zA=(dA - med)/mad, zB=(dB - med)/mad,
                nA_cyc=cons['A'][0], nA_neg=cons['A'][1], A_cyc_median_ppt=cons['A'][2], A_ctl_ppt=cons['A'][3],
                nB_cyc=cons['B'][0], nB_neg=cons['B'][1], B_cyc_median_ppt=cons['B'][2], B_ctl_ppt=cons['B'][3])

if __name__ == '__main__':
    m = pd.read_csv(os.path.join(HERE, 'ellipsoidal-main.csv'))
    g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
    d = m.merge(g[['tic', 'ra', 'dec', 'period', 't_periastron', 'eccentricity', 'arg_periastron']], on='tic')
    d['eccentricity'] = d.eccentricity.fillna(0.); d['arg_periastron'] = d.arg_periastron.fillna(90.)
    with cf.ProcessPoolExecutor(os.cpu_count()) as ex: res = [x for x in ex.map(one, d.to_dict("records"), chunksize=4) if x]
    R = pd.DataFrame(res)
    R['flag'] = ((R.zA < -5) & (R.dip_A_ppt < R.away_min_ppt)) | ((R.zB < -5) & (R.dip_B_ppt < R.away_min_ppt))
    def ok(n, k, med, ctl): return (n >= 3) & (k >= 0.8*n) & (med < -1.0) & (med < -3*ctl)
    R['consistent'] = R.flag & (ok(R.nA_cyc, R.nA_neg, R.A_cyc_median_ppt, R.A_ctl_ppt) | ok(R.nB_cyc, R.nB_neg, R.B_cyc_median_ppt, R.B_ctl_ppt))
    sysc = pd.read_csv('overview/systems.csv'); known = set(pd.to_numeric(sysc.tic, errors='coerce').dropna().astype(int))
    R['in_systems_csv'] = R.tic.isin(known)
    R.round(4).to_csv(os.path.join(HERE, 'conjunction-dips.csv'), index=False)
    P_(f'{len(R)} targets scanned ({int((R.cycles >= 2).sum())} with two or more usable cycles at A); flagged on the stack: {int(R.flag.sum())}; '
       f'consistent (3+ cycles, 80% negative, median below -1 ppt and below -3 times the quadrature controls): {int(R.consistent.sum())}, '
       f'of which in overview/systems.csv: {int((R.consistent & R.in_systems_csv).sum())}')
    for r in R[R.consistent].sort_values('zA').itertuples():
        P_(f'  TIC {r.tic}: P {r.P:.3f} d, R1/a {r.R1_over_a:.2f}, {r.n_sectors} sectors; dip A {r.dip_A_ppt:+.1f} ppt (z {r.zA:+.1f}), '
           f'B {r.dip_B_ppt:+.1f} (z {r.zB:+.1f}); other phases median {r.away_median_ppt:+.2f}, rsigma {r.away_rsigma_ppt:.2f}, min {r.away_min_ppt:+.1f}; tide {r.A_inphase:.1f} vs {r.A_pred:.1f} ppt; per cycle A {r.nA_neg}/{r.nA_cyc} neg, median {r.A_cyc_median_ppt:+.1f}, B {r.nB_neg}/{r.nB_cyc}, {r.B_cyc_median_ppt:+.1f} (controls {r.A_ctl_ppt:.1f}, {r.B_ctl_ppt:.1f}){' [systems.csv]' if r.in_systems_csv else ''}')
    P_('flagged on the stack but not consistent per cycle: ' + ', '.join(str(t) for t in R[R.flag & ~R.consistent].tic))
    open(os.path.join(HERE, 'conjunction-dips-output.txt'), 'w').write('\n'.join(OUT) + '\n')

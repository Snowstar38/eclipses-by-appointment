"""Gaia DR4 G-band epochs of the 24 unplaced probable systems, set against their TESS eclipses on one clock.

For each row with a QLP light curve: the TESS period and epoch come from a box fold of every QLP sector (SAP_FLUX,
quality 0, a running median of max(1.5 d, 6 widths) divided out) within 3 widths' drift of the catalogue period; the
folded TESS curve (bins of 1/8 width) is the template. Gaia's G magnitudes (BTJD = g_obs_time - 1802.5; transits more
than 0.8 mag from the median dropped) are fitted as c + a * template(phase), with a jitter from the out-of-eclipse
scatter. a ~ 1 means the target's own Gaia source dims as deeply as TESS sees (more where TESS is diluted); a ~ 0 with
points in the eclipse core means it does not. Checks: a period scan over +-40 TESS period errors (P D / span / 2), and
2000 random epochs at the TESS period. Rows whose TESS curve is a double wave are also tested for narrow eclipses
under a four-harmonic fit. R1834 (no QLP) is tested on Gaia alone: a phase-binned variance scan over 1-10 cycles/day.

Inputs: catalogue/systems-table.csv, novelty/probable-checks.csv (TIC ids),
reviews/2026-12-10-earthshine-run115-asks/ep/<dr3 id>.csv, QLP from stpubdata (sectors 1-98).
Writes novelty/gaia-epoch-unplaced.csv and novelty/gaia-epoch-unplaced-output.txt. Needs numpy, pandas, scipy, astropy.
Run from the repo root: python reviews/duet-findings/novelty/gaia_epoch_unplaced.py
"""
import os, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.ndimage import median_filter

D = 'reviews/duet-findings/'
EP = 'reviews/2026-12-10-earthshine-run115-asks/ep/'
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-unplaced'); os.makedirs(LCD, exist_ok=True)
UNPLACED = ('A3 A7 A10 A40 A53 C23 R217 R254 R678 R716 R723 R752 R754 R755 R769 R798 R855 R938 R1539 R1754 '
            'R1834 R1853 R1863 R1875').split()
ST = pd.read_csv('catalogue/systems-table.csv', dtype={'gaia_dr3_source_id': str}).set_index('row_id')
TIC = pd.read_csv(D + 'novelty/probable-checks.csv').set_index('review_id').tic
L = []
def p_(s=''): L.append(s); print(s)

def num(x, d):
    try:
        v = float(str(x).replace('–', '-').split('-')[0]); return v if v == v else d
    except Exception: return d

def url(tic, s):
    t = f'{int(tic):016d}'
    return (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
            f'hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits')

def sectors(tic):
    def ok(s):
        try: urllib.request.urlopen(urllib.request.Request(url(tic, s), method='HEAD'), timeout=30); return s
        except Exception: return None
    with cf.ThreadPoolExecutor(32) as ex: return [s for s in ex.map(ok, range(1, 99)) if s]

def qlp(r):
    T, F = [], []
    for s in sectors(TIC[r]):
        p = f'{LCD}/{TIC[r]}_s{s}.fits'
        if not os.path.exists(p): urllib.request.urlretrieve(url(TIC[r], s), p)
        d = fits.open(p)[1].data; t = np.asarray(d['TIME'], float); f = np.asarray(d['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (d['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
        if len(t) >= 50: T.append(t); F.append(f/np.median(f))
    return T, F

def detrend(T, F, win):
    out = []
    for t, f in zip(T, F):
        w = max(5, int(win/np.median(np.diff(t))) | 1); ff = np.empty_like(f)
        for k in np.split(np.arange(len(t)), np.where(np.diff(t) > 0.5)[0] + 1):
            n = min(w, len(k) if len(k) % 2 else len(k) - 1)
            ff[k] = f[k]/median_filter(f[k], size=max(n, 1), mode='nearest')
        out.append(ff)
    return out

def boxscan(t, f, P0, W, dP):
    best = (-np.inf,); sig = 1.4826*np.median(np.abs(f - np.median(f)))
    for P in np.linspace(P0 - dP, P0 + dP, 401):
        nb = int(np.ceil(P/(W/4))); b = (((t/P) % 1)*nb).astype(int); k = max(1, int(round(W/P*nb)))
        s = np.bincount(b, f - 1, nb); c = np.bincount(b, None, nb)
        cs = np.convolve(np.r_[s, s[:k]], np.ones(k), 'valid')[:nb]; cc = np.convolve(np.r_[c, c[:k]], np.ones(k), 'valid')[:nb]
        z = -cs/np.sqrt(np.maximum(cc, 1))/sig; i = np.argmax(z)
        if z[i] > best[0]: best = (z[i], P, (i + k/2)/nb*P, -cs[i]/max(cc[i], 1)*1e3)
    return best

def gaia(r):
    g = pd.read_csv(EP + ST.loc[r, 'gaia_dr3_source_id'] + '.csv'); g = g[np.isfinite(g.g_flux) & (g.g_flux > 0)]
    m = -2.5*np.log10(g.g_flux.values); e = 1.0857*g.g_flux_error.values/g.g_flux.values
    m = m - np.median(m); k = np.abs(m) < 0.8
    return (g.g_obs_time.values - 1802.5)[k], m[k], e[k], np.nanmedian(g.g_mag)

def template(t, f, P, t0, W):
    nb = int(np.ceil(P/(W/8))); b = ((((t - t0)/P) % 1)*nb).astype(int); tm = np.ones(nb)
    for i in range(nb):
        if (b == i).sum() >= 3: tm[i] = np.median(f[b == i])
    return lambda ph: np.interp((ph % 1)*nb, np.arange(nb) + 0.5, tm, period=nb)

def fit(m, w, pred):
    A = np.c_[np.ones_like(pred), pred]; s = np.sqrt(w)
    c, a = np.linalg.lstsq(A*s[:, None], m*s, rcond=None)[0]
    return a, np.sum(w*(m - c - a*pred)**2), np.sum(w*(m - np.average(m, weights=w))**2)

def narrow(T, F, P, t0, K=4):
    """Narrow dips at conjunction under a K-harmonic (plus quadratic) fit per sector; 1.5-h boxes. Harmonics to 12 model
    any feature wider than about P/12 at its phase, so a dip that survives them is narrower than a smooth ellipsoidal
    light curve can make."""
    t = np.concatenate(T); res = []
    for tt, ff in zip(T, F):
        ph = 2*np.pi*(tt - t0)/P; tc = (tt - tt.mean())/np.ptp(tt)
        A = np.column_stack([np.ones_like(tt), tc, tc**2] + [fn(k*ph) for k in range(1, K + 1) for fn in (np.cos, np.sin)])
        res.append(ff - A @ np.linalg.lstsq(A, ff, rcond=None)[0])
    res = np.concatenate(res); sig = 1.4826*np.median(np.abs(res)); ph = ((t - t0)/P) % 1; out = []
    for c0 in (0, 0.5):
        dd = np.abs(((ph - c0 + 0.5) % 1) - 0.5); k = dd < 0.75/24/P; o = dd > 2.25/24/P
        out.append(((np.median(res[o]) - res[k].mean())*1e3, sig/np.sqrt(k.sum())*1e3))
    return out

def verdict(r, jit):
    """on target: the TESS template fits Gaia at a ~ 1 (0.5-3), the scan's best period lies within 2 TESS errors and beats
    every other period by >= 100 in chi2. double wave on target: the same at >= 50, for rows whose TESS curve is an
    ellipsoidal double wave with narrow dips at its conjunctions (the eclipse itself is below Gaia's noise).
    tentative: >= 25 and above every random epoch. no test: no Gaia epoch in the eclipse core, or a TESS depth under
    three times Gaia's scatter. Otherwise not seen."""
    near = abs(r['scan_best_offset']) <= 2 and 0.5 <= r['a'] <= 3
    if near and r['scan_gain_vs_offpeak'] >= 100: return 'on target'
    if near and 'narrow_ppt_0' in r and r['scan_gain_vs_offpeak'] >= 50: return 'double wave on target'
    if near and r['scan_gain_vs_offpeak'] >= 25 and r['dchi2'] > r['random_epoch_max']: return 'tentative'
    if r['gaia_core_points'] == 0 or r['tess_depth_ppt'] < 3*jit*1e3: return 'no test'
    return 'not seen'

def main():
    rows = []
    for r in UNPLACED:
        s = ST.loc[r]; P0 = num(s.eclipse_period_d, num(s.gaia_orbit_period_d, np.nan)); W0 = num(s.primary_duration_h, 4.0)/24
        tg, mg, eg, gmag = gaia(r); rec = dict(row_id=r, gaia_dr3_source_id=s.gaia_dr3_source_id, G=round(gmag, 2), n_gaia=len(tg))
        T, F = qlp(r)
        if not T:
            rows.append(rec | dict(verdict='no QLP')); p_(f'{r}: no QLP light curve'); continue
        Fd = detrend(T, F, max(1.5, 6*W0)); t = np.concatenate(T); f = np.concatenate(Fd); span = np.ptp(t)
        dP = max(P0*W0/span*3, 1e-5); _, P, t0, _ = boxscan(t, f, P0, W0, dP)
        z, P, t0, dep, W = max([boxscan(t, f, P, w, dP/5) + (w,) for w in W0*np.array([0.5, 0.75, 1, 1.5, 2])], key=lambda x: x[0])
        t0 += np.round((np.median(t) - t0)/P)*P
        tm = template(t, f, P, t0, W); pred = lambda PP, TT=t0: -2.5*np.log10(np.clip(tm((tg - TT)/PP), 1e-3, None))
        p = pred(P); out = p < 0.1*max(p.max(), 1e-6)
        jit = np.sqrt(max(0, (1.4826*np.median(np.abs(mg[out] - np.median(mg[out]))))**2 - np.median(eg)**2)); w = 1/(eg**2 + jit**2)
        a, chi, chi0 = fit(mg, w, p); dPT = P*W/span/2
        grid = P + np.linspace(-40, 40, 4001)*dPT; ch = np.array([fit(mg, w, pred(x))[1] for x in grid]); i = np.argmin(ch)
        off = np.abs(grid - grid[i]) > 2*dPT
        rng = np.random.default_rng(1); nul = []
        for _ in range(2000):
            a2, c2, c0 = fit(mg, w, pred(P, t0 + rng.uniform(0.1, 0.9)*P)); nul.append(c0 - c2 if a2 > 0 else 0)
        nul = np.array(nul); tdep = -2.5e3*np.log10(1 - dep/1e3); core = p*1e3 > 0.5*tdep
        rec |= dict(sectors=len(T), P_tess=round(P, 7), t0_btjd=round(t0, 5), width_h=round(W*24, 2), tess_depth_ppt=round(dep, 1),
                    tess_z=round(z, 1), cycles_back=int(round((t0 - np.median(tg))/P)), gaia_core_points=int(core.sum()),
                    a=round(a, 2), dchi2=round(chi0 - chi, 1), random_epoch_max=round(nul.max(), 1),
                    scan_best_offset=round((grid[i] - P)/dPT, 1), scan_gain_vs_offpeak=round(ch[off].min() - ch[i], 1))
        p_(f'{r}: TESS P {P:.6f} (catalogue {P0}), t0 {t0:.4f}, width {W*24:.1f} h, {dep:.0f} ppt, {len(T)} sectors; '
           f'Gaia G {gmag:.2f}, {len(tg)} epochs, {core.sum()} in the eclipse core, {(t0 - np.median(tg))/P:.0f} cycles back')
        p_(f'   a = {a:.2f}, dchi2 = {chi0 - chi:.1f} (random epochs at this period: max {nul.max():.1f}); '
           f'period scan best at {(grid[i] - P)/dPT:+.1f} TESS errors, {ch[off].min() - ch[i]:.1f} below the best elsewhere')
        for j in np.where(core | (mg*1e3 > max(5*jit*1e3, 15)))[0]:
            p_(f'      BTJD {tg[j]:8.3f}: Gaia {mg[j]*1e3:+7.1f} mmag, TESS template {p[j]*1e3:+7.1f}')
        if r in ('R678', 'R1863', 'R1875'):
            (d0, e0), (d5, e5) = narrow(T, F, P, t0)
            (c0, f0), (c5, f5) = narrow(T, F, P, t0, 12)
            rec |= dict(narrow_ppt_0=round(d0, 2), narrow_ppt_05=round(d5, 2), narrow12_ppt_0=round(c0, 2), narrow12_ppt_05=round(c5, 2))
            p_(f'   double wave; narrow 1.5-h dips under four harmonics: {d0:.2f} +- {e0:.2f} ppt at phase 0, {d5:.2f} +- {e5:.2f} at 0.5; '
               f'under twelve: {c0:.2f} +- {f0:.2f} and {c5:.2f} +- {f5:.2f}')
        rec['verdict'] = verdict(rec, jit)
        p_(f"   verdict: {rec['verdict']}")
        rows.append(rec)
    # R1834: Gaia alone
    tg, mg, eg, gmag = gaia('R1834')
    def vr(PP, nb=12):
        b = (((tg/PP) % 1)*nb).astype(int); m = np.array([mg[b == i].mean() if (b == i).any() else 0 for i in range(nb)])
        return 1 - np.var(mg - m[b])/np.var(mg)
    fr = np.linspace(1, 10, 90001); v = np.array([vr(1/x) for x in fr]); top = np.argsort(-v)[:6]
    P0 = num(ST.loc['R1834', 'eclipse_period_d'], np.nan); b = (((tg/P0) % 1)*12).astype(int)
    prof = [np.median(mg[b == i])*1e3 for i in range(12)]
    p_(f'R1834 (Gaia alone, G {gmag:.2f}): top periods 1-10 c/d ' + ', '.join(f'{1/fr[i]:.6f} ({v[i]:.2f})' for i in top)
       + f'; catalogue {P0}; 12-bin profile at P (mmag): ' + ' '.join(f'{x:+.0f}' for x in prof))
    for rec in rows:
        if rec['row_id'] == 'R1834':
            hit = min(abs(1/fr[top[0]] - P0)/P0, abs(2/fr[top[0]] - P0)/P0) < 1e-4
            rec |= dict(gaia_best_period=round(1/fr[top[0]], 6), verdict='on target (Gaia alone)' if hit else 'not seen')
            p_(f"   verdict: {rec['verdict']}")
    pd.DataFrame(rows).to_csv(D + 'novelty/gaia-epoch-unplaced.csv', index=False)
    open(D + 'novelty/gaia-epoch-unplaced-output.txt', 'w').write('\n'.join(L) + '\n')

if __name__ == '__main__': main()

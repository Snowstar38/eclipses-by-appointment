"""The ellipsoidal test of ellipsoidal.py on the main appointment search (G < 11.5): evolved stars (R1 > 2.5 Rsun in
the yield model) with Gaia SB1 or SB2 orbits of P <= 28 d and significance >= 20.

Gaia's conjunction A (true anomaly 90 deg - omega, the convention of the search windows, which this reproduces to
0.06 d on the fresh band) comes from each row's period, t_periastron (days from JD 2457389.0), e and omega in
`reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv`; its error grows as
sqrt(sigma_Tp^2 + (n sigma_P)^2) over the n cycles from Gaia's epoch. Radii and companion minimum masses are
fresh_band_yield.py's (M1 = 1.4 Msun for giants). The sectors that hold each star come from tess-point, and the QLP
light curves from the public bucket at their standard paths (no archived sha256 for these; a missing file is
skipped). Fit, per-sector coherence and summary as in ellipsoidal.py.

Run from the repository root: python3 reviews/duet-findings/yield/ellipsoidal_main.py
Needs numpy, pandas, scipy, astropy, tess-point. Writes ellipsoidal-main.csv and ellipsoidal-main-output.txt.
"""
import importlib.util, os, sys, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ell', os.path.join(HERE, 'ellipsoidal.py')); ell = importlib.util.module_from_spec(spec); spec.loader.exec_module(ell)
spec = importlib.util.spec_from_file_location('fby', os.path.join(HERE, 'fresh_band_yield.py')); fby = importlib.util.module_from_spec(spec); spec.loader.exec_module(fby)
from tess_stars2px import tess_stars2px_function_entry as s2p
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
G, MSUN, RSUN, DAY = ell.G, ell.MSUN, ell.RSUN, ell.DAY
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-ellipsoidal-main'); os.makedirs(LCD, exist_ok=True)

g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
g = g[g.semi_amplitude_primary.notna() & g.t_periastron.notna()]
pops = {str(r.tic): {k: getattr(r, k) for k in ['parallax', 'phot_g_mean_mag', 'bp_rp', 'period', 'eccentricity', 'arg_periastron',
                                                  'semi_amplitude_primary', 'significance']} for r in g.itertuples()}
rows = pd.DataFrame(fby.stars(pops, {t: 1.0 for t in pops}))
rows['tic'] = rows.tic.astype(int)
d = rows.merge(g, on='tic')
d['A_pred'] = 1e3*1.3*(d.M2/d.M1)*(d.R1/d.a)**3
sel = d[(d.R1 > 2.5) & (d.P <= 28) & (d.significance_x >= 20)].copy()
P_(f'{len(sel)} main-search targets with R1 > 2.5 Rsun, P <= 28 d, significance >= 20')

def conjA(r):
    e = float(r.eccentricity) if np.isfinite(r.eccentricity) else 0.; w = np.radians(float(r.arg_periastron) if np.isfinite(r.arg_periastron) else 90.)
    nu = np.pi/2 - w; E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); M = E - e*np.sin(E)
    return r.t_periastron + 389.0 + M/(2*np.pi)*r.P

def url(tic, s):
    t = f'{tic:016d}'
    return f'{ell.BUCKET}qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'

def fetch(tic, ra, dec):
    out = []
    res = s2p(tic, ra, dec)
    for s in sorted(set(int(x) for x in res[3] if int(x) <= 98)):
        p = f'{LCD}/{tic}_s{s:03d}.fits'
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(url(tic, s), p)
            except Exception: continue
        out.append((s, p))
    return out

with cf.ThreadPoolExecutor(8) as ex:
    files = dict(zip(sel.tic, ex.map(lambda r: fetch(int(r.tic), float(r.ra), float(r.dec)), sel.itertuples())))

res = []
for r in sel.itertuples():
    TA0 = conjA(r); secs, sig = [], []
    for s, p in files[r.tic]:
        try: z = ell.load(p)
        except Exception: continue
        if z is None or len(z[0]) < 200: continue
        tm = z[0].mean(); n = np.round((tm - TA0)/r.P); ta = TA0 + n*r.P
        if not (np.isfinite(ta) and np.all(np.isfinite(z[1]))): continue
        secs.append((z[0], z[1], ta)); sig.append(np.hypot(r.t_periastron_error, n*r.period_error))
    if not secs: continue
    a2, b2, a1, b1 = ell.fit(secs, r.P)
    per = np.array([ell.fit([x], r.P)[:2] for x in secs]); n = len(per); m = per.mean(0)
    se = per.std(0, ddof=1)/np.sqrt(n) if n >= 3 else np.array([np.nan, np.nan])
    best = None
    for Pt in r.P + np.linspace(-3, 3, 121)*r.period_error:
        c = ell.fit(secs, Pt); amp = np.hypot(c[0], c[1])
        if best is None or amp > best[0]: best = (amp, Pt, c)
    amp, Pb, c = best; dphi = np.arctan2(c[1], -c[0])/(4*np.pi)
    res.append(dict(tic=r.tic, source_id=r.source_id, nss=r.nss_solution_type, significance=round(r.significance_x, 1), G=round(r.G, 2),
                    bp_rp=round(r.bp_rp_x, 3), R1=round(r.R1, 2), M1=round(r.M1, 2), M2=round(r.M2, 3), P=round(r.P, 4), e=round(r.e, 3),
                    K1=round(r.semi_amplitude_primary, 2), sectors=n, A_pred=round(r.A_pred, 2), A_inphase=round(-a2, 2), b2=round(b2, 2),
                    sector_in_mean=round(-m[0], 2), sector_in_se=round(se[0], 2), sector_quad_mean=round(m[1], 2),
                    z_coherent=round(-m[0]/se[0], 1) if n >= 3 else np.nan, P_best=round(Pb, 4), amp_best=round(amp, 2),
                    minima_offset_d=round(dphi*Pb, 2), sigma_T=round(float(np.median(sig)), 2), amp_P=round(np.hypot(a1, b1), 2)))
t = pd.DataFrame(res); t.to_csv(os.path.join(HERE, 'ellipsoidal-main.csv'), index=False)
c3 = t[t.sectors >= 3]
P_(f'{len(t)} fitted, {len(c3)} with three or more sectors; in-phase z >= 3 in {int((c3.z_coherent >= 3).sum())}, <= -3 in '
   f'{int((c3.z_coherent <= -3).sum())}; >= 5 in {int((c3.z_coherent >= 5).sum())}, <= -5 in {int((c3.z_coherent <= -5).sum())}')
for lo, hi in [(0, 1), (1, 3), (3, 10), (10, 1e3)]:
    x = c3[(c3.A_pred >= lo) & (c3.A_pred < hi)]
    if not len(x): continue
    P_(f'  predicted {lo}-{hi:g} ppt: {len(x)} targets, in phase on average {int((x.sector_in_mean > 0).sum())}, coherent (z >= 5) {int((x.z_coherent >= 5).sum())}; '
       f'median amplitude/predicted {np.median(x.amp_best/x.A_pred):.2f}, median in-phase/predicted {np.median(x.sector_in_mean/x.A_pred):.2f}')
det = c3[c3.z_coherent >= 5].copy()
det['ratio'] = det.amp_best/det.A_pred; det['off_sig'] = det.minima_offset_d/det.sigma_T
P_(f'\nCoherent targets (z >= 5): minima offset from Gaia median |{np.median(np.abs(det.off_sig)):.2f}| sigma_T; amplitude/predicted median {det.ratio.median():.2f} (16-84%: {det.ratio.quantile(0.16):.2f}-{det.ratio.quantile(0.84):.2f})')
# the primary mass at which the photometric radius and Gaia's mass function (i = 90 deg) give the observed amplitude
from scipy.optimize import brentq
def m1_needed(r):
    Ps = r.P*DAY; f = Ps*(r.K1*1e3)**3*(1 - r.e**2)**1.5/(2*np.pi*G)/MSUN; A = r.amp_best/1e3
    def resid(M1):
        M2 = brentq(lambda x: x**3/(M1 + x)**2 - f, 1e-4, 500); a = (G*(M1 + M2)*MSUN*Ps**2/(4*np.pi**2))**(1/3)/RSUN
        return 1.3*(M2/M1)*(r.R1/a)**3 - A
    try: return brentq(resid, 0.05, 10)
    except ValueError: return np.nan
det['fM'] = [r.P*DAY*(r.K1*1e3)**3*(1 - r.e**2)**1.5/(2*np.pi*G)/MSUN for r in det.itertuples()]
det['M1_needed'] = [m1_needed(r) for r in det.itertuples()]
det['veb'] = det.tic.map(dict(zip(g.tic, g.veb.notna())))
P_(det.sort_values('ratio', ascending=False)[['tic', 'nss', 'significance', 'G', 'bp_rp', 'R1', 'P', 'e', 'K1', 'fM', 'sectors', 'A_pred', 'amp_best', 'ratio',
                                              'M1_needed', 'z_coherent', 'minima_offset_d', 'sigma_T', 'veb']].round(2).to_string(index=False))
hi = det[det.ratio > 3]; lo = det[det.ratio <= 3]
P_(f'\namplitude above 3x the prediction: {len(hi)} targets, median BP-RP {hi.bp_rp.median():.2f}, K1 {hi.K1.median():.0f} km/s, f(M) {hi.fM.median():.2f} Msun, '
   f'M1 needed {hi.M1_needed.median():.2f} Msun; the other {len(lo)}: BP-RP {lo.bp_rp.median():.2f}, K1 {lo.K1.median():.0f} km/s, '
   f'f(M) {lo.fM.median():.3f} Msun, M1 needed {lo.M1_needed.median():.2f} Msun')
open(os.path.join(HERE, 'ellipsoidal-main-output.txt'), 'w').write('\n'.join(OUT) + '\n')

# eclipses on top of the tide? Fold each high-amplitude star at its best period (per-sector quadratics removed with the
# harmonics fitted beside them), bin in 100 phase bins, and look for dips under a two-harmonic fit of the profile
P_('\nhigh-amplitude stars folded at their best period: two-harmonic profile residual (ppt) at the lowest bins')
for r in det[det.ratio > 3].itertuples():
    gr = g[g.tic == r.tic].iloc[0]; TA = conjA(gr.to_frame().T.assign(P=gr.period).iloc[0]); ph_, fl_ = [], []
    for s, p in files[r.tic]:
        try: z = ell.load(p)
        except Exception: continue
        if z is None: continue
        t_, f_ = z; ph = ((t_ - TA)/r.P_best) % 1
        X = np.column_stack([np.ones_like(t_), (t_ - t_.mean())/10, ((t_ - t_.mean())/10)**2] + [fn(2*np.pi*k*ph) for k in (1, 2, 3, 4) for fn in (np.cos, np.sin)])
        c, *_ = np.linalg.lstsq(X, f_, rcond=None); ph_.append(ph); fl_.append(f_ - X[:, :3] @ c[:3] + 1)
    ph = np.concatenate(ph_); fl = np.concatenate(fl_); idx = np.minimum((ph*100).astype(int), 99)
    prof = np.array([np.median(fl[idx == k]) if (idx == k).sum() > 5 else np.nan for k in range(100)]); pc = (np.arange(100) + 0.5)/100; ok = np.isfinite(prof)
    X = np.column_stack([np.ones(100)] + [fn(2*np.pi*k*pc) for k in (1, 2) for fn in (np.cos, np.sin)])
    c, *_ = np.linalg.lstsq(X[ok], prof[ok], rcond=None); res = 1e3*(prof - X @ c)
    mad = 1.4826*np.nanmedian(np.abs(res - np.nanmedian(res))); low = np.argsort(np.nan_to_num(res, nan=0))[:3]
    P_(f'  TIC {r.tic}: residual scatter {mad:.1f}; lowest ' + ', '.join(f'{res[i]:.0f} at phase {pc[i]:.2f}' for i in low))
open(os.path.join(HERE, 'ellipsoidal-main-output.txt'), 'w').write('\n'.join(OUT) + '\n')

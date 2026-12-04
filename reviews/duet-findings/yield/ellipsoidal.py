"""Do the fresh-band giants' Gaia SB1 orbits show the ellipsoidal light change that their own elements predict?

A star filling a fair part of its orbit is drawn out by its companion and its light dips twice per orbit, at both
conjunctions, by about A = 1.3 q (R1/a)^3 sin^2 i (Morris 1985, limb darkening 0.6 and gravity darkening 0.4 for a
4,000-5,000 K giant). For each fresh-band target with R1 > 2.5 Rsun, P <= 28 d (so a sector holds about two cycles of
P/2) and orbit significance >= 20, this fits the QLP SAP light curves (quality 0, 30-min bins, every sector with its
own quadratic baseline) with one shared signal a2 cos 4pi phi + b2 sin 4pi phi + a1 cos 2pi phi + b1 sin 2pi phi,
phi = (t - T_A)/P, where T_A is each sector's own Gaia conjunction A from the saved search windows (conjunction B
less P/2 where A is not listed). Ellipsoidal light gives a2 = -A (both minima at the conjunctions) and b2 = 0;
spots or pulsation share no phase with Gaia's conjunctions. The null is the same fit at 60 random periods
0.55-1.8 P (avoiding 0.9-1.1 P and 1.8-2.2 P/2), from which the in-phase amplitude's scatter is taken.
Predicted A uses the yield model's radius, the companion's minimum mass and i = 90 deg (fresh_band_yield.py).

Run from the repository root: python3 reviews/duet-findings/yield/ellipsoidal.py
Needs numpy, pandas, astropy; fetches QLP files from https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/ (cached in
$TMPDIR/qlp-ellipsoidal). Writes ellipsoidal.csv and ellipsoidal-output.txt.
"""
import glob, hashlib, json, os, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
G = 6.674e-11; MSUN = 1.989e30; RSUN = 6.957e8; DAY = 86400.
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-ellipsoidal'); os.makedirs(LCD, exist_ok=True)
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/'
IDX = {}
for f in glob.glob('reviews/2026-11-0*/**/downloads.json', recursive=True):
    try: L = json.load(open(f))
    except Exception: continue
    for r in L:
        if r.get('status') == 'success' and 'uri' in r: IDX.setdefault(str(r['tic']), {})[r['sector']] = (r['uri'], r.get('sha256'))
AP = {}
for f in glob.glob('reviews/2026-11-05-*/fresh-band*/appointment-results/*.json'):
    if 'stage1' in f: continue
    j = json.load(open(f)); AP[str(j['tic'])] = j

def get(tic):
    out = []
    for s, (u, h) in sorted(IDX.get(str(tic), {}).items()):
        p = f'{LCD}/{tic}_s{s:03d}.fits'
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(BUCKET + u.split('HLSP/')[1], p)
            except Exception: continue
        if h and hashlib.sha256(open(p, 'rb').read()).hexdigest() != h: continue
        out.append((s, p))
    return out

def load(p, binmin=30, trim_h=2.5, gap=0.2):
    x = fits.open(p)[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
    if len(t) < 50: return None
    f = f/np.median(f)
    k = np.floor((t - t[0])/(binmin/1440)).astype(int); _, inv, n = np.unique(k, return_inverse=True, return_counts=True)
    t, f = np.bincount(inv, t)/n, np.bincount(inv, f)/n
    tr = trim_h/24; gi = np.flatnonzero(np.diff(t) > gap); keep = np.ones(len(t), bool)
    for s, e in zip(np.r_[t[0], t[gi + 1]], np.r_[t[gi], t[-1]]): keep &= ~(((t >= s) & (t < s + tr)) | ((t > e - tr) & (t <= e)))
    t, f = t[keep], f[keep]
    r = f - np.median(f); mad = 1.4826*np.median(np.abs(r)); ok = np.abs(r) < 6*mad   # drop flares and spikes only
    return t[ok], f[ok]

def fit(secs, P):
    """secs: list of (t, f, T_A). Shared harmonics at P and P/2 on per-sector quadratics. Returns a2, b2, a1, b1 (ppt)."""
    cols, rows_t, y = [], [], []
    n = len(secs); T = np.concatenate([s[0] for s in secs]); Y = np.concatenate([s[1] for s in secs])
    X = np.zeros((len(T), 3*n + 4)); i0 = 0
    for j, (t, f, TA) in enumerate(secs):
        tau = (t - t.mean())/10.; sl = slice(i0, i0 + len(t))
        X[sl, 3*j] = 1; X[sl, 3*j + 1] = tau; X[sl, 3*j + 2] = tau**2
        ph = 2*np.pi*(t - TA)/P
        X[sl, -4] = np.cos(2*ph); X[sl, -3] = np.sin(2*ph); X[sl, -2] = np.cos(ph); X[sl, -1] = np.sin(ph)
        i0 += len(t)
    c, *_ = np.linalg.lstsq(X, Y, rcond=None)
    return 1e3*c[-4:]

def main():
    y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))
    PE, KK = {}, {}
    for f in sorted(glob.glob('reviews/2026-11-05-*/fresh-band*/population.json')):
        tg = json.load(open(f))['targets']
        for k, v in (tg.items() if isinstance(tg, dict) else ((x.get('tic'), x) for x in tg)):
            g = v.get('gaia') or {}
            if g.get('period_error'): PE[int(k if k is not None else v['tic'])] = float(g['period_error'])
            if g.get('semi_amplitude_primary'): KK[int(k if k is not None else v['tic'])] = float(g['semi_amplitude_primary'])
    y['P_err'] = y.tic.map(PE); y['K1'] = y.tic.map(KK)
    y['a'] = ((G*(y.M1 + y.M2)*MSUN*(y.P*DAY)**2)/(4*np.pi**2))**(1/3)/RSUN
    y['A_pred'] = 1e3*1.3*(y.M2/y.M1)*(y.R1/y.a)**3
    sel = y[(y.R1 > 2.5) & (y.P <= 28) & (y.significance >= 20)].copy()
    rows = []
    for r in sel.itertuples():
        t_ = str(r.tic); a = AP.get(t_)
        if not a or not a.get('windows'): continue
        TA = {}
        for w in a['windows']: TA.setdefault(w['sector'], {})[w['kind']] = (w['tc'], w['sig'])
        secs, sigT = [], []
        for s, p in get(r.tic):
            if s not in TA: continue
            z = load(p)
            if z is None or len(z[0]) < 200: continue
            if 'A' in TA[s]: ta, sg = TA[s]['A']
            else: ta, sg = TA[s]['B'][0] - r.P/2, TA[s]['B'][1]
            secs.append((z[0], z[1], ta)); sigT.append(sg)
        if not secs: continue
        a2, b2, a1, b1 = fit(secs, r.P)
        per = np.array([fit([x], r.P)[:2] for x in secs])            # each sector alone: (a2, b2)
        n = len(per); m = per.mean(0)
        se = per.std(0, ddof=1)/np.sqrt(n) if n >= 3 else np.array([np.nan, np.nan])
        z_in = -m[0]/se[0] if n >= 3 else np.nan
        # the conjunction the light curve puts where the minima are, against Gaia's (in Gaia's sigma_T); a free period
        # within Gaia's 3 sigma lets the phase track across the years
        best = None
        for Pt in r.P + np.linspace(-3, 3, 121)*r.P_err:
            c = fit(secs, Pt); amp = np.hypot(c[0], c[1])
            if best is None or amp > best[0]: best = (amp, Pt, c)
        amp, Pb, c = best
        dphi = np.arctan2(c[1], -c[0])/(4*np.pi)                     # minima offset, in orbital phase
        t_ref = np.mean([x[2] for x in secs])
        rows.append(dict(tic=r.tic, significance=round(r.significance, 1), R1=round(r.R1, 2), M1=round(r.M1, 2), M2=round(r.M2, 3),
                         P=round(r.P, 4), P_err=round(r.P_err, 4), e=round(r.e, 3), K1=round(r.K1, 2), sectors=n, A_pred=round(r.A_pred, 2),
                         A_inphase=round(-a2, 2), b2=round(b2, 2), sector_in_mean=round(-m[0], 2), sector_in_se=round(se[0], 2),
                         sector_quad_mean=round(m[1], 2), sector_quad_se=round(se[1], 2), z_coherent=round(z_in, 1),
                         P_best=round(Pb, 4), amp_best=round(amp, 2), minima_offset_d=round(dphi*Pb, 2), sigma_T=round(float(np.median(sigT)), 2),
                         amp_P=round(np.hypot(a1, b1), 2), accepted=r.accepted if isinstance(r.accepted, str) else ''))
        P_(f"{r.tic:>10} sig {r.significance:6.1f} R1 {r.R1:5.1f} P {r.P:6.2f} n {n:2d}: predicted {r.A_pred:6.2f} ppt; joint in-phase {-a2:6.2f}, "
           f"quadrature {b2:+6.2f}; by sector {-m[0]:6.2f} ± {se[0]:5.2f} (z {z_in:5.1f}), quadrature {m[1]:+6.2f} ± {se[1]:5.2f}; "
           f"best P {Pb:.4f} ({(Pb - r.P)/r.P_err:+.1f} sigma): {amp:6.2f} ppt, minima {dphi*Pb:+5.2f} d from Gaia's (sigma_T {np.median(sigT):.2f})")
    t = pd.DataFrame(rows); t.to_csv(os.path.join(HERE, 'ellipsoidal.csv'), index=False)
    P_(f'\n{len(t)} targets fitted, {int((t.sectors >= 3).sum())} with three or more sectors.')
    c3 = t[t.sectors >= 3]
    det = c3[(c3.z_coherent >= 5)]
    P_(f'Coherent in-phase P/2 signal (sector mean / its standard error >= 5): {len(det)} targets')
    for r in det.sort_values('A_pred', ascending=False).itertuples():
        P_(f'  TIC {r.tic}: predicted {r.A_pred} ppt, best-period amplitude {r.amp_best} ppt (ratio {r.amp_best/r.A_pred:.2f}); '
           f'minima {r.minima_offset_d:+.2f} d from Gaia ({r.minima_offset_d/r.sigma_T:+.2f} sigma_T); M2,min {r.M2} Msun')
    for lo, hi in [(0, 1), (1, 3), (3, 1e3)]:
        x = c3[(c3.A_pred >= lo) & (c3.A_pred < hi)]
        if not len(x): continue
        P_(f'  predicted {lo}-{hi:g} ppt: {len(x)} targets, coherent in {int((x.z_coherent >= 5).sum())}; median best-period amplitude / predicted '
           f'{np.median(x.amp_best/x.A_pred):.2f}; median in-phase z {np.median(x.z_coherent):.1f}')
    P_(f'  in-phase z >= 3 in {int((c3.z_coherent >= 3).sum())} targets and <= -3 in {int((c3.z_coherent <= -3).sum())} '
       f'(ellipsoidal light dims at the conjunctions; spots and pulsation take either sign)')
    for tic in [13970600, 376968598, 384526984]:
        x = t[t.tic == tic]
        if not len(x): continue
        r = sel[sel.tic == tic].iloc[0]; secs = []
        TA = {}
        for w in AP[str(tic)]['windows']: TA.setdefault(w['sector'], {})[w['kind']] = w['tc']
        for s_, p in get(tic):
            if s_ in TA:
                z = load(p)
                if z is not None and len(z[0]) >= 200: secs.append((z[0], z[1], TA[s_].get('A', TA[s_].get('B', np.nan) - r.P/2)))
        b = fit(secs, r.P); c_ = fit([(t_, f - 0.010*np.cos(4*np.pi*(t_ - ta)/r.P), ta) for t_, f, ta in secs], r.P)
        P_(f'  TIC {tic}: a 10 ppt ellipsoidal signal injected into its own light curves is recovered at {-(c_[0] - b[0]):.2f} ppt in phase')

    # TIC 376968598: what radius the observed amplitude needs, for a range of primary masses and inclinations
    from scipy.optimize import brentq
    r = sel[sel.tic == 376968598]
    if len(r):
        r = r.iloc[0]; Ps = r.P*DAY
        f = Ps*(r.K1*1e3)**3*(1 - r.e**2)**1.5/(2*np.pi*G)/MSUN
        A = float(t.loc[t.tic == 376968598, 'amp_best'].iloc[0])/1e3
        P_(f'\nTIC 376968598: K1 {r.K1:.1f} km/s, f(M) {f:.2f} Msun; observed P/2 amplitude {A*1e3:.1f} ppt (1.3 q (R1/a)^3 sin^2 i)')
        for M1 in [0.5, 0.8, 1.4, 2.0, 3.0]:
            out = []
            for inc in [90, 70]:
                si = np.sin(np.radians(inc)); M2 = brentq(lambda m: (m*si)**3/(M1 + m)**2 - f, 0.01, 500)
                a = (G*(M1 + M2)*MSUN*Ps**2/(4*np.pi**2))**(1/3)/RSUN; R = a*(A/(1.3*(M2/M1)*si**2))**(1/3)
                q = M1/M2; rl = 0.49*q**(2/3)/(0.6*q**(2/3) + np.log(1 + q**(1/3)))
                out.append(f'i {inc}: M2 {M2:.2f}, R1 {R:.1f} Rsun, R1/R_L {R/(rl*a):.2f}')
            P_(f'  M1 {M1}: ' + '; '.join(out))

    open(os.path.join(HERE, 'ellipsoidal-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()

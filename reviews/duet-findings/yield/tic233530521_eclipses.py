"""TIC 233530521 (Gaia DR3 2256492671048736768): a large-amplitude ellipsoidal giant on Gaia DR3's 20.52-d SB1 orbit that
also eclipses at Gaia's conjunction A in every TESS orbit, with a depth that changes from year to year.

Light curves: every QLP SAP_FLUX sector from the public bucket, TESS-SPOC SAP_FLUX where QLP has none (sectors 74-79),
quality 0, 30-min bins, each sector normalised; sectors 14-86 (2019-2024).
Test: around each conjunction (and four control phases) a quartic is fitted to |x| = 0.05-0.15 in phase and the mean
residual inside |x| < 0.035 is the dip; its error comes from bootstrapping the fitted points. Only windows inside one
sector with both sides covered are used. The same test on ellc Roche models of a lobe-filling giant with no eclipse
(q 0.3-3, filling 0.90-0.97, i 60 deg) calibrates what the tidal cusp alone leaves.
Eclipse times: quartic plus a Gaussian dip (sigma held at 0.7 d) per cycle; a line through them gives the eclipse
period; Gaia's conjunction A (true anomaly 90 deg - omega) is propagated on Gaia's period with its errors.
Run from the repository root: python3 reviews/duet-findings/yield/tic233530521_eclipses.py  (a few minutes; writes
tic233530521-eclipses-output.txt, tic233530521-cycle-depths.csv, tic233530521-eclipse-times.csv)."""
import os, urllib.request, numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
HERE = 'reviews/duet-findings/yield'; TIC = 233530521
LCD = os.environ.get('LCD', os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tic233530521')); os.makedirs(LCD, exist_ok=True)
QLP = [14, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 40, 41, 47, 48, 49, 50, 51, 52, 53, 54, 55, 57, 58, 59, 60, 73, 80,
       81, 82, 84, 85, 86]
SPOC = [74, 75, 76, 77, 78, 79]
G = dict(P=20.519155, eP=0.005989, K1=41.647547, e=0.064643, w=303.4346, tp=-2.407238, etp=1.434675)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def fetch(s, kind):
    t = f'{TIC:016d}'; p = f'{LCD}/{TIC}_{kind}_s{s:03d}.fits'
    if kind == 'qlp':
        u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
             f'hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits')
    else:
        u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/s{s:04d}/target/{t[0:4]}/{t[4:8]}/{t[8:12]}/'
             f'{t[12:16]}/hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits')
    if not os.path.exists(p): urllib.request.urlretrieve(u, p)
    return p

def load():
    T, F, S = [], [], []
    for s, kind in [(s, 'qlp') for s in QLP] + [(s, 'tsp') for s in SPOC]:
        x = fits.open(fetch(s, kind))[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
        k = np.floor((t - t[0])*48).astype(int); _, inv, c = np.unique(k, return_inverse=True, return_counts=True)
        tb, fb = np.bincount(inv, t)/c, np.bincount(inv, f)/c
        T.append(tb); F.append(fb/np.median(fb)); S.append(np.full(len(tb), s))
    T, F, S = map(np.concatenate, (T, F, S)); o = np.argsort(T)
    return T[o], F[o], S[o]

T, F, S = load()

def conjA():
    e, w = G['e'], np.radians(G['w']); nu = np.pi/2 - w
    E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); M = E - e*np.sin(E)
    return G['tp'] + 389.0 + M/(2*np.pi)*G['P']

def dips(c0, P, t=None, f=None, s=None, w_out=0.15, w_mask=0.05, w_in=0.035, deg=4, boot=60):
    t = T if t is None else t; f = F if f is None else f; s = S if s is None else s
    out = []
    for n in range(int(np.floor((t.min() - c0)/P)) - 1, int(np.ceil((t.max() - c0)/P)) + 1):
        tc = c0 + n*P; x = (t - tc)/P; m = np.abs(x) < w_out
        if m.sum() < 0.6*2*w_out*P*48 or len(np.unique(s[m])) > 1: continue
        xx, ff = x[m], f[m]; o = np.abs(xx) > w_mask; i = np.abs(xx) < w_in
        if (xx < -w_mask).sum() < 30 or (xx > w_mask).sum() < 30 or i.sum() < 0.6*2*w_in*P*48: continue
        c = np.polyfit(xx[o], ff[o], deg); d = np.mean(ff[i] - np.polyval(c, xx[i]))
        rng = np.random.default_rng(abs(n) + 7); bs = []
        for _ in range(boot):
            j = rng.integers(0, o.sum(), o.sum()); bs.append(np.mean(ff[i] - np.polyval(np.polyfit(xx[o][j], ff[o][j], deg), xx[i])))
        out.append((n, tc, s[m][0], d*1e3, np.std(bs)*1e3))
    return np.array(out)

def summary(o, tag):
    w = 1/o[:, 4]**2; mu = np.sum(o[:, 3]*w)/w.sum(); chi = np.sum((o[:, 3] - mu)**2*w); sc = np.sqrt(max(1, chi/(len(o) - 1)))
    X = np.vstack([np.ones(len(o)), (o[:, 1] - 2700)/365.25]).T; A = (X*w[:, None]).T @ X
    c = np.linalg.solve(A, (X*w[:, None]).T @ o[:, 3]); chi2l = np.sum((o[:, 3] - X @ c)**2*w)
    sl = np.sqrt(np.linalg.inv(A)[1, 1]*max(1, chi2l/(len(o) - 2)))
    P_(f'  {tag}: {len(o)} cycles, mean dip {mu:+.2f} +- {sc/np.sqrt(w.sum()):.2f} ppt (scatter-scaled), negative in {np.sum(o[:, 3] < 0)}; '
       f'trend {c[1]:+.2f} +- {sl:.2f} ppt/yr')
    return mu

if __name__ == '__main__':
    P_(f'{len(T)} 30-min points, sectors {sorted(set(int(v) for v in S))} (QLP; TESS-SPOC for {SPOC})')
    tA = conjA()
    # period and conjunction from the deeper minimum first (four harmonics), then everything on the eclipse ephemeris
    P0 = G['P']; Ps = np.linspace(P0 - 0.02, P0 + 0.02, 81); best = None
    for P in Ps:
        ph = 2*np.pi*(T - tA)/P; cols = [f(k*ph) for k in range(1, 5) for f in (np.cos, np.sin)]
        for s in np.unique(S): mm = S == s; tc = T[mm].mean(); cols += [np.where(mm, (T - tc)**j, 0.) for j in range(3)]
        A = np.array(cols).T; c = np.linalg.lstsq(A, F - 1, rcond=None)[0]; r2 = np.sum((F - 1 - A @ c)**2)
        if best is None or r2 < best[0]: best = (r2, P)
    P_(f'four-harmonic period {best[1]:.4f} d (Gaia DR3 {G["P"]} +- {G["eP"]})')
    # eclipse times
    res = []
    for n in range(-10, 200):
        tc = tA + n*G['P']; x = T - tc; m = np.abs(x) < 0.15*G['P']
        if m.sum() < 0.6*0.3*G['P']*48 or len(np.unique(S[m])) > 1: continue
        xx, ff = x[m], F[m]
        if (xx < -1).sum() < 30 or (xx > 1).sum() < 30 or (np.abs(xx) < 0.5).sum() < 30: continue
        def r(p): return ff - (np.polyval(p[:5], xx/3.) - p[5]*np.exp(-0.5*((xx - p[6])/0.7)**2))
        s_ = least_squares(r, np.r_[np.polyfit(xx/3., ff, 4), 0.02, 0.0], bounds=(np.r_[[-np.inf]*5, 0, -1.5], np.r_[[np.inf]*5, 0.08, 1.5]))
        cov = np.linalg.pinv(s_.jac.T @ s_.jac)*np.sum(s_.fun**2)/(len(xx) - 7)
        res.append((n, tc + s_.x[6], np.sqrt(cov[6, 6]), s_.x[5]*1e3, S[m][0]))
    o = np.array(res); w = 1/o[:, 2]**2; X = np.vstack([np.ones(len(o)), o[:, 0]]).T; A = (X*w[:, None]).T @ X
    c = np.linalg.solve(A, (X*w[:, None]).T @ o[:, 1]); rr = o[:, 1] - X @ c; sc = np.sqrt(np.sum(rr**2*w)/(len(o) - 2))
    n0 = int(np.round(np.median(o[:, 0]))); T0 = c[0] + n0*c[1]
    eT0 = np.sqrt(np.array([1, n0]) @ np.linalg.inv(A) @ np.array([1, n0]))*sc
    Pe, ePe = c[1], np.sqrt(np.linalg.inv(A)[1, 1])*sc
    P_(f'eclipse times at conjunction A: {len(o)} cycles, T0 BTJD {T0:.4f} +- {eT0:.4f} + {Pe:.5f} +- {ePe:.5f} E '
       f'(rms {rr.std()*24:.2f} h); Gaia DR3 period {G["P"]} +- {G["eP"]} ({(Pe - G["P"])/G["eP"]:+.1f} sigma)')
    nn = np.round((T0 - tA)/G['P']); pred = tA + nn*G['P']; sig = np.hypot(G['etp'], nn*G['eP'])
    P_(f'Gaia conjunction A carried to BTJD {pred:.2f} +- {sig:.2f} d ({int(nn)} cycles); the eclipse falls {T0 - pred:+.2f} d from it')
    np.savetxt(os.path.join(HERE, 'tic233530521-eclipse-times.csv'), o, delimiter=',', header='cycle,t_mid_btjd,err_d,gauss_depth_ppt,sector',
               fmt=['%d', '%.5f', '%.5f', '%.2f', '%d'], comments='')
    P_('dips (quartic over 0.05-0.15 in phase, mean residual inside 0.035):')
    rows = []
    for tag, off in [('conjunction A (companion in front)', 0.0), ('conjunction B (giant in front)', 0.5),
                     ('control A + 0.25', 0.25), ('control A + 0.75', 0.75), ('control A + 0.375 (window reaches B)', 0.375), ('control A + 0.875 (window reaches A)', 0.875)]:
        d = dips(T0 + off*Pe, Pe); summary(d, tag); rows += [(tag, *r) for r in d]
    import csv
    with open(os.path.join(HERE, 'tic233530521-cycle-depths.csv'), 'w', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['window', 'cycle', 't_btjd', 'sector', 'dip_ppt', 'err_ppt'])
        for r in rows: wr.writerow([r[0], int(r[1]), f'{r[2]:.4f}', int(r[3]), f'{r[4]:.3f}', f'{r[5]:.3f}'])
    dA = dips(T0, Pe)
    for lo, hi, lab in [(1680, 2040, '2019-20 (s14-26)'), (2390, 2960, '2021-22 (s40-60)'), (3290, 3670, '2023-24 (s73-86)')]:
        k = (dA[:, 1] > lo) & (dA[:, 1] < hi); w = 1/dA[k, 4]**2
        P_(f'  conjunction A, {lab}: {np.sum(dA[k, 3]*w)/w.sum():+.1f} ppt over {k.sum()} cycles (median {np.median(dA[k, 3]):+.1f})')
    P_('tide (P/2) amplitude by season, four harmonics and a quadratic per sector, on the eclipse ephemeris:')
    for lo, hi, lab in [(1680, 2040, '2019-20'), (2390, 2960, '2021-22'), (3290, 3670, '2023-24')]:
        k = (T > lo) & (T < hi); t, f, ss = T[k], F[k], S[k]; ph = 2*np.pi*(t - T0)/Pe
        cols = [g(j*ph) for j in range(1, 5) for g in (np.cos, np.sin)]
        for v in np.unique(ss): mm = ss == v; tc = t[mm].mean(); cols += [np.where(mm, (t - tc)**j, 0.) for j in range(3)]
        cc = np.linalg.lstsq(np.array(cols).T, f - 1, rcond=None)[0]*1e3
        P_(f'  {lab}: P/2 {np.hypot(cc[2], cc[3]):.1f} ppt, P {np.hypot(cc[0], cc[1]):.1f} ppt (cos {cc[0]:+.1f}, sin {cc[1]:+.1f})')
    P_('stacked residual profile at conjunction A by season (0.02-phase bins from -0.15 to +0.15; quartic outside 0.05):')
    for lo, hi, lab in [(1680, 2040, '2019-20'), (2390, 2960, '2021-22'), (3290, 3670, '2023-24')]:
        xs, rs = [], []
        for n in range(-80, 60):
            tc = T0 + n*Pe
            if not (lo <= tc < hi): continue
            x = (T - tc)/Pe; m = np.abs(x) < 0.15
            if m.sum() < 0.6*0.3*Pe*48 or len(np.unique(S[m])) > 1: continue
            xx, ff = x[m], F[m]; ob = np.abs(xx) > 0.05
            if (xx < -0.05).sum() < 30 or (xx > 0.05).sum() < 30: continue
            xs.append(xx); rs.append(ff - np.polyval(np.polyfit(xx[ob], ff[ob], 4), xx))
        xs, rs = np.concatenate(xs), np.concatenate(rs); k = np.digitize(xs, np.linspace(-0.15, 0.15, 16)) - 1
        P_(f'  {lab}: ' + ' '.join(f'{np.median(rs[k == j])*1e3:+.1f}' for j in range(15)))
    P_('the same test on ellc Roche models of a lobe-filling giant with no eclipse, sampled at the 2020 sectors (ppt at A / B):')
    import ellc
    t = T[(T > 1900) & (T < 2100)]; s = S[(T > 1900) & (T < 2100)]
    for q in (0.3, 1.0, 3.0):
        x = (1/q)**(1/3.); rl = 0.49*x*x/(0.6*x*x + np.log(1 + x))
        for fill in (0.90, 0.97):
            f = ellc.lc(t, radius_1=fill*rl, radius_2=0.01, sbratio=0.0, incl=60., t_zero=T0, period=Pe, q=q,
                        shape_1='roche', shape_2='sphere', ld_1='quad', ldc_1=[0.55, 0.18], gdc_1=0.4)
            a, b = dips(T0, Pe, t, f, s, boot=2), dips(T0 + Pe/2, Pe, t, f, s, boot=2)
            P_(f'  q {q}, filling {fill}: peak-to-peak {(f.max() - f.min())*1e3:.0f} ppt; dip at A {np.mean(a[:, 3]):+.2f}, at B {np.mean(b[:, 3]):+.2f}')
    open(os.path.join(HERE, 'tic233530521-eclipses-output.txt'), 'w').write('\n'.join(OUT) + '\n')

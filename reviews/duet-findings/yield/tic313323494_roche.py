"""TIC 313323494 (Gaia DR3 1508231646356731392): a Roche light-curve model of its tide, reflection and both
eclipses, and the masses and radii that the model and Gaia's K1 give without the distance.

Light curves: QLP SAP_FLUX for sectors 16, 22, 23, 49 and 50 and TESS-SPOC SAP_FLUX for sectors 76 and 77, all from the
public bucket (quality 0, 30-min bins, each sector normalised), times a quadratic per sector solved linearly at every
step. Model (ellc): the giant (star 1) is a Roche-distorted star (volume-equivalent radius r1 = R1/a, quadratic limb
darkening 0.55, 0.18, gravity-darkening exponent 0.4, simplified reflection with coefficient heat), the companion a
sphere (r2, limb darkening 0.25, 0.20); free: r1, r2, i, q = M2/M1, the TESS surface-brightness ratio S2/S1, T0 (the
deeper eclipse, the companion behind the giant), P, heat, sqrt(e)cos w, sqrt(e)sin w. Least squares from eight starts,
then emcee (24 walkers, 1,500 steps, 600 discarded; per-sector noise from the best fit's residuals, a Huber-like cap
at 5 sigma).
Masses: K1 and e from Gaia DR4's SB1 (68.11 +- 0.29 km/s, P 25.3666 d) and i give a1; a = a1 (1 + q)/q and Kepler's law
give M1 + M2, so q, i and K1 fix both masses and, with r1 and r2, both radii, with no distance.
Checks: Roche-lobe filling factor (Eggleton); the photocentre ratio that the model's masses and TESS light share imply
against DR4's astrometric orbit (a0 = 0.1161 +- 0.0086 mas at parallax 0.9205 mas); the temperatures that the radii, the
surface-brightness ratio and Gaia G at DR4's parallax require (no extinction at b = +63 deg); systematics refits.
Run from the repository root: python3 reviews/duet-findings/yield/tic313323494_roche.py [fit|mcmc|report]
(fit and report take a few minutes, mcmc about 30 minutes on four cores; report writes tic313323494-roche-output.txt
and reads tic313323494-roche-chain.csv)."""
import os, sys, urllib.request, numpy as np
from astropy.io import fits
import ellc
from scipy.optimize import least_squares, brentq
HERE = 'reviews/duet-findings/yield'; sys.path.insert(0, HERE)
TIC = 313323494
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tic313323494'); os.makedirs(LCD, exist_ok=True)
QLP = [16, 22, 23, 49, 50]; SPOC = [76, 77]
T0G, PG = 1749.19, 25.375            # deeper-eclipse ephemeris of ellipsoidal_313323494.py
DR4 = dict(P=25.366597, K1=68.1091, eK1=0.2887, e=0.010276, plx=0.920521, eplx=0.008465, a0=0.116059, ea0=0.008620,
           G=10.385918, bprp=1.0978947)
NAMES = ['r1', 'r2', 'inc', 'q', 'sb', 'T0', 'P', 'heat', 'fc', 'fs']
LO = np.array([0.05, 0.005, 60, 0.2, 0.05, T0G - 0.5, PG - 0.05, 0, -0.3, -0.3])
HI = np.array([0.45, 0.2, 90, 15, 30, T0G + 0.5, PG + 0.05, 5, 0.3, 0.3])

def fetch(s):
    t = f'{TIC:016d}'; p = f'{LCD}/s{s:03d}.fits'
    if s in QLP:
        u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
             f'hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits')
    else:
        u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/s{s:04d}/target/{t[0:4]}/{t[4:8]}/{t[8:12]}/'
             f'{t[12:16]}/hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits')
    if not os.path.exists(p): urllib.request.urlretrieve(u, p)
    return p

def load(bin_min=30):
    out = []
    for s in QLP + SPOC:
        x = fits.open(fetch(s))[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
        k = np.floor((t - t[0])/(bin_min/1440.)).astype(int); _, inv, c = np.unique(k, return_inverse=True, return_counts=True)
        tb, fb = np.bincount(inv, t)/c, np.bincount(inv, f)/c; g = c >= max(1, int(0.5*np.median(c)))
        out.append((s, tb[g], fb[g]/np.median(fb[g])))
    return out

LCS = load(); T = np.concatenate([x[1] for x in LCS]); FL = np.concatenate([x[2] for x in LCS])
SID = np.concatenate([np.full(len(x[1]), i) for i, x in enumerate(LCS)])
TC = np.concatenate([x[1] - x[1].mean() for x in LCS])
OPT = dict(ldc1=[0.55, 0.18], gdc1=0.4, order=2)

def model(p, tt=T):
    r1, r2, inc, q, sb, T0, P, heat, fc, fs = p
    return ellc.lc(tt, radius_1=r1, radius_2=r2, sbratio=sb, incl=inc, t_zero=T0 + P/2, period=P, q=q, f_c=fc, f_s=fs,
                   shape_1='roche', shape_2='sphere', ld_1='quad', ldc_1=OPT['ldc1'], ld_2='quad', ldc_2=[0.25, 0.20],
                   gdc_1=OPT['gdc1'], gdc_2=0.25, heat_1=heat)

def detrend(m):
    out = np.empty_like(FL)
    for i in range(len(LCS)):
        k = SID == i; A = np.vander(TC[k], OPT['order'] + 1, increasing=True)*m[k][:, None]
        out[k] = A @ np.linalg.lstsq(A, FL[k], rcond=None)[0]
    return out

def resid(p, sig=0.003):
    try:
        m = model(p)
        if not np.all(np.isfinite(m)) or np.any(m <= 0): return np.full(len(FL), 1.0)
        return (FL - detrend(m))/sig
    except Exception: return np.full(len(FL), 1.0)

def fit(p0=None, fix=()):
    starts = [p0] if p0 is not None else [[r10, 0.05, 85., q0, 2.5, T0G, PG, 0.1, 0., 0.] for q0 in (0.5, 1.5, 3, 6) for r10 in (0.15, 0.22)]
    best = None
    for p in starts:
        p = np.array(p, float); free = np.array([n not in fix for n in NAMES])
        def r(x): y = p.copy(); y[free] = x; return resid(y)
        s = least_squares(r, p[free], bounds=(LO[free], HI[free]), x_scale='jac', diff_step=1e-4, max_nfev=300)
        y = p.copy(); y[free] = s.x; c2 = np.sum(s.fun**2)
        if best is None or c2 < best[0]: best = (c2, y)
    return best

SIG = None
def lnp(p):
    if np.any(p < LO) or np.any(p > HI): return -np.inf
    try: m = model(p)
    except Exception: return -np.inf
    if not np.all(np.isfinite(m)): return -np.inf
    x = (FL - detrend(m))/SIG
    return -0.5*np.sum(np.minimum(x**2, 25 + 10*(np.abs(x) - 5)))

def physical(r1, r2, inc, q, K1, e=DR4['e'], P=DR4['P']):
    a1 = K1*1e3*P*86400*np.sqrt(1 - e**2)/(2*np.pi)/np.sin(np.radians(inc))           # m
    a = a1*(1 + q)/q; Mt = 4*np.pi**2*a**3/(6.674e-11*(P*86400)**2)/1.989e30
    return Mt/(1 + q), Mt*q/(1 + q), r1*a/6.957e8, r2*a/6.957e8, a/1.496e11

def roche_lobe(q):  # giant's lobe, q = M2/M1
    x = (1/q)**(1/3.); return 0.49*x*x/(0.6*x*x + np.log(1 + x))

def temps(R1, R2, sb, AG=0.0):
    import fresh_band_yield as F
    MG = DR4['G'] - AG + 5*np.log10(DR4['plx']/100.)
    def gmag(T, R): return 4.74 - 2.5*np.log10(R**2*(T/5772.)**4) - F.bc_g(T)
    def T2of(T1): return brentq(lambda T2: F.planck_ratio(T2, T1) - sb, 2500, 40000)
    def g(T1):
        T2 = T2of(T1); m1, m2 = gmag(T1, R1), gmag(T2, R2)
        return -2.5*np.log10(10**(-0.4*m1) + 10**(-0.4*m2)) - MG
    T1 = brentq(g, 3000, 9000); T2 = T2of(T1)
    L1, L2 = R1**2*(T1/5772.)**4, R2**2*(T2/5772.)**4
    fG2 = 10**(-0.4*gmag(T2, R2))/(10**(-0.4*gmag(T1, R1)) + 10**(-0.4*gmag(T2, R2)))
    return T1, T2, L1, L2, fG2

def tess_share(p):  # companion's share of the TESS light at the two quadratures (no eclipse)
    r1, r2, inc, q, sb, T0, P, heat, fc, fs = p
    tq = np.array([T0 + P/4, T0 + 3*P/4])
    f1, f2 = ellc.fluxes(tq, radius_1=r1, radius_2=r2, sbratio=sb, incl=inc, t_zero=T0 + P/2, period=P, q=q, f_c=fc,
                         f_s=fs, shape_1='roche', shape_2='sphere', ld_1='quad', ldc_1=OPT['ldc1'], ld_2='quad',
                         ldc_2=[0.25, 0.20], gdc_1=OPT['gdc1'], gdc_2=0.25, heat_1=heat)
    return float(np.mean(f2/(f1 + f2)))

def report():
    OUT = []
    def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
    import pandas as pd
    ch = pd.read_csv(os.path.join(HERE, 'tic313323494-roche-chain.csv')).values
    b = np.load(os.path.join(LCD, 'best.npy')) if os.path.exists(os.path.join(LCD, 'best.npy')) else np.median(ch, 0)
    q3 = lambda x: f'{np.median(x):.4g} (+{np.percentile(x, 84) - np.median(x):.2g} / -{np.median(x) - np.percentile(x, 16):.2g})'
    P_(f'{len(T)} 30-min points in sectors {[x[0] for x in LCS]}; best-fit chi2/N {np.sum(resid(b)**2)/len(FL):.2f} at 3 ppt')
    for i, n in enumerate(NAMES): P_(f'  {n}: {q3(ch[:, i])}')
    e = ch[:, 8]**2 + ch[:, 9]**2; P_(f'  e: {q3(e)}; e cos w {q3(ch[:, 8]*np.sqrt(e))}, e sin w {q3(ch[:, 9]*np.sqrt(e))}')
    rng = np.random.default_rng(2); K1 = rng.normal(DR4['K1'], DR4['eK1'], len(ch))
    M1, M2, R1, R2, a = physical(ch[:, 0], ch[:, 1], ch[:, 2], ch[:, 3], K1)
    fill = ch[:, 0]/roche_lobe(ch[:, 3])
    P_(f'masses and radii (DR4 K1, no distance): M1 {q3(M1)}, M2 {q3(M2)} Msun; R1 {q3(R1)}, R2 {q3(R2)} Rsun; a {q3(a*215.03)} Rsun')
    P_(f'giant fills {q3(fill)} of its Roche lobe (volume-equivalent radii)')
    sh = np.array([tess_share(p) for p in ch[::max(1, len(ch)//300)]]); P_(f'companion share of TESS light at quadrature: {q3(sh)}')
    idx = np.arange(0, len(ch), max(1, len(ch)//300)); tt = []
    for j in idx:
        try: tt.append(temps(R1[j], R2[j], ch[j, 4]))
        except Exception: pass
    tt = np.array(tt)
    P_(f'at DR4 parallax, no extinction: T1 {q3(tt[:, 0])} K, T2 {q3(tt[:, 1])} K, L1 {q3(tt[:, 2])}, L2 {q3(tt[:, 3])} Lsun, companion G share {q3(tt[:, 4])}')
    tt5 = np.array([temps(R1[j], R2[j], ch[j, 4], AG=0.05) for j in idx[:100]])
    P_(f'  with A_G 0.05: T1 {np.median(tt5[:, 0]):.0f} K, T2 {np.median(tt5[:, 1]):.0f} K')
    a1 = (a*ch[:, 3]/(1 + ch[:, 3]))[idx[:len(tt)]]; qq = ch[idx[:len(tt)], 3]
    pred = 1 - tt[:, 4]*(1 + qq)/qq; obs = DR4['a0']/DR4['plx']/a1
    P_(f'photocentre ratio a0/a1: predicted from the G share {q3(pred)}, DR4 astrometry {q3(obs)} (+- {np.median(obs)*DR4["ea0"]/DR4["a0"]:.2f})')
    Lc = lambda Mc: 10**5.3*Mc**6/(1 + 10**0.4*Mc**4 + 10**0.5*Mc**5); Rc = lambda Mc: 3.7e3*Mc**4/(1 + Mc**3 + 1.75*Mc**4)
    P_(f'log g1 {q3(np.log10(27400*M1/R1**2))}, log g2 {q3(np.log10(27400*M2/R2**2))}')
    P_(f'giant core mass (Rappaport et al. 1995 relations): from L1 {brentq(lambda m: Lc(m) - np.median(tt[:, 2]), 0.1, 0.5):.3f}, '
       f'from R1 {brentq(lambda m: Rc(m) - np.median(R1), 0.1, 0.5):.3f} Msun, against M1 {np.median(M1):.3f}')
    c20 = np.sum(resid(b)**2)
    P_(f'systematics (least squares from the best fit, whose chi2 at 3 ppt is {c20:.0f}):')
    for tag, opt, fix, p0 in [('giant limb darkening 0.45, 0.25', dict(ldc1=[0.45, 0.25]), (), None),
                              ('giant limb darkening 0.65, 0.10', dict(ldc1=[0.65, 0.10]), (), None),
                              ('gravity darkening 0.3', dict(gdc1=0.3), (), None), ('gravity darkening 0.55', dict(gdc1=0.55), (), None),
                              ('cubic baseline per sector', dict(order=3), (), None),
                              ('circular orbit', {}, ('fc', 'fs'), np.r_[b[:8], 0, 0]), ('no reflection', {}, ('heat',), np.r_[b[:7], 0, b[8:]])]:
        keep = dict(OPT); OPT.update(opt)
        c2, x = fit(p0=b if p0 is None else p0, fix=fix)
        m1, m2, rr1, rr2, aa = physical(x[0], x[1], x[2], x[3], DR4['K1'])
        P_(f'  {tag}: chi2 {c2:.0f}, r1 {x[0]:.4f}, r2 {x[1]:.4f}, i {x[2]:.2f}, q {x[3]:.2f}, S2/S1 {x[4]:.2f}, '
           f'M1 {m1:.3f}, M2 {m2:.3f}, R1 {rr1:.2f}, R2 {rr2:.2f}')
        OPT.clear(); OPT.update(keep)
    P_('mass ratio held fixed (8.07 is Gaia DR4\'s EclipsingBinary solution):')
    for qf in (3.0, 4.0, 5.5, 8.07):
        p = b.copy(); p[3] = qf; p[0] = min(p[0], 0.93*roche_lobe(qf)); c2, x = fit(p0=p, fix=('q',))
        m1, m2, rr1, rr2, aa = physical(x[0], x[1], x[2], qf, DR4['K1'])
        P_(f'  q {qf}: chi2 {c2:.0f} ({c2 - c20:+.0f}), r1 {x[0]:.4f}, r2 {x[1]:.4f}, i {x[2]:.2f}, M1 {m1:.3f}, M2 {m2:.3f}, R1 {rr1:.2f}, fill {x[0]/roche_lobe(qf):.3f}')
    rv_check(b, P_)
    open(os.path.join(HERE, 'tic313323494-roche-output.txt'), 'w').write('\n'.join(OUT) + '\n')

def rv_check(b, P_):
    """Gaia DR4 epoch velocities (Fable 5.1's read, reviews/2026-12-04-fable51-dec4-asks/rv/TIC313323494.csv; Gaia times
    are BJD - 2455197.5, so BTJD = obs_time_rv - 1802.5) against the eclipse ephemeris: K1, gamma and a shift of the
    giant's inferior conjunction from the deeper eclipse, for a circular orbit, the light curve's e and w, DR3's, and e free."""
    import pandas as pd
    d = pd.read_csv('reviews/2026-12-04-fable51-dec4-asks/rv/TIC313323494.csv')
    t = d.obs_time_rv.values - 1802.5; v = d.radial_velocity.values; ev = d.radial_velocity_error.values
    Tecl, P = b[5], b[6]
    def rv(p, ecw, esw):
        K, g, dt = p[:3]
        if len(p) > 3: ecw, esw = p[3], p[4]
        e = np.hypot(ecw, esw); w = np.arctan2(esw, ecw); nu0 = 1.5*np.pi - w       # giant nearest us at nu + w = 3 pi / 2
        E0 = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu0/2)); M = np.mod(2*np.pi*(t - Tecl - dt)/P + E0 - e*np.sin(E0), 2*np.pi)
        E = M.copy()
        for _ in range(50): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
        nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
        return g + K*(np.cos(nu + w) + e*np.cos(w))
    e = b[8]**2 + b[9]**2; lc = (b[8]*np.sqrt(e), b[9]*np.sqrt(e))
    P_(f'Gaia DR4 epoch velocities ({len(t)}, BTJD {t.min():.0f} to {t.max():.0f}) on the eclipse ephemeris:')
    for lab, ew, fe in [('circular', (0, 0), False), ('light-curve e', lc, False), ('DR3 e 0.021, w 77 deg', (0.0046, 0.0204), False), ('e free', (0, 0), True)]:
        p0 = [68, -45, 0] + ([0, 0] if fe else [])
        s = least_squares(lambda p: (v - rv(p, *ew))/ev, p0); n = len(t) - len(p0)
        er = np.sqrt(np.diag(np.linalg.inv(s.jac.T @ s.jac)*np.sum(s.fun**2)/n))
        P_(f'  {lab}: K1 {s.x[0]:.2f} +- {er[0]:.2f}, gamma {s.x[1]:.2f}, conjunction minus deeper eclipse {s.x[2]*24:+.2f} +- {er[2]*24:.2f} h, '
           f'chi2 {np.sum(s.fun**2):.1f}' + (f', e cos w {s.x[3]:.4f} +- {er[3]:.4f}, e sin w {s.x[4]:.4f} +- {er[4]:.4f}' if fe else ''))

def main(mode):
    global SIG
    if mode == 'fit':
        c2, b = fit(); np.save(os.path.join(LCD, 'best.npy'), b); print('chi2', c2, dict(zip(NAMES, np.round(b, 5))))
    elif mode == 'mcmc':
        import emcee, multiprocessing as mp
        b = np.load(os.path.join(LCD, 'best.npy')); r = FL - detrend(model(b))
        SIG = np.array([1.4826*np.median(abs(r[SID == i] - np.median(r[SID == i]))) for i in range(len(LCS))])[SID]
        rng = np.random.default_rng(1); sc = np.array([1e-3, 5e-4, 0.1, 0.05, 0.01, 1e-3, 1e-5, 0.01, 1e-3, 1e-3])
        p0 = b + rng.normal(0, 1, (24, len(b)))*sc
        with mp.Pool(4) as pool:
            s = emcee.EnsembleSampler(24, len(b), lnp, pool=pool); s.run_mcmc(p0, 1500)
        ch = s.get_chain(discard=600, thin=20, flat=True)
        np.savetxt(os.path.join(HERE, 'tic313323494-roche-chain.csv'), ch, delimiter=',', header=','.join(NAMES), comments='', fmt='%.7g')
    elif mode == 'report':
        report()

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'fit')

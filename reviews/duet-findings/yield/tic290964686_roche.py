"""TIC 290964686 (Gaia DR3 5930265584229067264): two red giants that eclipse each other every 22.244 d on Gaia DR3's
double-lined orbit; a Roche light-curve model and the absolute masses and radii that the eclipses and Gaia's two
velocity amplitudes give.

Light curves: QLP SAP_FLUX for sectors 12, 39, 66 and 93 from the public bucket (quality 0, 30-min bins, each sector
normalised), times a quadratic per sector solved linearly at every step. Model (ellc): both stars Roche-distorted
(volume-equivalent radii r1, r2 in units of a), quadratic limb darkening 0.55, 0.18 for both, gravity-darkening
exponent 0.4, circular orbit (Gaia: e = 0.014 +- 0.018), q = M2/M1 held at Gaia's K1/K2 = 0.989 (the light curve alone
runs q to 0.3 while keeping the radii sum and i; see the systematics); free: r1, r2, i, the TESS surface-brightness ratio S2/S1, T0 (the eclipse of star 1; with near-equal eclipses the light curve
alone does not say which of Gaia's two stars is star 1) and P. Least squares from
several starts, then emcee (16 walkers, 700 steps, 300 discarded, q fixed; per-sector noise from the best fit's residuals).
Masses: Gaia DR3 SB2 K1 = 54.60 and K2 = 55.21 km/s with the eclipse inclination give M1, M2 = 1.0361e-7 (K1 + K2)^2
K_other P / sin^3 i (Msun, km/s, d) and a = (K1 + K2) P / (2 pi sin i); the DR3 table carries no amplitude errors, so
the masses are quoted at the catalogue amplitudes with their scaling (a 1% change in K1 + K2 moves both by 3%).
Run from the repository root: python3 reviews/duet-findings/yield/tic290964686_roche.py [fit|mcmc|report]
(writes tic290964686-roche-output.txt and reads tic290964686-roche-chain.csv)."""
import os, sys, urllib.request, numpy as np
from astropy.io import fits
import ellc
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield'
TIC = 290964686
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tic290964686'); os.makedirs(LCD, exist_ok=True)
SECTORS = [12, 39, 66, 93]
G = dict(P=22.249128, eP=0.0077655, K1=54.601685, K2=55.211295, e=0.013864, plx=0.761991, Gmag=10.138053, bprp=1.540556)
T0G, PG = 3108.18, 22.2438                       # an eclipse in sector 66, and the period of the TESS fold
NAMES = ['r1', 'r2', 'inc', 'q', 'sb', 'T0', 'P']
LO = np.array([0.08, 0.08, 60, 0.8, 0.2, T0G - 0.5, PG - 0.05])
HI = np.array([0.45, 0.45, 90, 1.25, 5.0, T0G + 0.5, PG + 0.05])
QPRIOR = (G['K1']/G['K2'], 0.03)

def fetch(s):
    t = f'{TIC:016d}'; p = f'{LCD}/s{s:03d}.fits'
    u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
         f'hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits')
    if not os.path.exists(p): urllib.request.urlretrieve(u, p)
    return p

def load(bin_min=30):
    out = []
    for s in SECTORS:
        x = fits.open(fetch(s))[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
        k = np.floor((t - t[0])/(bin_min/1440.)).astype(int); _, inv, c = np.unique(k, return_inverse=True, return_counts=True)
        tb, fb = np.bincount(inv, t)/c, np.bincount(inv, f)/c; g = c >= max(1, int(0.5*np.median(c)))
        out.append((s, tb[g], fb[g]/np.median(fb[g])))
    return out

LCS = load(); T = np.concatenate([x[1] for x in LCS]); FL = np.concatenate([x[2] for x in LCS])
SID = np.concatenate([np.full(len(x[1]), i) for i, x in enumerate(LCS)])
TC = np.concatenate([x[1] - x[1].mean() for x in LCS])
OPT = dict(ldc=[0.55, 0.18], gdc=0.4, order=2, ecc=(0.0, 0.0))

def model(p, tt=T):
    r1, r2, inc, q, sb, T0, P = p
    fc, fs = OPT['ecc']
    return ellc.lc(tt, radius_1=r1, radius_2=r2, sbratio=sb, incl=inc, t_zero=T0, period=P, q=q, f_c=fc, f_s=fs,
                   shape_1='roche', shape_2='roche', ld_1='quad', ldc_1=OPT['ldc'], ld_2='quad', ldc_2=OPT['ldc'],
                   gdc_1=OPT['gdc'], gdc_2=OPT['gdc'])

def detrend(m):
    out = np.empty_like(FL)
    for i in range(len(LCS)):
        k = SID == i; A = np.vander(TC[k], OPT['order'] + 1, increasing=True)*m[k][:, None]
        out[k] = A @ np.linalg.lstsq(A, FL[k], rcond=None)[0]
    return out

def resid(p, sig=0.003, prior=True):
    try:
        m = model(p)
        if not np.all(np.isfinite(m)) or np.any(m <= 0): return np.full(len(FL) + 1, 1e3)
        r = (FL - detrend(m))/sig
        return np.r_[r, (p[3] - QPRIOR[0])/QPRIOR[1] if prior else 0.0]
    except Exception: return np.full(len(FL) + 1, 1e3)

def fit(p0=None, fix=(), prior=True):
    starts = [p0] if p0 is not None else [[r1, r2, i0, QPRIOR[0], 1.0, T0G, PG] for r1, r2 in ((0.3, 0.25), (0.25, 0.3), (0.33, 0.33))
                                          for i0 in (75., 82.)]
    best = None
    for p in starts:
        p = np.array(p, float); free = np.array([n not in fix for n in NAMES])
        def r(x): y = p.copy(); y[free] = x; return resid(y, prior=prior)
        s = least_squares(r, p[free], bounds=(LO[free], HI[free]), x_scale='jac', diff_step=1e-4, max_nfev=200)
        y = p.copy(); y[free] = s.x; c2 = np.sum(s.fun[:-1]**2)
        if best is None or c2 < best[0]: best = (c2, y)
    return best

SIG = None
FREE = np.array([0, 1, 2, 4, 5, 6])
def lnp(x):
    p = np.insert(x, 3, QPRIOR[0])
    if np.any(p < LO) or np.any(p > HI): return -np.inf
    try: m = model(p)
    except Exception: return -np.inf
    if not np.all(np.isfinite(m)): return -np.inf
    x = (FL - detrend(m))/SIG
    return -0.5*np.sum(np.minimum(x**2, 25 + 10*(np.abs(x) - 5)))

def physical(r1, r2, inc, K1=G['K1'], K2=G['K2'], P=G['P'], e=G['e']):
    s3 = np.sin(np.radians(inc))**3; f = 1.0361e-7*(1 - e**2)**1.5*(K1 + K2)**2*P
    M1, M2 = f*K2/s3, f*K1/s3
    a = (K1 + K2)*P*86400*np.sqrt(1 - e**2)/(2*np.pi)/np.sin(np.radians(inc))/6.957e5     # Rsun
    return M1, M2, r1*a, r2*a, a

def eggleton(x): return 0.49*x**(2/3)/(0.6*x**(2/3) + np.log(1 + x**(1/3)))

def report():
    import pandas as pd
    OUT = []
    def P_(s): print(s); OUT.append(s)
    ch = pd.read_csv(os.path.join(HERE, 'tic290964686-roche-chain.csv')).values
    b = np.load(os.path.join(LCD, 'best.npy')) if os.path.exists(os.path.join(LCD, 'best.npy')) else np.median(ch, 0)
    q3 = lambda x: f'{np.median(x):.4g} (+{np.percentile(x, 84) - np.median(x):.2g} / -{np.median(x) - np.percentile(x, 16):.2g})'
    r = resid(b, prior=False)[:-1]; P_(f'radii sum r1 + r2 {q3(ch[:, 0] + ch[:, 1])}')
    P_(f'{len(T)} 30-min points in sectors {SECTORS}; best fit rms {1e3*np.std(FL - detrend(model(b))):.2f} ppt '
       f'(per sector {", ".join(f"{1e3*np.std((FL - detrend(model(b)))[SID == i]):.2f}" for i in range(len(LCS)))}); light curve range '
       f'{1e3*(FL.max() - FL.min()):.0f} ppt')
    for i, n in enumerate(NAMES):
        if n != 'q': P_(f'  {n}: {q3(ch[:, i])}')
    P_(f'  q: {QPRIOR[0]:.4f} (Gaia K1/K2, held)')
    M1, M2, R1, R2, a = physical(ch[:, 0], ch[:, 1], ch[:, 2])
    P_(f'masses and radii (Gaia DR3 SB2 amplitudes, eclipse inclination): M1 {q3(M1)}, M2 {q3(M2)} Msun; '
       f'R1 {q3(R1)}, R2 {q3(R2)} Rsun; a {q3(a)} Rsun')
    P_(f'  minimum masses (sin i = 1): {physical(0, 0, 90.)[0]:.3f}, {physical(0, 0, 90.)[1]:.3f} Msun')
    f1 = ch[:, 0]/eggleton(1/ch[:, 3]); f2 = ch[:, 1]/eggleton(ch[:, 3])
    P_(f'Roche-lobe filling (volume-equivalent radius over Eggleton lobe): star 1 {q3(f1)}, star 2 {q3(f2)}')
    P_(f'log g1 {q3(np.log10(27400*M1/R1**2))}, log g2 {q3(np.log10(27400*M2/R2**2))}')
    # luminosities at Gaia's parallax from the composite G and the surface-brightness ratio, for a check on the colour
    d = 1000/G['plx']; MG = G['Gmag'] + 5 - 5*np.log10(d)
    P_(f'Gaia: parallax {G["plx"]:.3f} mas (d {d:.0f} pc), M_G {MG:.2f} before extinction, BP-RP {G["bprp"]:.2f}')
    ra = np.median(R2/R1); sb = np.median(ch[:, 4])
    P_(f'  TESS light ratio L2/L1 = S2/S1 (R2/R1)^2 = {sb*ra**2:.3f}')
    c20 = np.sum(r**2)
    P_(f'systematics (least squares from the best fit, whose chi2 at 3 ppt is {c20:.0f}):')
    for tag, opt in [('limb darkening 0.45, 0.25', dict(ldc=[0.45, 0.25])), ('limb darkening 0.65, 0.10', dict(ldc=[0.65, 0.10])),
                     ('gravity darkening 0.3', dict(gdc=0.3)), ('gravity darkening 0.55', dict(gdc=0.55)),
                     ('cubic baseline per sector', dict(order=3)), ('Gaia e = 0.014, w = 62 deg', dict(ecc=(np.sqrt(0.014)*np.cos(np.radians(61.6)), np.sqrt(0.014)*np.sin(np.radians(61.6)))))]:
        keep = dict(OPT); OPT.update(opt)
        c2, x = fit(p0=b, fix=('q',), prior=False)
        m1, m2, rr1, rr2, aa = physical(x[0], x[1], x[2])
        P_(f'  {tag}: chi2 {c2:.0f}, r1 {x[0]:.4f}, r2 {x[1]:.4f}, i {x[2]:.2f}, q {x[3]:.3f}, S2/S1 {x[4]:.3f}, '
           f'M1 {m1:.3f}, M2 {m2:.3f}, R1 {rr1:.2f}, R2 {rr2:.2f}')
        OPT.clear(); OPT.update(keep)
    LO[3] = 0.3; c2, x = fit(p0=np.r_[b[:3], 0.75, b[4:]], prior=False)
    m1, m2, rr1, rr2, aa = physical(x[0], x[1], x[2])
    P_(f'  mass ratio free (light curve alone; bound 0.3): M1 {m1:.3f}, M2 {m2:.3f}, R1 {rr1:.2f}, R2 {rr2:.2f}, radii sum {rr1 + rr2:.2f},' f' chi2 {c2:.0f}, q {x[3]:.3f}, i {x[2]:.2f}, r1 {x[0]:.4f}, r2 {x[1]:.4f}')
    T0m, Pm = np.median(ch[:, 5]), np.median(ch[:, 6])
    P_(f'eclipse ephemeris: T0 {T0m:.4f} + {Pm:.5f} E (Gaia DR3 SB2 period {G["P"]:.4f} +- {G["eP"]:.4f}, {(Pm - G["P"])/G["eP"]:+.1f} sigma)')
    # Gaia DR3's conjunctions (t_periastron from J2016.0 = BTJD 389.0) carried to each sector's eclipses with Gaia's period
    tp, w = 3.605505, np.radians(61.62879)
    for lab, nu in (('A', np.pi/2 - w), ('B', 3*np.pi/2 - w)):
        E = 2*np.arctan(np.sqrt((1 - G['e'])/(1 + G['e']))*np.tan(nu/2)); M = E - G['e']*np.sin(E)
        TG = tp + 389.0 + (M/(2*np.pi) % 1)*G['P']
        offs = []
        for sct, tt_, ff_ in LCS:
            for half in (0.0, 0.5):
                n = np.round((tt_.mean() - T0m)/Pm - half); te = T0m + (n + half)*Pm
                if tt_.min() <= te <= tt_.max():
                    k = np.round((te - TG)/G['P']); dt = te - (TG + k*G['P'])
                    if abs(dt) < G['P']/4: offs.append(f's{sct} {dt:+.2f}')
        P_(f'  model eclipse times minus Gaia conjunction {lab} (Gaia period): ' + ', '.join(offs) + ' d')
    open(os.path.join(HERE, 'tic290964686-roche-output.txt'), 'w').write('\n'.join(OUT) + '\n')

def main(mode):
    global SIG
    if mode == 'fit':
        c2, b = fit(fix=('q',), prior=False); np.save(os.path.join(LCD, 'best.npy'), b); print('chi2', c2, dict(zip(NAMES, np.round(b, 5))))
    elif mode == 'mcmc':
        import emcee, multiprocessing as mp
        b = np.load(os.path.join(LCD, 'best.npy')); r = FL - detrend(model(b))
        SIG = np.array([1.4826*np.median(abs(r[SID == i] - np.median(r[SID == i]))) for i in range(len(LCS))])[SID]
        rng = np.random.default_rng(1); sc = np.array([1e-3, 1e-3, 0.1, 0.005, 1e-3, 1e-5])
        p0 = b[FREE] + rng.normal(0, 1, (16, len(FREE)))*sc
        with mp.Pool(4) as pool:
            s = emcee.EnsembleSampler(16, len(FREE), lnp, pool=pool); s.run_mcmc(p0, 700)
        ch = np.insert(s.get_chain(discard=300, thin=10, flat=True), 3, QPRIOR[0], axis=1)
        np.savetxt(os.path.join(HERE, 'tic290964686-roche-chain.csv'), ch, delimiter=',', header=','.join(NAMES), comments='', fmt='%.7g')
    elif mode == 'report':
        report()

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'fit')

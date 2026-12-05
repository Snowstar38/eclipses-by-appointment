"""TIC 220635855: a physical model of its six eclipses, and distance-free masses.
Light curve: QLP SAP_FLUX (quality 0, 30-min bins, via conjunction_transits.load), the six events of
tic220635855_events.py, each with its own quadratic baseline over +-(T14/2 + 2.5 d), solved linearly at every step.
Model (batman, circular orbit, supersampled x5): the companion (radius k R1, flux fraction L2/L1) transits the giant at
conjunction A (giant limb darkening quadratic, u1, u2 with Gaussian priors 0.55 +- 0.10 and 0.15 +- 0.10, close to
TESS-band tables for a 4,300 K, log g 2.4 giant) and is occulted as a uniform disc at conjunction B. Free: T0, P, a/R1,
b, k, L2/L1, u1, u2, and one white-noise scale per event. Sampled with emcee.
Masses without the distance: K1, P, e (DR4 AstroSpectroSB1) and the eclipse inclination give a1 in AU; a/R1 and
Kepler's third law then tie M1 + M2 to R1, the mass function ties M2 to M1 + M2, and a third relation closes it:
(a) R1 from Gaia (parallax, G, BP-RP, no extinction; fresh_band_yield.py's estimate), at DR3's and at DR4's parallax, or
(b) a self-consistent solution: the companion's temperature from its mass (main-sequence table MS_T), the giant's from
the eclipse surface-brightness ratio, the reddening from the giant's colour against that temperature, and R1 from the
parallax with that reddening, again at each parallax. The DR4 photocentre size is compared with each.
Run from the repository root: python3 reviews/duet-findings/yield/tic220635855_model.py (the fit, about 8 minutes; writes
tic220635855-model-chain.csv, every 10th posterior draw), then the same with the argument masses (writes
tic220635855-model-output.txt)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/yield')
import conjunction_transits as C
import batman, emcee

HERE = 'reviews/duet-findings/yield'; TIC = 220635855
T0G, PG = 1579.7617, 55.5035
EV = [('B', 10, 1579.76), ('B', 36, 2301.31), ('B', 63, 3022.85), ('A', 9, 1552.04), ('A', 37, 2329.04), ('A', 90, 3772.07)]
HW = 1.45 + 2.5
DR4 = dict(P=55.494454, K1=32.38809, eK1=0.42413, e=0.012304, ee=0.008035, i=88.7156, ei=4.2077, plx=0.57221, eplx=0.00556,
           a0=0.092921, ea0=0.006734)
DR3 = dict(K1=32.61772, eK1=0.38142, plx=None)


def data():
    a, keys = C.meta(TIC); lcs = {}
    for k in keys:
        s = int(k.split('/s0')[1][:3])
        try: L = C.load(k)
        except Exception: continue
        if L is not None: lcs[s] = L
    segs = []
    for kind, s, tc in EV:
        t, y, _ = lcs[s]; m = np.abs(t - tc) < HW
        segs.append((kind, s, t[m], y[m] + 1.0))
    return segs


def make_models(segs):
    ms = []
    for kind, s, t, y in segs:
        p = batman.TransitParams(); p.t0 = 0.; p.per = PG; p.rp = 0.07; p.a = 6.5; p.inc = 89.; p.ecc = 0.; p.w = 90.
        p.u = [0.55, 0.15]; p.limb_dark = 'quadratic'; p.fp = 0.015; p.t_secondary = PG/2
        ms.append((p, t))
    return ms


def lc(theta, segs, cache={}):
    T0, P, aR, b, k, L2, u1, u2 = theta[:8]
    inc = np.degrees(np.arccos(b/aR)); out = []
    for j, (kind, s, t, y) in enumerate(segs):
        p = batman.TransitParams(); p.t0 = T0 - P/2; p.per = P; p.rp = k; p.a = aR; p.inc = inc; p.ecc = 0.; p.w = 90.
        p.u = [u1, u2]; p.limb_dark = 'quadratic'; p.fp = L2; p.t_secondary = T0
        if j not in cache:    # batman's step factor is set once, from the starting parameters
            cache[j] = batman.TransitModel(p, t, supersample_factor=5, exp_time=1/48., **({} if kind == 'A' else {'transittype': 'secondary'}))
        m = cache[j]
        if kind == 'A':
            f = (m.light_curve(p) + L2)/(1 + L2)
        else:
            f = m.light_curve(p)/(1 + L2)    # batman secondary: 1 + fp out of eclipse, 1 in
        out.append(f)
    return out


def lnprob(theta, segs):
    T0, P, aR, b, k, L2, u1, u2 = theta[:8]; sc = theta[8:]
    if not (2 < aR < 15 and 0 <= b < 1 and 0.02 < k < 0.2 and 0 < L2 < 0.05 and 0 < u1 < 1 and -0.3 < u2 < 0.7 and u1 + u2 < 1):
        return -np.inf
    if np.any(sc < 0.2) or np.any(sc > 5): return -np.inf
    lp = -0.5*((u1 - 0.55)/0.10)**2 - 0.5*((u2 - 0.15)/0.10)**2
    for (kind, s, t, y), f, c in zip(segs, lc(theta, segs), sc):
        x = t - np.median(t); A = np.vstack([f, f*x, f*x*x]).T
        cf, *_ = np.linalg.lstsq(A, y, rcond=None); r = y - A@cf
        sig = c*SIG[s]
        lp += -0.5*np.sum((r/sig)**2) - len(r)*np.log(sig)
    return lp


def main():
    global SIG
    segs = data()
    SIG = {}
    for kind, s, t, y in segs:
        SIG[s] = 1.4826*np.median(np.abs(np.diff(y)))/np.sqrt(2)
    th0 = np.r_[1579.7588, 55.50355, 6.56, 0.1, 0.0767, 0.01576, 0.40, 0.15, np.ones(len(segs))]
    nd = len(th0); nw = 48; rng = np.random.default_rng(3)
    scl = np.r_[0.002, 0.0002, 0.1, 0.1, 0.002, 0.0005, 0.05, 0.05, 0.05*np.ones(len(segs))]
    p0 = th0 + scl*rng.standard_normal((nw, nd)); p0[:, 3] = np.abs(p0[:, 3])
    S = emcee.EnsembleSampler(nw, nd, lnprob, args=(segs,))
    S.run_mcmc(p0, 12000, progress=False)
    ch = S.get_chain(discard=4000, thin=20, flat=True)
    names = ['T0', 'P', 'aR', 'b', 'k', 'L2', 'u1', 'u2'] + ['s%d' % s for _, s, _, _ in segs]
    df = pd.DataFrame(ch, columns=names)
    df.iloc[::10].to_csv(os.path.join(HERE, 'tic220635855-model-chain.csv'), index=False, float_format='%.9g')   # every 10th draw
    print('acceptance', np.mean(S.acceptance_fraction))
    for n in names:
        q = np.percentile(df[n], [16, 50, 84]); print(f'{n:4s} {q[1]:.5g} +{q[2]-q[1]:.3g} -{q[1]-q[0]:.3g}')


if __name__ == '__main__' and len(sys.argv) == 1:
    main()


def masses():
    """Distance-free masses from the posterior chain, DR4's K1 and e, and three closures."""
    from scipy.optimize import brentq
    sys.path.insert(0, HERE); import fresh_band_yield as F
    ch = pd.read_csv(os.path.join(HERE, 'tic220635855-model-chain.csv')); n = len(ch); rng = np.random.default_rng(7)
    out = open(os.path.join(HERE, 'tic220635855-model-output.txt'), 'w')
    def pr(*a): print(*a); print(*a, file=out)
    for c in ['T0', 'P', 'aR', 'b', 'k', 'L2', 'u1', 'u2']:
        q = np.percentile(ch[c], [16, 50, 84]); pr(f'{c:3s} {q[1]:.9g} +{q[2]-q[1]:.2g} -{q[1]-q[0]:.2g}')
    inc = np.degrees(np.arccos(ch.b/ch.aR)); J = ch.L2/ch.k**2
    pr('inclination %.2f +- %.2f deg (DR4 astrometry 88.7 +- 4.2); companion/giant mean TESS surface brightness %.2f +- %.2f'
       % (inc.mean(), inc.std(), J.mean(), J.std()))
    T1 = F.teff(1.5076, True)
    for T1x in (T1, T1 + 300):
        T2 = brentq(lambda T: F.planck_ratio(T, T1x) - J.median(), 3000, 12000)
        pr(f'  for a giant at {T1x:.0f} K the companion is {T2:.0f} K at 800 nm')
    K1 = rng.normal(DR4['K1'], DR4['eK1'], n); e = np.abs(rng.normal(DR4['e'], DR4['ee'], n)); P = ch.P.values
    a1 = K1*1e3*P*86400*np.sqrt(1 - e*e)/(2*np.pi)/np.sin(np.radians(inc))/1.495978707e11   # AU
    Pyr = P/365.25; RSAU = 0.00465047
    def solve(Mt):  # given total mass: a, M2, R1, R2
        a = (Mt*Pyr**2)**(1/3); M2 = Mt*a1/a; R1 = a/ch.aR.values/RSAU; return a, M2, R1, ch.k.values*R1
    grid = np.linspace(0.8, 6, 2081)
    res = {}
    # (a) the giant's radius from Gaia photometry (G, BP-RP, no extinction) at DR3's and DR4's parallax, 3 % scatter
    MG = lambda plx: 11.934293 + 5*np.log10(plx/100.)
    for lab, plx in (('Gaia R1, DR4 parallax 0.5722', 0.57221), ('Gaia R1, DR3 parallax 0.6195', 0.61950)):
        L = 10**(-0.4*(MG(plx) + F.bc_g(T1) - 4.74)); R1g = np.sqrt(L)/(T1/5772.)**2*rng.normal(1, 0.03, n)
        Mt = (ch.aR.values*R1g*RSAU)**3/Pyr**2; res[lab + ' (R1 %.2f)' % np.median(R1g)] = Mt
    # (b) self-consistent: the companion's temperature from the main-sequence mass-temperature table of fresh_band_yield
    # (MS_T), the giant's temperature from the eclipse surface-brightness ratio J, the reddening as the giant's observed
    # BP-RP minus the colour of that temperature (Mucciarelli & Bellazzini giant relation inverted; A_G = 1.9 E(BP-RP)),
    # and the giant's radius from the parallax, G, A_G and the bolometric correction at that temperature
    from scipy.optimize import brentq as bq
    def colour_of(T): return bq(lambda c: F.teff(c, True) - T, 0.2, 2.6)
    for lab, plx in (('DR4 parallax', 0.57221), ('DR3 parallax', 0.61950)):
        Jm, km_, aRm = J.median(), ch.k.median(), ch.aR.median(); a1m = np.median(a1); Pm = np.median(Pyr)
        def state(Mt):
            a = (Mt*Pm**2)**(1/3); M2 = Mt*a1m/a; R1 = a/aRm/RSAU
            T2 = np.interp(M2, F.MS_T[:, 0], F.MS_T[:, 1]); T1x = bq(lambda T: F.planck_ratio(T2, T) - Jm, 2500, 9000)
            E = 1.5076 - colour_of(T1x); AG = 1.9*E
            L = 10**(-0.4*(11.934293 - AG + 5*np.log10(plx/100.) + F.bc_g(T1x) - 4.74)); Rg = np.sqrt(L)/(T1x/5772.)**2
            return R1, Rg, M2, T2, T1x, E
        gm = np.linspace(1.0, 4.5, 351); dd = []
        for m in gm:
            try: x = state(m); dd.append(x[0] - x[1])
            except ValueError: dd.append(np.nan)
        dd = np.array(dd); j = np.flatnonzero(np.isfinite(dd[:-1]) & np.isfinite(dd[1:]) & (np.sign(dd[:-1]) != np.sign(dd[1:])))
        if not len(j): pr(f'self-consistent, {lab}: no solution for 1.0-4.5 M_sun'); continue
        Mt = bq(lambda m: state(m)[0] - state(m)[1], gm[j[0]], gm[j[0] + 1])
        R1, Rg, M2, T2, T1x, E = state(Mt)
        pr(f'self-consistent, {lab}: M1+M2 {Mt:.2f}, M1 {Mt-M2:.2f}, M2 {M2:.2f} M_sun; companion {T2:.0f} K, giant {T1x:.0f} K, '
           f'R1 {R1:.2f} R_sun, E(BP-RP) {E:+.3f}')
    for lab, plx in (('DR4', 0.57221), ('DR3', 0.61950)):
        r = DR4['a0']/plx/np.median(a1); er = DR4['ea0']/plx/np.median(a1)
        pr(f'DR4 photocentre a0 {DR4["a0"]} +- {DR4["ea0"]} mas at the {lab} parallax: a0/a1 = {r:.3f} +- {er:.3f} '
           f'(a companion with 1.2-1.6 % of the light and 43 % of the mass gives 0.96-0.97)')
    pr('closure                                   M1+M2        M1           M2           R1           R2         log g1  numax(uHz)')
    for lab, Mt in res.items():
        ok = np.isfinite(Mt); a, M2, R1, R2 = solve(Mt); M1 = Mt - M2
        logg = np.log10(M1/R1**2) + 4.438; numax = 3090*10**(logg - 4.438)*(T1/5772.)**-0.5
        q = lambda x: '%5.2f+-%4.2f' % (np.nanmedian(x[ok]), np.nanstd(x[ok]))
        pr(f'{lab:40s} {q(Mt)}  {q(M1)}  {q(M2)}  {q(R1)}  {q(R2)}  {np.nanmedian(logg[ok]):5.2f}  {np.nanmedian(numax[ok]):5.1f}')
    out.close()


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'masses':
    masses()

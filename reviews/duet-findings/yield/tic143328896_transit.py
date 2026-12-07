"""TIC 143328896 (Gaia DR3 5518595477112147072): a 6 Rsun red giant on Gaia DR3's 21.69-d SB1 orbit, transited by its
M-dwarf companion at Gaia's conjunction A.
Light curves: QLP SAP_FLUX, sectors 7, 8, 61, 62, 88, 89 (the conjunction-dip scan's cache, $TMPDIR/qlp-ellipsoidal-main),
quality 0, 30-min bins, each sector normalised; TESS-SPOC SAP_FLUX for sectors 61 and 62 as a second extraction.
Test: around each conjunction a quadratic is fitted to 1.0-2.5 d on both sides and the mean residual inside +-0.5 d is the
dip; windows that span a sector edge or have a gap of more than 6 h inside +-0.5 d are skipped. The same is done at every 0.01 in phase
away from both conjunctions for the null. The stacked, detrended transits are fitted with ellc (dark sphere across a
quadratically limb-darkened sphere), first with R1/a held at the photometric value, then free.
Run from the repository root: python3 reviews/duet-findings/yield/tic143328896_transit.py
(writes tic143328896-transit-output.txt and tic143328896-transit-times.csv)."""
import os, sys, urllib.request, numpy as np, pandas as pd, warnings
from astropy.io import fits
from scipy.optimize import least_squares
import ellc
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield'; sys.path.insert(0, HERE)
from conjunction_dips import files, load, conjA, conjB_offset
TIC = 143328896; OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
m = pd.read_csv(os.path.join(HERE, 'ellipsoidal-main.csv'))
r = m.merge(g[['tic', 'ra', 'dec', 'period', 'period_error', 't_periastron', 't_periastron_error', 'eccentricity', 'arg_periastron',
               'semi_amplitude_primary']], on='tic').query('tic == @TIC').iloc[0]
T, F, S = load(files(TIC, r.ra, r.dec)); P = float(r.period); tA = conjA(r); fB = conjB_offset(r)
P_(f'TIC {TIC}: Gaia DR3 SB1 P {P:.5f} +- {r.period_error:.5f} d, e {r.eccentricity:.3f}, omega {r.arg_periastron:.1f}, K1 {r.semi_amplitude_primary:.2f} km/s; '
   f'R1 {r.R1:.2f} Rsun (photometric), G {r.G:.2f}; QLP sectors {sorted(set(int(s) for s in S))}')
fm = 1.0361e-7*r.semi_amplitude_primary**3*P*(1 - r.eccentricity**2)**1.5
P_(f'mass function {fm:.4f} Msun; conjunction A (Gaia) BTJD {tA:.3f}, conjunction B {fB:.4f} in phase after A')

def dips(c, T=T, F=F, S=S, hw=0.5, o1=1.0, o2=2.5, deg=2):
    out = []
    for n in range(int((T.min() - c)/P) - 1, int((T.max() - c)/P) + 2):
        u = T - c - n*P; inn = np.abs(u) < hw; o = (np.abs(u) > o1) & (np.abs(u) < o2)
        if inn.sum() < 15 or (u[o] < 0).sum() < 15 or (u[o] > 0).sum() < 15 or len(np.unique(S[inn | o])) > 1: continue
        if np.max(np.diff(np.concatenate([[-hw], np.sort(u[inn]), [hw]]))) > 0.25: continue
        cc = np.polyfit(u[o], F[o], deg); out.append((n, int(S[inn][0]), np.mean(F[inn] - np.polyval(cc, u[inn]))))
    return out

# the dip near A: scan +-sigma_T for the deepest stacked dip
sT = np.hypot(r.t_periastron_error, r.period_error*abs((T.mean() - tA)/P))
offs = np.arange(-0.03, 0.0301, 0.0025)
med = [np.median([d for _, _, d in dips(tA + o*P)]) for o in offs]
o0 = offs[int(np.argmin(med))]; c0 = tA + o0*P
P_(f'Gaia conjunction A carried to the data: sigma {sT:.2f} d; deepest stacked dip at {o0*P:+.2f} d from it ({o0*P/sT:+.1f} sigma)')
A = dips(c0)
for n, s, d in A: P_(f'  cycle {n} (sector {s}): {d*1e3:+.2f} ppt')
good = [x for x in A if abs(x[2]) < 0.02]
dA = np.median([d for _, _, d in good])
null = []
for ph in np.arange(0.0, 1.0, 0.01):
    if min(abs(((ph - o0 + 0.5) % 1) - 0.5), abs(((ph - o0 - fB + 0.5) % 1) - 0.5)) < 0.1: continue
    v = [d for _, _, d in dips(tA + ph*P) if abs(d) < 0.02]
    if len(v) >= 3: null.append(np.median(v))
null = np.array(null)
P_(f'at A: median {dA*1e3:+.2f} ppt over {len(good)} cycles ({len(A) - len(good)} with a sector jump left out); '
   f'{len(null)} phases away from both conjunctions: median {np.median(null)*1e3:+.2f}, rms {np.std(null)*1e3:.2f} ppt, '
   f'deepest {null.min()*1e3:+.2f}; none as deep: {bool((null > dA).all())}')
B = [x for x in dips(c0 + fB*P) if abs(x[2]) < 0.02]
dB = np.median([d for _, _, d in B]) if B else np.nan
P_(f'at B ({fB:.4f} after A): median {dB*1e3:+.2f} ppt over {len(B)} cycles ({", ".join(f"{d*1e3:+.2f}" for _, _, d in B)}); '
   f'{np.mean(null <= dB)*100:.0f}% of the null phases are as deep')

# second extraction: TESS-SPOC sectors 61, 62
t = f'{TIC:016d}'; LCD = os.environ.get('LCD', os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-ellipsoidal-main'))
TT, FF, SS = [], [], []
for s in (61, 62):
    p = f'{LCD}/{TIC}_tsp_s{s:03d}.fits'
    if not os.path.exists(p):
        urllib.request.urlretrieve(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/s{s:04d}/target/{t[0:4]}/{t[4:8]}/{t[8:12]}/'
                                   f'{t[12:16]}/hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits', p)
    x = fits.open(p)[1].data; tt = np.asarray(x['TIME'], float); ff = np.asarray(x['SAP_FLUX'], float)
    k = np.isfinite(tt) & np.isfinite(ff) & (x['QUALITY'] == 0); tt, ff = tt[k], ff[k]
    b = np.floor((tt - tt[0])*48).astype(int); _, inv, c = np.unique(b, return_inverse=True, return_counts=True)
    tb, fb = np.bincount(inv, tt)/c, np.bincount(inv, ff)/c; TT.append(tb); FF.append(fb/np.median(fb)); SS.append(np.full(len(tb), s))
TT, FF, SS = map(np.concatenate, (TT, FF, SS))
for n, s, d in dips(c0, TT, FF, SS):
    q = [x for x in A if x[0] == n]
    P_(f'  TESS-SPOC cycle {n} (sector {s}): {d*1e3:+.2f} ppt (QLP {q[0][2]*1e3:+.2f})' if q else f'  TESS-SPOC cycle {n}: {d*1e3:+.2f} ppt')

# stacked transit fit
U, R, N = [], [], []
for n, s, d in good:
    u = T - c0 - n*P; w = np.abs(u) < 2.5; o = w & (np.abs(u) > 1.0)
    cc = np.polyfit(u[o], F[o], 2); U.append(u[w]); R.append(F[w]/np.polyval(cc, u[w])); N.append(np.full(w.sum(), n))
U, R, N = map(np.concatenate, (U, R, N)); sig = np.std(R[np.abs(U) > 1.0])
e = np.arange(-2.5, 2.51, 0.25); kk = np.digitize(U, e)
P_('stacked profile (0.25-d bins, ppt): ' + ' '.join(f'{(np.mean(R[kk == i]) - 1)*1e3:+.1f}' for i in range(1, len(e)) if (kk == i).sum()))
a_nom = (r.M1 + r.M2)**(1/3)*(P/365.25)**(2/3)*215.03; r1_ph = r.R1/a_nom
def model(p, u, r1=None):
    if r1 is None: r1, r2, inc, dt = p
    else: r2, inc, dt = p
    return ellc.lc((u - dt)/P, radius_1=r1, radius_2=r2, sbratio=0, incl=inc, t_zero=0, period=1, shape_1='sphere',
                   shape_2='sphere', ld_1='quad', ldc_1=[0.50, 0.20])
fits_ = {}
for lab, r1 in (('R1/a held', r1_ph), ('R1/a free', None)):
    best = None
    for r2 in (0.006, 0.01, 0.015):
        for inc in (85.0, 88.0, 89.9):
            p0 = ([r2, inc, 0.0] if r1 else [r1_ph, r2, inc, 0.0]); lb = ([0.002, 75, -0.5] if r1 else [0.05, 0.002, 75, -0.5])
            ub = ([0.05, 90, 0.5] if r1 else [0.4, 0.05, 90, 0.5])
            try: s = least_squares(lambda p: (model(p, U, r1) - R)/sig, p0, bounds=(lb, ub), diff_step=1e-3)
            except Exception: continue
            if best is None or s.cost < best.cost: best = s
    x = best.x; chi = 2*best.cost; red = chi/(len(U) - len(x))
    # errors: cycle bootstrap (red noise)
    rng = np.random.default_rng(1); bs = []
    cyc = np.unique(N)
    for _ in range(40):
        pick = rng.choice(cyc, len(cyc)); idx = np.concatenate([np.where(N == c)[0] for c in pick])
        try: bs.append(least_squares(lambda p: (model(p, U[idx], r1) - R[idx])/sig, x, bounds=(lb, ub), diff_step=1e-3).x)
        except Exception: pass
    er = np.std(bs, axis=0)
    rr1 = r1 if r1 else x[0]; r2, inc, dt = x[-3:]; er2, einc, edt = er[-3:]
    b = np.cos(np.radians(inc))/rr1; f0 = model(x, np.array([dt]), r1)[0]
    t14 = (P/np.pi)*np.arcsin(min(1, np.sqrt(max(0, (rr1 + r2)**2 - np.cos(np.radians(inc))**2))))
    fits_[lab] = (rr1, r2, inc)
    P_(f'{lab}: chi2 {chi:.0f} for {len(U)} points against {np.sum(((R - 1)/sig)**2):.0f} flat; R1/a {rr1:.4f}'
       + (f' +- {er[0]:.4f}' if not r1 else ' (photometric)') + f', R2/a {r2:.4f} +- {er2:.4f}, R2/R1 {r2/rr1:.4f}, i {inc:.2f} +- {einc:.2f} deg, '
       f'b {b:.2f}; mid-transit {dt*24:+.1f} +- {edt*24:.1f} h from the window centre; depth {(1 - f0)*1e3:.2f} ppt; T14 {t14*24:.1f} h')
# physical scale: M1 range, M2 from the mass function at the fitted inclination
for M1 in (1.0, 1.4, 1.8):
    inc = fits_['R1/a held'][2]; s3 = np.sin(np.radians(inc))**3; M2 = 0.3
    for _ in range(60): M2 = (fm*(M1 + M2)**2/s3)**(1/3)
    a = (M1 + M2)**(1/3)*(P/365.25)**(2/3)*215.03
    P_(f'  M1 {M1:.1f} Msun: M2 {M2:.3f} Msun, a {a:.1f} Rsun; R1/a held -> R2 {fits_["R1/a held"][1]*a:.2f} Rsun; '
       f'R1/a free -> R1 {fits_["R1/a free"][0]*a:.2f}, R2 {fits_["R1/a free"][1]*a:.2f} Rsun')
# transit times per cycle (template shift) and the period
x = fits_['R1/a held']; rows = []
for n in np.unique(N):
    w = N == n
    s = least_squares(lambda p: (model([x[1], x[2], p[0]], U[w], x[0]) - R[w])/sig, [0.0], bounds=([-0.5], [0.5]), diff_step=1e-3)
    J = s.jac; e_ = np.sqrt(np.linalg.inv(J.T@J)[0, 0]*max(1, 2*s.cost/(w.sum() - 1)))
    rows.append(dict(cycle=int(n), t_btjd=c0 + n*P + s.x[0], err_d=e_))
tt = pd.DataFrame(rows); tt.round(5).to_csv(os.path.join(HERE, 'tic143328896-transit-times.csv'), index=False)
A_ = np.vstack([np.ones(len(tt)), tt.cycle.values]).T; W = 1/tt.err_d.values**2
cov = np.linalg.inv(A_.T@(A_*W[:, None])); c = cov@A_.T@(W*tt.t_btjd.values); res = tt.t_btjd.values - A_@c
chi = np.sum(res**2*W); sc = max(1, np.sqrt(chi/max(1, len(tt) - 2)))
P_(f'transit times: ' + ', '.join(f'{t:.4f} +- {e:.4f}' for t, e in zip(tt.t_btjd, tt.err_d)) +
   f'; period {c[1]:.5f} +- {np.sqrt(cov[1, 1])*sc:.5f} d (Gaia {P:.5f} +- {r.period_error:.5f}; {(c[1] - P)/np.hypot(np.sqrt(cov[1, 1])*sc, r.period_error):+.1f} sigma), '
   f'rms {np.std(res)*24*60:.0f} min')
open(os.path.join(HERE, 'tic143328896-transit-output.txt'), 'w').write('\n'.join(OUT) + '\n')

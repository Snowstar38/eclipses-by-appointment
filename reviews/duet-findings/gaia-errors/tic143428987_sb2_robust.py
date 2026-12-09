"""TIC 143428987 (V0434 Pup): the mass ratio of the 3.823-d A-star pair, from Gaia DR4's double-lined epoch velocities
fitted with heavy-tailed likelihoods, checked against the TESS light curve.

Velocities: Earthshine's 32 RvsEpochParametersDouble epochs, already assigned to the two stars
(reviews/2026-12-07-earthshine-run91-asks/r143428987-sb2-assigned.csv; A = broad-lined, B = sharp-lined Gaia primary).
Circular orbit on the TESS ephemeris (BTJD 1509.58382 + 3.823104 E), phase offset free. Each epoch's two stars are
re-assigned by best match at every step. Likelihoods: (1) Gaussian with a free error scale per star; (2) Student-t with a
free scale per star and nu = 4; (3) a good/bad mixture with a free scale per star and a 100 km/s-wide bad component.
Gaia's Double solution fits every epoch with two profiles of fixed width (vbroad 32 and 108 km/s for this source, both
10,500 K templates; RvsEpochParametersDouble.csv in the same folder). The amplitude each profile reads is listed epoch by
epoch, (v - gamma)/(-+ sin phase), for whichever star it lands on. Then the narrow profile's velocities alone, on
whichever star they fall, are fitted (Student-t, nu 4, free scale; and Gaussian with a free scale after a 3-sigma clip).

Light curve: QLP SAP flux of sectors 61 and 88 (200-s cadence; public bucket), folded and binned in 0.001 phase,
fitted with ellc (two Roche-shaped stars, quadratic limb darkening fixed near A-star TESS values, gravity darkening
0.25 each, circular orbit) at q = M_B/M_A of 0.80, 0.865, 0.93 and 1.00. The out-of-eclipse ellipsoidal light carries q.
Run from the repository root: python3 reviews/duet-findings/gaia-errors/tic143428987_sb2_robust.py
(writes tic143428987-sb2-robust-output.txt)."""
import os, urllib.request, numpy as np
from scipy.optimize import minimize, least_squares
from scipy.special import gammaln
from astropy.io import fits

HERE = 'reviews/duet-findings/gaia-errors'
OUT = []
def P_(s): print(s); OUT.append(s)
P, T0 = 3.823104, 1509.58382
d = np.genfromtxt('reviews/2026-12-07-earthshine-run91-asks/r143428987-sb2-assigned.csv', delimiter=',', skip_header=1,
                  names=['btjd', 'ph', 'v_A', 'e_A', 'v_B', 'e_B'])
t = d['btjd']; v1 = d['v_A']; v2 = d['v_B']; e1 = d['e_A']; e2 = d['e_B']

def model(p):
    g, KA, KB, dph = p[:4]; s = np.sin(2*np.pi*((t - T0)/P - dph)); return g - KA*s, g + KB*s, s
def assign(p):
    a, b, _ = model(p); sw = np.abs(v1 - a) + np.abs(v2 - b) > np.abs(v2 - a) + np.abs(v1 - b)
    return np.where(sw, v2, v1), np.where(sw, v1, v2), np.where(sw, e2, e1), np.where(sw, e1, e2)

def nll(p, kind):
    A, B, EA, EB = assign(p); a, b, _ = model(p)
    out = 0.0
    for r, e, ls in ((A - a, EA, p[4]), (B - b, EB, p[5])):
        s = e*np.exp(ls); z = r/s
        if kind == 'gauss': out += np.sum(0.5*z**2 + np.log(s))
        elif kind == 't':
            nu = 4.0; out += np.sum(-(gammaln((nu + 1)/2) - gammaln(nu/2) - 0.5*np.log(nu*np.pi)) + np.log(s) + (nu + 1)/2*np.log1p(z**2/nu))
        else:
            fb = 1/(1 + np.exp(-p[6])); good = (1 - fb)*np.exp(-0.5*z**2)/(np.sqrt(2*np.pi)*s); bad = fb*np.exp(-0.5*(r/100)**2)/(np.sqrt(2*np.pi)*100)
            out += -np.sum(np.log(good + bad))
    return out

def fitit(kind, starts):
    best = None
    for p0 in starts:
        x0 = list(p0) + [np.log(3), np.log(3)] + ([-3.0] if kind == 'mix' else [])
        r = minimize(nll, x0, args=(kind,), method='Nelder-Mead', options=dict(maxiter=40000, maxfev=40000, xatol=1e-6, fatol=1e-7))
        r = minimize(nll, r.x, args=(kind,), method='Nelder-Mead', options=dict(maxiter=40000, maxfev=40000, xatol=1e-7, fatol=1e-8))
        if best is None or r.fun < best.fun: best = r
    return best

def hess_err(f, x, h=1e-3):
    n = len(x); H = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            xs = []
            for si, sj in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                y = np.array(x, float); y[i] += si*h*max(1, abs(x[i]))*0.01; y[j] += sj*h*max(1, abs(x[j]))*0.01; xs.append(f(y))
            H[i, j] = (xs[0] - xs[1] - xs[2] + xs[3])/(4*(h*max(1, abs(x[i]))*0.01)*(h*max(1, abs(x[j]))*0.01))
    return np.sqrt(np.diag(np.linalg.inv(H)))

starts = [(32, KA, KB, dp) for KA in (80, 100, 120) for KB in (110, 120) for dp in (-0.01, 0.0, 0.01)]
P_(f'{len(t)} double-lined epochs; circular orbit on the TESS ephemeris; {len(starts)} starts per fit')
res = {}
for kind, label in (('gauss', 'Gaussian, free scale per star'), ('t', 'Student-t (nu 4), free scale per star'), ('mix', 'good/bad mixture, free scale per star')):
    r = fitit(kind, starts); x = r.x; e = hess_err(lambda y: nll(y, kind), x); res[kind] = x
    q = x[1]/x[2]  # M_B/M_A = K_A/K_B
    Ms = 1.0361e-7*(x[1] + x[2])**3*P
    extra = f', bad fraction {1/(1 + np.exp(-x[6])):.3f}' if kind == 'mix' else ''
    P_(f'  {label}: gamma {x[0]:.2f} +- {e[0]:.2f}, K_A {x[1]:.1f} +- {e[1]:.1f}, K_B {x[2]:.1f} +- {e[2]:.1f} km/s, '
       f'phase {x[3]:+.4f} +- {e[3]:.4f}; error scales {np.exp(x[4]):.1f} (A), {np.exp(x[5]):.1f} (B){extra}; '
       f'q = K_A/K_B {q:.3f}, M sin^3 i {Ms:.2f} Msun; -lnL {r.fun:.1f}')

import pandas as pd
dd = pd.read_csv('reviews/2026-12-07-earthshine-run91-asks/RvsEpochParametersDouble.csv')
dd = dd[dd.source_id == 5699492593315430144].copy(); dd['btjd'] = dd.obs_time_rv - 1802.5
P_(f'\nGaia profiles: narrow vbroad {dd.vbroad_primary.iloc[0]:.1f} km/s (every epoch), broad {dd.vbroad_secondary.iloc[0]:.1f}; '
   f'templates {dd.template_teff_primary.iloc[0]:.0f} and {dd.template_teff_secondary.iloc[0]:.0f} K')
x = res['mix']; s_ = np.sin(2*np.pi*((dd.btjd.values - T0)/P - x[3])); a_ = x[0] - x[1]*s_; b_ = x[0] + x[2]*s_
vn, vw = dd.radial_velocity_primary.values, dd.radial_velocity_secondary.values
en, ew = dd.radial_velocity_primary_error.values, dd.radial_velocity_secondary_error.values
nA = np.abs(vn - a_) + np.abs(vw - b_) < np.abs(vw - a_) + np.abs(vn - b_)   # narrow profile on star A
amp = lambda v, onA: np.where(onA, (v - x[0])/(-s_), (v - x[0])/s_)
kn, kw = amp(vn, nA), amp(vw, ~nA)
P_('per-epoch amplitude read by each profile (|sin| >= 0.9 / 0.5-0.9 / < 0.5): mean, sd, n')
for lab, k, star in (('narrow on A', kn, nA), ('narrow on B', kn, ~nA), ('broad on A', kw, ~nA), ('broad on B', kw, nA)):
    row = []
    for lo, hi in ((0.9, 1.1), (0.5, 0.9), (0.0, 0.5)):
        m = star & (np.abs(s_) >= lo) & (np.abs(s_) < hi)
        row.append(f'{np.mean(k[m]):6.1f} {np.std(k[m]):5.1f} {m.sum():2d}' if m.sum() else '     -     -  0')
    P_(f'  {lab:12s}: ' + ' | '.join(row))

# narrow-profile velocities only, on whichever star they fall
tn = dd.btjd.values
def nll_n(p, kind='t'):
    g, KA, KB, dph, ls = p; ss = np.sin(2*np.pi*((tn - T0)/P - dph)); a2, b2 = g - KA*ss, g + KB*ss
    onA = np.abs(vn - a2) < np.abs(vn - b2); r = vn - np.where(onA, a2, b2); sc = en*np.exp(ls); z = r/sc
    if kind == 'g': return np.sum(0.5*z**2 + np.log(sc))
    nu = 4.0; return np.sum(-(gammaln((nu + 1)/2) - gammaln(nu/2) - 0.5*np.log(nu*np.pi)) + np.log(sc) + (nu + 1)/2*np.log1p(z**2/nu))
best = None
for KA in (90, 110, 120):
    r = minimize(nll_n, [32, KA, 119, -0.004, np.log(3)], method='Nelder-Mead', options=dict(maxiter=40000, xatol=1e-7, fatol=1e-8))
    if best is None or r.fun < best.fun: best = r
xn = best.x; en_ = hess_err(nll_n, xn)
ss = np.sin(2*np.pi*((tn - T0)/P - xn[3])); onA = np.abs(vn - (xn[0] - xn[1]*ss)) < np.abs(vn - (xn[0] + xn[2]*ss))
P_(f'\nnarrow profile only ({len(tn)} epochs, {onA.sum()} on star A), Student-t nu 4: gamma {xn[0]:.2f} +- {en_[0]:.2f}, '
   f'K_A {xn[1]:.1f} +- {en_[1]:.1f}, K_B {xn[2]:.1f} +- {en_[2]:.1f} km/s, phase {xn[3]:+.4f} +- {en_[3]:.4f}, scale {np.exp(xn[4]):.1f}; '
   f'q = K_A/K_B {xn[1]/xn[2]:.3f}, M sin^3 i {1.0361e-7*(xn[1] + xn[2])**3*P:.2f} Msun')
# Gaussian with an iterative 3-sigma clip, same data
m = np.ones(len(tn), bool)
for it in range(8):
    X = np.c_[np.ones_like(ss), np.where(onA, -ss, 0), np.where(onA, 0, ss)]
    c, *_ = np.linalg.lstsq(X[m]/en[m, None], vn[m]/en[m], rcond=None); r = vn - X @ c
    sc = np.std(r[m]/en[m]); new = np.abs(r/en) < 3*sc
    if (new == m).all(): break
    m = new
C = np.linalg.inv((X[m]/(en[m, None]*sc)).T @ (X[m]/(en[m, None]*sc))); ec = np.sqrt(np.diag(C))
P_(f'narrow profile only, Gaussian, 3-sigma clip ({m.sum()}/{len(tn)} kept, {(m & onA).sum()} on A, rms {np.std(r[m]):.1f} km/s): '
   f'K_A {c[1]:.1f} +- {ec[1]:.1f}, K_B {c[2]:.1f} +- {ec[2]:.1f} km/s; q {c[1]/c[2]:.3f}')

# ---------------- light curve ----------------
import ellc
TIC = 143428987; LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tic143428987'); os.makedirs(LCD, exist_ok=True)
def fetch(sec):
    tt = f'{TIC:016d}'; p = f'{LCD}/s{sec:03d}.fits'
    u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{sec:04d}/{tt[0:4]}/{tt[4:8]}/{tt[8:12]}/{tt[12:16]}/'
         f'hlsp_qlp_tess_ffi_s{sec:04d}-{tt}_tess_v01_llc.fits')
    if not os.path.exists(p): urllib.request.urlretrieve(u, p)
    return p
TT, FF = [], []
for sec in (61, 88):
    h = fits.open(fetch(sec))[1].data; tt = np.asarray(h['TIME'], float); ff = np.asarray(h['SAP_FLUX'], float)
    k = np.isfinite(tt) & np.isfinite(ff) & (h['QUALITY'] == 0) & (ff > 0); tt, ff = tt[k], ff[k]
    ph = ((tt - T0)/P) % 1; oot = (np.abs(ph - 0.25) < 0.12) | (np.abs(ph - 0.75) < 0.12)
    # one straight line per TESS orbit through quadrature light only removes slow drifts but keeps the ellipsoidal shape
    gap = np.argmax(np.diff(tt)); parts = [slice(0, gap + 1), slice(gap + 1, None)]
    for sl in parts:
        a = np.polyfit(tt[sl][oot[sl]] - tt[sl].mean(), ff[sl][oot[sl]], 1); ff[sl] = ff[sl]/np.polyval(a, tt[sl] - tt[sl].mean())
    TT.append(tt); FF.append(ff)
tt, ff = np.concatenate(TT), np.concatenate(FF)
ph = ((tt - T0)/P) % 1; nb = 1000; b = np.floor(ph*nb).astype(int)
cnt = np.bincount(b, None, nb); fb = np.bincount(b, ff, nb)/np.maximum(cnt, 1)
sd = np.sqrt(np.bincount(b, ff**2, nb)/np.maximum(cnt, 1) - fb**2)
ok = cnt >= 5; xb = ((np.arange(nb) + 0.5)/nb)[ok]; yb = fb[ok]; eb = (sd/np.sqrt(np.maximum(cnt, 1)))[ok]
eb = np.maximum(eb, np.median(eb))
P_(f'\nlight curve: {len(tt)} points (sectors 61, 88), {ok.sum()} phase bins of 0.001')

def lc(p, q):
    r1, r2, inc, sb, f0 = p
    if not (0.03 < r1 < 0.4 and 0.03 < r2 < 0.4 and 75 < inc <= 90 and 0.3 < sb < 3): return None
    try:
        m = ellc.lc(xb*P, radius_1=r1, radius_2=r2, sbratio=sb, incl=inc, t_zero=0, period=P, q=q,
                    ld_1='quad', ldc_1=[0.20, 0.25], ld_2='quad', ldc_2=[0.20, 0.25], gdc_1=0.25, gdc_2=0.25,
                    shape_1='roche', shape_2='roche', grid_1='default', grid_2='default')
    except Exception: return None
    return f0*m
def resid(p, q):
    m = lc(p, q)
    return np.full(len(yb), 1e3) if m is None else (yb - m)/eb
P_('  q = M_B/M_A: r_A, r_B (fractions of a), i, surface-brightness ratio B/A, chi2 over bins; R_B/R_A, TESS light ratio B/A')
lcres = {}
for q in (0.70, 0.80, 0.865, 0.93, 0.96, 1.00):
    best = None
    for p0 in ([0.16, 0.15, 86, 1.0, 1.0], [0.15, 0.16, 86, 1.0, 1.0], [0.17, 0.14, 88, 0.95, 1.0]):
        r = least_squares(resid, p0, args=(q,), x_scale=[0.01, 0.01, 1, 0.05, 0.001], diff_step=1e-4)
        if best is None or r.cost < best.cost: best = r
    p = best.x; chi2 = 2*best.cost; lcres[q] = (p, chi2)
    lr = (p[1]/p[0])**2*p[3]
    P_(f'  q {q:.3f}: r_A {p[0]:.4f}, r_B {p[1]:.4f}, i {p[2]:.2f}, J {p[3]:.3f}; chi2 {chi2:.0f}; k {p[1]/p[0]:.3f}, light ratio {lr:.3f}')
oot = (np.abs(xb - 0.25) < 0.1) | (np.abs(xb - 0.75) < 0.1)
P_('  out-of-eclipse chi2 only (quadrature bins, |phase - 0.25 or 0.75| < 0.1):')
for q, (p, chi2) in lcres.items():
    P_(f'    q {q:.3f}: {np.sum(resid(p, q)[oot]**2):.0f} over {oot.sum()} bins')

# masses and radii from the narrow-profile velocities and the nearest light-curve q
qn = xn[1]/xn[2]; qq = min(lcres, key=lambda q: abs(q - qn)); p, _ = lcres[qq]; inc = np.radians(p[2])
a = (xn[1] + xn[2])*P*86400/(2*np.pi)/6.957e5/np.sin(inc)
MA = 1.0361e-7*(xn[1] + xn[2])**2*xn[2]*P/np.sin(inc)**3; MB = 1.0361e-7*(xn[1] + xn[2])**2*xn[1]*P/np.sin(inc)**3
P_(f'\nnarrow-profile velocities with the q {qq} light curve (i {p[2]:.2f}): a {a:.2f} Rsun, M_A {MA:.2f}, M_B {MB:.2f} Msun, '
   f'R_A {p[0]*a:.2f}, R_B {p[1]*a:.2f} Rsun')
x = res['mix']; p, _ = lcres[0.865]; inc = np.radians(p[2]); a = (x[1] + x[2])*P*86400/(2*np.pi)/6.957e5/np.sin(inc)
P_(f'mixture velocities with the q 0.865 light curve (i {p[2]:.2f}): M_A {1.0361e-7*(x[1] + x[2])**2*x[2]*P/np.sin(inc)**3:.2f}, '
   f'M_B {1.0361e-7*(x[1] + x[2])**2*x[1]*P/np.sin(inc)**3:.2f} Msun, R_A {p[0]*a:.2f}, R_B {p[1]*a:.2f} Rsun')
open(f'{HERE}/tic143428987-sb2-robust-output.txt', 'w').write('\n'.join(OUT) + '\n')

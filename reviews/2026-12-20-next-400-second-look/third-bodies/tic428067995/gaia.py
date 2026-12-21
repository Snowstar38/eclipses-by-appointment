"""TIC 428067995: eclipse phase in Gaia DR4 G epoch photometry (2014.8-2020.0) and the Gaia SB1 conjunction, as O-C points
before TESS.
Photometry: reviews/2026-12-20-next-400/trial/visits.csv (g_obs_time = barycentric TCB JD - 2455197.5, converted to TDB with
astropy; visits with >= 5 CCDs). Model: the TESS two-sphere shape of model.json (sector-18 geometry; the eclipse widths did
not change over TESS), evaluated at each visit for a trial primary epoch T_G and period P_G over the Gaia span, a free
depth scale for primaries and for secondaries (G band vs TESS band), free out-of-eclipse level; the secondary's phase
either fixed at the sector-18 value or free (e cos w). Noise = robust scatter of the residuals (ellipsoidal/spot wave
included), errors from delta chi2 = 1 after scaling chi2 to its degrees of freedom, and from a bootstrap over visits.
Also fitted in two halves of the Gaia span with P_G fixed, to give two timing points.
SB1 orbit (orbits/orbit-inputs.csv): conjunction A (the SB1 star behind = primary eclipse) nearest the reference epoch
J2017.5, from 20000 draws of (P, e, omega, T_p) with their correlations (after physical.py).
Writes gaia-visits.csv, gaia-oc.csv, gaia-output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic428067995/gaia.py"""
import os, sys, json, math
import numpy as np, pandas as pd
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import events as EV
STAGE = os.path.join(HERE, '..', '..', '..', '2026-12-20-next-400')
TIC = '428067995'
M = json.load(open(os.path.join(HERE, 'model.json')))
r1, r2, J = M['r1'], M['r2'], M['J']; ci, ecw0, esw = M['epochs'][0]
# TESS reference line (primaries, sectors 18-85): used only to express O-C
E = pd.read_csv(os.path.join(HERE, 'events.csv')); E['flags'] = E['flags'].fillna('')
p = E[(E.kind == 'P')]; cl = np.polyfit(p.cycle, p.t_mid, 1, w=1/p.t_err_min); PT, TT = cl[0], cl[1]
log = []


def pr(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); log.append(s)


GX = np.linspace(-0.36, 0.36, 1441)
EV.P = PT
TP = 1 - EV.flux(GX, 'P', ci, ecw0, esw, r1, r2, J, 1e-4, nsub=1); TS = 1 - EV.flux(GX, 'S', ci, ecw0, esw, r1, r2, J, 1e-4, nsub=1)


def model(t, T, Pg, ecw, dP, dS):
    """eclipse profiles (in days from mid-eclipse) tabulated once; the secondary sits interval(ecw) after the primary"""
    x = (t - T + Pg/2) % Pg - Pg/2; out = 1 - dP*np.interp(x, GX, TP, left=0, right=0)
    iv = EV.interval(ecw, esw)*Pg/EV.P; x = (t - T - iv + Pg/2) % Pg - Pg/2
    return out - dS*np.interp(x, GX, TS, left=0, right=0)


def chi(t, f, T, Pg, ecw, robust=None):
    """linear solve for level, dP, dS"""
    a = model(t, T, Pg, ecw, 1, 0) - 1; b = model(t, T, Pg, ecw, 0, 1) - 1
    A = np.vstack([np.ones_like(t), a, b]).T; c = np.linalg.lstsq(A, f, rcond=None)[0]
    r = f - A @ c
    return np.sum(r**2), c, r


def fit(t, f, Pgrid, Tgrid, ecw):
    best = (1e99,)
    for Pg in Pgrid:
        for T in Tgrid:
            c2, c, r = chi(t, f, T, Pg, ecw)
            if c2 < best[0] and c[1] > 0: best = (c2, T, Pg, c, r)
    return best


def main():
    v = pd.read_csv(os.path.join(STAGE, 'trial', 'visits.csv'), dtype={'tic': str}); v = v[(v.tic == TIC) & (v.g_n_obs >= 5)]
    t = Time(v.g_obs_time.values + 2455197.5, format='jd', scale='tcb').tdb.jd - 2457000.0
    pr(f'{len(t)} Gaia visits, BTJD {t.min():.1f} to {t.max():.1f} ({2000 + (t.min() + 2457000 - 2451545)/365.25:.2f} to {2000 + (t.max() + 2457000 - 2451545)/365.25:.2f}); TCB-TDB {np.mean(v.g_obs_time.values + 2455197.5 - 2457000 - t)*86400:.1f} s')
    f = 10**(-0.4*(v.g_mag.values - np.median(v.g_mag.values)))
    tm = 0.5*(t.min() + t.max()); n0 = round((tm - TT)/PT); Tref = TT + n0*PT          # TESS-line primary near the Gaia mid-time
    pr(f'TESS primaries line: P {PT:.6f}, T {TT:.5f}; extrapolated primary near Gaia mid-span: {Tref:.4f} (cycle {n0})')
    # 1. free period and epoch over the whole Gaia span
    Pgrid = np.arange(5.4040, 5.4090, 0.00002); Tgrid = Tref + np.arange(-0.6, 0.6, 0.004)
    surf = np.array([[chi(t, f, T, Pg, ecw0)[0] for T in Tgrid] for Pg in Pgrid])
    i, j = np.unravel_index(np.argmin(surf), surf.shape); c2, c, r = chi(t, f, Tgrid[j], Pgrid[i], ecw0)
    s2 = c2/(len(t) - 5); sc = surf/s2
    okP = Pgrid[(sc.min(axis=1) - sc.min()) < 1]; okT = Tgrid[(sc.min(axis=0) - sc.min()) < 1]
    pr(f'Gaia G, free P and T: P_G {Pgrid[i]:.5f} (+- {0.5*(okP.max()-okP.min()):.5f}), T_G {Tgrid[j]:.4f} (+- {0.5*(okT.max()-okT.min())*1440:.0f} min), rms {1e3*math.sqrt(s2):.2f} ppt, depth scales P {c[1]:.3f} S {c[2]:.3f}')
    pr(f'   O-C of T_G against the TESS line: {(Tgrid[j]-Tref)*1440:+.0f} min;  chi2/s2 at the TESS line (P {PT:.5f}, O-C 0): {chi(t, f, Tref, PT, ecw0)[0]/s2:.1f} vs best {c2/s2:.1f};'
       f' at Gaia SB1 P 5.40716 (best T): {min(chi(t, f, T, 5.40716, ecw0)[0] for T in Tgrid)/s2:.1f}')
    # local minima list (aliases)
    mins = []
    for a in range(1, len(Pgrid) - 1):
        row = sc.min(axis=1)
        if row[a] < row[a-1] and row[a] < row[a+1] and row[a] - sc.min() < 25: mins.append((Pgrid[a], Tgrid[np.argmin(sc[a])], row[a] - sc.min()))
    pr('   local minima in P_G (P, T, delta chi2): ' + '; '.join(f'{a:.5f}, {b:.4f}, {d:.1f}' for a, b, d in mins))
    Pb, Tb = Pgrid[i], Tgrid[j]
    # bootstrap
    rng = np.random.default_rng(1); bs = []
    Pg2 = np.arange(Pb - 0.0012, Pb + 0.0012, 0.00004); Tg2 = Tb + np.arange(-0.15, 0.15, 0.004)
    for _ in range(200):
        k = rng.integers(0, len(t), len(t)); b = fit(t[k], f[k], Pg2, Tg2, ecw0); bs.append((b[2], b[1]))
    bs = np.array(bs); pr(f'   bootstrap (200): P_G {np.median(bs[:,0]):.5f} +- {0.5*np.diff(np.percentile(bs[:,0],[16,84]))[0]:.5f}, T_G +- {0.5*np.diff(np.percentile(bs[:,1],[16,84]))[0]*1440:.0f} min, corr {np.corrcoef(bs.T)[0,1]:+.2f}')
    eP, eT = 0.5*np.diff(np.percentile(bs[:, 0], [16, 84]))[0], 0.5*np.diff(np.percentile(bs[:, 1], [16, 84]))[0]
    # free secondary phase
    eg = np.arange(-0.02, 0.02, 0.0005); cc = [min(chi(t, f, T, Pb, e)[0] for T in Tb + np.arange(-0.05, 0.05, 0.004)) for e in eg]
    k = int(np.argmin(cc)); oke = eg[(np.array(cc) - cc[k])/s2 < 1]
    pr(f'   secondary phase free: e cos w {eg[k]:+.4f} (+- {0.5*(oke.max()-oke.min()):.4f}); TESS s18 {ecw0:+.4f}')
    # 2. two halves with the period fixed at P_G, and with the period fixed at the TESS line
    rows = [dict(what='gaia_G_all', btjd=Tb, cycle=round((Tb - TT)/PT), oc_min=(Tb - Tref)*1440, err_min=eT*1440, P_local=Pb, P_err=eP)]
    med = np.median(t)
    for nm, m in (('gaia_G_first_half', t < med), ('gaia_G_second_half', t >= med)):
        tmid = t[m].mean(); nn = round((tmid - Tb)/Pb); Tc = Tb + nn*Pb; Tg3 = Tc + np.arange(-0.3, 0.3, 0.003)
        cs = np.array([chi(t[m], f[m], T, Pb, ecw0)[0] for T in Tg3]); k = int(np.argmin(cs)); s2h = cs[k]/(m.sum() - 4); ok = Tg3[(cs - cs[k])/s2h < 1]
        nt = round((Tg3[k] - TT)/PT)
        rows.append(dict(what=nm, btjd=Tg3[k], cycle=nt, oc_min=(Tg3[k] - TT - nt*PT)*1440, err_min=max(0.5*(ok.max() - ok.min()), 0.003)*1440, P_local=np.nan, P_err=np.nan))
        pr(f'   {nm}: {m.sum()} visits, mean BTJD {tmid:.0f}: primary at {Tg3[k]:.4f} +- {rows[-1]["err_min"]:.0f} min, O-C vs TESS line {rows[-1]["oc_min"]:+.0f} min')
    vis = pd.DataFrame(dict(btjd=t, flux=f, n_ccd=v.g_n_obs.values, phase=((t - Tb)/Pb) % 1, model=model(t, Tb, Pb, ecw0, c[1], c[2])*c[0], resid_ppt=1e3*r))
    vis.to_csv(os.path.join(HERE, 'gaia-visits.csv'), index=False, float_format='%.6f')
    pr('   visits in eclipse (phase, flux deficit ppt, model ppt): ' + '; '.join(f'{a:.3f} {1e3*(c[0]-b):.0f} {1e3*(c[0]-d):.0f}' for a, b, d in zip(vis.phase, vis.flux, vis.model) if c[0] - d > 0.003))
    # 3. SB1 conjunction
    o = pd.read_csv(os.path.join(STAGE, 'orbits', 'orbit-inputs.csv'), dtype={'tic': str}); o = o[o.tic == TIC].iloc[0]
    q = np.array([o.period, o.eccentricity, math.radians(o.arg_periastron), o.t_periastron + 936.875])
    er = np.array([o.period_error, o.eccentricity_error, math.radians(o.arg_periastron_error), o.t_periastron_error])
    C = np.eye(4)
    for b in range(1, 4):
        for a in range(b): C[a, b] = C[b, a] = o[f'corr_{a}{b}']
    vals, vecs = np.linalg.eigh(C); z = np.random.default_rng(7).normal(size=(4, 20000))
    d = q[:, None] + er[:, None]*((vecs*np.sqrt(np.maximum(vals, 0))) @ z)

    def conj(q):
        P_, e, w, Tp = q; nu = np.pi/2 - w; Ec = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2))
        return Tp + ((Ec - e*np.sin(Ec))/(2*np.pi))*P_
    c0 = conj(q); cd = conj(d); cd = c0 + ((cd - c0 + q[0]/2) % q[0] - q[0]/2)
    nt = round((c0 - TT)/PT); oc = (c0 - TT - nt*PT)*1440; es = 0.5*np.diff(np.percentile(cd, [16, 84]))[0]*1440
    pr(f'Gaia SB1: P {q[0]:.5f} +- {er[0]:.5f}, e {q[1]:.3f} +- {er[1]:.3f}, omega {o.arg_periastron:.0f} +- {o.arg_periastron_error:.0f} deg, T_p {q[3]:.3f} +- {er[3]:.3f} BTJD')
    pr(f'   conjunction A (SB1 star behind) at {c0:.4f} +- {es:.0f} min; O-C vs TESS line (cycle {nt}) {oc:+.0f} min; vs Gaia G fit (P_G, T_G) {(c0 - Tb - round((c0 - Tb)/Pb)*Pb)*1440:+.0f} min')
    pr(f'   e sin w {q[1]*math.sin(q[2]):+.3f}, e cos w {q[1]*math.cos(q[2]):+.3f} (draws: e sin w +- {np.std(d[1]*np.sin(d[2])):.3f}, e cos w +- {np.std(d[1]*np.cos(d[2])):.3f}); TESS: e sin w {esw:+.4f}, e cos w {ecw0:+.4f}')
    rows.append(dict(what='gaia_SB1_conjunction', btjd=c0, cycle=nt, oc_min=oc, err_min=es, P_local=q[0], P_err=er[0]))
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'gaia-oc.csv'), index=False, float_format='%.6f')
    open(os.path.join(HERE, 'gaia-output.txt'), 'w').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()

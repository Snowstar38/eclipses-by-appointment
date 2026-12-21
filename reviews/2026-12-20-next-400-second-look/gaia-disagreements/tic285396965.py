"""TIC 285396965 (held; Gaia DR4 SB2, P = 18.208 d, e = 0.62): is the eclipse really 0.045 cycles off Gaia's conjunction,
and did the orbit move?
1. Times of all six eclipses in sectors 26, 40, 80 (the only sectors 1-111 that hold the star), template method of ecl.py
   on TESS-SPOC SAP, the cube 3 x 3 and 5 x 5 apertures and QLP SAP; linear ephemeris; lost-light centroid per event.
2. Gaia DR4 G epoch photometry (2014.8-2020.0): eclipse period and phase with the TESS template (free period and epoch;
   epoch with the TESS period; bootstrap over visits).
3. A second eclipse: box search at every phase in TESS-SPOC SAP, and the phase coverage.
4. Eclipse shape with the two-sphere model of third-bodies/tic1340608/eclipse_model.py: radius ratio, impact parameter and
   the speed at conjunction, (a/R1) g with g = (1 +- e sin w)/sqrt(1 - e^2).
5. Gaia's orbit: where its two conjunctions fall, how far omega, T_p or e must move to put one on the eclipse, the nearest
   point of Gaia's own error ellipsoid that does, and the apsidal rate that a real change would need.
6. Eclipse dates for 2027.
Writes tic285396965-events.csv, -gaia-visits.csv, -fold-bins.csv, -output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/gaia-disagreements/tic285396965.py"""
import os, re, sys, math
import numpy as np, pandas as pd
from scipy.optimize import least_squares, minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ecl
sys.path.insert(0, os.path.join(ecl.lcs.REV, '2026-12-20-next-400-second-look', 'third-bodies', 'tic1340608'))
import eclipse_model as EM
TIC = 285396965; P0, T0 = 18.2082267, 3486.93432; W = 5.0/24; SECT = [26, 40, 80]
log = []
yr = lambda b: 2000 + (b + 2457000 - 2451545)/365.25


def pr(*a):
    s = ' '.join(str(x) for x in a); s = re.sub(r'np\.(?:float64|int64)\(([^()]+)\)', r'\1', s); print(s, flush=True); log.append(s)


def main():
    # 1. times
    ev, tpl, wins = ecl.time_star(TIC, P0, T0, W, SECT)
    g = tpl.g[tpl.v > 0.02*tpl.depth]; t14 = (g.max() - g.min())*24
    pr(f'1. Eclipse times. Template: depth {tpl.depth*1e3:.1f} ppt, first to last contact (2 percent of depth) {t14:.2f} h, V-shaped')
    ev['kind'] = 'P'; ev['T14_h'] = round(t14, 2); ev['flags'] = np.where(ev.flagged_frac > 0.5, 'quality-flagged frames', '')
    ev.loc[(ev.sector == 80) & (ev.cycle == 0), 'flags'] = 'scattered light; baseline poor'
    for r in ev.itertuples():
        d = ecl.diff_centroid(TIC, r.sector, r.t_mid, W) if r.product == 'cube3' else None
        ev.loc[r.Index, 'centroid_offset_arcsec'] = round(math.hypot(d[0], d[1]), 1) if d else np.nan
    fits = {}
    for prod in ('tspoc', 'cube3', 'cube5', 'qlp'):
        e = ev[ev['product'] == prod]; r = ecl.linfit(e.cycle, e.t_mid, np.hypot(e.t_err_min, 0.3)/1440); fits[prod] = r
        pr(f'   {prod:6s} n {len(e)}: P {r["P"]:.7f} +- {r["eP"]:.7f}, T0 {r["T0"]:.5f}, chi2 {r["chi2"]:.1f}/{r["dof"]}; O-C (min) {np.round((e.t_mid - r["T0"] - r["P"]*e.cycle).values*1440, 2).tolist()} at cycles {e.cycle.tolist()}; depth {np.round(e.depth_ppt.values, 1).tolist()}')
    PT, TT = fits['tspoc']['P'], fits['tspoc']['T0']
    e = ev[ev['product'] == 'tspoc']; clean = e[~((e.sector == 80) & (e.cycle == 0))]; r = ecl.linfit(clean.cycle, clean.t_mid, np.hypot(clean.t_err_min, 0.3)/1440)
    pr(f'   without the scattered-light event: P {r["P"]:.7f} +- {r["eP"]:.7f}; products differ by up to {1e6*(max(f["P"] for f in fits.values()) - min(f["P"] for f in fits.values())):.1f}e-6 d')
    e2 = ev[(ev['product'] == 'tspoc') & (ev.sector <= 40)]; r2 = ecl.linfit(e2.cycle, e2.t_mid, np.hypot(e2.t_err_min, 0.3)/1440)
    pr(f'   period by epoch: sectors 26-40 (2020.4-2021.5) {r2["P"]:.6f} +- {r2["eP"]:.6f}; sector 40 to 80 (2021.5-2024.6) {(e[e.cycle == 1].t_mid.iloc[0] - e[e.cycle == -59].t_mid.iloc[0])/60:.6f} +- 0.000008')
    pr(f'   lost-light centroid minus aperture-light centroid (cube, arcsec): {ev[ev["product"] == "cube3"].centroid_offset_arcsec.tolist()}')
    ev['tic'] = TIC
    ev[['tic', 'sector', 'product', 'kind', 'cycle', 't_mid', 't_err_min', 'depth_ppt', 'depth_err', 'T14_h', 'rms_ppt', 'cadence_min', 'flagged_frac', 'centroid_offset_arcsec', 'flags']].to_csv(
        os.path.join(HERE, 'tic285396965-events.csv'), index=False, float_format='%.6f')

    # 2. Gaia G
    t, f, n, g0 = ecl.gaia_visits(TIC); x = ((t - TT + PT/2) % PT) - PT/2; oot = np.abs(x) > 0.2; base = np.median(f[oot]); sd = 1.4826*np.median(np.abs(f[oot] - base))
    pr(f'2. Gaia DR4 G: {len(t)} visits, {yr(t.min()):.2f} to {yr(t.max()):.2f}, median G {g0:.2f}, robust scatter {sd*1e3:.2f} ppt')
    pr('   visits within 3.5 h of an eclipse centre on the TESS line (BTJD, year, cycle, hours from centre, deficit ppt, TESS template ppt):')
    for i in np.where(np.abs(x) < 3.5/24)[0]:
        pr(f'     {t[i]:.4f} {yr(t[i]):.2f} {round((t[i] - TT)/PT)} {x[i]*24:+.2f} {1e3*(base - f[i]):+.1f} {1e3*tpl(np.array([x[i]]))[0]:.1f}')
    tm = 0.5*(t.min() + t.max()); n0 = round((tm - TT)/PT); Tref = TT + n0*PT
    Pg = np.arange(18.2000, 18.2160, 0.00002); Tg = Tref + np.arange(-1.2, 1.2, 0.002)
    S = np.array([[ecl.gaia_chi(t, f, tpl, T, P)[0] for T in Tg] for P in Pg]); i, j = np.unravel_index(np.argmin(S), S.shape)
    c2, c, r = ecl.gaia_chi(t, f, tpl, Tg[j], Pg[i]); s2 = c2/(len(t) - 4); sc = S/s2
    okP = Pg[(sc.min(axis=1) - sc.min()) < 1]; okT = Tg[(sc.min(axis=0) - sc.min()) < 1]; row = sc.min(axis=1)
    mins = [(round(Pg[a], 5), round(row[a] - sc.min(), 1)) for a in range(1, len(Pg) - 1) if row[a] < row[a - 1] and row[a] < row[a + 1] and row[a] - sc.min() < 30]
    pr(f'   free period and epoch: P_G {Pg[i]:.5f} +- {0.5*(okP.max() - okP.min()):.5f} d, eclipse at {Tg[j]:.4f} (cycle {n0}), {(Tg[j] - Tref)*24:+.2f} +- {0.5*(okT.max() - okT.min())*24:.2f} h from the TESS line; G depth / TESS depth {c[1]/c[0]:.3f}; rms {1e3*math.sqrt(s2):.1f} ppt')
    pr(f'   chi2 in units of the residual variance: best {sc.min():.0f}, no eclipse {np.sum((f - np.median(f))**2)/s2:.0f}; minima within 30 of the best (P, delta): {mins}')
    cs = np.array([ecl.gaia_chi(t, f, tpl, T, PT)[0] for T in Tg])/s2; k = int(np.argmin(cs)); ok = Tg[cs - cs[k] < 1]; ok3 = Tg[cs - cs[k] < 9]
    pr(f'   period fixed at the TESS value: eclipse {(Tg[k] - Tref)*24:+.2f} +- {0.5*(ok.max() - ok.min())*24:.2f} h from the TESS line (3 sigma {(ok3.min() - Tref)*24:+.2f} to {(ok3.max() - Tref)*24:+.2f} h)')
    rng = np.random.default_rng(1); bs = []; Pg2 = np.arange(Pg[i] - 0.0015, Pg[i] + 0.0015, 0.00005); Tg2 = Tg[j] + np.arange(-0.12, 0.12, 0.004)
    for _ in range(200):
        kk = rng.integers(0, len(t), len(t)); best = (1e99, np.nan, np.nan)
        for P in Pg2:
            for T in Tg2:
                v = ecl.gaia_chi(t[kk], f[kk], tpl, T, P)
                if v[0] < best[0] and v[1][1] > 0: best = (v[0], P, T)
        bs.append(best[1:])
    bs = np.array(bs); eTb = 0.5*np.diff(np.nanpercentile(bs[:, 1], [16, 84]))[0]
    pr(f'   bootstrap over visits (200): P_G {np.nanmedian(bs[:, 0]):.5f} +- {0.5*np.diff(np.nanpercentile(bs[:, 0], [16, 84]))[0]:.5f} d, epoch +- {eTb*24:.2f} h')
    pd.DataFrame(dict(btjd=t, flux=f, n_ccd=n, hours_from_tess_line=x*24, cycle=np.round((t - TT)/PT).astype(int))).to_csv(os.path.join(HERE, 'tic285396965-gaia-visits.csv'), index=False, float_format='%.6f')

    # 3. a second eclipse
    pr('3. Second eclipse: TESS-SPOC SAP, primaries and the sector 80 scattered-light stretch (3484.4-3489.0) masked, 1.5 d running median removed')
    allp, allr, cov = [], [], np.zeros(1000, int); worst = []
    for s in SECT:
        ts, fs, cl = ecl.source(TIC, s, 'tspoc'); m = np.abs(((ts - TT)/PT + 0.5) % 1 - 0.5)*PT > 0.15
        if s == 80: m &= ~((ts > 3484.4) & (ts < 3489.0))
        ts, fs = ts[m], fs[m]; tr = np.array([np.median(fs[np.abs(ts - a) < 0.75]) for a in ts]); rr = fs/tr - 1; sdd = 1.4826*np.median(np.abs(rr))
        nn = np.floor((ts - TT)/PT)
        for cc in np.unique(nn): cov[np.unique((((ts[nn == cc] - TT)/PT) % 1*1000).astype(int))] += 1
        allp.append(((ts - TT)/PT) % 1); allr.append(rr); cad = np.median(np.diff(ts))
        for dur in (2/24, 4/24, 6/24):
            for cen in np.arange(ts.min() + dur, ts.max() - dur, dur/4):
                w = np.abs(ts - cen) < dur/2; o = (np.abs(ts - cen) > dur/2 + 0.02) & (np.abs(ts - cen) < 1.5*dur + 0.02)
                if w.sum() < 0.7*dur/cad or o.sum() < 0.7*dur/cad: continue
                d = np.median(rr[o]) - np.mean(rr[w]); worst.append((d*1e3, 1.5*sdd*math.sqrt(1/w.sum() + 1/o.sum())*1e3, s, cen, ((cen - TT)/PT) % 1, dur*24))
    worst = np.array(worst)
    for dur in (2, 4, 6):
        o = worst[worst[:, 5] == dur]; top = o[np.argsort(-o[:, 0])[:3]]
        pr(f'   {dur} h boxes: {len(o)} tested, median error {np.median(o[:, 1]):.2f} ppt; deepest (ppt, sector, BTJD, phase): {[(round(a[0], 2), int(a[2]), round(a[3], 2), round(a[4], 3)) for a in top]}')
    pr(f'   phase coverage in 0.001 bins: never {int((cov == 0).sum())}, once {int((cov == 1).sum())}, twice {int((cov == 2).sum())}, three or more passes {int((cov >= 3).sum())}')
    p = np.concatenate(allp); rr = np.concatenate(allr); bins = np.arange(0, 1, 0.01)
    med = np.array([np.median(rr[(p >= a) & (p < a + 0.01)]) if ((p >= a) & (p < a + 0.01)).sum() > 5 else np.nan for a in bins])
    pr(f'   fold in 0.01-phase (4.4 h) bins: lowest {np.nanmin(med)*1e3:+.2f} ppt at phase {bins[np.nanargmin(med)] + 0.005:.3f}, rms {np.nanstd(med)*1e3:.2f} ppt; phases 0.10-0.22 (Gaia other conjunction 0.140 +- 0.020): {np.round(med[10:22]*1e3, 2).tolist()}')
    np.savetxt(os.path.join(HERE, 'tic285396965-fold-bins.csv'), np.c_[bins + 0.005, med*1e3], fmt='%.3f', delimiter=',', header='phase,median_residual_ppt', comments='')

    # 4. shape
    X, Y = [], []
    for key in ((40, -60, 'tspoc'), (40, -59, 'tspoc'), (80, 1, 'tspoc'), (80, 1, 'cube3')):
        v = wins[key]; r = ev[(ev.sector == key[0]) & (ev.cycle == key[1]) & (ev['product'] == key[2])].iloc[0]; xx = v['x'] - (r.t_mid - v['tc']); yy = v['y']
        if key[0] == 80:
            o = np.argsort(xx); xx = xx[o]; yy = yy[o]; m = len(xx)//3*3; xx = xx[:m].reshape(-1, 3).mean(1); yy = yy[:m].reshape(-1, 3).mean(1)
        w = np.abs(xx) < 0.25; X.append(xx[w]); Y.append(yy[w])
    X = np.concatenate(X); Y = np.concatenate(Y); sub = np.linspace(-0.5, 0.5, 5)*10/1440
    pr(f'4. Shape ({len(X)} points at 10 min; limb darkening 0.32, 0.22): companion light L2, radius ratio k -> impact parameter b (R1), speed (R1/d), (a/R1) g, rms ppt')
    for L2, name, ks in ((0.01, 'M dwarf', (0.26, 0.28, 0.30, 0.32, 0.35, 0.40, 0.50, 0.60)), (0.3, 'K dwarf', (0.6, 0.8)), (1.0, 'equal stars', (0.8, 1.0, 1.2))):
        for k in ks:
            best = None
            for b0 in (0.3, 0.6, 0.9, 1.1):
                fn = lambda q: np.mean([1 - EM.blocked(np.sqrt(q[0]**2 + ((X + s_ - q[2])*q[1])**2), k, 0.32, 0.22)/(1 + L2) for s_ in sub], axis=0) - Y
                r = least_squares(fn, [b0, 25.0, 0.0], bounds=([0, 3, -0.01], [1 + k, 200, 0.01]))
                if best is None or r.cost < best.cost: best = r
            pr(f'   {name:11s} L2 {L2:.2f} k {k:.2f}: b {best.x[0]:.3f}, speed {best.x[1]:.2f}, (a/R1) g {best.x[1]*PT/(2*math.pi):.1f}, rms {math.sqrt(2*best.cost/(len(X) - 4))*1e3:.2f}')
    q, er, C, sol = ecl.orbit(TIC); P, e, w, Tp = q; K1 = 22.935
    fm = 1.0361e-7*K1**3*P*(1 - e*e)**1.5
    pr(f'   Gaia {sol}: K1 {K1:.1f} km/s, e {e:.3f}: f(m) {fm:.4f} Msun; g at conjunction A {(1 + e*math.sin(w))/math.sqrt(1 - e*e):.2f}, at B {(1 - e*math.sin(w))/math.sqrt(1 - e*e):.2f}')
    for M1 in (1.1, 1.3, 1.5):
        M2 = 0.3
        for _ in range(60): M2 = (fm*(M1 + M2)**2)**(1/3)
        a = ((M1 + M2)*(PT/365.25)**2)**(1/3)*215.03
        pr(f'     M1 {M1}: M2 {M2:.2f} Msun for an edge-on orbit, a {a:.1f} Rsun; a/R1 {a/1.2:.1f}, {a/1.4:.1f}, {a/1.7:.1f} for R1 = 1.2, 1.4, 1.7 Rsun; edge-on twin stars would give K1 = {29.78*(M1/(2*M1)**(2/3))*(PT/365.25)**(-1/3)/math.sqrt(1 - e*e):.0f} km/s')

    # 5. Gaia's orbit
    Tecl = TT + round((Tp - TT)/PT)*PT
    pr(f'5. Gaia orbit: P {P:.5f} +- {er[0]:.5f}, e {e:.3f} +- {er[1]:.3f}, omega {math.degrees(w):.1f} +- {math.degrees(er[2]):.1f} deg, T_p BTJD {Tp:.3f} +- {er[3]:.3f}; TESS - Gaia period {(PT - P)/er[0]:+.2f} sigma')
    pr(f'   eclipse nearest T_p on the TESS line (and on the Gaia G fit, same to {abs(Tg[j] - Tref)*24:.1f} h): {Tecl:.4f} = T_p {Tecl - Tp:+.4f} d = {(Tecl - Tp)/P:+.4f} cycles')
    d = ecl.draws(q, er, C); Ci = np.linalg.inv(C)
    for side in 'AB':
        other = 'B' if side == 'A' else 'A'; c0 = ecl.conj(q, side); cd = ecl.conj(d, side); cd = c0 + ((cd - c0 + P/2) % P - P/2)
        nu = math.degrees(((math.pi/2 if side == 'A' else 1.5*math.pi) - w + math.pi) % (2*math.pi) - math.pi)
        pr(f'   conjunction {side}: true anomaly {nu:+.1f} deg, T_p {c0 - Tp:+.3f} d, BTJD {c0:.3f} +- {np.std(cd):.3f}, separation {ecl.sep(q, side):.3f} a; eclipse - conjunction {Tecl - c0:+.3f} d = {(Tecl - c0)/P:+.4f} cycles = {(Tecl - c0)/np.std(cd):+.1f} sigma')
        sens = []
        for jx, nm, h in ((2, 'per degree of omega', math.radians(1)), (1, 'per 0.01 of e', 0.01)):
            q2 = q.copy(); q2[jx] += h; sens.append(f'{ecl.conj(q2, side) - c0:+.4f} d {nm}')
        ws = np.radians(np.arange(0, 360, 0.05)); dd = np.array([(ecl.conj(np.array([P, e, a, Tp]), side) - Tecl + P/2) % P - P/2 for a in ws])
        z = [ii for ii in np.where(np.diff(np.sign(dd)) != 0)[0] if abs(dd[ii]) < 1]
        for ii in z:
            qq = np.array([P, e, ws[ii], Tp])
            pr(f'     sensitivity {", ".join(sens)}, +1 d per day of T_p. With T_p and e kept: omega = {math.degrees(ws[ii]):.1f} deg ({(math.degrees(ws[ii]) - math.degrees(w) + 180) % 360 - 180:+.1f} deg, {((math.degrees(ws[ii]) - math.degrees(w) + 180) % 360 - 180)/math.degrees(er[2]):+.1f} sigma); '
               f'the other conjunction is then {((ecl.conj(qq, other) - Tecl)/P) % 1:.3f} cycles later at {ecl.sep(qq, other)/ecl.sep(qq, side):.2f} of this separation')
        pr(f'     with omega and e kept: T_p {Tecl - c0:+.3f} d ({(Tecl - c0)/er[3]:+.1f} sigma); the other conjunction is {((ecl.conj(q, other) - c0)/P) % 1:.3f} cycles later at {ecl.sep(q, other)/ecl.sep(q, side):.2f} of this separation')

        def cost(zz):
            qq = q + er*zz; qq[1] = min(max(qq[1], 0.01), 0.95)
            return zz @ Ci @ zz + (((ecl.conj(qq, side) - Tecl + qq[0]/2) % qq[0] - qq[0]/2)/0.002)**2
        best = min((minimize(cost, z0, method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-6, maxiter=20000, maxfev=20000))
                    for z0 in (np.zeros(4), np.array([0, 0, 3, -3.]), np.array([0, -2, 2, -5.]), np.array([0, 2, 5, 0.]), np.array([0, 0, -5, 5.]))), key=lambda r_: r_.fun)
        zz = best.x; qq = q + er*zz
        pr(f'     nearest point of Gaia\'s error ellipsoid with this conjunction on the eclipse: {math.sqrt(zz @ Ci @ zz):.1f} sigma (P {qq[0]:.5f}, e {qq[1]:.3f}, omega {math.degrees(qq[2]) % 360:.1f}, T_p {qq[3]:.3f}; shifts {np.round(zz, 1).tolist()} sigma); '
           f'other conjunction {((ecl.conj(qq, other) - Tecl)/P) % 1:.3f} cycles later at {ecl.sep(qq, other)/ecl.sep(qq, side):.2f} of this separation')
    a_au = (1.6*(PT/365.25)**2)**(1/3); gr = 6*math.pi*1.6*1.4766e5/(a_au*1.496e13*(1 - e**2))
    span = (yr(0.5*(2012 + 3505)) - 2017.5)
    pr(f'   a real change of omega by 33 deg between Gaia (mean epoch 2017.5) and TESS (mean {yr(0.5*(2012 + 3505)):.1f}) needs {33.3/span:.1f} deg/yr; general relativity gives {math.degrees(gr)*365.25/PT:.4f} deg/yr (1.6 Msun)')
    pr(f'   and would have moved the eclipse by 0.045 cycles = 19.6 h against a fixed period; the Gaia G eclipses sit {(Tg[j] - Tref)*24:+.1f} +- {eTb*24:.1f} h from the TESS line')
    pr(f'   reference epoch check: with T_p counted from J2016.0 instead of J2017.5 the eclipse would fall {((Tecl - (Tp - 547.875) + P/2) % P - P/2)/P:+.4f} cycles from periastron and {((Tecl - (ecl.conj(q, "B") - 547.875) + P/2) % P - P/2)/P:+.4f} from conjunction B (no better); five other SB2 orbits of this batch pass the phase test on J2017.5')

    # 6. dates
    from astropy.time import Time
    n1 = int(np.ceil((Time('2027-01-01').jd - 2457000 - TT)/PT)); out = []
    for nn in range(n1, n1 + 21):
        tb = TT + nn*PT; out.append(f'{Time(tb + 2457000, format="jd", scale="tdb").utc.iso[:16]} ({tb:.3f})')
    pr(f'6. Mid-eclipse 2027, barycentric UTC (BTJD), +- {math.hypot(fits["tspoc"]["eP"]*(n1 + 10), 0.0003)*1440:.0f} min; 83 ppt, {t14:.1f} h: ' + '; '.join(out))
    open(os.path.join(HERE, 'tic285396965-output.txt'), 'w').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()

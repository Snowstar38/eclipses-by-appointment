"""TIC 1340608: geometry by epoch and the analytic bounds on the third body, from events.csv / events-shape.json /
secondary-fit.json (no light curves read).
(1) Stars: TIC Teff 6336 K, R 1.24 Rsun, log g 4.35 -> M1 = 1.25 Msun; Gaia DR4 SB1 K1 = 28.6 km/s, P = 7.83113 d,
    e = 0.062 -> f(m); m2 from f(m) at i = 86 deg; a from Kepler; R1, R2 from the fitted r1 and k.
(2) Per sector: weighted mean and slope of the impact parameter b (units of R1), cos i = b r1 (circular speed; with
    e sin w = es the true cos i is this times (1 + es)^2/(1 - e^2)^1.5, a common factor), inclination and di/dt, within
    each sector and between sectors.
(3) Third body, analytic: nodal precession P_node = (4/3) (M123/m3) (P2^2/P1) (1 - e2^2)^1.5 / cos(i_m) x L-factor (taken
    1: outer angular momentum dominant); the observed tilt rate cannot exceed (360 deg/P_node) sin(i_m), which bounds P2
    for each m3 and i_m. Timing: light-travel amplitude and the dynamical delay amplitude (Borkovits et al. 2015:
    (3/8 pi)(m3/M123)(P1^2/P2)(1 - e2^2)^-1.5 x a factor up to about 1) against the observed timing curvature.
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/geometry.py
Writes geometry-output.txt (print) and epochs.csv beside this script."""
import os, sys, json, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eclipse_model as M
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


sh = json.load(open(os.path.join(HERE, 'events-shape.json'))); r1, k = sh['r1'], sh['k']
sec = json.load(open(os.path.join(HERE, 'secondary-fit.json')))
ev = pd.read_csv(os.path.join(HERE, 'events.csv')); pe = ev[ev.kind == 'P'].copy()
M1 = 10**(4.34836 - 4.438)*1.23968**2; K1, PG, EG = 28.614862, 7.831128, 0.062489
fm = 1.0361e-7*K1**3*PG*(1 - EG**2)**1.5
m2 = 0.3
for _ in range(50): m2 = (fm*(M1 + m2)**2)**(1/3)/math.sin(math.radians(86))
a = ((M1 + m2)*(sh['P0']/365.25)**2)**(1/3)*215.032
say(f'Stars: M1 = {M1:.2f} Msun (TIC log g 4.35, R 1.24); f(m) = {fm:.4f} Msun (K1 28.6 km/s) -> m2 = {m2:.3f} Msun; a = {a:.2f} Rsun')
say(f'  light curve: r1 = {r1:.4f} +- {sh["r1_err"]:.4f}, k = {k:.3f} +- {sh["k_err"]:.3f} -> R1 = {r1*a:.2f} Rsun, R2 = {k*r1*a:.2f} +- {sh["k_err"]*r1*a:.2f} Rsun; first contact at b = {1 + k:.3f} (cos i = {(1 + k)*r1:.4f}),')
say(f'  star 2 fully on the disc at b < {1 - k:.3f} (cos i < {(1 - k)*r1:.4f}); central depth {M.depth(0, k)*1e3:.0f} ppt, T14 {M.t14_hours(0, r1, k):.2f} h; L2/L1 = {sec["e sin w = 0"]["L2"]*1e3:.1f} +- {sec["e sin w = 0"]["L2_err"]*1e3:.1f} ppt (TESS band)')
es = sec['e sin w free']['esinw']; ec = math.pi/2*(sec['e sin w = 0']['phase'] - 0.5)
say(f'  e cos w = {ec:+.4f} +- {math.pi/2*sec["e sin w = 0"]["phase_err"]:.4f} (secondary at phase {sec["e sin w = 0"]["phase"]:.4f}); e sin w = {es:+.3f} +- {sec["e sin w free"]["esinw_err"]:.3f} (secondary depth and width); Gaia: e cos w = {EG*math.cos(math.radians(236.919)):+.3f}, e sin w = {EG*math.sin(math.radians(236.919)):+.3f} (+- 0.05)')
say(f'  cos i scale for e sin w = {es:+.3f}: x {(1 + es)**2/(1 - es*es - ec*ec)**1.5:.3f} (common to all epochs)')
say('Per sector: mean b, slope of b within the sector, cos i = b r1, i, tilt rate within the sector')
rows = []; yr = lambda t: 2000 + (t + 2457000 - 2451545.0)/365.25
for s in (62, 89, 99):
    e = pe[pe.sector == s]; t = e.t_mid.values; b = e.b.values; w = 1/np.maximum(e.b_err.values, 0.002)**2
    tm = np.sum(w*t)/w.sum(); A = np.c_[np.ones(len(t)), t - tm]; cv = np.linalg.inv(A.T @ (A*w[:, None])); co = cv @ (A.T @ (w*b))
    chi = np.sum(w*(b - A @ co)**2); sc = max(1.0, math.sqrt(chi/max(len(t) - 2, 1)))
    eb, esl = math.sqrt(cv[0, 0])*sc, math.sqrt(cv[1, 1])*sc
    ci = co[0]*r1; inc = math.degrees(math.acos(ci)); rate = -co[1]*r1*365.25*180/math.pi; erate = esl*r1*365.25*180/math.pi
    dep = M.depth(co[0], k)*1e3
    say(f'  s{s} ({yr(tm):.2f}, BTJD {tm:.1f}, {len(t)} primaries): b = {co[0]:.4f} +- {eb:.4f}; db/dt = {co[1]*365.25:+.3f} +- {esl*365.25:.3f} /yr; cos i = {ci:.5f} +- {eb*r1:.5f}; i = {inc:.3f} deg; '
        f'di/dt = {rate:+.2f} +- {erate:.2f} deg/yr; depth {dep:.1f} ppt, T14 {M.t14_hours(co[0], r1, k):.2f} h')
    rows.append(dict(sector=s, year=round(yr(tm), 3), btjd=round(tm, 2), n_primaries=len(t), b=round(co[0], 4), b_err=round(eb, 4), dbdt_per_yr=round(co[1]*365.25, 4), dbdt_err=round(esl*365.25, 4),
                     cos_i=round(ci, 5), cos_i_err=round(eb*r1, 5), i_deg=round(inc, 3), didt_deg_yr=round(rate, 3), didt_err=round(erate, 3), depth_ppt=round(dep, 2), T14_h=round(M.t14_hours(co[0], r1, k), 2)))
for s, tm in ((8, 1529.9), (35, 2269.9)):
    rows.append(dict(sector=s, year=round(yr(tm), 3), btjd=tm, n_primaries=0, b='>1.23', cos_i=f'>{1.23*r1:.4f}', i_deg=f'<{math.degrees(math.acos(1.23*r1)):.2f}', depth_ppt='<1.5'))
    say(f'  s{s} ({yr(tm):.2f}): no eclipse deeper than about 1.5 ppt -> b > 1.23, cos i > {1.23*r1:.4f}, i < {math.degrees(math.acos(1.23*r1)):.2f} deg')
E = pd.DataFrame(rows).sort_values('btjd'); E.to_csv(os.path.join(HERE, 'epochs.csv'), index=False)
R = [r for r in rows if r['n_primaries']]
say('Between sectors:')
for a_, b_ in ((R[0], R[1]), (R[1], R[2])):
    dt = (b_['btjd'] - a_['btjd'])/365.25; db = b_['b'] - a_['b']; edb = math.hypot(a_['b_err'], b_['b_err'])
    say(f"  s{a_['sector']} -> s{b_['sector']} ({dt:.2f} yr): db/dt = {db/dt:+.4f} +- {edb/dt:.4f} /yr; di/dt = {-db/dt*r1*180/math.pi:+.3f} +- {edb/dt*r1*180/math.pi:.3f} deg/yr")
say('  a k error of +-%.3f moves every b together by about +-%.3f and leaves the differences within 15 %%' % (sh['k_err'], np.mean(sh['b_shift_per_k_sigma'])))
# timing
say('Timing:')
t = pe.t_mid.values; n = pe.cycle.values; g = pe.sector.values
P8999 = np.polyfit(n[g >= 89], t[g >= 89], 1)
for s in (62, 89, 99):
    m = g == s; w = 1/pe.t_err_min.values[m]**2; oc = (t[m] - np.polyval(P8999, n[m]))*1440
    say(f'  s{s}: O - C against the s89-s99 line (P = {P8999[0]:.6f} d): {np.sum(w*oc)/w.sum():+.1f} +- {w.sum()**-0.5:.1f} min; period within the sector {np.polyfit(n[m], t[m], 1, w=np.sqrt(w))[0]:.5f} d')
w62 = 1/pe.t_err_min.values[g == 62]**2; t62 = np.sum(w62*t[g == 62])/w62.sum(); n62 = np.sum(w62*n[g == 62])/w62.sum()
t89, n89 = t[g == 89].mean(), n[g == 89].mean(); t99, n99 = t[g == 99].mean(), n[g == 99].mean()
Pa, Pb = (t89 - t62)/(n89 - n62), (t99 - t89)/(n99 - n89)
say(f'  mean period s62 -> s89: {Pa:.6f} d; s89 -> s99: {Pb:.6f} d; difference {(Pb - Pa)*86400:+.1f} s; Gaia DR4 SB1 (2014.6-2020.0): {PG:.5f} +- 0.00108 d ({(PG - Pa)/0.00108:+.1f} sigma from the eclipse period)')
# analytic third body
say('Third body, analytic (M12 = %.2f Msun, P1 = %.4f d):' % (M1 + m2, sh['P0']))
P1y = sh['P0']/365.25; M12 = M1 + m2
for rate, lab in ((R[0]['b'] - R[1]['b'], 's62 -> s89'), (R[1]['b'] - R[2]['b'], 's89 -> s99')):
    pass
mean_rate = -(R[2]['b'] - R[0]['b'])/((R[2]['btjd'] - R[0]['btjd'])/365.25)*r1*180/math.pi
say(f'  mean tilt rate 2023.1-2026.0: {mean_rate:.3f} deg/yr; so P_node <= {360/mean_rate:.0f} yr x sin(i_m) x |sin(phase)|')
say('  largest P2 (d) that can tilt the pair this fast, circular outer orbit, by m3 (Msun) and mutual inclination i_m:')
say('     m3     ' + ' '.join(f'i_m={im:>2d}' for im in (5, 10, 20, 30, 45, 60)))
for m3 in (0.1, 0.2, 0.4, 0.7, 1.0, 1.5):
    out = []
    for im in (5, 10, 20, 30, 45, 60):
        x = math.radians(im); Pn = 360/mean_rate*math.sin(x)              # yr, upper limit
        P2 = math.sqrt(Pn*P1y*0.75*(m3/(M12 + m3))*math.cos(x))*365.25; out.append(f'{P2:6.0f}')
    say(f'     {m3:4.1f}   ' + ' '.join(out))
say('  timing amplitudes (min) for those bodies at P2 = 100, 300, 1000 d: light travel (i2 = 90), dynamical (factor 1, e2 = 0)')
for m3 in (0.2, 0.4, 0.7, 1.0):
    out = []
    for P2 in (100, 300, 1000):
        a2 = ((M12 + m3)*(P2/365.25)**2)**(1/3); ltte = a2*m3/(M12 + m3)*499.005/60
        dyn = 3/(8*math.pi)*(m3/(M12 + m3))*sh['P0']**2/P2*1440; out.append(f'{ltte:5.1f} / {dyn:5.1f}')
    say(f'     m3 {m3:.1f}:  ' + '   '.join(out))
open(os.path.join(HERE, 'geometry-output.txt'), 'w').write('\n'.join(OUT) + '\n')

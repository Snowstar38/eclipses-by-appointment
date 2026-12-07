"""Gaia DR4 epoch RVs for the three run-91 stars, phased on their TESS eclipse ephemerides.
Circular orbits, phase 0 = primary eclipse: v = gamma - K sin(2 pi phase) for the eclipsed (primary) star.
Gaia epoch time is BJD(TCB) - 2455197.5, so BTJD = t - 1802.5."""
import csv, numpy as np
def load(f):
    r = list(csv.DictReader(open(f)))
    return r
def lin(t, v, e, P, T0, phase_free=False):
    ph = 2*np.pi*((t - T0)/P % 1)
    A = np.c_[np.ones_like(t), -np.sin(ph)] if not phase_free else np.c_[np.ones_like(t), -np.sin(ph), np.cos(ph)]
    w = 1/e; x, *_ = np.linalg.lstsq(A*w[:, None], v*w, rcond=None)
    C = np.linalg.inv((A*w[:, None]).T @ (A*w[:, None])); res = v - A @ x
    chi2 = np.sum((res/e)**2); dof = len(t) - len(x)
    s = np.sqrt(max(chi2/dof, 1)); return x, np.sqrt(np.diag(C))*s, chi2, dof, res
def report(name, t, v, e, P, T0):
    print(f'\n== {name}: {len(t)} epochs, P {P}, T0 {T0}')
    for pf in (False, True):
        x, ex, chi2, dof, res = lin(t, v, e, P, T0, pf)
        lab = 'phase free' if pf else 'phase fixed at eclipse'
        K = np.hypot(x[1], x[2]) if pf else x[1]
        extra = f', phase offset {np.degrees(np.arctan2(x[2], x[1])):+.0f} deg' if pf else ''
        print(f'  {lab}: gamma {x[0]:.2f} +- {ex[0]:.2f}, K {K:.2f} +- {ex[1]:.2f} km/s{extra}; chi2 {chi2:.1f}/{dof}, rms {res.std():.2f}')
    c = np.sum(((v - np.average(v, weights=1/e**2))/e)**2)
    print(f'  constant: chi2 {c:.1f}/{len(t)-1}')
    return
def scan(t, v, e, Ps):
    out = []
    for P in Ps:
        ph = 2*np.pi*t/P; A = np.c_[np.ones_like(t), np.sin(ph), np.cos(ph)]
        x, *_ = np.linalg.lstsq(A/e[:, None], v/e, rcond=None); out.append(np.sum(((v - A @ x)/e)**2))
    return np.array(out)
EP = {'r290964686': (22.24386, 3108.1700), 'r143428987': (3.823104, 1509.58382), 'r289060227': (2.423161, 2770.36844)}
DR3 = {'r290964686': 22.249128, 'r143428987': 23.8699, 'r289060227': 24.729}
for lab, (P, T0) in EP.items():
    r = [x for x in load(lab + '.csv') if x['rv_validity_flag'] == 'true']
    t = np.array([float(x['obs_time_rv']) for x in r]) - 1802.5
    v = np.array([float(x['radial_velocity']) for x in r]); e = np.array([float(x['radial_velocity_error']) for x in r])
    print(f'\n######## {lab} single-lined epochs (rv_assumed_sb2: {sorted(set(x["rv_assumed_sb2"] for x in r))})')
    report(lab + ' at the eclipse period', t, v, e, P, T0)
    if abs(DR3[lab] - P) > 0.1:
        report(lab + ' at the DR3 period (phase meaningless)', t, v, e, DR3[lab], T0)
    if len(t) >= 12:
        Ps = 1/np.linspace(1/200, 1/1.2, 200000); c2 = scan(t, v, e, Ps); o = np.argsort(c2)
        best = []
        for i in o:
            if all(abs(1/Ps[i] - 1/b) > 0.002 for b in best): best.append(Ps[i])
            if len(best) == 5: break
        print('  best periods 1.2-200 d (sinusoid chi2):', ', '.join(f'{b:.4f} ({c2[np.argmin(abs(Ps-b))]:.1f})' for b in best))
# 143428987 double-lined epochs
r = load('RvsEpochParametersDouble.csv')
print('\n######## r143428987 double-lined epochs')
P, T0 = EP['r143428987']
rows = []
for x in r:
    ok1, ok2 = x['rv_validity_flag_primary'] == 'true', x['rv_validity_flag_secondary'] == 'true'
    t = float(x['obs_time_rv']) - 1802.5; ph = ((t - T0)/P) % 1
    v1 = float(x['radial_velocity_primary']) if x['radial_velocity_primary'] else np.nan
    v2 = float(x['radial_velocity_secondary']) if x['radial_velocity_secondary'] else np.nan
    e1 = float(x['radial_velocity_primary_error'] or 'nan'); e2 = float(x['radial_velocity_secondary_error'] or 'nan')
    rows.append((t, ph, v1, e1, v2, e2, ok1, ok2, x['is_reordered'], x['vbroad_primary'], x['vbroad_secondary']))
    print(f'  {t:9.3f} ph {ph:.3f}  v1 {v1:8.2f} +- {e1:5.2f} ({ok1})  v2 {v2:8.2f} +- {e2:5.2f} ({ok2})  reord {x["is_reordered"]}  vb {x["vbroad_primary"]} / {x["vbroad_secondary"]}')
R = np.array([[a[0], a[1], a[2], a[3], a[4], a[5]] for a in rows if a[6] and a[7] and np.isfinite(a[2]) and np.isfinite(a[4])])
t, ph, v1, e1, v2, e2 = R.T
s = -np.sin(2*np.pi*ph)
# star A follows gamma + KA s, star B gamma - KB s; assign each epoch's pair to A/B by sign, iterate
gam, KA, KB = np.mean(np.r_[v1, v2]), 100, 100
for it in range(20):
    sw = np.abs(v1 - (gam + KA*s)) + np.abs(v2 - (gam - KB*s)) > np.abs(v2 - (gam + KA*s)) + np.abs(v1 - (gam - KB*s))
    a = np.where(sw, v2, v1); b = np.where(sw, v1, v2); ea = np.where(sw, e2, e1); eb = np.where(sw, e1, e2)
    A = np.r_[np.c_[np.ones_like(s), s, 0*s], np.c_[np.ones_like(s), 0*s, -s]]; y = np.r_[a, b]; w = 1/np.r_[ea, eb]
    x, *_ = np.linalg.lstsq(A*w[:, None], y*w, rcond=None); gam, KA, KB = x
res = y - A @ x; chi2 = np.sum((res*w)**2); dof = len(y) - 3
C = np.linalg.inv((A*w[:, None]).T @ (A*w[:, None])) * max(chi2/dof, 1)
ex = np.sqrt(np.diag(C))
print(f'  SB2 fit at the eclipse ephemeris ({len(t)} epochs with both velocities valid, {sw.sum()} relabelled):')
print(f'    gamma {gam:.2f} +- {ex[0]:.2f}, K_A {KA:.1f} +- {ex[1]:.1f}, K_B {KB:.1f} +- {ex[2]:.1f} km/s; chi2 {chi2:.1f}/{dof}, rms {res.std():.1f}')
Ksum = KA + KB; M = 1.0361e-7*Ksum**3*P; q = KA/KB
print(f'    K_A + K_B {Ksum:.1f} +- {np.hypot(ex[1], ex[2]):.1f}: M sin^3 i = {M:.2f} Msun, q = K_A/K_B = M_B/M_A = {q:.3f}; a sin i = {Ksum*P*86400/(2*np.pi)/6.957e5:.2f} Rsun')
np.savetxt('r143428987-sb2-assigned.csv', np.c_[t, ph, a, ea, b, eb], delimiter=',', fmt='%.5f', header='btjd,phase,v_A,e_A,v_B,e_B (A = star eclipsed at phase 0)', comments='')

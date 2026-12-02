"""A82 (TIC 317250623, Gaia DR3/DR4 5193353340543454848, 19.603-d SB2): Gaia DR4's 1815-d astrometric orbit against
the eclipse times and the shrinking primary-to-secondary interval (timing/a82-sectors.csv, timing/a82_interval.py).

1. Light travel alone: DR4's orbit shape (P, t_periastron, e, omega fixed) with a signed amplitude, on the sector O-C of
   both eclipses (separate offsets, common linear term, quadratic in the secondary for the interval drift; 2.36-min
   scatter added as in a82_interval.py). The photocentre orbit (5.454 mas at parallax 6.319 mas) sets the minimum.
2. N-body: pair m1 0.984 + m2 0.901 Msun (DR4 SB2 K1 47.4, K2 51.8 km/s, e 0.181, edge-on), e cos w 0.145 and
   e sin w 0.109 on the sky (omega 36.9 deg), i 89 or 91 deg, sky node in 20-deg steps; tertiary on DR4's orbit with
   either z direction; eclipse times from nbody_eclipses.py compared with the observed sector O-C (two offsets and a
   common linear term free, 2.36-min scatter added).
3. Forecast: the primary O-C and the interval in 2027.5 from the solutions within chi2 4 of each mass's best.
Needs NumPy and REBOUND. Run from the repository root:  python3 reviews/duet-findings/triples/a82_dr4.py
"""
import sys, csv, numpy as np
sys.path.insert(0, 'reviews/duet-findings/triples')
from nbody_eclipses import build, eclipses, label, mutual, kepler_shape

DR4 = dict(Pout=1815.145, eout=0.2008, iout=93.512, Oout=87.237, wphot=209.96, tp=584.614)
APH, APHE, PLX = 5.454377, 0.151206, 6.318715
P0, T00, PH2, SCAT = 19.6052711, 1.67960, 0.5925, 2.36
PIN, M1, M2 = 19.60296, 0.984, 0.901
OBS = []
for r in csv.DictReader(open('reviews/duet-findings/timing/a82-sectors.csv')):
    for kind in ('pri', 'sec'):
        if r[f'{kind}_oc_min']:
            OBS.append((float(r['btjd']), kind, float(r[f'{kind}_oc_min']), float(r[f'{kind}_err_min'])))
bt = np.array([o[0] for o in OBS]); sec = np.array([o[1] == 'sec' for o in OBS]) * 1.
y = np.array([o[2] for o in OBS]); err = np.sqrt(np.array([o[3] for o in OBS])**2 + SCAT**2)


def wls(X, d):
    W = 1 / err**2; C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * d)); r = d - X @ c
    return c, C, float((W * r * r).sum())


def model_oc(T, K):
    pk = label(T, K, PIN, PH2); out = []
    for b, s in zip(bt, sec):
        want = pk if s == 0 else 3 - pk; tt = T[K == want]; t = tt[np.argmin(np.abs(tt - b))]
        base = T00 + (PH2 * P0 if s else 0); n = np.round((t - base) / P0)
        out.append((t - base - n * P0) * 1440)
    return np.array(out)


def chi2(m3, iin, Oin, zs, t_end=3900):
    s = build(M1, M2, m3, PIN, 0.181, 36.9, iin, Oin, t0=1600., **DR4)
    T, K = eclipses(s, 1600., t_end, PIN, zs)
    m = model_oc(T, K); x = (bt - 2700) / 365.25
    c, _, x2 = wls(np.vstack([1 - sec, sec, x]).T, y - m)
    return x2, T, K, c


if __name__ == '__main__':
    x = (bt - 2700) / 365.25
    a12min = APH / PLX
    print(f'{len(y)} sector O-C ({int((1-sec).sum())} primary, {int(sec.sum())} secondary), {SCAT} min scatter added')
    S = kepler_shape(bt, DR4['Pout'], DR4['tp'], DR4['eout'], DR4['wphot'])
    base = [1 - sec, sec, x, sec * x, sec * x**2]
    _, _, x0 = wls(np.vstack(base).T, y)
    c1, C1, x1 = wls(np.vstack(base + [S]).T, y)
    amin = a12min * np.sin(np.radians(DR4['iout'])) * 499.005 / 60
    print(f'1. Light travel alone: chi2 {x0:.1f} without, {x1:.1f} with; amplitude {c1[-1]:+.2f} +- {np.sqrt(C1[-1,-1]):.2f} min; '
          f'the photocentre orbit ({a12min:.3f} au) needs at least {amin:.2f} min')
    for A in (amin, -amin):
        _, _, xa = wls(np.vstack(base).T, y - A * S)
        print(f'   amplitude fixed at {A:+.2f} min: chi2 {xa:.1f} (+{xa-x0:.1f})')
    print('   dark tertiary for that photocentre: m3 >= ', end='')
    m = next(q for q in np.arange(0.3, 2, 0.005) if (q / (M1 + M2 + q)) * ((M1 + M2 + q) * (DR4['Pout'] / 365.25)**2)**(1/3) >= a12min)
    m_lo = next(q for q in np.arange(0.3, 2, 0.005) if (q / (M1 + M2 + q)) * ((M1 + M2 + q) * (DR4['Pout'] / 365.25)**2)**(1/3) >= (APH - APHE) / PLX)
    print(f'{m:.3f} Msun ({m_lo:.3f} at 1 sigma down)')
    print('\n2. N-body eclipse times (light travel + the tertiary\'s pull), chi2 for 15 - 3 free:')
    s0 = build(M1, M2, 1e-6, PIN, 0.181, 36.9, 89., 0., t0=1600., **DR4); T, K = eclipses(s0, 1600., 3900, PIN)
    print(f'   no tertiary: chi2 {wls(np.vstack([1-sec, sec, x]).T, y - model_oc(T, K))[2]:.1f}')
    rows = []
    for m3 in (0.5, 0.6, 0.7, 0.85, 1.0):
        for zs in (1, -1):
            for iin in (89., 91.):
                for Oin in range(0, 360, 20):
                    rows.append((chi2(m3, iin, Oin, zs)[0], m3, zs, iin, Oin))
        b = sorted(q for q in rows if q[1] == m3)
        print(f'   m3 {m3:.2f}: best chi2 {b[0][0]:5.1f} (z {b[0][2]:+d}, i {b[0][3]:.0f}, node {b[0][4]:3d}, mutual inclination '
              f'{mutual(b[0][3], b[0][4], DR4["iout"], DR4["Oout"]):.0f} deg); {sum(q[0] < 21 for q in b)} of {len(b)} '
              f'orientations under chi2 21 (5% for 12 dof)')
        rows = [q for q in rows if q[1] != m3] + b
    print('\n3. Forecast for 2027.5 (BTJD 4580) from the solutions within chi2 4 of each mass\'s best, m3 >= 0.6:')
    good = []
    for m3 in (0.6, 0.7, 0.85, 1.0):
        b = sorted(q for q in rows if q[1] == m3); good += [q for q in b if q[0] < b[0][0] + 4]
    P_list = []; I_list = []
    for (_, m3, zs, iin, Oin) in good:
        x2, T, K, c = chi2(m3, iin, Oin, zs, t_end=4700)
        pk = label(T, K, PIN, PH2); tp_ = T[K == pk]; ts_ = T[K != pk]
        tp1 = tp_[np.argmin(np.abs(tp_ - 4580))]; ts1 = ts_[ts_ > tp1][0]
        n = np.round((tp1 - T00) / P0); xx = (tp1 - 2700) / 365.25
        oc = (tp1 - T00 - n * P0) * 1440 + c[0] + c[2] * xx
        iv = ((ts1 - tp1) - PH2 * P0) * 1440 + (c[1] - c[0])
        P_list.append(oc); I_list.append(iv)
        print(f'   m3 {m3:.2f} z {zs:+d} i {iin:.0f} node {Oin:3d} (chi2 {x2:.1f}): primary O-C {oc:+6.1f} min, interval {iv:+6.1f} min')
    print(f'   range: primary O-C {min(P_list):+.0f} to {max(P_list):+.0f} min; interval {min(I_list):+.0f} to {max(I_list):+.0f} min '
          f'(2025.5: primary about +1, interval -16 min)')

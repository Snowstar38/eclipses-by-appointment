"""R3495 (TIC 428067995, Gaia DR4 438762043508636544, 5.406-d pair, 108-ppt primaries lasting 10 h, G 10.2): the outer
orbit Gaia DR4 publishes for it against the eclipse times, and a dated forecast for 2027.
The second-look follow-up (reviews/2026-12-20-next-400-second-look/third-bodies/tic428067995/) timed every eclipse in TESS
sectors 18, 58 and 85 from cube photometry (+20.7, -18.8, +16.1 min off a line) and the 2014.7-2017.3 half of Gaia's G
photometry (+4.3 +- 4.3 min on the same line); its light-travel fits left the outer period open (5.3 yr or longer).
Gaia DR4 publishes an astrometric Orbital solution (house census, Earthshine Dec 22): P 2557.8 d (7.0 yr), e 0.412,
omega 298.6 deg, periastron BTJD 300.4, i 80.75 deg, a0 1.964 mas, parallax 0.939 mas (significance 11.6).
Model: O-C = c0 + c1 n + k L(t), L the light-travel delay of an orbit of size a0/plx at DR4's elements (k = 1: the
photocentre is the pair's centre, a dark or faint third body; k > 1 if the third body gives light; k < 0 is omega + 180).
Primaries only (the follow-up's events.csv), per-sector weighted means, against the follow-up's TESS line
(P 5.406112, T0 2885.46950), plus the Gaia first-half point. Then the 2027 primaries (eclipses-2027.csv) forecast.
python3 r3495_dr4.py   (numpy only)"""
import os, csv, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', '..', '2026-12-20-next-400-second-look', 'third-bodies', 'tic428067995')
P0, T0 = 5.406112, 2885.46950
PO, EO, OM, TP, INC, A0, PLX = 2557.78037, 0.41236, 298.55686, 300.43399, 80.75202, 1.96428, 0.93932

def delay(t, P=PO, tp=TP, om=OM):
    M = 2*np.pi*(np.asarray(t, float) - tp)/P; E = M.copy()
    for _ in range(80): E = E - (E - EO*np.sin(E) - M)/(1 - EO*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + EO)*np.sin(E/2), np.sqrt(1 - EO)*np.cos(E/2)); r = A0/PLX*(1 - EO*np.cos(E))
    return r*np.sin(nu + math.radians(om))*math.sin(math.radians(INC))*8.3167

ev = [r for r in csv.DictReader(open(os.path.join(SRC, 'events.csv'))) if r['kind'] == 'P']
pts = []
for s in sorted(set(int(r['sector']) for r in ev)):
    rr = [r for r in ev if int(r['sector']) == s]
    n = np.array([int(r['cycle']) for r in rr]); t = np.array([float(r['t_mid']) for r in rr]); e = np.array([float(r['t_err_min']) for r in rr])
    oc = (t - (T0 + n*P0))*1440; w = 1/e**2; m = float(np.sum(w*oc)/np.sum(w))
    sc = max(1.0, math.sqrt(float(np.sum(w*(oc - m)**2))/max(len(oc) - 1, 1)))
    pts.append((f's{s}', float(np.mean(t)), float(np.mean(n)), m, sc/math.sqrt(np.sum(w))))
g = [r for r in csv.DictReader(open(os.path.join(SRC, 'gaia-oc.csv'))) if r['what'] == 'gaia_G_first_half'][0]
pts.append(('Gaia G 2014.7-17.3', float(g['btjd']), float(g['cycle']), float(g['oc_min']), float(g['err_min'])))
lab = [p[0] for p in pts]; t = np.array([p[1] for p in pts]); n = np.array([p[2] for p in pts])
y = np.array([p[3] for p in pts]); s = np.array([p[4] for p in pts])
print('R3495 primaries on the line P 5.406112 T0 2885.46950 (min): ' + '; '.join(f'{a} {b:+.1f} +- {c:.1f}' for a, b, c in zip(lab, y, s)))
print(f'DR4 Orbital: P {PO:.1f} d e {EO:.3f} omega {OM:.1f} i {INC:.1f}; photocentre orbit {A0/PLX:.3f} au; light travel at k = 1 spans '
      f'{np.ptp(delay(np.linspace(0, PO, 500))):.1f} min')

def wls(X):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, y/s, rcond=None); r = (y - X @ c)/s
    return c, float(r @ r), np.sqrt(np.diag(np.linalg.inv(A.T @ A))), r

one = np.ones_like(t)
c0, ch0, _, _ = wls(np.c_[one, n])
c, ch, se, r = wls(np.c_[one, n, delay(t)])
print(f'line only: chi2 {ch0:.0f} ({len(t) - 2} dof); line + k x DR4 light travel: chi2 {ch:.2f} ({len(t) - 3} dof), k = {c[2]:+.3f} +- {se[2]:.3f}; '
      'residuals (min): ' + ' '.join(f'{a} {v*e:+.2f}' for a, v, e in zip(lab, r, s)))
null = np.array([wls(np.c_[one, n, delay(t + f*PO)])[1] for f in (np.arange(1000) + 0.5)/1000])
print(f'  outer phase shifted at random: {(null <= ch).mean()*100:.1f}% of 1000 shifts fit as well')
y1 = y - delay(t); A = np.c_[one, n]/s[:, None]; cc, *_ = np.linalg.lstsq(A, y1/s, rcond=None); rr = (y1 - np.c_[one, n] @ cc)/s
print(f'k held at 1: chi2 {float(rr @ rr):.1f} ({len(t) - 2} dof)')
ks = []
for dP in (-0.1, 0, 0.1):
    for dT in (-150, 0, 150):
        for dw in (-10, 0, 10):
            q, chq, *_ = wls(np.c_[one, n, delay(t, PO*(1 + dP), TP + dT, OM + dw)]); ks.append((q[2], chq))
ks = np.array(ks)
print(f'  DR4 elements moved (P +-10%, periastron +-150 d, omega +-10 deg; DR4 errors not in the census file): k {ks[:, 0].min():+.2f} to {ks[:, 0].max():+.2f}, chi2 {ks[:, 1].min():.1f} to {ks[:, 1].max():.1f}')
# third mass: pair 4.05 Msun (the follow-up's), a_pair = k a0/plx = a2 m3/M, beta 0 when k = 1
M12 = 4.05
for kk in (c[2] - se[2], c[2], c[2] + se[2]):
    ap = kk*A0/PLX; m3 = 2.0
    for _ in range(300): M = M12 + m3; a2 = (M*(PO/365.25)**2)**(1/3); m3 = ap/a2*M
    print(f'  k {kk:.2f}: pair orbit {ap:.2f} au, m3 {m3:.2f} Msun for a {M12}-Msun pair (beta = f(1 - 1/k) = {m3/(M12 + m3)*(1 - 1/kk):+.2f})')
print('Forecast, 2027 primaries (eclipses-2027.csv), O-C on the line and UTC mid-time at the fitted k (and at k 1):')
from astropy.time import Time
rows = list(csv.DictReader(open(os.path.join(SRC, 'eclipses-2027.csv'))))
for rw in rows[::4][:6]:
    nn = int(rw['cycle']); tl = float(rw['line_btjd'])
    oc = c[0] + c[1]*nn + c[2]*float(delay([tl])[0])
    oc1 = cc[0] + cc[1]*nn + float(delay([tl])[0])
    print(f'  cycle {nn}: {oc:+.1f} min ({oc1:+.1f} at k 1), mid {Time(tl + oc/1440 + 2457000, format="jd").iso[:16]} UTC')

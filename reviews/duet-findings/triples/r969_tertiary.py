"""R969: what Gaia's 1389-d AstroSpectroSB1 orbit implies for the 1.61-d eclipsing pair.

Reads only repo files. Converts Gaia's Thiele-Innes constants to the photocentre
orbit, scales it with the TIC distance (via TIC radius, Teff and G), asks which
triples can give that wobble with the system's total light, and predicts the
light-travel signal in the TESS sectors that hold the eclipses (45, 46, 72).
"""
import csv, numpy as np, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = '3914894820955094272'
T3 = os.path.join(ROOT, 'reviews/novelty-reconciliation/chopard-evidence/extracted/'
     'gaia-dr3-edge-on-orbits-tess-eclipses-v1.2.0/track3_astrometric_orbits_selected.csv')
TEFF = os.path.join(ROOT, 'reviews/duet-findings/circularisation/duet-teff-secondaries.csv')
HOST = os.path.join(ROOT, 'reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv')
row = next(r for r in csv.DictReader(open(T3)) if r['source_id'] == SRC)
tic = next(r for r in csv.DictReader(open(TEFF)) if r['gaia_dr3'] == SRC)
host = next(r for r in csv.DictReader(open(HOST)) if r['gaia_dr3'] == SRC)
A, B, F, G = (float(row[k + '_thiele_innes']) for k in 'abfg')
P = float(row['period']); e = float(row['eccentricity'])
Tp = 389.0 + float(row['t_periastron'])            # Gaia epoch J2016.0 = BTJD 389.0
u = (A*A + B*B + F*F + G*G) / 2; v = A*G - B*F
a0 = np.sqrt(u + np.sqrt((u + v) * (u - v)))
wpO = np.arctan2(B - F, A + G); wmO = np.arctan2(-B - F, A - G)
w = (wpO + wmO) / 2
inc = 2*np.arctan(np.sqrt(abs((A - G)*np.cos(wpO)) / abs((A + G)*np.cos(wmO))))
print(f'Gaia {row["nss_solution_type"]}: P {P:.2f} d, e {e:.3f}, photocentre a0 {a0:.2f} mas, '
      f'i {np.degrees(inc):.1f} deg (file {float(row["inclination_deg"]):.1f}), omega {np.degrees(w) % 360:.1f} deg')
R, T, g = float(tic['tic_rad']), float(tic['teff_tic']), float(tic['g_mag'])
L = R**2 * (T/5772)**4; MG = 4.74 - 2.5*np.log10(L); d = 10**((g - MG + 5)/5); plx = 1000/d
print(f'TIC R {R:.2f} Rsun, Teff {T:.0f} K -> L_tot {L:.2f} Lsun, d ~ {d:.0f} pc, parallax ~ {plx:.1f} mas')
a0au = a0/plx; Py = P/365.25
print(f'photocentre semi-major axis ~ {a0au:.2f} au (x0.8..1.25 for a 25% distance error: '
      f'{a0au*0.8:.2f}..{a0au*1.25:.2f})')
print('\nMain-sequence triple with total light fixed at L_tot (L ~ m^4), equal inner twins:')
print(' beta = third-light fraction; photocentre wobble a0 = a_rel |m3/M - beta|')
for b in [0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.85, 0.9, 0.95]:
    m = (L*(1 - b)/2)**0.25; m3 = (L*b)**0.25; M = 2*m + m3; ar = (M*Py*Py)**(1/3)
    print(f'  beta {b:.2f}: pair 2x{m:.2f}, third {m3:.2f} Msun, a0 {ar*abs(m3/M - b):.2f} au, '
          f'pair orbit {ar*m3/M:.2f} au, intrinsic primary depth {float(host["depth_ppt"])/1000/(1 - b):.2f}')
print('Dark third (beta = 0) needs m3 with a_rel m3/M >= a0:')
for m in [0.9, 1.0, 1.1]:
    for m3 in np.arange(0.05, 4, 0.001):
        M = 2*m + m3; ar = (M*Py*Py)**(1/3)
        if ar*m3/M >= a0au:
            print(f'  pair 2x{m:.1f} -> m3 >= {m3:.2f} Msun'); break
Pin = float(host['adopted_period_days']); dur = float(host['duration_h'])
for m, lab in [(1.03, 'twin ~1 Msun pair'), (0.6, 'pair of ~0.6 Msun dwarfs')]:
    a = ((2*m)*(Pin/365.25)**2)**(1/3)*215.03; Rst = m**0.8
    print(f'central-eclipse duration for {lab}: {Pin*24/np.pi*2*Rst/a:.1f} h (observed {dur:.2f} h)')
def kepler(t):
    Mn = 2*np.pi*(t - Tp)/P; E = Mn.copy()
    for _ in range(50): E = E - (E - e*np.sin(E) - Mn)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return nu, 1 - e*np.cos(E)
def tau(t, a_au, om):
    nu, rr = kepler(np.atleast_1d(t)); return a_au*499.005*rr*np.sin(nu + om)*np.sin(inc)
mids = {'s45-46': 2551.0, 's72': 3274.0}
print('\nPredicted light-travel delay of the eclipsing pair (s); omega_pair = omega for a dark third,')
print('omega + 180 deg when the third star dominates the light and the spectrum:')
for lab, om, a_in in [('dark third, pair orbit 1.42 au', w, a0au), ('bright third, pair orbit 1.63 au', w + np.pi, 1.63)]:
    out = []
    for k, t in mids.items():
        tt = np.array([t - 0.5, t + 0.5]); s = np.diff(tau(tt, a_in, om))[0]
        out.append((k, tau(t, a_in, om)[0], s*Pin))
    dP = out[1][2] - out[0][2]
    print(f'  {lab}: ' + '; '.join(f'{k} delay {d0:+.0f} s, local period shift {sp:+.2f} s/cycle' for k, d0, sp in out)
          + f'; s72 minus s45-46 local period {dP:+.2f} s/cycle; delay change {out[1][1] - out[0][1]:+.0f} s')
print(f'\nTESS adopted period {Pin} d; the ffi review lists {host.get("period_alternative_days") or "no alternative"}.')

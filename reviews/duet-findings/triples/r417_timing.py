"""R417 (TIC 131731452): eclipse times of both eclipses, 2019-2026, and the apsidal motion they give.
Per-event trapezoid fits with a free centre (shape per sector as in r417_fading.py) on QLP SAP flux (s9-90) and the
FFI aperture photometry of r417_ffi.py (s99, s110). The two eclipses get separate linear ephemerides; their
period difference is the rate at which the interval from eclipse A (star 1 eclipsed, nu + w = 90 deg) to eclipse B
changes:  interval(B after A)/P ~ 0.5 + (2/pi) e cos w  (i near 90 deg), so the interval from B to A is
0.5 - (2/pi) e cos w, d(e cos w)/dt = -(pi/2) (P_A - P_B)/P per cycle, and dw/dt = -d(e cos w)/dt / (e sin w).
GR: dw/dt = 6 pi G M / (c^2 a (1 - e^2)) per orbit, with M from TIC (1.11 Msun) plus the companion implied by
Gaia's mass function at the eclipses' inclination. Errors on the times: the larger of the formal error and the
scatter of the sector's own events about the line (none for single-event sectors: the formal error doubled).
Run from the repository root after r417_fading.py and r417_ffi.py:  python3 reviews/duet-findings/triples/r417_timing.py
"""
import sys, numpy as np
sys.path.insert(0, 'reviews/duet-findings/novelty'); sys.path.insert(0, 'reviews/duet-findings/triples')
import r417_fading as R, r417_model as Mo

EPH = {'A': (1554.93187, 13.033725, 0.41), 'B': (1548.61485, 13.0333221, 0.39)}


def times():
    sets = Mo.data()
    out = []
    for S in sets:
        for k, (T0, P, f12) in EPH.items():
            evs = R.events(S['t'], S['y'], P, T0)
            for n, tc, dt, y in evs:
                x, e, rms = R.fit_stack([(n, tc, dt, y)], S['cad'], f12)
                if np.isfinite(e[2]) and e[2] < 0.01:
                    out.append((k, S['s'], S['src'], n, tc + x[2], e[2]))
    return out


def line(n, t, e):
    W = 1 / e**2; A = np.vstack([np.ones_like(n), n]).T
    C = np.linalg.inv(A.T @ (A * W[:, None])); c = C @ (A.T @ (W * t)); r = t - A @ c
    return c, C, r, float(np.sum(W * r * r))


if __name__ == '__main__':
    T = times()
    res = {}
    for k in ('A', 'B'):
        rows = [r for r in T if r[0] == k]
        n = np.array([r[3] for r in rows], float); t = np.array([r[4] for r in rows]); e = np.array([r[5] for r in rows])
        s = np.array([r[1] for r in rows])
        # calibrate: per-sector scatter about the line
        c, C, r, chi = line(n, t, e)
        e2 = e.copy()
        for ss in np.unique(s):
            m = s == ss
            e2[m] = e[m] * 2 if m.sum() == 1 else np.maximum(e[m], np.std(r[m], ddof=1))
        c, C, r, chi = line(n, t, e2)
        sc = max(1, chi / (len(t) - 2))
        res[k] = (c, C * sc)
        print(f'Eclipse {k}: {len(t)} events, T0 {c[0]:.5f}, P {c[1]:.7f} +- {np.sqrt(C[1,1]*sc):.7f} d, chi2 {chi:.1f} for {len(t)-2}')
        for row, rr, ee in zip(rows, r, e2):
            print(f'   s{row[1]:3d} {row[2]}  cycle {row[3]:4d}  BTJD {row[4]:.5f}  O-C {rr*1440:+6.2f} +- {ee*1440:.2f} min')
    dP = res['A'][0][1] - res['B'][0][1]; edP = np.sqrt(res['A'][1][1, 1] + res['B'][1][1, 1]); P = res['A'][0][1]
    print(f'\nP_A - P_B = {dP*86400:+.1f} +- {edP*86400:.1f} s per cycle ({dP/edP:.1f} sigma)')
    # phase of A after B at a common epoch
    tA = res['A'][0][0]; tB = res['B'][0][0]
    for yr, btjd in (('2019.2', 1560), ('2026.9', 4357)):
        nA = np.round((btjd - tA) / P); a = tA + nA * res['A'][0][1]
        nB = np.round((a - tB) / P - 0.5); b = tB + nB * res['B'][0][1]
        print(f'   interval B -> A at {yr}: {(a - b)/P:.5f} P')
    decw = -np.pi / 2 * dP / P                           # per cycle
    cyc_yr = 365.25 / P
    print(f'd(e cos w)/dt = {decw*cyc_yr:+.5f} +- {np.pi/2*edP/P*cyc_yr:.5f} per yr')
    for lab, esw in (('photometric model', 0.0937), ('Gaia SB1', 0.1529 * np.sin(np.radians(91.81)))):
        wd = -decw * cyc_yr / esw
        print(f'   with e sin w = {esw:.3f} ({lab}): dw/dt = {np.degrees(wd):+.3f} +- {np.degrees(np.pi/2*edP/P*cyc_yr/esw):.3f} deg/yr, U = {360/abs(np.degrees(wd)):.0f} yr')
    G, c_, Ms, Rs, AU = 6.674e-11, 2.998e8, 1.989e30, 6.957e8, 1.496e11
    Pin = P * 86400; K = 46.02e3; e = 0.153
    fm = Pin * K**3 * (1 - e**2)**1.5 / (2 * np.pi * G) / Ms
    M1 = 1.11
    m2 = 0.3
    for _ in range(60):
        m2 = (fm * (M1 + m2)**2)**(1 / 3)
    M = M1 + m2; a = (G * M * Ms * Pin**2 / (4 * np.pi**2))**(1 / 3)
    gr = 6 * np.pi * G * M * Ms / (c_**2 * a * (1 - e**2)) * cyc_yr
    print(f'\nGaia mass function {fm:.4f} Msun: m2 = {m2:.2f} Msun for M1 = {M1} (sin i = 1); a = {a/Rs:.1f} Rsun; R1 = {0.0538*a/Rs:.2f}, R2 = {0.0305*a/Rs:.2f} Rsun (model r1, r2)')
    print(f'GR apsidal rate {np.degrees(gr):.4f} deg/yr; tides (k2 0.004 per star, r = 0.054 and 0.030): '
          f'{np.degrees(15 * 0.004 * (0.0538**5 * m2 / M1 + 0.0305**5 * M1 / m2) * 2 * np.pi * cyc_yr * (1 + 1.5 * e**2 + e**4 / 8) / (1 - e**2)**5):.5f} deg/yr')
    # third body: the longest outer period that can drive the measured tilt (quadrupole nodal precession,
    # P_nod = (4/3) (P_out^2 / P_in) (M / m3) (1 - e3^2)^1.5 / cos(i_m); |di/dt| <= (2 pi / P_nod) sin(i_m), largest at i_m = 45 deg)
    didt = np.radians(0.1528)                      # deg/yr, r417-model-output.txt
    Pin_yr = P / 365.25; M12 = M1 + m2
    print(f'\nThird body (circular outer orbit) that can tilt the pair at {np.degrees(didt):.3f} deg/yr:')
    for m3 in (0.2, 0.5, 1.0, 2.0):
        q = m3 / (M12 + m3)
        Pout = np.sqrt(0.75 * np.pi * Pin_yr * q / didt)
        aout = ((M12 + m3) * Pout**2)**(1 / 3)
        print(f'   m3 = {m3:.1f} Msun: P_out <= {Pout:.2f} yr ({Pout*365.25:.0f} d), a_out <= {aout:.2f} au, '
              f'light-travel semi-amplitude <= {aout*q*499/60:.1f} min x sin(i_out), systemic-velocity semi-amplitude <= {2*np.pi*aout*q/Pout*4.74:.1f} km/s x sin(i_out)')

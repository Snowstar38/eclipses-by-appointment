"""R1576 (TIC 6660276): the eclipse-timing three-body model against Gaia DR4's astrometric orbit of the third star.

Gaia DR4 (Orbital solution, significance 22.8): P 170.134 +/- 0.22 d, e 0.577 +/- 0.048, omega 134.2 +/- 5.4 deg
(astrometry alone: omega and the node are each ambiguous by 180 deg), i 87.6 +/- 1.7 deg, T_peri BTJD 1001.35 +/- 1.92
(BTJD = 936.875 + t_periastron), photocentre semi-major axis a0 0.4069 +/- 0.0178 mas at parallax 1.2124 mas
(timing/r1576-gaia-dr4.csv). Uses the integrator and eclipse finder of timing/r1576_nbody.py.

1. Timing alone at Gaia's period: P2 fixed at 170.134 d, the rest free (m3, e2, omega2, periastron, inner period and
   phase), for pair masses 2.8, 3.2 and 3.6 Msun. The fitted e2, omega2 and periastron are compared with Gaia's.
   omega2 here is the REBOUND argument of the tertiary with +z towards the observer, which equals the standard
   (z away) argument of the pair's orbit, so it compares directly with Gaia's photocentre omega, modulo 180.
2. Mass and light: with the timing's m3, Kepler's law gives the outer semi-major axis a; the photocentre orbit is
   a0 = a (m3/M - beta), beta = L3/(L12 + L3) in G. Solved for beta.
Run from the repository root:
  python3 reviews/duet-findings/timing/r1576_gaia_dr4.py > reviews/duet-findings/timing/r1576-gaia-dr4-output.txt
"""
import sys, importlib.util
import numpy as np
from scipy.optimize import least_squares

G = dict(P=170.134149, P_e=0.22, e=0.577057, e_e=0.047769, w=134.162, w_e=5.358, i=87.566, i_e=1.686,
         Tp=936.875 + 64.472196, Tp_e=1.918976, a0=0.40689, a0_e=0.01781, plx=1.21242)
spec = importlib.util.spec_from_file_location('nb', 'reviews/duet-findings/timing/r1576_nbody.py')


def load(M12):
    sys.argv = ['x', str(M12)]
    nb = importlib.util.module_from_spec(spec); spec.loader.exec_module(nb); return nb


def fit_fixedP(nb, M12):
    P2 = G['P']; n = int(round((2533.5 - G['Tp']) / P2)); Tp_pred = G['Tp'] + n * P2
    best = None
    for w0 in (np.radians(140), np.radians(315)):
        for e0 in (0.55, 0.62):
            M20 = 2 * np.pi * (nb.T0 - 2533.5) / P2
            Pin = 2 * nb.PH; ph = (np.pi / 2 - 2 * np.pi * (nb.t[0] - nb.T0) / Pin) % (2 * np.pi)
            p0 = np.array([0.75 * M12, e0, w0, M20, Pin, ph])
            f = lambda q: nb.resid(np.r_[q[0], P2, q[1:]])
            lb = [0.05, 0.0, -10, -10, Pin - 0.01, -1]; ub = [8, 0.95, 10, 10, Pin + 0.01, 7.5]
            r = least_squares(f, p0, bounds=(lb, ub), x_scale='jac', diff_step=1e-6, max_nfev=200)
            if best is None or r.cost < best.cost:
                best = r
    p = best.x; J = best.jac; cov = np.linalg.pinv(J.T @ J) * max(1, 2 * best.cost / (len(nb.t) - 7))
    err = np.sqrt(np.diag(cov))
    Tp = nb.T0 + (-p[3] % (2 * np.pi)) / (2 * np.pi) * P2
    Tp = Tp + P2 * round((Tp_pred - Tp) / P2)
    return 2 * best.cost, p, err, Tp, err[3] / (2 * np.pi) * P2, Tp_pred


if __name__ == '__main__':
    print('Gaia DR4 outer orbit: P %.3f d, e %.3f +/- %.3f, omega %.1f +/- %.1f deg (or +180), i %.1f, a0 %.4f mas, plx %.4f mas'
          % (G['P'], G['e'], G['e_e'], G['w'], G['w_e'], G['i'], G['a0'], G['plx']))
    n = int(round((2533.5 - G['Tp']) / G['P']))
    print('Gaia periastron carried %d cycles: BTJD %.1f +/- %.1f' % (n, G['Tp'] + n * G['P'], np.hypot(G['Tp_e'], n * G['P_e'])))
    a0_au = G['a0'] / G['plx']
    print('photocentre orbit a0 = %.3f +/- %.3f au\n' % (a0_au, G['a0_e'] / G['plx']))
    rows = []
    for M12 in (2.8, 3.2, 3.6):
        nb = load(M12)
        c2, p, err, Tp, Tpe, Tpp = fit_fixedP(nb, M12)
        w = np.degrees(p[2]) % 360
        dw = min(abs(w - G['w']), abs(w - G['w'] - 180), abs(w - G['w'] + 180), abs(w - G['w'] - 360))
        M = M12 + p[0]; a = (M * (G['P'] / 365.25) ** 2) ** (1 / 3)
        beta = p[0] / M - a0_au / a
        print('pair %.1f Msun: chi2 %.1f for %d; m3 %.2f +/- %.2f, e2 %.3f +/- %.3f, omega2 %.1f +/- %.1f deg, periastron BTJD %.1f +/- %.1f'
              % (M12, c2, len(nb.t) - 7, p[0], err[0], p[1], err[1], w, np.degrees(err[2]), Tp, Tpe))
        print('   vs Gaia: e %+.1f sigma, omega %.1f deg from Gaia (mod 180; %.1f sigma combined), periastron %+.1f d'
              % ((p[1] - G['e']) / np.hypot(err[1], G['e_e']), dw, dw / np.hypot(np.degrees(err[2]), G['w_e']), Tp - Tpp))
        print('   outer a %.3f au; dark-tertiary photocentre a*m3/M = %.3f au against Gaia %.3f; light fraction beta = %.2f'
              % (a, a * p[0] / M, a0_au, beta))
        rows.append((M12, c2, p[0], err[0], p[1], w, Tp, a, beta))
    print('\nbeta = L3/(L12+L3) in G that Gaia\'s a0 needs, against m3: the third star is at least as massive as one pair star')
    print('but gives less light than its mass share; a main-sequence star of that mass would give beta ~ m3^3.5/(m3^3.5 + 2 (M12/2)^3.5).')
    for M12, c2, m3, m3e, e2, w, Tp, a, beta in rows:
        ms = m3 ** 3.5 / (m3 ** 3.5 + 2 * (M12 / 2) ** 3.5)
        print('  pair %.1f: m3 %.2f, beta needed %.2f, main-sequence beta %.2f' % (M12, m3, beta, ms))

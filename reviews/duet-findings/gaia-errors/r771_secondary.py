"""R771 (TIC 259614821): where Gaia's SB1 orbit puts the second eclipse, against where it is.

The faint-band review fitted seven deep (256-290 ppt) and four shallow (156-173 ppt) eclipses
(lead-timing.json: trapezoid mid-times, depths, durations). This assigns each to the nearer of Gaia's two
conjunctions, compares the measured deep-to-shallow phase with Gaia's (e and omega drawn with their
correlation from corr_vec), and solves the two eclipse times and durations for e cos(omega) and
e sin(omega) to first order. Errors are also scaled by the solution's fit quality (F2) as the other
Gaia-errors entries do, with nu = 20, 40, 80 bracketing the unknown RV count.

Run from the repository root: python3 reviews/duet-findings/gaia-errors/r771_secondary.py
Needs numpy. Writes r771-secondary-output.txt here.
"""
import csv, json, math, os, sys
sys.dont_write_bytecode = True
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EV = 'reviews/2026-11-05-faint-band/fresh-review/259614821/lead-timing.json'
NSS = 'reviews/2026-11-05-faint-band/fresh-review/shared-catalogues/gaia_nss-pending.csv'
SID = '5800475623873553024'


def mean_anom(nu, e):
    E = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2))
    return (E - e*np.sin(E)) % (2*np.pi)


def main():
    out = open(os.path.join(HERE, 'r771-secondary-output.txt'), 'w')
    def P_(*a):
        print(*a, file=out); print(*a)
    g = next(x for x in csv.DictReader(open(NSS)) if x['source_id'] == SID and x.get('t_periastron'))
    P, e, w, tp = float(g['period']), float(g['eccentricity']), math.radians(float(g['arg_periastron'])), float(g['t_periastron']) + 389
    eP, ee_, ew, et = (float(g[k]) for k in ('period_error', 'eccentricity_error', 'arg_periastron_error', 't_periastron_error'))
    # SB1 corr_vec order: P, gamma, K, e, omega, Tp (lower triangle)
    v = [float(x) for x in g['corr_vec'].strip('{}').split(',')]; C = np.eye(6); z = 0
    for i in range(1, 6):
        for j in range(i): C[i, j] = C[j, i] = v[z]; z += 1
    rho_ew = C[3, 4]
    P_(f'Gaia DR3 {SID} (SB1): P {P:.4f} +- {eP:.4f} d, e {e:.3f} +- {ee_:.3f}, omega {math.degrees(w):.1f} +- {ew:.1f} deg, '
       f'corr(e, omega) {rho_ew:+.2f}, goodness of fit {float(g["goodness_of_fit"]):.2f}')
    ev = [x for x in json.load(open(EV)) if x.get('fit_usable')]
    deep = np.array([x['center_btjd'] for x in ev if x['kind'] == 'deep'])
    sh = np.array([x['center_btjd'] for x in ev if x['kind'] == 'shallow'])
    # eclipse clock from the deep events, then the shallow ones on the same clock
    n = np.round((deep - deep[0])/23.208); A = np.vstack([np.ones_like(n), n]).T
    (T0, Pe), res = np.linalg.lstsq(A, deep, rcond=None)[:2]
    rms = np.std(deep - A @ [T0, Pe]); cov = rms**2*np.linalg.inv(A.T @ A)
    phs = ((sh - T0)/Pe) % 1
    P_(f'deep eclipses: {len(deep)}, P {Pe:.6f} +- {math.sqrt(cov[1,1]):.6f} d, rms {rms*1440:.1f} min')
    P_(f'shallow eclipses: {len(sh)}, phase after deep {np.round(phs, 4).tolist()} -> {phs.mean():.4f} +- {phs.std():.4f} ({phs.mean()*Pe:.3f} d)')
    dd = np.mean([x['duration_d'] for x in ev if x['kind'] == 'deep']); ds = np.mean([x['duration_d'] for x in ev if x['kind'] == 'shallow'])
    P_(f'durations: deep {dd:.3f} d, shallow {ds:.3f} d, ratio {ds/dd:.3f}')
    cA = tp + mean_anom(np.pi/2 - w, e)/(2*np.pi)*P; cB = tp + mean_anom(1.5*np.pi - w, e)/(2*np.pi)*P
    wrap = lambda d: (d/P + 0.5) % 1*P - P/2
    P_('\neach eclipse against Gaia\'s conjunctions at TESS (Gaia period carried forward):')
    for x in sorted(ev, key=lambda x: x['center_btjd']):
        t = x['center_btjd']
        P_(f'  S{x["sector"]:<4d} {x["kind"]:8s} {t:10.3f} {x["depth_ppt"]:5.0f} ppt  from A {wrap(t - cA):+7.2f} d  from B {wrap(t - cB):+7.2f} d')
    # phase from deep to shallow under Gaia, either assignment
    rng = np.random.default_rng(1); N = 200000
    L = np.linalg.cholesky(np.array([[1, rho_ew], [rho_ew, 1]])); zz = L @ rng.standard_normal((2, N))
    eS = np.clip(e + ee_*zz[0], 0, 0.95); wS = w + math.radians(ew)*zz[1]
    gAB = ((mean_anom(1.5*np.pi - wS, eS) - mean_anom(np.pi/2 - wS, eS)) % (2*np.pi))/(2*np.pi)
    sep = phs.mean()
    P_('\ndeep-to-shallow phase, measured against Gaia:')
    for lab, gs in (('deep at A, shallow at B', gAB), ('deep at B, shallow at A', 1 - gAB)):
        ns = abs(gs.mean() - sep)/gs.std(); within = np.mean(np.abs(gs - sep) < 0.005)
        P_(f'  {lab}: Gaia {gs.mean():.4f} +- {gs.std():.4f} ({gs.mean()*P:.2f} d) vs {sep:.4f}: {ns:.1f} sigma; '
           f'draws within 0.005 phase {within:.4f}')
        F2 = float(g['goodness_of_fit'])
        for nu in (20, 40, 80):
            s = max(np.clip(F2/np.sqrt(9*nu/2) + 1 - 2/(9*nu), 0.1, None)**1.5, 1)
            P_(f'      errors scaled by {s:.2f} (nu = {nu}): {ns/s:.1f} sigma')
    # first-order geometry: phase of B after A = 0.5 + (2/pi) e cos w ; duration B / A = (1 + e sin w)/(1 - e sin w)
    P_('\nfirst-order e cos(omega), e sin(omega) from the eclipses (i = 90 deg):')
    for lab, s_, r_ in (('deep at A', sep, ds/dd), ('deep at B', 1 - sep, dd/ds)):
        ec = math.pi/2*(s_ - 0.5); es = (r_ - 1)/(r_ + 1)
        P_(f'  {lab}: e cos w {ec:+.3f}, e sin w {es:+.3f} -> e {math.hypot(ec, es):.3f}, omega {math.degrees(math.atan2(es, ec)) % 360:.0f} deg')
    P_(f'  Gaia: e cos w {e*math.cos(w):+.3f}, e sin w {e*math.sin(w):+.3f}')
    # exact: solve e, omega so both conjunction phase and duration ratio match
    for s_, r_, lab in ((sep, ds/dd, 'A'), (1 - sep, dd/ds, 'B')):
        best = None
        for E_ in np.linspace(0, 0.6, 601):
            W_ = np.radians(np.arange(0, 360, 0.25))
            ph = ((mean_anom(1.5*np.pi - W_, E_) - mean_anom(np.pi/2 - W_, E_)) % (2*np.pi))/(2*np.pi)
            rr = (1 + E_*np.sin(W_))/(1 - E_*np.sin(W_))
            c = ((ph - s_)/0.002)**2 + ((rr - r_)/0.03)**2; k = np.argmin(c)
            if best is None or c[k] < best[0]: best = (c[k], E_, math.degrees(W_[k]))
        P_(f'  exact, deep eclipse at conjunction {lab}: e {best[1]:.3f} ({(best[1] - e)/ee_:+.1f} sigma from Gaia), '
           f'omega {best[2]:.0f} deg ({((best[2] - math.degrees(w) + 180) % 360 - 180)/ew:+.1f} sigma)')
    out.close()


if __name__ == '__main__':
    main()

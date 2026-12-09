"""Does Gaia DR4's double-lined velocity depend on which of its two fixed-width profiles fits the star?

DR4's RvsEpochParametersDouble fits each transit with two profiles of fixed width (vbroad_primary and vbroad_secondary,
the same at every epoch of a source); is_reordered says which star each profile landed on. For V0434 Pup the broader
profile reads velocities pulled towards gamma (gaia-errors/tic143428987_sb2_robust.py). Here each star's semi-amplitude
is fitted separately for the transits where the archive's 'primary' profile fits it and where the 'secondary' does.

Model per transit (both stars): v = g0 + Kout S(t) +/- K[star, profile] cos(2 pi (t - T0)/P_in) (circular inner orbit, A82
eccentric at DR4's SB2 e 0.181, w 36.9 and period 19.60296 d; T0 on a grid, Kout on the DR4 outer orbit's shape as in triples/components_outer_fit.py); one star per profile per
transit, labels as the archive gives them after is_reordered (the assignment EM in components_outer_fit.py swaps one A119
transit, ignored here). Errors scaled to chi2/dof = 1. A95 is a near-twin with identical templates and widths, the
control. Run from the repository root; writes gaia-errors/profile-split-sb2-output.txt."""
import csv, numpy as np
RV = 'reviews/duet-findings/triples/dr4-epoch-rv/'
SYS = {'A119': dict(P=6.348792, Pout=596.0168413471574, eout=0.34950985959474656, tpo=-176.1299834058202 + 936.875, wout=145.428549151101),
       'A82': dict(e_in=0.181, w_in=36.9, P=19.60296, Pout=1815.1450595686572, eout=0.20081236677049347, tpo=584.6140668598443 + 936.875, wout=209.9605025129004),
       'A95': dict(P=3.549541, Pout=541.9357374822663, eout=0.15083984907246198, tpo=228.48762114891645 + 936.875, wout=237.99071357407303)}
OUT = []
def P_(s): print(s); OUT.append(s)


def nu(t, P, e, tp):
    M = np.mod(2 * np.pi * (t - tp) / P, 2 * np.pi); E = M.copy()
    for _ in range(50): E -= (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def load(name):
    R = [r for r in csv.DictReader(open(RV + name + '-components.csv', encoding='utf-8-sig'))
         if r['rv_validity_flag_primary'].lower() == 'true' and r['rv_validity_flag_secondary'].lower() == 'true']
    t = np.array([float(r['obs_time_rv']) - 1802.5 for r in R])
    vp = np.array([float(r['radial_velocity_primary']) for r in R]); ep = np.array([float(r['radial_velocity_primary_error']) for r in R])
    vs = np.array([float(r['radial_velocity_secondary']) for r in R]); es = np.array([float(r['radial_velocity_secondary_error']) for r in R])
    ro = np.array([r['is_reordered'].lower() == 'true' for r in R])
    wb = (float(R[0]['vbroad_primary']), float(R[0]['vbroad_secondary']))
    return t, vp, ep, vs, es, ro, wb


EW = (0.0, 0.0)


def design(t, S, P, T0, star_p):
    e, w = EW
    c = np.cos(nu(t, P, e, T0) + np.radians(w)) + e * np.cos(np.radians(w)); n = len(t)
    X = np.zeros((2, n, 6)); X[:, :, 0] = 1; X[:, :, 1] = S
    for prof, st in ((0, star_p), (1, 3 - star_p)):
        for k in range(n):
            X[prof, k, 2 + 2 * (st[k] - 1) + prof] = (1 if st[k] == 1 else -1) * c[k]
    return X


def fit(t, vp, ep, vs, es, star_p, S, P):
    best = None
    y = np.concatenate([vp, vs]); w = 1 / np.concatenate([ep, es])
    for T0 in np.linspace(0, P, 361)[:-1]:
        X = design(t, S, P, T0, star_p).reshape(-1, 6)
        A = X * w[:, None]; b = y * w; used = np.abs(A).sum(0) > 0
        cf = np.zeros(6); cf[used], *_ = np.linalg.lstsq(A[:, used], b, rcond=None)
        chi = np.sum((A @ cf - b) ** 2)
        if best is None or chi < best[0]:
            cov = np.zeros((6, 6)); cov[np.ix_(used, used)] = np.linalg.inv(A[:, used].T @ A[:, used])
            best = (chi, T0, cf, cov, used)
    return best


def transit_chi(t, vp, ep, vs, es, star_p, S, P, T0, cf):
    X = design(t, S, P, T0, star_p)
    # a star whose (star, profile) amplitude is unfitted borrows the other profile's
    c2 = cf.copy()
    for st in (0, 1):
        if c2[2 + 2 * st] == 0: c2[2 + 2 * st] = c2[3 + 2 * st]
        if c2[3 + 2 * st] == 0: c2[3 + 2 * st] = c2[2 + 2 * st]
    return ((X[0] @ c2 - vp) / ep) ** 2 + ((X[1] @ c2 - vs) / es) ** 2


for name, s in SYS.items():
    EW = (s.get('e_in', 0.0), s.get('w_in', 0.0))
    t, vp, ep, vs, es, ro, wb = load(name)
    n = len(t)
    S = np.cos(nu(t, s['Pout'], s['eout'], s['tpo']) + np.radians(s['wout'])) + s['eout'] * np.cos(np.radians(s['wout']))
    # rows: the 'primary' profile's velocity and the 'secondary' profile's; star 1 is on the primary profile unless reordered
    swap = np.zeros(n, bool)
    for it in range(6):
        best = fit(t, vp, ep, vs, es, np.where(ro ^ swap, 2, 1), S, s['P'])
        chi, T0, cf, cov, used = best
        r = transit_chi(t, vp, ep, vs, es, np.where(ro ^ swap, 2, 1), S, s['P'], T0, cf)
        r2 = transit_chi(t, vp, ep, vs, es, np.where(ro ^ ~swap, 2, 1), S, s['P'], T0, cf)
        flip = r2 < r - 9
        if not flip.any(): break
        swap ^= flip
    star_p = np.where(ro ^ swap, 2, 1); star_s = 3 - star_p
    chi, T0, cf, cov, used = best
    dof = 2 * n - used.sum() - 1; sc = max(1, chi / dof); err = np.sqrt(np.diag(cov) * sc)
    P_(f'{name}: {n} transits, profile widths primary {wb[0]:.1f} / secondary {wb[1]:.1f} km/s; star 1 on the primary profile in '
       f'{np.sum(star_p == 1)}, on the secondary in {np.sum(star_p == 2)} ({swap.sum()} transits relabelled against is_reordered); chi2 {chi:.1f} for {dof} (errors x{np.sqrt(sc):.2f})')
    P_(f'  gamma {cf[0]:+.2f}  Kout {cf[1]:+.2f} +- {err[1]:.2f}')
    for st in (1, 2):
        a, b_ = 2 + 2 * (st - 1), 3 + 2 * (st - 1)
        ka = f'{abs(cf[a]):6.2f} +- {err[a]:4.2f} ({wb[0]:.0f} km/s profile, {np.sum(star_p == st)} transits)' if used[a] else 'no transits'
        kb = f'{abs(cf[b_]):6.2f} +- {err[b_]:4.2f} ({wb[1]:.0f} km/s profile, {np.sum(star_s == st)} transits)' if used[b_] else 'no transits'
        d = f'difference {abs(cf[b_]) - abs(cf[a]):+.2f} +- {np.hypot(err[a], err[b_]):.2f}' if used[a] and used[b_] else ''
        P_(f'  star {st}: K {ka}  |  K {kb}  {d}')
    P_('')
open('reviews/duet-findings/gaia-errors/profile-split-sb2-output.txt', 'w').write('\n'.join(OUT) + '\n')


def _unused():
    best = None
    for T0 in np.linspace(0, s['P'], 721)[:-1]:
        c = np.cos(2 * np.pi * (t - T0) / s['P'])
        rows, y, w = [], [], []
        for v, e, st, prof in ((vp, ep, star_p, 0), (vs, es, star_s, 1)):
            for k in range(n):
                x = np.zeros(6); x[0] = 1; x[1] = S[k]
                sign = 1 if st[k] == 1 else -1
                x[2 + 2 * (st[k] - 1) + prof] = sign * c[k]        # K[star, profile]
                rows.append(x); y.append(v[k]); w.append(1 / e[k])
        A = np.array(rows) * np.array(w)[:, None]; b = np.array(y) * np.array(w)
        used = np.abs(A).sum(0) > 0
        cf = np.zeros(6); cf[used], *_ = np.linalg.lstsq(A[:, used], b, rcond=None)
        chi = np.sum((A @ cf - b) ** 2)
        if best is None or chi < best[0]:
            cov = np.zeros((6, 6)); cov[np.ix_(used, used)] = np.linalg.inv(A[:, used].T @ A[:, used])
            best = (chi, T0, cf, cov, used)
    chi, T0, cf, cov, used = best
    dof = 2 * n - used.sum() - 1; sc = max(1, chi / dof); err = np.sqrt(np.diag(cov) * sc)
    P_(f'{name}: {n} transits, profile widths primary {wb[0]:.1f} / secondary {wb[1]:.1f} km/s; star 1 on the primary profile in '
       f'{np.sum(~ro)}, on the secondary in {np.sum(ro)}; chi2 {chi:.1f} for {dof} (errors x{np.sqrt(sc):.2f})')
    P_(f'  gamma {cf[0]:+.2f}  Kout {cf[1]:+.2f} +- {err[1]:.2f}')
    for st in (1, 2):
        a, b_ = 2 + 2 * (st - 1), 3 + 2 * (st - 1)
        ka = f'{cf[a]:6.2f} +- {err[a]:4.2f} ({wb[0]:.0f} km/s profile, {np.sum((star_p if True else 0) == st)} transits)' if used[a] else 'no transits'
        kb = f'{cf[b_]:6.2f} +- {err[b_]:4.2f} ({wb[1]:.0f} km/s profile, {np.sum(star_s == st)} transits)' if used[b_] else 'no transits'
        d = f'difference {cf[b_] - cf[a]:+.2f} +- {np.hypot(err[a], err[b_]):.2f}' if used[a] and used[b_] else ''
        P_(f'  star {st}: K {ka}  |  K {kb}  {d}')
    P_('')
open('reviews/duet-findings/gaia-errors/profile-split-sb2-output.txt', 'w').write('\n'.join(OUT) + '\n')

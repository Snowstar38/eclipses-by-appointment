"""Fit Gaia DR4 epoch component RVs (RvsEpochParametersDouble) of A82 and A95:
inner SB2 orbit plus a systemic-velocity term on the DR4 astrometric outer orbit.

Model per transit t (both components share the systemic velocity):
    v1(t) = g0 + Kout*S(t) + K1*[cos(nu_in+w_in) + e_in*cos(w_in)]
    v2(t) = g0 + Kout*S(t) - K2*[cos(nu_in+w_in) + e_in*cos(w_in)]
with S(t) = cos(nu_out+w_out) + e_out*cos(w_out), the outer orbit's RV shape at
unit amplitude, (P, e, w, t_peri) fixed from the DR4 Orbital solution
(t_peri counts from J2017.5 = BTJD 936.875; obs_time_rv - 1802.5 = BTJD).
w_out is the photocentre's argument of periastron: for both systems the
photocentre is dominated by the eclipsing pair, so a positive Kout means the
pair moves with the photocentre (same convention as the timing fits' positive
light-travel amplitude). The astrometric 180-degree ambiguity flips S's sign,
which the signed Kout absorbs.

Component identity is NOT stable across epochs in the archive files. Adjacent
FoV transit pairs (0.07 d apart, same orbital phase) show identical velocities
with the labels exchanged: for A82 the is_reordered flag marks the swapped rows
exactly, for A95 (a near-twin pair with identical templates) the flag does not.
So the per-epoch assignment is a latent variable, solved by EM inside every
grid point: solve the weighted linear fit at the current assignment, then flip
any transit whose flip lowers its chi2 contribution, and repeat to convergence.
The systemic term is carried by v1+v2, which a swap leaves unchanged, so Kout
is insensitive to the assignment; only K1, K2 ride on it. The flat model gets
the same freedom, so the Delta chi2 for the outer term is not assignment air.

At fixed (P_in, e_in, tp_in) the model is linear in
(g0, K1 cos w, K1 sin w, K2 cos w, K2 sin w, Kout) via
K[cos(nu+w)+e cos w] = (K cos w)(cos nu + e) - (K sin w) sin nu.
Chi2 uses the per-transit 2x2 covariance (covariance_v1_v2 read as a covariance
in km^2/s^2, clipped to |corr| 0.99); a swap permutes the two errors with the
velocities.

Three models: flat (Kout=0), dr4 (signed Kout free), and a control with the
outer phase free (t_peri scanned, cos/sin amplitudes free). Jackknife over
transits gives Kout's spread.

Run from the repository root:
  python3 reviews/duet-findings/triples/components_outer_fit.py
      > reviews/duet-findings/triples/components-outer-fit-output.txt
"""
import csv, math, sys
import numpy as np

RVDIR = 'reviews/duet-findings/triples/dr4-epoch-rv'
J2017_5 = 936.875
AU_S = 499.004784          # light seconds per au
AU_YR_KMS = 4.740470464    # 1 au/yr in km/s

SYS = {
    'A82': dict(
        comp=RVDIR + '/A82-components.csv',
        P_in=19.605278,           # eclipse period (catalogue)
        P_in_alt=19.60296,        # DR4 SB2 period
        e_in_grid=np.arange(0.0, 0.35, 0.005),
        Pout=1815.1450595686572, eout=0.20081236677049347,
        tp_out=584.6140668598443, w_out=209.9605025129004,
        iout=93.512050172913, a0_mas=5.454377463203303,
        plx=6.31871542421587,
        note='DR4 SB2: K1 47.4, K2 51.8, e 0.181, w 36.9; run-66 N-body m3~0.85 tentative'),
    'A95': dict(
        comp=RVDIR + '/A95-components.csv',
        P_in=3.549541,            # eclipse period (catalogue)
        P_in_alt=None,
        e_in_grid=np.arange(0.0, 0.20, 0.005),
        Pout=541.9357374822663, eout=0.15083984907246198,
        tp_out=228.48762114891645, w_out=237.99071357407303,
        iout=103.34918066236789, a0_mas=1.6555388776878095,
        plx=4.109176817538686,
        note='timing (run 65): LTTE amplitude 3.48+-0.25 min, sign -, on this orbit'),
    'A119': dict(
        comp=RVDIR + '/A119-components.csv',
        P_in=6.348792,            # eclipse period (catalogue)
        P_in_alt=None,
        e_in_grid=np.arange(0.0, 0.30, 0.005),
        # DR4 astrometric Orbital; DR4 also holds an outer SB1
        # (602.45 d, K 11.2 +- 1.6, run 66), measured independently here
        Pout=596.0168413471574, eout=0.34950985959474656,
        tp_out=-176.1299834058202, w_out=145.428549151101,
        iout=102.9250061314547, a0_mas=0.617210684567192,
        plx=1.37493747900256,
        note='run 66: solid triple, timing open; DR4 outer SB1 K 11.2 +- 1.6'),
    'R1571': dict(
        comp=RVDIR + '/R1571-components.csv',
        P_in=9.0065872,           # eclipse period (catalogue)
        P_in_alt=None,
        e_in_grid=np.arange(0.0, 0.35, 0.005),
        # DR4 Orbital (Campbell elements published directly; batch-3 NSS pull);
        # matches the run-74 three-body sawtooth period. NOTE: for R1571 the
        # two CCF components are the TERTIARY and one pair star, so this
        # script's pair model does not apply — use r1571_tertiary_fit.py.
        Pout=471.63104461489866, eout=0.48827471484859003,
        tp_out=-200.7655075174706, w_out=316.720774934282,
        iout=87.16587311972219, a0_mas=0.9013765883705425,
        plx=2.6395948065027697,
        note='DR4 Orbital 471.6 d = run-74 sawtooth 474 d; NssMasses m1 1.65'),
}


def true_anom(t, P, e, tp):
    M = np.mod(2 * np.pi * (t - tp) / P, 2 * np.pi)
    E = M.copy()
    for _ in range(60):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


class Data:
    """Transits with both component RVs valid (the only kind in these files).
    va, vb are the archive's primary/secondary AFTER undoing is_reordered,
    which is only the EM start point, not trusted."""

    def __init__(self, path=None, arrays=None):
        if arrays is not None:
            self.t, self.va, self.ea, self.vb, self.eb, self.c12 = arrays
        else:
            t, va, ea, vb, eb, c12 = [], [], [], [], [], []
            skipped = 0
            for r in csv.DictReader(open(path, encoding='utf-8-sig')):
                ok1 = r['rv_validity_flag_primary'].strip().lower() == 'true'
                ok2 = r['rv_validity_flag_secondary'].strip().lower() == 'true'
                if not (ok1 and ok2):
                    skipped += 1
                    continue
                v1, e1 = float(r['radial_velocity_primary']), float(r['radial_velocity_primary_error'])
                v2, e2 = float(r['radial_velocity_secondary']), float(r['radial_velocity_secondary_error'])
                if r['is_reordered'].strip().lower() == 'true':
                    v1, e1, v2, e2 = v2, e2, v1, e1
                t.append(float(r['obs_time_rv']) - 1802.5)
                va.append(v1); ea.append(e1); vb.append(v2); eb.append(e2)
                c12.append(float(r['covariance_v1_v2']) if r.get('covariance_v1_v2') else 0.0)
            o = np.argsort(t)
            self.t = np.array(t)[o]
            self.va, self.ea = np.array(va)[o], np.array(ea)[o]
            self.vb, self.eb = np.array(vb)[o], np.array(eb)[o]
            self.c12 = np.array(c12)[o]
            self.skipped = skipped
        self.n = len(self.t)

    def drop(self, k):
        keep = np.arange(self.n) != k
        return Data(arrays=(self.t[keep], self.va[keep], self.ea[keep],
                            self.vb[keep], self.eb[keep], self.c12[keep]))

    def weights(self, swap):
        """Per-transit 2x2 inverse covariance, errors permuted where swapped."""
        e1 = np.where(swap, self.eb, self.ea)
        e2 = np.where(swap, self.ea, self.eb)
        c = np.clip(self.c12, -0.99 * e1 * e2, 0.99 * e1 * e2)
        det = (e1 * e2) ** 2 - c ** 2
        W = np.empty((self.n, 2, 2))
        W[:, 0, 0] = e2 ** 2 / det
        W[:, 1, 1] = e1 ** 2 / det
        W[:, 0, 1] = W[:, 1, 0] = -c / det
        return W

    def y(self, swap):
        y = np.empty((self.n, 2))
        y[:, 0] = np.where(swap, self.vb, self.va)
        y[:, 1] = np.where(swap, self.va, self.vb)
        return y


def em_solve(data, P_in, e_in, tp_in, s_cols, swap0=None, iters=8):
    """EM over per-transit assignment. s_cols: list of outer-shape columns
    (each (n,)); 5 + len(s_cols) parameters. Returns (chi2, c, swap)."""
    n = data.n
    nu = true_anom(data.t, P_in, e_in, tp_in)
    x1 = np.cos(nu) + e_in
    x2 = -np.sin(nu)
    npar = 5 + len(s_cols)
    X = np.zeros((n, 2, npar))
    X[:, 0, 0] = X[:, 1, 0] = 1.
    X[:, 0, 1], X[:, 0, 2] = x1, x2
    X[:, 1, 3], X[:, 1, 4] = -x1, -x2
    for j, s in enumerate(s_cols):
        X[:, 0, 5 + j] = X[:, 1, 5 + j] = s
    swap = np.zeros(n, bool) if swap0 is None else swap0.copy()
    chi2 = None
    for _ in range(iters):
        W = data.weights(swap)
        y = data.y(swap)
        A = np.einsum('nip,nij,njq->pq', X, W, X)
        b = np.einsum('nip,nij,nj->p', X, W, y)
        try:
            c = np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            return math.inf, None, swap
        pred = np.einsum('nip,p->ni', X, c)
        # chi2 per transit under both assignments (weights follow the errors)
        Wk, Wf = data.weights(np.zeros(n, bool)), data.weights(np.ones(n, bool))
        yk, yf = data.y(np.zeros(n, bool)), data.y(np.ones(n, bool))
        rk, rf = yk - pred, yf - pred
        x2k = np.einsum('ni,nij,nj->n', rk, Wk, rk)
        x2f = np.einsum('ni,nij,nj->n', rf, Wf, rf)
        new = x2f < x2k
        chi2 = float(np.where(new, x2f, x2k).sum())
        if (new == swap).all():
            break
        swap = new
    return chi2, c, swap


def fit(data, cfg, use_outer, free_phase=False, periods=None, e_grid=None, swap0=None):
    tt = data.t
    s_fixed = []
    if use_outer and not free_phase:
        nu_o = true_anom(tt, cfg['Pout'], cfg['eout'], J2017_5 + cfg['tp_out'])
        s_fixed = [np.cos(nu_o + math.radians(cfg['w_out'])) + cfg['eout'] * math.cos(math.radians(cfg['w_out']))]
    phase_cols = []
    if free_phase:
        for tq in np.linspace(0., cfg['Pout'], 36, endpoint=False):
            nu_o = true_anom(tt, cfg['Pout'], cfg['eout'], tq)
            phase_cols.append([np.cos(nu_o), np.sin(nu_o)])
    best = None
    periods = periods or [p for p in (cfg['P_in'], cfg['P_in_alt']) if p]
    for P_in in periods:
        for e_in in (e_grid if e_grid is not None else cfg['e_in_grid']):
            ntp = max(60, int(80 * (1 + 8 * e_in)))
            for tp_in in np.linspace(0., P_in, ntp, endpoint=False):
                if free_phase:
                    for cols in phase_cols:
                        x2, c, sw = em_solve(data, P_in, e_in, tp_in, cols, swap0)
                        if best is None or x2 < best['chi2']:
                            best = dict(chi2=x2, c=c, swap=sw, P_in=P_in, e_in=e_in, tp_in=tp_in)
                else:
                    x2, c, sw = em_solve(data, P_in, e_in, tp_in, s_fixed, swap0)
                    if best is None or x2 < best['chi2']:
                        best = dict(chi2=x2, c=c, swap=sw, P_in=P_in, e_in=e_in, tp_in=tp_in)
    return best


def cov_at(data, best, s_cols):
    nu = true_anom(data.t, best['P_in'], best['e_in'], best['tp_in'])
    x1 = np.cos(nu) + best['e_in']
    x2 = -np.sin(nu)
    npar = 5 + len(s_cols)
    X = np.zeros((data.n, 2, npar))
    X[:, 0, 0] = X[:, 1, 0] = 1.
    X[:, 0, 1], X[:, 0, 2] = x1, x2
    X[:, 1, 3], X[:, 1, 4] = -x1, -x2
    for j, s in enumerate(s_cols):
        X[:, 0, 5 + j] = X[:, 1, 5 + j] = s
    W = data.weights(best['swap'])
    A = np.einsum('nip,nij,njq->pq', X, W, X)
    return np.linalg.inv(A)


def report(name, cfg):
    data = Data(cfg['comp'])
    print('=' * 72)
    print(f'{name}: {data.n} transits with both components valid'
          + (f' ({data.skipped} skipped)' if data.skipped else '')
          + f'; BTJD {data.t.min():.1f} to {data.t.max():.1f} '
            f'({(data.t.max() - data.t.min()) / cfg["Pout"]:.2f} outer cycles)')
    print(f'  outer (DR4 Orbital): P {cfg["Pout"]:.1f} d, e {cfg["eout"]:.3f}, '
          f'i {cfg["iout"]:.1f}, w_phot {cfg["w_out"]:.1f}, t_peri BTJD {J2017_5 + cfg["tp_out"]:.1f}')
    print(f'  [{cfg["note"]}]')

    flat = fit(data, cfg, use_outer=False)
    dr4 = fit(data, cfg, use_outer=True)
    for d, u in ((flat, False), (dr4, True)):   # refine e around each best
        eg = np.arange(max(0, d['e_in'] - 0.008), d['e_in'] + 0.0081, 0.001)
        d.update(fit(data, cfg, use_outer=u, periods=[d['P_in']], e_grid=eg, swap0=d['swap']))
    free = fit(data, cfg, use_outer=True, free_phase=True,
               periods=[dr4['P_in']], e_grid=[dr4['e_in']], swap0=dr4['swap'])

    nf, nd = 2 * data.n - 5 - data.n, 2 * data.n - 6 - data.n  # per-epoch swap eats ~n binary choices; quote both
    print(f'\n  flat (no outer term):  chi2 {flat["chi2"]:10.1f}  ({2 * data.n - 5} RV dof before swaps; '
          f'{int(flat["swap"].sum())} transits swapped)')
    print(f'  DR4 outer, signed K:   chi2 {dr4["chi2"]:10.1f}  ({int(dr4["swap"].sum())} swapped)')
    print(f'  outer phase free:      chi2 {free["chi2"]:10.1f}  '
          f'(gain over DR4-fixed: {dr4["chi2"] - free["chi2"]:.1f} for 1 more parameter)')
    print(f'  Delta chi2 (flat - DR4) = {flat["chi2"] - dr4["chi2"]:.1f} for 1 parameter, '
          f'swap freedom in both')

    c = dr4['c']
    nu_o = true_anom(data.t, cfg['Pout'], cfg['eout'], J2017_5 + cfg['tp_out'])
    s_fixed = [np.cos(nu_o + math.radians(cfg['w_out'])) + cfg['eout'] * math.cos(math.radians(cfg['w_out']))]
    C = cov_at(data, dr4, s_fixed)
    ndof = 2 * data.n - 6
    scale = math.sqrt(max(dr4['chi2'] / ndof, 1.0))
    K1 = math.hypot(c[1], c[2]); K2 = math.hypot(c[3], c[4])
    w_in = math.degrees(math.atan2(c[2], c[1])) % 360
    Kout, Kerr = c[5], math.sqrt(C[5, 5]) * scale
    # K errors by linear propagation from (Kcosw, Ksinw)
    def kerr(ci, si, i, j):
        g = np.array([ci / math.hypot(ci, si), si / math.hypot(ci, si)])
        S = C[np.ix_([i, j], [i, j])]
        return math.sqrt(g @ S @ g) * scale
    K1e, K2e = kerr(c[1], c[2], 1, 2), kerr(c[3], c[4], 3, 4)
    print(f'\n  inner SB2 at the joint best: K1 {K1:.2f} +- {K1e:.2f}, K2 {K2:.2f} +- {K2e:.2f} km/s, '
          f'q = K1/K2 = {K1 / K2:.3f}, e {dr4["e_in"]:.3f}, w {w_in:.1f} deg, gamma0 {c[0]:.2f} km/s')
    fac = 1.036149e-7 * dr4['P_in'] * (1 - dr4['e_in'] ** 2) ** 1.5
    M1 = fac * (K1 + K2) ** 2 * K2
    M2 = fac * (K1 + K2) ** 2 * K1
    print(f'  masses (i_in = 90): M1 {M1:.3f}, M2 {M2:.3f} Msun (M12 {M1 + M2:.3f})')
    print(f'\n  Kout = {Kout:+.2f} +- {Kerr:.2f} km/s '
          f'({abs(Kout) / Kerr:.1f} sigma from 0; errors x{scale:.2f} for chi2/dof {dr4["chi2"] / ndof:.2f})')

    ks = []
    for k in range(data.n):
        sub = data.drop(k)
        b = fit(sub, cfg, use_outer=True, periods=[dr4['P_in']], e_grid=[dr4['e_in']],
                swap0=np.delete(dr4['swap'], k))
        ks.append(b['c'][5])
    ks = np.array(ks)
    jk = math.sqrt((len(ks) - 1) / len(ks) * np.sum((ks - ks.mean()) ** 2))
    print(f'  jackknife: Kout spread {jk:.2f} km/s (range {ks.min():+.2f} to {ks.max():+.2f})')

    Pyr = cfg['Pout'] / 365.25
    a12sini = abs(Kout) / AU_YR_KMS * Pyr * math.sqrt(1 - cfg['eout'] ** 2) / (2 * math.pi)
    a12sini_err = Kerr / AU_YR_KMS * Pyr * math.sqrt(1 - cfg['eout'] ** 2) / (2 * math.pi)
    tau = a12sini * AU_S
    a0_au = cfg['a0_mas'] / cfg['plx']
    sini = abs(math.sin(math.radians(cfg['iout'])))
    print(f'\n  a12 sin i = {a12sini:.3f} +- {a12sini_err:.3f} au '
          f'(LTTE amplitude {tau:.0f} +- {a12sini_err * AU_S:.0f} s = {tau / 60:.2f} min)')
    print(f'  photocentre a0 = {a0_au:.3f} au; a12 > a0 means the tertiary is not dark')
    a12 = a12sini / sini
    m3 = None
    for q in np.arange(0.01, 5, 0.001):
        if (q / (M1 + M2 + q)) * ((M1 + M2 + q) * Pyr ** 2) ** (1 / 3) >= a12:
            m3 = q
            break
    if m3:
        print(f'  m3 (from Kout, i_out {cfg["iout"]:.1f}, M12 {M1 + M2:.2f}): {m3:.3f} Msun')
    sign = 'the pair moves WITH the photocentre orbit as published (omega as given)' if Kout > 0 \
        else 'the pair moves OPPOSITE the published omega (astrometric 180-deg branch flipped)'
    print(f'  sign: {sign}')

    nflip = int((dr4['swap'] != np.zeros(data.n, bool)).sum())
    print(f'\n  assignment: {nflip} of {data.n} transits swapped relative to the '
          f'is_reordered-corrected archive labels')
    # per-transit residuals at the best fit
    _, cbest, swbest = em_solve(data, dr4['P_in'], dr4['e_in'], dr4['tp_in'], s_fixed, dr4['swap'])
    nu = true_anom(data.t, dr4['P_in'], dr4['e_in'], dr4['tp_in'])
    x1 = np.cos(nu) + dr4['e_in']; x2 = -np.sin(nu)
    y = data.y(swbest)
    p1 = cbest[0] + cbest[1] * x1 + cbest[2] * x2 + cbest[5] * s_fixed[0]
    p2 = cbest[0] - cbest[3] * x1 - cbest[4] * x2 + cbest[5] * s_fixed[0]
    print('  per-transit residuals (km/s), DR4 fit: BTJD, r1, r2, swapped')
    for k in range(data.n):
        print(f'    {data.t[k]:8.2f}  {y[k, 0] - p1[k]:+7.2f}  {y[k, 1] - p2[k]:+7.2f}  {"S" if swbest[k] else "."}')
    return dict(Kout=Kout, Kerr=Kerr, K1=K1, K2=K2, M1=M1, M2=M2, m3=m3, a12sini=a12sini)


if __name__ == '__main__':
    np.seterr(all='ignore')
    for name in (sys.argv[1:] or ['A82', 'A95', 'A119']):
        report(name, SYS[name])

"""R1571 (TIC 459969365): the DR4 component RVs resolve the TERTIARY plus one
star of the 9.007-d eclipsing pair, not the two pair stars — v1 tracks the
single-lined pipeline's velocity (the dominant light) and shows only a slow
eccentric 471-d swing; v2 swings at +-70 km/s on the eclipse period.

Model (S = outer RV shape at unit amplitude, DR4 Orbital shape/phase fixed;
f = inner RV shape at unit amplitude, eclipse period fixed, phase/e on a grid):
    v_tert(t) = g0 + K3  * S(t)
    v_pair(t) = g0 - K12 * S(t) + K2 * f(t)
The published photocentre omega belongs to whichever body dominates the light;
K3 and K12 are fitted signed, and K3 > 0 with K12 > 0 means the tertiary moves
with the published omega and the pair opposite, as it must if the tertiary is
the bright one. K12/K3 = m3/M12 directly, and (K3+K12) with P, e, i gives the
total mass: a_rel = (K3+K12) P sqrt(1-e^2) / (2 pi sin i), M_tot = a_rel^3/P^2.

Per-epoch assignment (which archive column is the tertiary) is latent, EM as in
sb2_outer_fit.py; is_reordered is all false here and the start point is
tertiary = column 1, which matches the single-lined pipeline.

Run from the repository root:
  python3 reviews/duet-findings/triples/r1571_tertiary_fit.py
      > reviews/duet-findings/triples/r1571-tertiary-output.txt
"""
import math, sys
import numpy as np

sys.path.insert(0, 'reviews/duet-findings/triples')
import components_outer_fit as base

cfg = base.SYS['R1571']
J2017_5 = base.J2017_5
AU_YR_KMS = base.AU_YR_KMS
AU_S = base.AU_S


def em_solve_t3(data, P_in, e_in, tp_in, s_col, swap0=None, iters=10, use_outer=True):
    """Params: g0, K3, K12, K2 cos w, K2 sin w (K3/K12 dropped when use_outer
    is False). Row 0 = tertiary, row 1 = pair star; swap flips which archive
    column is which."""
    n = data.n
    nu = base.true_anom(data.t, P_in, e_in, tp_in)
    x1 = np.cos(nu) + e_in
    x2 = -np.sin(nu)
    npar = 5 if use_outer else 3
    X = np.zeros((n, 2, npar))
    X[:, 0, 0] = X[:, 1, 0] = 1.
    if use_outer:
        X[:, 0, 1] = s_col
        X[:, 1, 2] = -s_col
        X[:, 1, 3], X[:, 1, 4] = x1, x2
    else:
        X[:, 1, 1], X[:, 1, 2] = x1, x2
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
    return chi2, c, swap, X


def grid_fit(data, s_col, use_outer=True, e_grid=None, swap0=None):
    best = None
    P_in = cfg['P_in']
    for e_in in (e_grid if e_grid is not None else cfg['e_in_grid']):
        ntp = max(60, int(80 * (1 + 8 * e_in)))
        for tp_in in np.linspace(0., P_in, ntp, endpoint=False):
            x2, c, sw, X = em_solve_t3(data, P_in, e_in, tp_in, s_col, swap0, use_outer=use_outer)
            if best is None or x2 < best['chi2']:
                best = dict(chi2=x2, c=c, swap=sw, X=X, e_in=e_in, tp_in=tp_in)
    return best


def main():
    np.seterr(all='ignore')
    data = base.Data(cfg['comp'])
    print(f'R1571: {data.n} transits; BTJD {data.t.min():.1f} to {data.t.max():.1f} '
          f'({(data.t.max() - data.t.min()) / cfg["Pout"]:.2f} outer cycles)')
    print(f'  outer (DR4 Orbital): P {cfg["Pout"]:.2f} d, e {cfg["eout"]:.3f}, i {cfg["iout"]:.2f}, '
          f'w_phot {cfg["w_out"]:.1f}, t_peri BTJD {J2017_5 + cfg["tp_out"]:.1f}, a0 {cfg["a0_mas"] / cfg["plx"]:.3f} au')

    nu_o = base.true_anom(data.t, cfg['Pout'], cfg['eout'], J2017_5 + cfg['tp_out'])
    w = math.radians(cfg['w_out'])
    s_col = np.cos(nu_o + w) + cfg['eout'] * math.cos(w)

    flat = grid_fit(data, s_col, use_outer=False)
    full = grid_fit(data, s_col, use_outer=True)
    eg = np.arange(max(0, full['e_in'] - 0.008), full['e_in'] + 0.0081, 0.001)
    full.update(grid_fit(data, s_col, use_outer=True, e_grid=eg, swap0=full['swap']))

    ndof = 2 * data.n - 5
    print(f'\n  no outer term:          chi2 {flat["chi2"]:9.1f}')
    print(f'  outer on both (K3,K12): chi2 {full["chi2"]:9.1f}  '
          f'(e_in {full["e_in"]:.3f}; {int(full["swap"].sum())} transits swapped from archive order)')
    print(f'  Delta chi2 = {flat["chi2"] - full["chi2"]:.1f} for 2 parameters')

    c, X = full['c'], full['X']
    W = data.weights(full['swap'])
    A = np.einsum('nip,nij,njq->pq', X, W, X)
    C = np.linalg.inv(A)
    scale = math.sqrt(max(full['chi2'] / ndof, 1.0))
    g0, K3, K12 = c[0], c[1], c[2]
    K2 = math.hypot(c[3], c[4])
    e3, e12 = math.sqrt(C[1, 1]) * scale, math.sqrt(C[2, 2]) * scale
    print(f'\n  gamma {g0:.2f} km/s; K3 {K3:+.2f} +- {e3:.2f}; K12 {K12:+.2f} +- {e12:.2f} km/s '
          f'(errors x{scale:.2f} for chi2/dof {full["chi2"] / ndof:.2f})')
    print(f'  pair star inner K2 {K2:.2f} km/s at e_in {full["e_in"]:.3f}')

    # jackknife on the mass ratio and the sum
    ratios, sums = [], []
    for k in range(data.n):
        sub = data.drop(k)
        nu_s = base.true_anom(sub.t, cfg['Pout'], cfg['eout'], J2017_5 + cfg['tp_out'])
        s_s = np.cos(nu_s + w) + cfg['eout'] * math.cos(w)
        b = grid_fit(sub, s_s, use_outer=True, e_grid=[full['e_in']],
                     swap0=np.delete(full['swap'], k))
        ratios.append(b['c'][2] / b['c'][1])
        sums.append(b['c'][1] + b['c'][2])
    ratios, sums = np.array(ratios), np.array(sums)
    n = len(ratios)
    jr = math.sqrt((n - 1) / n * ((ratios - ratios.mean()) ** 2).sum())
    js = math.sqrt((n - 1) / n * ((sums - sums.mean()) ** 2).sum())

    ratio = K12 / K3
    Ksum = K3 + K12
    print(f'\n  m3/M12 = K12/K3 = {ratio:.3f} (jackknife {jr:.3f})')
    Pyr = cfg['Pout'] / 365.25
    sini = math.sin(math.radians(cfg['iout']))
    a_rel = abs(Ksum) / AU_YR_KMS * Pyr * math.sqrt(1 - cfg['eout'] ** 2) / (2 * math.pi) / sini
    Mtot = a_rel ** 3 / Pyr ** 2
    # proportional errors: a_rel ~ Ksum, Mtot ~ Ksum^3
    print(f'  a_rel = {a_rel:.3f} au (jackknife on Ksum: {js / abs(Ksum) * 100:.1f}%)  '
          f'M_tot = {Mtot:.2f} Msun (x3 that: {3 * js / abs(Ksum) * 100:.0f}%)')
    m3 = Mtot * ratio / (1 + ratio)
    M12 = Mtot / (1 + ratio)
    print(f'  M12 = {M12:.2f}, m3 = {m3:.2f} Msun   (NssMasses had m1 1.65 for the Orbital model)')
    a3 = a_rel / (1 + ratio)           # tertiary's orbit about the COM: a3 = a_rel * M12/Mtot
    a12 = a_rel - a3
    tau12 = a12 * sini * AU_S
    print(f'  pair orbit a12 sin i = {a12 * sini:.3f} au (LTTE amplitude {tau12:.0f} s = {tau12 / 60:.2f} min '
          f'for the eclipse timing); tertiary a3 sin i = {a3 * sini:.3f} au')
    af = cfg['a0_mas'] / cfg['plx']
    print(f'  photocentre a0 = {af:.3f} au against a3 = {a3:.3f}: the astrometric orbit is the '
          f'tertiary side if a0 ~ a3 (light-dominant tertiary), diluted by the pair light')
    print(f'  signs: K3 {"+" if K3 > 0 else "-"}, K12 {"+" if K12 > 0 else "-"} — both positive = '
          f'tertiary moves with the published omega, pair opposite, consistent with the tertiary '
          f'dominating the light')

    pred = np.einsum('nip,p->ni', X, c)
    y = data.y(full['swap'])
    print('\n  per-transit residuals (km/s): BTJD, tert, pair, swapped')
    for k in range(data.n):
        print(f'    {data.t[k]:8.2f}  {y[k, 0] - pred[k, 0]:+7.2f}  {y[k, 1] - pred[k, 1]:+7.2f}  '
              f'{"S" if full["swap"][k] else "."}')


if __name__ == '__main__':
    main()

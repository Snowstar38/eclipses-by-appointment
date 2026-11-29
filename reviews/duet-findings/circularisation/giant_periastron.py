"""Do Gaia's eccentric giant orbits keep periastron outside the Roche lobe, and where do the host-table rows sit?

Run from the repository root:
    python3 reviews/duet-findings/circularisation/giant_periastron.py
Needs numpy and pandas. Reads giant-edge.csv (giant_edge.py) and host-edge.csv (host_edge.py); writes
giant-periastron-output.txt here.

Periastron filling is R1/R_L divided by (1 - e): Eggleton's lobe at the periastron separation. Gaia giants use
giant_edge.py's nominal lobe (M1 = 1.4 Msun, M2 from K1); 'strong' means Gaia significance >= 20, and the
nominally overfilling orbits (the M-giant entry) are left out. Host rows use host_edge.py's nominal lobe (TIC mass
or 1.4 Msun, q = 0.5) and |e cos w| from Earthshine's real secondaries as e, which can only make e larger.
"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out = open(os.path.join(HERE, 'giant-periastron-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    g = pd.read_csv(os.path.join(HERE, 'giant-edge.csv'))
    g['pfill'] = g.fill / (1 - g.e)
    s = g[g.ecc_sig & (g.fill < 1)]
    for lab, t in (('all significance', s), ('significance >= 20', s[s.gaia_sig >= 20])):
        q = t.pfill.quantile([0.5, 0.9, 0.99]).values
        p(f'Gaia giants, significantly eccentric, nominal fill < 1, {lab}: {len(t)}; periastron filling median {q[0]:.2f}, '
          f'90% {q[1]:.2f}, 99% {q[2]:.2f}, max {t.pfill.max():.2f}; above 0.7: {(t.pfill > 0.7).sum()}, above 1: {(t.pfill > 1).sum()}')
    st = s[s.gaia_sig >= 20]
    p('  strong orbits above 1:', ', '.join(f'TIC {r.tic} (e {r.e:.2f}, R1 {r.R1:.1f}, fill {r.fill:.2f} -> {r.pfill:.2f})'
                                       for r in st[st.pfill > 1].itertuples()))
    p('  largest e by nominal fill (strong): ' + '; '.join(
        f'{lo}-{hi}: {st[(st.fill >= lo) & (st.fill < hi)].e.max():.2f}' for lo, hi in ((0, .2), (.2, .3), (.3, .45), (.45, .6), (.6, 1))))
    h = pd.read_csv(os.path.join(HERE, 'host-edge.csv'))
    h = h[(h.rad > 2.5) & (h.sec_real == True) & (h.ecosw.abs() > 0.05)].copy()
    h['pfill'] = h.fill / (1 - h.ecosw.abs())
    q99 = st.pfill.quantile(0.99)
    p(f'\neccentric evolved host rows (|e cos w| > 0.05): {len(h)}; periastron filling above the strong giants\' 99% ({q99:.2f}): {(h.pfill > q99).sum()}')
    for r in h.sort_values('pfill', ascending=False).itertuples():
        if r.pfill > q99:
            frac = (st.pfill >= r.pfill).mean()
            p(f'  {r.review_id}: P {r.P_d:.3f} d, TIC R {r.rad:.1f} Rsun, {r.teff:.0f} K, |e cos w| {abs(r.ecosw):.2f}, fill {r.fill:.2f} -> periastron {r.pfill:.2f}; '
              f'strong Gaia giants at or above: {frac:.3%}')
    # the host-table edge test without the rows whose eclipse cannot be on the host (host_gaia.py)
    from host_edge import fisher_greater
    bad = set(pd.read_csv(os.path.join(HERE, 'host-gaia.csv')).review_id)
    a = pd.read_csv(os.path.join(HERE, 'host-edge.csv'))
    a = a[(a.rad > 2.5) & (a.sec_real == True) & (a.fill >= 0.265)]
    for lab, t in (('all', a), ('without the %d host-gaia rows' % len(bad), a[~a.review_id.isin(bad)])):
        hot, cool = t[t.teff >= 6250], t[t.teff < 6250]
        p(f'\nevolved hosts beyond the edge (lobe filling included), {lab}: hot eccentric {int(hot.ecc.sum())} of {len(hot)}, '
          f'cool {int(cool.ecc.sum())} of {len(cool)}; one-sided Fisher p = {fisher_greater(int(hot.ecc.sum()), len(hot), int(cool.ecc.sum()), len(cool)):.4f}')
    out.close()


if __name__ == '__main__':
    main()

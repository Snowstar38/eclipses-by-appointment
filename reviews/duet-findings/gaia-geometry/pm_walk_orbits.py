"""Do Gaia DR4's astrometric outer orbits predict the DR3->DR4 proper-motion change of the same sources?
For each catalogue addition with a DR4 Orbital outer orbit (triples/dr4-additions-outer-orbits.csv: P, e, i, omega, Omega,
photocentre a0 in mas, t_periastron from J2017.5), the photocentre orbit is sampled evenly over each release's window
(DR3 2014.569-2017.405, DR4 2014.569-2020.054) and a position + proper motion line fitted per coordinate; the fitted slopes
are what a single-star solution of each release takes up. Hypotheses for DR4's gaia_source proper motion:
  H0 no change; H1 DR4 is a single-star line over its own window (dpm = slope4 - slope3); H2 DR4 is barycentric (dpm = -slope3).
Compared with the house's frame-corrected walk (dpm = DR4 - DR3, errors inflated ~2)."""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WALK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'pm-walk-corrected.csv')
W3, W4 = (2014.569, 2017.405), (2014.569, 2020.054)
def kepE(M, e):
    E = M.copy()
    for _ in range(50): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return E
def photocentre(t, P, e, i, w, W, a, tp):
    M = 2*np.pi*(t - tp)/P; E = kepE(np.mod(M, 2*np.pi), e)
    X, Y = np.cos(E) - e, np.sqrt(1 - e*e)*np.sin(E)
    i, w, W = np.radians([i, w, W])
    A = a*(np.cos(w)*np.cos(W) - np.sin(w)*np.sin(W)*np.cos(i)); B = a*(np.cos(w)*np.sin(W) + np.sin(w)*np.cos(W)*np.cos(i))
    F = a*(-np.sin(w)*np.cos(W) - np.cos(w)*np.sin(W)*np.cos(i)); G = a*(-np.sin(w)*np.sin(W) + np.cos(w)*np.cos(W)*np.cos(i))
    return B*X + G*Y, A*X + F*Y   # ra*, dec in mas
def slope(win, r):
    t = np.linspace(*win, 600)
    x, y = photocentre(t, *r)
    return np.polyfit(t, x, 1)[0], np.polyfit(t, y, 1)[0]
def main():
    o = pd.read_csv(os.path.join(ROOT, 'reviews/duet-findings/triples/dr4-additions-outer-orbits.csv'))
    cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id']]
    w = pd.read_csv(WALK)
    o = o.merge(cat, on='row_id').merge(w, on='gaia_dr3_source_id', how='inner')
    o = o[o.solution_type.str.startswith('Orbital')]
    rows = []
    for _, r in o.iterrows():
        el = (r.period/365.25, r.eccentricity, r.inclination, r.arg_periastron, r.pos_ascending_node, r.semi_major_axis, 2017.5 + r.t_periastron/365.25)
        s3 = slope(W3, el); s4 = slope(W4, el)
        ob = np.array([r.dpmra_corrected, r.dpmdec_corrected]); er = np.array([r.err_pmra_inflated, r.err_pmdec_inflated])
        pr = {'H0': np.zeros(2), 'H1': np.subtract(s4, s3), 'H2': -np.array(s3), 'H1flip': -np.subtract(s4, s3), 'H2flip': np.array(s3)}
        d = dict(row_id=r.row_id, P_yr=round(r.period/365.25, 2), a0_mas=round(r.semi_major_axis, 3), dpmra=ob[0], dpmdec=ob[1],
                 err=round(float(np.hypot(*er)), 3), pred_H1_ra=round(pr['H1'][0], 3), pred_H1_dec=round(pr['H1'][1], 3),
                 pred_H2_ra=round(pr['H2'][0], 3), pred_H2_dec=round(pr['H2'][1], 3))
        for k, v in pr.items(): d['chi2_' + k] = round(float(np.sum(((ob - v)/er)**2)), 1)
        rows.append(d)
    R = pd.DataFrame(rows).merge(o[['row_id', 'dr4_astrometric_params']], on='row_id').sort_values('P_yr')
    # bit 11 (2048) of DR4 astrometric_params: the source's gaia_source astrometry comes from its NSS solution (H2); else a line (H1)
    R['bit11'] = (R.dr4_astrometric_params.fillna(0).astype(int) & 2048) > 0
    R['chi2_Hbit'] = np.where(R.bit11, R.chi2_H2, R.chi2_H1)
    R.to_csv(os.path.join(HERE, 'pm-walk-orbits.csv'), index=False)
    print(f'{len(R)} additions with a DR4 Orbital outer orbit and a DR3+DR4 proper motion')
    print(f'DR4 astrometric_params: {R.bit11.sum()} carry bit 11 (2048), {(~R.bit11).sum()} do not ({", ".join(R[~R.bit11].row_id)})')
    for k in ('H0', 'H1', 'H2', 'Hbit', 'H1flip', 'H2flip'):
        c = R['chi2_' + k]; print(f'  {k:6s}: total chi2 {c.sum():9.1f} for {2*len(R)} dof, median per source {c.median():6.1f}, sources above 13.8: {(c > 13.8).sum()}')
    b = R[R.bit11]; nb = R[~R.bit11]
    print(f'  bit 11 set ({len(b)}): H1 {b.chi2_H1.sum():.1f}, H2 {b.chi2_H2.sum():.1f}; bit 11 clear ({len(nb)}): H1 {nb.chi2_H1.sum():.1f}, H2 {nb.chi2_H2.sum():.1f}')
    lp = R[R.P_yr > 3]
    print(f'  P > 3 yr ({len(lp)}): sources preferring H2 by dchi2 > 4: {list(lp[(lp.chi2_H1 - lp.chi2_H2) > 4].row_id)}; preferring H1: {list(lp[(lp.chi2_H2 - lp.chi2_H1) > 4].row_id)}')
    z = R.chi2_Hbit
    print(f'  under Hbit: median chi2 per source {z.median():.2f} (chi2_2 median 1.39), above 9.21: {(z > 9.21).sum()} of {len(z)} (expect {0.01*len(z):.1f})')
    big = R[np.hypot(R.pred_H1_ra, R.pred_H1_dec) > 3*R.err]
    print(f'\nsources whose predicted change is > 3x its error: {len(big)}')
    print(R.to_string(index=False))
    # correlation of predicted vs observed components
    for k in ('pred_Hbit_ra', 'pred_Hbit_dec'):
        R[k] = np.where(R.bit11, R[k.replace('Hbit', 'H2')], R[k.replace('Hbit', 'H1')])
    for k in ('H1', 'H2', 'Hbit'):
        p = np.r_[R[f'pred_{k}_ra'], R[f'pred_{k}_dec']]; ob = np.r_[R.dpmra, R.dpmdec]
        cc = np.corrcoef(p, ob)[0, 1]; sl = np.sum(p*ob)/np.sum(p*p)
        print(f'{k}: correlation of predicted and observed components {cc:.2f}, scale observed/predicted {sl:.2f}')
if __name__ == '__main__': main()

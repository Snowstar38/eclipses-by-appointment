"""The proper-motion prediction of pm_walk_orbits.py extended to the catalogue's older rows (not additions) with a DR4 outer
orbit carrying photocentre elements (triples/dr4-older-outer-orbits.csv, house export: Orbital, OrbitalAlternative,
OrbitalPoorlyConstrained and AstroSpectroSB1 solutions with period > 10 eclipse periods). One solution per row: Orbital
first, then AstroSpectroSB1, OrbitalAlternative, OrbitalPoorlyConstrained (ties by significance); the alternative is
reported where a row has two. Same windows and hypotheses: H0 no change, H1 a line over each release's window, H2 DR4
barycentric (orbit taken out); Hbit picks H2 where DR4's astrometric_params has bit 11 (2048), H1 otherwise."""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
from pm_walk_orbits import slope, W3, W4
RANK = {'Orbital': 0, 'AstroSpectroSB1': 1, 'OrbitalAlternative': 2, 'OrbitalPoorlyConstrained': 3}
def pred(r):
    el = (r.period/365.25, r.eccentricity, r.inclination, r.arg_periastron, r.pos_ascending_node, r.semi_major_axis, 2017.5 + r.t_periastron/365.25)
    s3 = np.array(slope(W3, el)); s4 = np.array(slope(W4, el))
    return s4 - s3, -s3
def main():
    o = pd.read_csv(os.path.join(ROOT, 'reviews/duet-findings/triples/dr4-older-outer-orbits.csv'))
    o['rank'] = o.solution_type.map(RANK)
    o = o.sort_values(['row_id', 'rank', 'significance'], ascending=[True, True, False])
    cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id']]
    w = pd.read_csv(os.path.join(HERE, 'pm-walk-corrected.csv'))
    rows = []
    for rid, g in o.groupby('row_id', sort=False):
        r = g.iloc[0]
        m = cat[cat.row_id == rid].merge(w, on='gaia_dr3_source_id')
        if not len(m): continue
        m = m.iloc[0]
        ob = np.array([m.dpmra_corrected, m.dpmdec_corrected]); er = np.array([m.err_pmra_inflated, m.err_pmdec_inflated])
        if not np.all(np.isfinite(np.r_[ob, er])): continue
        h1, h2 = pred(r)
        bit11 = (int(m.dr4_astrometric_params) & 2048) > 0 if np.isfinite(m.dr4_astrometric_params) else False
        c = {k: float(np.sum(((ob - v)/er)**2)) for k, v in (('H0', 0*ob), ('H1', h1), ('H2', h2), ('H1flip', -h1), ('H2flip', -h2))}
        d = dict(row_id=rid, solution_type=r.solution_type, P_yr=round(r.period/365.25, 2), e=round(r.eccentricity, 2), a0_mas=round(r.semi_major_axis, 3),
                 significance=round(r.significance, 1), dr4_astrometric_params=m.dr4_astrometric_params, bit11=bit11, dr4_ruwe=m.dr4_ruwe,
                 dpmra=round(ob[0], 3), dpmdec=round(ob[1], 3), err=round(float(np.hypot(*er)), 3),
                 pred_H1_ra=round(h1[0], 3), pred_H1_dec=round(h1[1], 3), pred_H2_ra=round(h2[0], 3), pred_H2_dec=round(h2[1], 3))
        d.update({'chi2_' + k: round(v, 1) for k, v in c.items()})
        d['chi2_Hbit'] = d['chi2_H2'] if bit11 else d['chi2_H1']
        if len(g) > 1:
            a1, a2 = pred(g.iloc[1]); d['alt_type'] = g.iloc[1].solution_type
            d['chi2_Hbit_alt'] = round(float(np.sum(((ob - (a2 if bit11 else a1))/er)**2)), 1)
        rows.append(d)
    R = pd.DataFrame(rows).sort_values('P_yr')
    R.to_csv(os.path.join(HERE, 'pm-walk-orbits-older.csv'), index=False)
    pd.set_option('display.width', 250)
    print(f'{len(R)} older rows with a DR4 photocentre outer orbit and a DR3+DR4 proper motion (of {o.row_id.nunique()} in the export)')
    print(R.solution_type.value_counts().to_string())
    print(f'bit 11 set: {R.bit11.sum()}; astrometric_params values: {R.dr4_astrometric_params.value_counts().to_dict()}')
    def summ(S, lab):
        print(f'\n{lab} ({len(S)} rows, {2*len(S)} dof):')
        for k in ('H0', 'H1', 'H2', 'Hbit', 'H1flip', 'H2flip'):
            c = S['chi2_' + k]; print(f'  {k:6s}: total {c.sum():9.1f}, median {c.median():6.2f}, above 9.21: {(c > 9.21).sum()}')
        b, nb = S[S.bit11], S[~S.bit11]
        print(f'  bit 11 set ({len(b)}): H1 {b.chi2_H1.sum():.1f}  H2 {b.chi2_H2.sum():.1f};  clear ({len(nb)}): H1 {nb.chi2_H1.sum():.1f}  H2 {nb.chi2_H2.sum():.1f}')
        for k in ('H1', 'H2'):
            pass
        pb = np.where(S.bit11, S.pred_H2_ra, S.pred_H1_ra); pd_ = np.where(S.bit11, S.pred_H2_dec, S.pred_H1_dec)
        p = np.r_[pb, pd_]; obs = np.r_[S.dpmra, S.dpmdec]
        if len(S) > 2: print(f'  Hbit: correlation predicted/observed components {np.corrcoef(p, obs)[0, 1]:.2f}, scale observed/predicted {np.sum(p*obs)/np.sum(p*p):.2f}')
    summ(R, 'all')
    for st in ('Orbital', 'AstroSpectroSB1', 'OrbitalAlternative', 'OrbitalPoorlyConstrained'):
        S = R[R.solution_type == st]
        if len(S): summ(S, st)
    summ(R[R.P_yr > 1], 'P > 1 yr')
    big = R[np.hypot(np.where(R.bit11, R.pred_H2_ra, R.pred_H1_ra), np.where(R.bit11, R.pred_H2_dec, R.pred_H1_dec)) > 3*R.err]
    summ(big, 'predicted change > 3x error')
    alt = R.dropna(subset=['chi2_Hbit_alt'])
    print(f'\nrows with a second solution ({len(alt)}): Hbit total {alt.chi2_Hbit.sum():.1f} with the chosen, {alt.chi2_Hbit_alt.sum():.1f} with the other')
    print('\nlargest Hbit residuals:'); print(R.sort_values('chi2_Hbit', ascending=False).head(15).to_string(index=False))
    print('\nall rows:'); print(R.to_string(index=False))
if __name__ == '__main__': main()

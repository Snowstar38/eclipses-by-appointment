"""What the blended eclipsing star must be for the host rows whose TIC host cannot be the eclipsed star.

Run from the repository root:
    python3 reviews/duet-findings/circularisation/blend_budget.py
Needs numpy and pandas. Writes blend-budget.csv and blend-budget-output.txt here.

For each row in host-gaia.csv, with Earthshine's fitted primary and secondary depths and primary T14:
- light floor: each eclipse removes at most its own star's light, so the eclipsing pair gives at least D1 + D2 of
  the aperture's light (D2 only where Earthshine marks the secondary real); with the TIC contamination ratio c the
  pair's share of the target's flux is at least (D1 + D2)(1 + c), hence at most dT magnitudes fainter than the target;
- density ceiling for the larger eclipsing star: on a circular orbit T14 >= (P/pi)(R1 + R2)/a, and R_big >= (R1 + R2)/2,
  so rho_big <= (3 pi / G P^2) (2 P / (pi T14 v))^3, with v = (1 + e sin w)/sqrt(1 - e^2) the sky speed at primary
  conjunction over the circular one, from Earthshine's e cos w and e sin w (both eclipses' durations);
- density floor from the Roche lobe (q = 1): rho >= 9.19 x 3 pi / (G P^2) / 2.
Where Gaia gives a parallax (host-gaia.csv) the floor becomes an absolute T magnitude if the pair is at the host's
distance (no extinction). Magnitudes: TIC Tmag and contratio from the Fable paired-review candidate list, or T from
Gaia G and BP-RP (Stassun et al. 2019) where the list has no row.
"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
G, RHO_SUN, DAY = 6.674e-11, 1408.0, 86400.0


def main():
    out = open(os.path.join(HERE, 'blend-budget-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    e = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv').set_index('review_id')
    hs = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
    c = pd.read_csv('reviews/2026-11-24-fable-paired-review/fable-inputs/candidates.csv').drop_duplicates('tic').set_index('tic')
    g = pd.read_csv(os.path.join(HERE, 'host-gaia.csv')).set_index('review_id')
    te = pd.read_csv(os.path.join(HERE, 'duet-teff-secondaries.csv')).drop_duplicates('review_id').set_index('review_id')
    rows = []
    for rid, gr in g.iterrows():
        r = e.loc[rid]; tic = int(hs.loc[rid, 'tic'])
        tmag, cr = (c.loc[tic, 'tmag'], c.loc[tic, 'contratio']) if tic in c.index else (np.nan, np.nan)
        if tmag != tmag and rid in te.index:
            gm, br = te.loc[rid, 'g_mag'], te.loc[rid, 'bp_rp']
            tmag = gm - 0.00522555 * br ** 3 + 0.0891337 * br ** 2 - 0.633923 * br + 0.0324473
        cr = 0.0 if cr != cr else cr
        D = r.depth_fit_ppt / 1e3 + (r.sec_depth_ppt / 1e3 if r.sec_real == True else 0.0)
        f = min(D * (1 + cr), 0.999)
        dT = -2.5 * np.log10(f / (1 - f))
        P = r.P_d * DAY; base = 3 * np.pi / (G * P ** 2) / RHO_SUN
        ee = r.e_min if (r.sec_real == True and r.e_min == r.e_min) else 0.0
        v = (1 + (r.esinw if ee else 0.0)) / np.sqrt(1 - ee ** 2)
        rho_max = base * (2 * r.P_d * 24 / (np.pi * r.T14_fit_h * v)) ** 3
        rho_min = base * 9.19 / 2
        MT = tmag + dT + 5 * np.log10(gr.parallax_mas / 100) if gr.parallax_mas == gr.parallax_mas and tmag == tmag else np.nan
        rows.append(dict(review_id=rid, P_d=r.P_d, T14_h=r.T14_fit_h, D1_ppt=r.depth_fit_ppt, D2_ppt=r.sec_depth_ppt if r.sec_real == True else 0.0,
                         ecosw=r.ecosw if r.sec_real == True else np.nan, speed=round(v, 3), tmag=round(tmag, 3), contratio=round(cr, 3), pair_share_min=round(f, 4),
                         dT_max=round(dT, 2), T_pair_max=round(tmag + dT, 2) if tmag == tmag else np.nan,
                         MT_pair_max_at_host_distance=round(MT, 2) if MT == MT else np.nan,
                         rho_big_max=round(rho_max, 3), rho_roche_min=round(rho_min, 4),
                         ms_mass_min=round(rho_max ** (-1 / 1.4), 2) if rho_max < 1 else np.nan))
    x = pd.DataFrame(rows); x.to_csv(os.path.join(HERE, 'blend-budget.csv'), index=False)
    p(x.to_string(index=False))
    p('\nms_mass_min: the main-sequence mass whose mean density equals the ceiling (rho ~ M^-1.4 above 1 Msun); '
      'a larger eclipsing star of lower mass on the main sequence would be too dense for the eclipse duration.')
    out.close()


if __name__ == '__main__':
    main()

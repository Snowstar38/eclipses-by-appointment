"""Which of the deeper-secondary rows invert under one common box, and which are deeper at any width.
Run from the repository root:  python3 reviews/duet-findings/host-table/deeper_secondary_width.py
Needs deeper-secondary.csv (deeper_secondary.py) and Earthshine's 855-row fits. Writes deeper-secondary-width.csv
and deeper-secondary-width-output.txt here.

Each event is Earthshine's trapezoid (own depth and T14; the primary's T23/T14, 0.2 where blank, for both). Depth
ratios sec/prim are box means at each event's own width, in one box of the primary's T14 (errata's common-box test),
and in the table's duration_h box. 'inverts' means the primary is the deeper in the common box.
"""
import os
import numpy as np, pandas as pd
D = 'reviews/duet-findings/host-table/'


def box_mean(f, w):
    t = np.linspace(-w / 2, w / 2, 2001); a = np.abs(t)
    return np.where(a < f / 2, 1.0, np.clip((0.5 - a) / ((1 - f) / 2 + 1e-12), 0, 1)).mean()


def main():
    out = open(D + 'deeper-secondary-width-output.txt', 'w')
    def p(*a): print(*a); print(*a, file=out)
    e = pd.read_csv(D + 'earthshine-pop-results-855.csv').set_index('review_id')
    d = pd.read_csv(D + 'deeper-secondary.csv').set_index('review_id')
    rows = []
    for rid, r in d.iterrows():
        f = e.loc[rid, 'T23_over_T14']; f = 0.2 if f != f else f
        Tp, Ts, tab = r.T14_fit_h, r.sec_T14_h, e.loc[rid, 'dur_tab_h']
        own = r.sec_depth_ppt / r.depth_fit_ppt
        com = r.sec_depth_ppt * box_mean(f, Tp / Ts) / (r.depth_fit_ppt * box_mean(f, 1.0))
        tb = r.sec_depth_ppt * box_mean(f, tab / Ts) / (r.depth_fit_ppt * box_mean(f, tab / Tp))
        rows.append(dict(review_id=rid, width_ratio=round(Ts / Tp, 3), own_width=round(own, 3), common_box=round(com, 3),
                         table_box=round(tb, 3), cls='inverts' if com < 1 else 'deeper at any width'))
    x = pd.DataFrame(rows)
    x.to_csv(D + 'deeper-secondary-width.csv', index=False)
    p(x.to_string(index=False))
    for c, g in x.groupby('cls'):
        p(f'{c}: {len(g)}; median secondary/primary T14 {g.width_ratio.median():.3f} (range {g.width_ratio.min():.2f}-{g.width_ratio.max():.2f}); '
          f'same rows invert in the table-width box: {((g.table_box < 1) == (c == "inverts")).all()}')
    p("errata's per-event box measurements over 64 systems: 18 invert, 29 deeper at any width, 3 under 3 sigma, 14 where a box and a "
      "trapezoid at the same width disagree; median width ratio 0.635 (invert) and 0.996 (real); R980, R983, R1437 invert, R1755 real")
    out.close()


if __name__ == '__main__':
    main()

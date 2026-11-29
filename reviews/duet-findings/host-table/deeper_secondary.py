"""Host-table rows whose tabled secondary eclipse is the deeper one in a per-event trapezoid fit.
Run from the repository root:  python3 reviews/duet-findings/host-table/deeper_secondary.py
Inputs: reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv (the table) and
reviews/duet-findings/host-table/earthshine-pop-results-855.csv (Earthshine's trapezoid fits, which give
each event its own depth and T14).  The methods say the epoch marks the deeper eclipse; a single-width
box (the table's duration_h is about two thirds of T14) makes a long shallow eclipse beat a short deep one.
Writes deeper-secondary.csv with the proposed re-zeroed epoch and secondary phase.
"""
import numpy as np, pandas as pd
D = 'reviews/duet-findings/host-table/'
e = pd.read_csv(D + 'earthshine-pop-results-855.csv')
h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
s = e[e.sec_real == True].copy()
err = np.hypot(s.sec_depth_err_ppt.clip(lower=0.1), (s.depth_fit_ppt / s.depth_snr).clip(lower=0.1))
s['ratio'] = s.sec_depth_ppt / s.depth_fit_ppt
s['z'] = (s.sec_depth_ppt - s.depth_fit_ppt) / err
s['dur_ratio'] = s.sec_T14_h / s.T14_fit_h
print(f'rows with a real secondary in the fits: {len(s)}')
sw = s[(s.ratio > 1.05) & (s.z > 5)].copy()
rest = s[s.ratio < 0.95]
print(f'secondary deeper by > 5% and > 5 sigma: {len(sw)}')
print(f'  secondary shorter than primary: {(sw.dur_ratio < 1).mean():.2f} of these '
      f'(median sec/prim T14 {sw.dur_ratio.median():.2f}); among rows with a clearly shallower '
      f'secondary: {(rest.dur_ratio < 1).mean():.2f} (median {rest.dur_ratio.median():.2f}, n={len(rest)})')

def box_mean(f, w):
    # mean depth of a unit trapezoid (T14 = 1, flat fraction f) inside a centred box of width w (in T14 units)
    t = np.linspace(-w / 2, w / 2, 2001); a = np.abs(t)
    return np.where(a < f / 2, 1.0, np.clip((0.5 - a) / ((1 - f) / 2 + 1e-12), 0, 1)).mean()


# the table's box (dur_tab_h wide) on each event's own trapezoid; the secondary's flat fraction is taken as the primary's
sw['box_prim'] = [d * box_mean(f, w / t) for d, f, w, t in zip(sw.depth_fit_ppt, sw.T23_over_T14.fillna(0.2), sw.dur_tab_h, sw.T14_fit_h)]
sw['box_sec'] = [d * box_mean(f, w / t) for d, f, w, t in zip(sw.sec_depth_ppt, sw.T23_over_T14.fillna(0.2), sw.dur_tab_h, sw.sec_T14_h)]
print(f'  the table-width box makes the primary the deeper in {(sw.box_prim > sw.box_sec).sum()} of {len(sw)} '
      f'(box depth ratio sec/prim median {(sw.box_sec / sw.box_prim).median():.2f}, fitted {sw.ratio.median():.2f})')
sw = sw.join(h[['adopted_period_days', 'adopted_epoch_btjd', 'secondary_phase', 'secondary_depth_ppt', 'depth_ppt']], on='review_id')
sw['tab_sec_shallower'] = sw.secondary_depth_ppt < sw.depth_ppt
sw['new_epoch_btjd'] = sw.adopted_epoch_btjd + sw.sec_phase * sw.adopted_period_days
sw['new_secondary_phase'] = 1 - sw.sec_phase
print(f'  of which the table also lists the secondary as the shallower: {int(sw.tab_sec_shallower.sum())} '
      f'(secondary depth blank: {int(sw.secondary_depth_ppt.isna().sum())})')
cols = ['review_id', 'tic', 'P_d', 'depth_fit_ppt', 'T14_fit_h', 'sec_depth_ppt', 'sec_T14_h', 'sec_phase', 'ratio', 'z',
        'depth_ppt', 'secondary_depth_ppt', 'adopted_epoch_btjd', 'new_epoch_btjd', 'new_secondary_phase', 'reading']
out = sw[cols].sort_values('review_id', key=lambda c: c.str[1:].astype(int))
out.round({'ratio': 3, 'z': 1, 'new_epoch_btjd': 5, 'new_secondary_phase': 4}).to_csv(D + 'deeper-secondary.csv', index=False)
print(out.round(2).to_string(index=False))

# Rows whose period_resolution text and secondary_phase column sum to 1: the text predates the audit's
# move of the epoch to the deeper eclipse.  Earthshine's fit tells which phase holds the secondary now.
import re
print('\nrows whose text phase = 1 - column phase:')
for rid, x in h.iterrows():
    g = re.search(r'secondary at phase ([0-9.]+)', str(x.period_resolution))
    if g and pd.notna(x.secondary_phase) and abs(float(g.group(1)) + x.secondary_phase - 1) < 0.01 \
            and abs(float(g.group(1)) - x.secondary_phase) > 0.01:
        r = e.set_index('review_id').loc[rid]
        print(f'  {rid}: text {g.group(1)}, column {x.secondary_phase}; Earthshine secondary at {r.sec_phase:.4f} '
              f'(S/N {r.sec_snr:.0f}, {r.sec_depth_ppt:.1f} ppt; primary {r.depth_fit_ppt:.1f} ppt)')

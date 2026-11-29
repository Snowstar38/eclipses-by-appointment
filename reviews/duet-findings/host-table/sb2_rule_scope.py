"""The host table's double-lined rule ("SB2 (two luminous stars) means a secondary eclipse should exist, so the
twin solution 2P is preferred"): which rows carry it, and what each row's own evidence says.
Run from the repository root:  python3 reviews/duet-findings/host-table/sb2_rule_scope.py
Writes sb2-rule-scope.csv next to this script.

Evidence, in order of precedence:
  duration   twin-duration-2p.csv (equal-dip rows: can circular twins at 2P make the fitted eclipse?)
  secondary  Earthshine finds a real secondary at P (earthshine-pop-results-855.csv: sec_real, period_check 'P: ...',
             a host that fits); strong if SNR >= 15 and depth >= 2 ppt
  parity     Earthshine's alternate eclipses differ (period_check '2P: ...')
  untested   too few events, or no fit
A secondary Earthshine fits but the review sheet's fold does not show at half its expected size or more
(sheet-secondary-phase.csv) is listed apart.
"""
import os
import numpy as np
import pandas as pd

D = 'reviews/duet-findings/host-table/'
h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv')
E = pd.read_csv(D + 'earthshine-pop-results-855.csv').drop_duplicates('review_id').set_index('review_id')
td = pd.read_csv(D + 'twin-duration-2p.csv').set_index('review_id')
sp = pd.read_csv(D + 'sheet-secondary-phase.csv').set_index('review_id')     # sheet_secondary_phase.py
sp['expected'] = E.sec_depth_ppt.reindex(sp.index) / E.depth_fit_ppt.reindex(sp.index) * sp.sheet_prim_depth
sheet_against = set(sp[(sp.expected >= 0.04) & (sp.sheet_sec_depth < 0.5 * sp.expected)].index)

txt = h.fillna('').astype(str).apply(lambda r: ' | '.join(r.values), axis=1)
s = h[txt.str.contains('means a secondary eclipse should exist', regex=False)].set_index('review_id')
P, Palt = s.adopted_period_days, pd.to_numeric(s.period_alternative_days, errors='coerce')
s['adopts'] = np.where(P > Palt * 1.0001, '2P', np.where(P < Palt * 0.9999, 'P', 'no alternative'))
s['equal_dips'] = s.period_resolution.astype(str).str.contains('alternate dips equal')
e = E.reindex(s.index)


def classify(rid):
    if rid in td.index:
        return 'duration: ' + td.loc[rid, 'reading']
    r = e.loc[rid]
    if r.sec_real is True or r.sec_real == 'True':
        if str(r.period_check).startswith('P:') and r.reading not in ('no host', 'weak'):
            if rid in sheet_against:
                return 'secondary at P, not on the review sheet'
            strong = r.sec_snr >= 15 and r.sec_depth_ppt >= 2
            return 'own secondary at P' + ('' if strong else ' (weak)')
    if str(r.period_check).startswith('2P'):
        return 'parity: alternate eclipses differ'
    return 'untested'


s['evidence'] = [classify(i) for i in s.index]
s['P_d'] = P
s['sec_phase'], s['sec_depth_ppt'], s['sec_snr'] = e.sec_phase, e.sec_depth_ppt, e.sec_snr
s['duration_ratio'] = td.ratio.reindex(s.index)
s['period_check'] = e.period_check
out = s[['P_d', 'adopts', 'equal_dips', 'evidence', 'duration_ratio', 'period_check', 'sec_phase', 'sec_depth_ppt', 'sec_snr']]
out.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sb2-rule-scope.csv'))

print(f"rows carrying the rule: {len(s)} (all from the ground-survey lane: {(s.search.str.startswith('Spectroscopic binaries from ground')).sum()})")
print(f"adopted period: {s.adopts.value_counts().to_dict()}; equal-dip wording: {int(s.equal_dips.sum())}")
print("\nwhat each row's own evidence says:")
print(s.evidence.value_counts().to_string())
print("\nby period:")
print(pd.crosstab(s.evidence, pd.cut(s.P_d, [0, 5, 10, 20, 60, 1000])).to_string())
print("\nrows the rule calls 2P whose own secondary at P says otherwise (strong):")
o = out[out.evidence == 'own secondary at P'].sort_values('P_d')
print(o[['P_d', 'period_check', 'sec_phase', 'sec_depth_ppt', 'sec_snr']].round(3).to_string())
print("\nuntested rows (no duration test, no secondary, no parity):")
print(', '.join(out[out.evidence == 'untested'].sort_values('P_d').index))

tested = out[~out.evidence.isin(['untested', 'own secondary at P (weak)', 'secondary at P, not on the review sheet'])]
for lab, sel in [('below 10 d', tested.P_d < 10), ('10 d and beyond', tested.P_d >= 10)]:
    t = tested[sel]
    print(f"{lab}: {int((t.evidence == 'duration: consistent with 2P').sum())} of {len(t)} tested rows fit twins at 2P")

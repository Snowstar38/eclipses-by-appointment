"""Secondary-eclipse phases of the 16 full-frame (ffi lane) expanded-search hosts, measured from the
house's own timed secondary centres, against the candidate phase in the extraction record and the
circularisation envelope (circularisation/: below 2 d no secondary has |e cos w| > 0.031).
Run from the repository root:  python3 reviews/duet-findings/expanded-search/ffi_secondary_phase.py
phase_measured = 0.5 + median(secondary centre - primary-ephemeris midpoint) / P; |e cos w| ~ (pi/2)|phase - 0.5|."""
import json
import numpy as np, pandas as pd
X = 'reviews/2026-11-24-expanded-search/'
H = pd.read_csv(X + 'host-stars.csv'); H = H[H.lane == 'ffi']
rows = []
for _, r in H.iterrows():
    d = json.load(open(X + r.evidence)); tm = d.get('timed_photometry') or d.get('timing')
    ext = d.get('raw_apertures') or d.get('two_extractions')
    P, T0 = tm['ephem']['period_days'], tm['ephem']['epoch_btjd']
    ev = tm['events']
    t = np.array([float(e['center_btjd']) for e in ev]); ph = np.array([float(e['phase']) for e in ev])
    pri, sec = ph == 0, ph > 0
    tp = t[pri]; E = np.round((tp - T0) / P); c = np.polyfit(E, tp, 1)
    rp = tp - np.polyval(c, E)
    m = 1.4826 * np.median(np.abs(rp - np.median(rp)))
    Es = (t[sec] - c[1]) / c[0]; frac = Es - np.floor(Es)
    sp = np.median(frac); mad = 1.4826 * np.median(np.abs(frac - sp)) / np.sqrt(sec.sum())
    rows.append(dict(review_id=r.review_id, P_d=round(P, 5), n_sec=int(sec.sum()), timed_at=round(ph[sec][0], 4),
                     candidate_phase=round(ext['candidate_secondary_phase'], 4), alternation_flag=ext.get('alternation_flag'),
                     phase_measured=round(sp, 4), err=round(mad, 4), abs_ecosw=round(np.pi / 2 * abs(sp - 0.5), 4),
                     sec_depth_ppt=round(np.median([float(e['depth_ppt']) for e in ev if float(e['phase']) > 0]), 1),
                     pri_depth_ppt=round(np.median([float(e['depth_ppt']) for e in ev if float(e['phase']) == 0]), 1)))
R = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print(R.to_string(index=False))
print("\nhosts whose extraction record gives a candidate phase more than 0.05 from where their secondaries are timed:")
print(R[(R.candidate_phase - R.phase_measured).abs() > 0.05][['review_id', 'P_d', 'candidate_phase', 'phase_measured', 'err']].to_string(index=False))
R.to_csv('reviews/duet-findings/expanded-search/ffi-secondary-phase.csv', index=False)

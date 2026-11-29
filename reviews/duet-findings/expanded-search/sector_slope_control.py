"""Control for astrometric_ltte.py: within-sector timing slopes of every expanded-search FFI host
(TESS-SPOC times) against its own linear ephemeris. A clock drift in a sector would show in every
star timed there; a light-travel delay only in its own star.
Run from the repository root:  python3 reviews/duet-findings/expanded-search/sector_slope_control.py"""
import json
import numpy as np, pandas as pd
X = 'reviews/2026-11-24-expanded-search/'
H = pd.read_csv(X + 'host-stars.csv')
rows = []
for _, r in H[H.lane == 'ffi'].iterrows():
    d = json.load(open(X + r.evidence)); tm = d.get('timed_photometry') or d.get('timing')
    ev = [e for e in tm['events'] if float(e['phase']) == 0]
    t = np.array([float(e['center_btjd']) for e in ev]); s = np.array([int(e['sector'][1:]) for e in ev])
    E = np.round((t - r.epoch_btjd) / r.period_days)
    A = np.c_[np.ones_like(t), E]; keep = np.ones_like(t, bool)
    for _ in range(4):
        c, *_ = np.linalg.lstsq(A[keep], t[keep], rcond=None); res = (t - A @ c) * 86400
        mad = 1.4826 * np.median(np.abs(res[keep] - np.median(res[keep]))); keep = np.abs(res) < 5 * max(mad, 1)
    for S in sorted(set(s)):
        m = keep & (s == S)
        if m.sum() < 4: continue
        tt = t[m] - t[m].mean(); p = np.polyfit(tt, res[m], 1, cov=True)
        rows.append(dict(review_id=r.review_id, sector=S, n=int(m.sum()), slope_s_per_day=p[0][0], err=np.sqrt(p[1][0, 0])))
R = pd.DataFrame(rows); R['z'] = R.slope_s_per_day / R.err
pd.set_option('display.width', 200)
print(R.round(2).to_string(index=False))
print("\nweighted mean slope per sector over the other hosts (excluding R1842 and R1850), s/day:")
o = R[~R.review_id.isin(['R1842', 'R1850'])]
for S, g in o.groupby('sector'):
    w = 1 / g.err**2
    print(f"  s{S}: {np.sum(w * g.slope_s_per_day) / w.sum():+6.2f} +- {1 / np.sqrt(w.sum()):.2f}  ({len(g)} hosts)")

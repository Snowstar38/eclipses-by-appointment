"""Event times of the 35 expanded-search hosts (R1820-R1854) against the TESS clock model.
Run from the repository root:  python3 reviews/duet-findings/expanded-search/host_clock.py
For each host, collects the individual primary event times from its evidence file, tags each
with the product it was measured on (QLP or TESS-SPOC/SPOC), refits the linear ephemeris with
and without the corrections of timing/time_offsets.py, and compares with host-stars.csv."""
import json, os, re, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from time_offsets import correction_min, extra_err_min

D = 'reviews/2026-11-24-expanded-search/'
H = pd.read_csv(D + 'host-stars.csv')

def sec(s): return int(re.sub(r'\D', '', str(s)))

def origin_map(products):
    m = {}
    for p in products or []:
        s = sec(p.get('sector'))
        txt = ' '.join(str(p.get(k, '')) for k in ('origin', 'uri', 'url', 'filename'))
        m[s] = 'QLP' if 'qlp' in txt.lower() else ('SPOC' if re.search('spoc|tess20|_lc.fits|tp.fits', txt.lower()) else '?')
    return m

def events(r, d):
    """list of (sector, btjd, origin)"""
    lane = r.lane
    if lane == 'gaia':
        om = origin_map(d['photometry']['products'])
        ev = [(sec(e['sector']), float(e['mid_btjd'])) for e in d.get('events', []) if str(e.get('strong')) == 'True']
    elif lane == 'neighbours' and 'events' in d:
        om = origin_map(d.get('products')); ev = [(sec(e['sector']), float(e['center_btjd'])) for e in d['events']]
    elif lane == 'neighbours':
        om = {}; ev = [(sec(e['sector']), float(e['mid_btjd'])) for e in d['timing']['events'] if e.get('used')]
    elif lane == 'spoc':
        om = origin_map(d['host_archive_timing'].get('products'))
        ev = [(sec(e['sector']), float(e['mid_btjd'])) for e in d['host_archive_timing'].get('events', [])]
    elif lane == 'ffi':
        t = d.get('timed_photometry') or d.get('timing'); om = origin_map(t.get('products'))
        ev = [(sec(e['sector']), float(e['center_btjd'])) for e in t['events'] if float(e.get('phase', 0)) == 0]
    else:
        return []
    return [(s, t, om.get(s, '?')) for s, t in ev]

def fit(t, E, w=None):
    A = np.vstack([np.ones_like(E), E]).T
    W = np.ones_like(t) if w is None else w
    c, *_ = np.linalg.lstsq(A * np.sqrt(W)[:, None], t * np.sqrt(W), rcond=None)
    res = t - A @ c
    cov = np.linalg.inv((A * W[:, None]).T @ A) * (np.sum(W * res**2) / max(len(t) - 2, 1))
    return c, np.sqrt(np.diag(cov)), res

rows = []
for _, r in H.iterrows():
    d = json.load(open(D + r.evidence))
    ra = d.get('ra_deg', d.get('ra', r.ra_deg)); dec = d.get('dec_deg', d.get('dec', r.dec_deg))
    ev = events(r, d)
    if not ev:
        rows.append(dict(review_id=r.review_id, lane=r.lane, n=0, note='no individual event times in the evidence file')); continue
    s = np.array([e[0] for e in ev]); t = np.array([e[1] for e in ev]); o = np.array([e[2] for e in ev])
    P0, T0 = r.period_days, r.epoch_btjd
    E = np.round((t - T0) / P0)
    corr = correction_min(s, t, float(ra), float(dec), tic=str(r.tic), spoc=(o == 'SPOC')) / 1440.
    faulty = (o != 'SPOC') & (np.isin(s, (14, 15)) | (s >= 100))
    c0, e0, res0 = fit(t, E); c1, e1, res1 = fit(t - corr, E)
    tp = 5000.0; n = np.round((tp - c0[0]) / c0[1])
    shift_min = ((c1[0] + n * c1[1]) - (c0[0] + n * c0[1])) * 1440
    T_corr = c1[0]                              # epoch at the tabled epoch's cycle (E = 0)
    table_miss_5000 = ((T0 + n * P0) - (c1[0] + n * c1[1])) * 1440   # table ephemeris against the corrected fit, BTJD 5000
    rows.append(dict(review_id=r.review_id, lane=r.lane, n=len(t), sectors=r.sectors, origins='|'.join(sorted(set(o))),
                     T_table=T0, T_corr=round(T_corr, 6), table_miss_at_5000_min=table_miss_5000,
                     n_faulty=int(faulty.sum()), faulty_sectors='|'.join(map(str, sorted(set(s[faulty])))),
                     P_table=P0, P_fit=c0[1], P_corr=c1[1], P_err=e0[1], dP_sigma=(c1[1] - c0[1]) / e0[1] if e0[1] > 0 else np.nan,
                     rms_min=np.std(res0) * 1440, rms_corr_min=np.std(res1) * 1440,
                     max_corr_min=np.abs(corr).max() * 1440, shift_at_5000_min=shift_min,
                     table_vs_fit_P_sigma=(P0 - c0[1]) / e0[1] if e0[1] > 0 else np.nan))
R = pd.DataFrame(rows)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(R.drop(columns=['note']).round(6).to_string(index=False))
print('\nno individual event times in the evidence file (ground lane):', ', '.join(R[R.n == 0].review_id))
print('\nhosts whose tabled ephemeris misses the corrected event fit by more than 3 min at BTJD 5000 (2028 August):')
x = R[R.table_miss_at_5000_min.abs() > 3]
print(x[['review_id', 'P_table', 'P_corr', 'P_err', 'table_vs_fit_P_sigma', 'T_table', 'T_corr', 'faulty_sectors', 'table_miss_at_5000_min']].round(7).to_string(index=False))
R.to_csv('reviews/duet-findings/expanded-search/host-clock.csv', index=False)

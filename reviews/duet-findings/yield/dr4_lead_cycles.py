"""Gaia DR4's periods against the G 11.5-12 review's PLAUSIBLE leads that hold two or more eclipse-like events.
Events are the local trapezoid fits that each lead's review saved (lead-timing*.json beside its REPORT.md, with
fit_usable true). For every pair of events of like depth (ratio < 1.6) and duration (ratio < 1.4) the separation is
divided by DR4's period (Fable 5.1's table of every yield target's DR4 non-single-star row,
reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv): an integer within 3 sigma (sigma = n x DR4's period error) says the
two are one kind of eclipse n cycles apart, a half-integer on a near-circular orbit says the two kinds. Pairs of unlike
events are listed with their phase. DR3's period is shown beside. The eclipse period is the separation over n.
Run from the repository root: python3 reviews/duet-findings/yield/dr4_lead_cycles.py
Needs numpy, pandas. Reads repository files only. Writes dr4-lead-cycles.csv and dr4-lead-cycles-output.txt here."""
import os, glob, json, itertools, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
r = pd.read_csv('faint-band-review.csv', dtype={'tic': str})
p = r[r.physical_verdict == 'PLAUSIBLE'].copy(); p['tic'] = p.tic.astype(int)
g = pd.read_csv('reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv')
p = p.merge(g[['tic', 'dr3_P', 'dr3_sig', 'dr4_types', 'dr4_P', 'dr4_P_err', 'dr4_P_match']], on='tic', how='left')
rows, MANY = [], []
for x in p.itertuples():
    ev = []
    for j in sorted(glob.glob(os.path.join(os.path.dirname(x.report), '*timing*.json'))):
        for e in json.load(open(j)):
            if isinstance(e, dict) and e.get('fit_usable', True) and 'center_btjd' in e:
                ev.append((int(e['sector']), float(e['center_btjd']), float(e.get('depth_ppt', np.nan)), float(e.get('duration_d', np.nan))))
    ev = sorted(set(ev), key=lambda v: v[1])
    if len(ev) > 4: MANY.append(f'{x.sample_id} ({len(ev)} fits)'); continue   # periodic dips or systematics, not a few eclipses
    for a, b in itertools.combinations(ev, 2):
        dt = b[1] - a[1]
        if dt < 1: continue
        like = (max(a[2], b[2])/max(min(a[2], b[2]), 1e-3) < 1.6) and (max(a[3], b[3])/max(min(a[3], b[3]), 1e-3) < 1.4)
        row = dict(lead=x.sample_id, tic=x.tic, dr3_sig=round(x.dr3_sig, 1), s1=a[0], t1=round(a[1], 4), d1=round(a[2], 1), w1=round(a[3], 2),
                   s2=b[0], t2=round(b[1], 4), d2=round(b[2], 1), w2=round(b[3], 2), sep=round(dt, 4), like=like, dr4_type=x.dr4_types)
        for lab, Pp, eP in (('dr3', x.dr3_P, np.nan), ('dr4', x.dr4_P, x.dr4_P_err)):
            if not np.isfinite(Pp): continue
            c = dt/Pp; n = np.round(c); row[f'{lab}_cycles'] = round(c, 3)
            if lab == 'dr4':
                s = c*eP/Pp; row['dr4_sigma_cycles'] = round(s, 3)
                row['int_pull'] = round((c - n)/s, 1); h = np.floor(c) + 0.5; row['half_pull'] = round((c - h)/s, 1)
                row['P_ecl_if_int'] = round(dt/n, 5) if n > 0 else np.nan
        rows.append(row)
t = pd.DataFrame(rows); t.to_csv(os.path.join(HERE, 'dr4-lead-cycles.csv'), index=False)
pd.set_option('display.width', 250)
P_(f'{len(p)} PLAUSIBLE leads; {t.lead.nunique()} hold two to four saved event fits; {int(t.like.sum())} like pairs; set aside with more than four: {", ".join(MANY)}')
P_(t[t.like].drop(columns=['like']).to_string(index=False))
P_('\nunlike pairs (different depth or duration):')
P_(t[~t.like][['lead', 'tic', 'dr3_sig', 't1', 'd1', 'w1', 't2', 'd2', 'w2', 'sep', 'dr4_cycles', 'dr4_sigma_cycles', 'half_pull']].to_string(index=False))
open(os.path.join(HERE, 'dr4-lead-cycles-output.txt'), 'w').write('\n'.join(OUT) + '\n')

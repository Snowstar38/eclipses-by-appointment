"""Eclipse times in the December 19 fold review (reviews/2026-12-19-dr4-fold-review) that enter a
star's clock twice or from a mistimed full-frame sector.

1. Duplicates: the same cycle timed from QLP and again from the full-frame cube (the same exposures
   in two reductions), both with used = 1 in phot.json. For each star: events and sectors with each
   cycle counted once (the QLP time kept), the period refitted, and its error with and without the
   duplicates (errors scaled by sqrt(reduced chi2) where that exceeds 1).
2. Full-frame times against the line through the star's QLP times alone: residual, its error (QLP
   prediction and timing error in quadrature) and z; printed for eclipses longer than 12 h.
Writes ffi-pixels/fold-review-duplicates.csv and ffi-pixels/fold-review-ffi-residuals.csv.
Run from the repository root: python3 reviews/duet-findings/ffi-pixels/fold_review_events.py"""
import json, glob, os, csv, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review')

lab = {}
for fn, col in [('host-stars.csv', 'tier'), ('probable-recheck.csv', 'outcome'), ('confirmed-audit.csv', 'outcome')]:
    for r in csv.DictReader(open(f'{REV}/{fn}')):
        lab.setdefault(r['tic'], []).append(f"{fn[:-4]}:{r.get('row_id', '')}:{r.get(col, '')}")


def fit(c, t, e):
    w = 1 / e ** 2; A = np.vstack([np.ones_like(c), c]).T
    C = np.linalg.inv(A.T @ (A * w[:, None])); p = C @ (A.T @ (w * t)); r = t - A @ p
    s = max(1.0, np.sqrt((r ** 2 * w).sum() / max(len(t) - 2, 1)))
    return p, C, np.sqrt(np.diag(C)) * s, r


def arr(E):
    return (np.array([e[0] for e in E], float), np.array([e[1] for e in E]), np.array([e[2] for e in E]))


dup, res = [], []
for f in sorted(glob.glob(REV + '/stars/*/phot.json')):
    tic = f.split('/')[-2]; d = json.load(open(f)); ev = [e for e in d.get('events', []) if e[5]]
    by = collections.defaultdict(list)
    for e in ev: by[e[0]].append(e)
    pairs = [L for L in by.values() if len({e[6] for e in L}) > 1]
    if pairs:
        uq = [L[0] if len(L) == 1 else [e for e in L if e[6] == 'qlp'][0] for L in by.values()]
        p0, _, pe0, _ = fit(*arr(ev)); p1, _, pe1, r1 = fit(*arr(uq))
        gap = max(abs(([e for e in L if e[6] == 'ffi'][0][1] - [e for e in L if e[6] == 'qlp'][0][1]) * 1440) for L in pairs)
        dup.append(dict(tic=tic, rows=' | '.join(lab.get(tic, [])), events_used=len(ev), events_unique=len(uq),
                        sectors_unique=len({e[4] for e in uq}), cycles_twice=len(pairs), max_qlp_ffi_gap_min=round(gap, 1),
                        P_unique=round(p1[1], 7), eP_as_used=f'{pe0[1]:.2e}', eP_unique=f'{pe1[1]:.2e}',
                        eP_ratio=round(pe1[1] / pe0[1], 2), rms_unique_min=round(np.sqrt(np.mean(r1 ** 2)) * 1440, 1)))
    q = [e for e in ev if e[6] == 'qlp']; ff = [e for e in ev if e[6] == 'ffi']
    if len({e[0] for e in q}) >= 2 and ff:
        p, C, _, _ = fit(*arr(q))
        for e in ff:
            A = np.array([1, e[0]]); r = (e[1] - A @ p) * 1440; s = np.hypot(np.sqrt(A @ C @ A), e[2]) * 1440
            res.append(dict(tic=tic, T14_h=round(d['T14_h'], 2), P=round(d['P'], 6), sector=e[4], cycle=e[0],
                            resid_min=round(r, 1), err_min=round(s, 1), z=round(r / s, 1)))
for name, rows in (('fold-review-duplicates.csv', dup), ('fold-review-ffi-residuals.csv', res)):
    with open(os.path.join(HERE, name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f'{len(dup)} stars with cycles timed twice ({sum(r["cycles_twice"] for r in dup)} cycles); '
      f'eP ratio median {np.median([r["eP_ratio"] for r in dup]):.2f}')
for r in dup:
    if r['events_unique'] < 4 or r['max_qlp_ffi_gap_min'] > 10: print(r)
z = np.array([r['z'] for r in res])
print(f'\n{len(res)} full-frame times on {len({r["tic"] for r in res})} stars; |z| > 5: {(abs(z) > 5).sum()}')
long_ = [r for r in res if r['T14_h'] > 12]
print(f'eclipses longer than 12 h: {len(long_)} times on {len({r["tic"] for r in long_})} stars')
for r in long_:
    if abs(r['z']) > 5: print(r)
tight = [r for r in res if r['err_min'] < 1.5 and r['T14_h'] < 12]
by = collections.defaultdict(list)
for r in tight: by[r['sector']].append(r['resid_min'])
print(f'\nper-sector median residual, {len(tight)} times with error < 1.5 min (eclipses under 12 h):')
for s in sorted(by): print(f'  s{s}: {len(by[s])} times, median {np.median(by[s]):+.2f} min')

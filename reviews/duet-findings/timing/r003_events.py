"""R003 (TIC 298645930, 2.519 d): eclipse times in every TESS sector on MAST's public bucket (timing/ruwe_all_sectors.py
machinery, best product per sector), with the secondary timed at its measured phase 0.5005 (the review's secondary
fit) rather than where the sweep's box search put it. Then the primaries' sector means, scatter between adjacent
sectors, and line, parabola and circular light-travel fits to the primaries (errors from each sector's scatter).
Needs numpy, pandas, astropy. Network. Run from the repository root:
  python3 reviews/duet-findings/timing/r003_events.py > reviews/duet-findings/timing/r003-output.txt
Writes timing/r003-events.csv."""
import os, sys, io, contextlib
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R

with contextlib.redirect_stdout(io.StringIO()):
    ev, eph = R.run('R003', 298645930, 2.518978031, sec_at=0.5005, sec_min=0)
ev = ev[ev.best]
ev.to_csv('reviews/duet-findings/timing/r003-events.csv', index=False, float_format='%.7g')
print(f"R003: P {eph['P']:.7f} d; {len(ev)} times, {(ev.kind == 'pri').sum()} primaries, sectors {sorted(int(s) for s in ev.sector.unique())}")
rows = []
for (s, k), g in ev.groupby(['sector', 'kind']):
    m = np.median(g.oc_min); sd = 1.4826 * np.median(np.abs(g.oc_min - m)); g = g[np.abs(g.oc_min - m) < max(4 * sd, 3)]
    rows.append(dict(sector=s, kind=k, product=g['product'].iloc[0], n=len(g), btjd=g.btjd.mean(), oc=g.oc_min.mean(),
                     err=g.oc_min.std(ddof=1) / np.sqrt(len(g)), scatter=g.oc_min.std(ddof=1)))
sm = pd.DataFrame(rows)
print('\nsector means (min; error from the scatter of the events):')
print(sm.pivot(index='sector', columns='kind', values=['oc', 'err', 'scatter']).round(2).to_string())
p = sm[sm.kind == 'pri'].sort_values('btjd'); t = p.btjd.values; y = p.oc.values; e = np.hypot(p.err.values, 0.2)
print('\nadjacent sectors (under 60 d apart): ' + ', '.join(
    f'{int(a)}-{int(b)} {y2 - y1:+.1f} +- {np.hypot(e1, e2):.1f}' for a, b, t1, t2, y1, y2, e1, e2 in
    zip(p.sector[:-1], p.sector[1:], t[:-1], t[1:], y[:-1], y[1:], e[:-1], e[1:]) if t2 - t1 < 60))
B = np.column_stack([np.ones_like(t), (t - 2600) / 1000])
def fit(A):
    c, *_ = np.linalg.lstsq(A / e[:, None], y / e, rcond=None); return c, float(np.sum(((y - A @ c) / e) ** 2))
for name, A in (('line', B), ('parabola', np.column_stack([B, ((t - 2600) / 1000) ** 2]))):
    print(f'{name}: chi2 {fit(A)[1]:.0f} for {len(t) - A.shape[1]}')
print('circular light travel, primaries:')
for P3 in (1500, 2000, 2500, 3000, 4000, 6000):
    n = 2 * np.pi / P3; c, x2 = fit(np.column_stack([B, np.cos(n * t), np.sin(n * t)])); K = np.hypot(c[2], c[3]); a = K / (499.005 / 60)
    print(f'  P3 {P3} d: chi2 {x2:.0f} for {len(t) - 4}, semi-amplitude {K:.1f} min, mass function {a ** 3 / (P3 / 365.25) ** 2:.3f} Msun')

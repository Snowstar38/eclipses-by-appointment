"""R1493: light-travel orbit from its TESS eclipse times, against Gaia DR3's acceleration.
Eclipse times: sector means of both eclipses from triples/gaia_accel_sweep_timing.py
(triples/gaia-accel-sweep/R1493-sector-means.csv; QLP and TESS-SPOC, QLP sectors 14-15 and 100 on left out as in
timing/ruwe_all_sectors.py). The light-travel scan, the photocentre acceleration model and the main-sequence table
are those of triples/gaia_accel_ltt.py (its definitions are run from that file's text, up to its first target).
First reading, inner pair 1.15 + 0.70 Msun: Gaia G 12.857 at parallax 1.851 mas gives M_G 4.20, a star a little above
a solar mass, and the 5 ppt secondary against the 53 ppt primary needs a much cooler companion; TESS magnitude taken
as G - 0.55 (the table has none). Second reading: the eclipsing pair is 0.65 + 0.45 Msun and the G star is the
tertiary (as R972, triples). Errors scaled by the best reduced chi2. Run from the repository root (NumPy, pandas):
  python3 reviews/duet-findings/triples/r1493_ltt.py > reviews/duet-findings/triples/r1493-ltt-output.txt
"""
import math
import numpy as np, pandas as pd

src = open('reviews/duet-findings/triples/gaia_accel_ltt.py').read().split('\nrows = []\n# R623')[0]
exec(src)

sm = pd.read_csv('reviews/duet-findings/triples/gaia-accel-sweep/R1493-sector-means.csv')
sm = sm[sm.err_min > 0].sort_values('btjd')
t = sm.btjd.values; x = (t - t.mean()) / 1000; sec = (sm.kind == 'sec').values.astype(float)
y = sm.oc_min.values / 1440; s = sm.err_min.values / 1440
Bm = np.column_stack([np.ones_like(x), x, sec])
pri = sec == 0
# simple checks first: a line and a parabola through the primaries
for deg in (1, 2):
    W = 1 / s[pri] ** 2; c = np.polyfit(t[pri], y[pri], deg, w=np.sqrt(W))
    print(f'R1493 primaries: {pri.sum()} sector means over {(t.max()-t.min())/365.25:.1f} yr; polynomial degree {deg} chi2 '
          f'{np.sum(W*(y[pri]-np.polyval(c,t[pri]))**2):.0f} for {pri.sum()-deg-1} dof')
rows = run('R1493', t, s, Bm, 1.15, 0.70, True, 12.857 - 0.55, 0.9, y=y)
# second reading: the bright G star (BP-RP 0.90, M_G 4.20) is the tertiary and the eclipses come from a fainter pair
# of K/M dwarfs that it dilutes (depth cap 1 - 0.053); the 2.0-h eclipses at 2.33 d suit stars of about 0.6 Msun
print('R1493, second reading: eclipsing pair 0.65 + 0.45 Msun, the G star as the tertiary')
rows2 = run('R1493', t, s, Bm, 0.65, 0.45, True, 12.857 - 0.55, 0.95, y=y)
for r in rows2:
    r['rid'] = 'R1493 (K/M pair)'
d = pd.DataFrame(rows)
best = d.sort_values('chi2').iloc[0]
print(f"   best light-travel orbit: P3 {best.P3_d:.0f} d, e {best.e3:.2f}, periastron BTJD {best.tp_btjd:.0f}, a12 sin i {best.a12sini_au:.2f} au")
# primaries and secondaries separately, at the best orbit: do both eclipses follow the same delay?
A = np.column_stack([Bm, ltt_cols(t, best.P3_d, best.e3, best.tp_btjd)]); w = 1 / s
c = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]; res = (y - A @ c) * 1440
K = math.hypot(c[-2], c[-1]) * 1440
for nm, m in (('primaries', pri), ('secondaries', ~pri)):
    print(f'   {nm}: rms residual {np.sqrt(np.mean(res[m]**2)):.2f} min about the best orbit (median error {np.median(sm.err_min.values[m]):.2f} min)')
As = np.column_stack([np.ones(int((~pri).sum())), ltt_cols(t[~pri], best.P3_d, best.e3, best.tp_btjd) @ np.array([c[-2], c[-1]]) * 1440])
ws = 1 / sm.err_min.values[~pri]
cs = np.linalg.lstsq(As * ws[:, None], (y[~pri] * 1440 - (Bm[~pri] @ c[:3]) * 1440 + c[0]*1440) * ws, rcond=None)[0]
print(f'   secondaries alone scale the primaries\' delay curve by {cs[1]:.2f} (1 for light travel); delay semi-amplitude {K:.1f} min')
# mass function and edge-on tertiary mass over every orbit within delta chi2 < 4
dd = d[d.model == 'dark tertiary'].copy(); dd['fm'] = dd.a12sini_au ** 3 / (dd.P3_d / 365.25) ** 2
mg = np.exp(np.linspace(np.log(0.01), np.log(100), 20000)); M12 = 1.85
dd['m3min'] = np.interp(dd.fm, mg ** 3 / (M12 + mg) ** 2, mg)
for lo, hi in ((3000, 3500), (3500, 6000), (6000, 12001)):
    q = dd[(dd.P3_d >= lo) & (dd.P3_d < hi)]
    if len(q):
        print(f'   P3 {lo}-{min(hi, 12000)} d: {len(q)} orbits, e {q.e3.min():.2f}-{q.e3.max():.2f}, a12 sin i {q.a12sini_au.min():.2f}-{q.a12sini_au.max():.2f} au, '
              f'mass function {q.fm.min():.2f}-{q.fm.max():.2f} Msun, edge-on m3 >= {q.m3min.min():.2f} Msun for a {M12} Msun pair')
for _, r in d[d.model == 'dark tertiary'].sort_values('chi2').head(1).iterrows():
    fm = r.a12sini_au ** 3 / (r.P3_d / 365.25) ** 2
    print(f'   mass function a12^3 sin^3 i / P3^2 = {fm:.3f} Msun at the best orbit')
pd.concat([d, pd.DataFrame(rows2)]).groupby(['rid', 'model', 'P3_d'], sort=False).agg(n_orbits=('chi2', 'size'), best_chi2=('chi2', 'min'),
    n_match=('n_match', lambda v: int((v > 0).sum())), i_lo=('i_lo', 'min'), i_hi=('i_hi', 'max'), m3_lo=('m3_lo', 'min'),
    m3_hi=('m3_hi', 'max'), L3_lo=('L3_lo', 'min'), L3_hi=('L3_hi', 'max')).reset_index().to_csv(
    'reviews/duet-findings/triples/r1493-ltt.csv', index=False, float_format='%.4g')
# forecast: primary-eclipse O-C (against the linear ephemeris of the sector means) over every orbit within delta chi2 < 4
tf = np.array([4100.0, 4300.0, 4500.0, 4700.0]); pred = []
for _, r in d[d.model == 'dark tertiary'].iterrows():
    A = np.column_stack([Bm, ltt_cols(t, r.P3_d, r.e3, r.tp_btjd)])
    c = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]
    xf = (tf - t.mean()) / 1000
    Af = np.column_stack([np.ones_like(tf), xf, np.zeros_like(tf), ltt_cols(tf, r.P3_d, r.e3, r.tp_btjd)])
    pred.append(Af @ c * 1440)
pred = np.array(pred)
print('   forecast primary O-C (min, same zero as the sector means), range over the timing orbits: ' +
      '; '.join(f'BTJD {int(T_)} {pred[:, k].min():+.0f} to {pred[:, k].max():+.0f}' for k, T_ in enumerate(tf)))

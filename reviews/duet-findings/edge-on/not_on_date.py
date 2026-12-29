"""Eclipses that Gaia's orbit doesn't explain: every clean star of eclipsers.csv with one eclipse, or one of each kind,
set against both of its orbit's conjunctions; then TIC 387238782, whose eclipses stopped, in TESS and ZTF.

    python3 not_on_date.py        writes not-on-date.csv and not-on-date-output.txt (about 1 min)
"""
import os, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares

H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path[:0] = [H + '../long-orbits', H + 'unseen']
import qlp as Q
from common import orbits, width, clean, S

out = []


def say(x):
    out.append(x); print(x)


E = pd.read_csv(H + 'eclipsers.csv', dtype={'gaia_dr4': str}); bad = set(pd.read_csv(H + 'false-singles.csv').tic)
O = orbits().drop_duplicates('source_id').set_index('source_id'); R = []
for r in E[(E.kind != 'repeats') & ~E.tic.isin(bad)].itertuples():
    if r.gaia_dr4 not in O.index: continue
    o = O.loc[r.gaia_dr4]; P = o.period; B = []
    for c in ('conj_a_btjd', 'conj_b_btjd'):
        k = round((r.epoch_btjd - o[c]) / P); d = r.epoch_btjd - o[c] - k * P
        s = np.sqrt((k * o.period_error) ** 2 + (width(o.significance) * P) ** 2 + (.5 * o.t_periastron_error) ** 2); B.append((abs(d) / s, d, s))
    z, d, s = min(B); R.append(dict(tic=r.tic, kind=r.kind, gaia_period=P, significance=o.significance, off_days=d, error_days=s, sigmas=z))
R = pd.DataFrame(R).sort_values('sigmas', ascending=False); R.to_csv(H + 'not-on-date.csv', index=False, float_format='%.5g')
g = R[R.error_days / R.gaia_period < .06]
say('%d clean stars with one eclipse or one of each kind; %d whose date Gaia gives to 0.06 of a turn: median %.2f sigma off, over 3 sigma: %s' % (
    len(R), len(g), g.sigmas.median(), ', '.join('TIC %d (%.0f d off, %.1f sigma)' % (a.tic, a.off_days, a.sigmas) for a in g[g.sigmas > 3].itertuples())))

T, tic = [], 387238782
for t, s in ((1735.697, 15), (1770.491, 17), (1805.247, 18)):
    x, f = Q.lc(tic, s); m = abs(x - t) < .45; x, f = x[m] - t, f[m]; l = np.median(f)
    F = lambda q: (q[4] + q[5] * x + q[6] * x * x) * (1 - q[1] * np.clip((q[2] - abs(x - q[0])) / q[3], 0, 1))
    r = least_squares(lambda q: (F(q) - f) / l, [0, .11, .12, .06, l, 0, 0], x_scale=[.01] * 4 + [l * .01] * 3, loss='soft_l1', f_scale=.004)
    C = np.linalg.pinv(r.jac.T @ r.jac) * (1.48 * np.median(abs(r.fun))) ** 2; T.append(t + r.x[0])
    say('TIC %d sector %d: BTJD %.4f +- %.4f, %.1f +- %.1f%% deep, %.1f h' % (tic, s, T[-1], C[0, 0] ** .5, 100 * r.x[1] * min(1, r.x[2] / r.x[3]), 100 * C[1, 1] ** .5, 48 * r.x[2]))
P = (T[2] - T[0]) / 2; say('  spacings %.4f and %.4f d; mean %.4f' % (T[1] - T[0], T[2] - T[1], P)); L = []
for s in S:
    if s < 19 or s > 98: continue
    l = Q.lc(tic, s)
    if l is None: continue
    x, f = clean(np.asarray(l[0]), np.asarray(l[1], float), 6)
    for k in range(int((x[0] - T[2]) // P), int((x[-1] - T[2]) // P) + 1):
        m = abs(x - T[2] - k * P) < .05
        if m.sum() > 2: L.append('s%d %.2f %+.1f%%' % (s, T[2] + k * P, 100 * (np.nanmedian(f[m]) - 1)))
say('  later laps, light at the due middle: ' + ', '.join(L))
z = pd.read_csv(H + 't387238782-ztf.csv'); z['lap'] = (z.t - T[1]) / P
say('  ZTF green, %d nights BTJD %.0f to %.0f, scatter %.3f mag; nights over 0.1 mag faint: %s' % (len(z), z.t.min(), z.t.max(), 1.48 * z.dm.abs().median(),
    ', '.join('%.3f (%.2f mag, lap %+.2f)' % (a.t, a.dm, a.lap) for a in z[z.dm > .1].itertuples())))
open(H + 'not-on-date-output.txt', 'w').write('\n'.join(out) + '\n')

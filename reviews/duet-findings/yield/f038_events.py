"""F038 (TIC 369760020, PLAUSIBLE and KNOWN in the period-free review, VSX-catalogued): its two deep events and the
secondary at Gaia's other conjunction, on Gaia's 41.05-d SB1 orbit.

As tic331825104_events.py, whose functions are reused with this star's period: QLP SAP flux in 30-min bins, each
sector's P/2 harmonic fitted against a cubic away from the conjunctions and taken out, then a trapezoid (T14 up to
4.5 d, depth up to 300 ppt, ingress up to 1.5 d) on a quadratic baseline. The cycle count between the deep events is tested against its neighbours with
Gaia's period error, and the shallower event's phase against the deep ones.
Run from the repository root (network; numpy, scipy, pandas, astropy): python3 reviews/duet-findings/yield/f038_events.py
Writes f038-events-output.txt."""
import importlib.util, os
import numpy as np

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('ev', HERE + 'tic331825104_events.py'); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
ev.TIC, ev.P_G, ev.TMAX, ev.DMAX, ev.TAUMAX = 369760020, 41.049705, 4.5, 0.3, 1.5
SP = 0.007857
ev.CACHE = os.path.expanduser('~/.cache/eba-tess/tic369760020'); os.makedirs(ev.CACHE, exist_ok=True)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

SECT = {13: [('B', 1670.81)], 92: [('A', 3826.63), ('B', 3806.10)]}
res = {}
for s, evs in SECT.items():
    t, y = ev.load(s)
    y, amp = ev.deharm(t, y, [c for _, c in evs])
    P_(f's{s}: {len(t)} points, BTJD {t.min():.2f}-{t.max():.2f}, P/2 harmonic {1e3 * amp:.1f} ppt')
    for k, c in evs:
        x, er, rms, n, cover, dchi = ev.fit(t, y, c)
        cov = ''.join('1234'[i] for i in range(4) if cover[i])
        # data gap check: largest gap inside the fitted event
        w = np.abs(t - x[0]) < x[2] / 2; gaps = np.diff(np.sort(t[w])) if w.sum() > 1 else np.array([0])
        P_(f'   s{s} {k}: BTJD {x[0]:.4f} +- {er[0]:.4f}, depth {1e3 * x[1]:.1f} +- {1e3 * er[1]:.1f} ppt, T14 {24 * x[2]:.1f} +- {24 * er[2]:.1f} h, '
           f'ingress {24 * x[3]:.1f} h, rms {1e3 * rms:.2f} ppt, Delta chi2 {dchi:.0f}, contacts {cov}, {w.sum()} points in the event, '
           f'largest gap {24 * gaps.max():.1f} h')
        res[(s, k)] = (x[0], er[0])
(t1, e1), (t2, e2) = res[(13, 'B')], res[(92, 'B')]
n0 = round((t2 - t1) / ev.P_G)
for n in (n0 - 1, n0, n0 + 1):
    Pn = (t2 - t1) / n; sig = np.hypot(e1, e2) / n
    P_(f'   deep events {n} cycles apart: P {Pn:.5f} +- {sig:.5f} d, {(Pn - ev.P_G) / SP:+.1f} sigma from Gaia {ev.P_G} +- {SP}')
Pn = (t2 - t1) / n0
ph = ((res[(92, 'A')][0] - t2) / Pn) % 1
P_(f'   the sector 92 shallow event at phase {ph:.4f} of the deep ones ({(ph - 0.5) * Pn * 24:+.1f} h from half a period)')
open(HERE + 'f038-events-output.txt', 'w').write('\n'.join(OUT) + '\n')

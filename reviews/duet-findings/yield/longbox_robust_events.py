"""The long-box candidates that one outlying opposing box had vetoed (longbox_robust.py), at both conjunctions:
each conjunction, and each control window a quarter period on, fitted as one event.

As tic331825104_events.py: QLP SAP flux in 30-min bins, each sector's P/2 harmonic at Gaia's period fitted against a
cubic away from the conjunctions (+-1.5 d) and taken out, then a trapezoid (centre within +-1.5 d of the window's
centre, T14 0.4-4.5 d) on a quadratic baseline over +-max(3.5, T14max/2 + 2) d. Delta chi2 is against the baseline alone, in units of
the residual rms. Conjunction and control centres are giant_long_box.py's ('tc' in giant-long-box-events.csv;
controls = tc + P/4). A real eclipse repeats at one conjunction with one depth and duration and is absent from the
controls.
Run from the repository root (network; numpy, scipy, pandas, astropy):
    python3 reviews/duet-findings/yield/longbox_robust_events.py [TIC ...]
Writes longbox-robust-events.csv and longbox-robust-events-output.txt."""
import importlib.util, os, sys
import numpy as np, pandas as pd

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('ev', HERE + 'tic331825104_events.py'); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
ev.TMAX = 4.5   # these giants' central durations run to 102 h
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

GB = pd.read_csv(HERE + 'giant-long-box.csv').drop_duplicates('tic').set_index('tic')
EV = pd.read_csv(HERE + 'giant-long-box-events.csv').drop_duplicates()
rows = []
TICS = [int(x) for x in sys.argv[1:]] or [307018189, 236899970, 231922372, 99243741, 140539473, 453498061, 142761762]
for tic in TICS:
    P = float(GB.loc[tic, 'P']); ev.TIC = tic; ev.P_G = P
    ev.CACHE = os.path.expanduser(f'~/.cache/eba-tess/tic{tic}'); os.makedirs(ev.CACHE, exist_ok=True)
    e = EV[(EV.tic == tic) & EV.kind.isin(['A', 'B'])][['sector', 'kind', 'tc']].drop_duplicates()
    P_(f'\nTIC {tic} (Gaia P {P:.4f} d, model depth {GB.loc[tic, "model_depth"]} ppt, central duration {GB.loc[tic, "dur_h"]} h)')
    for s in sorted(e.sector.unique()):
        try: t, y = ev.load(int(s))
        except Exception as x: P_(f'   s{s}: no QLP file ({x})'); continue
        cs = e[e.sector == s]
        conj = list(cs.tc)
        # the other conjunction of the sector too, half a period from each listed one, when it falls in the sector
        kinds = list(cs.kind)
        for k, c in zip(list(kinds), list(conj)):
            for o in (c - P / 2, c + P / 2):
                if t.min() + 1 < o < t.max() - 1 and all(abs(o - q) > 1 for q in conj):
                    conj.append(o); kinds.append('B' if k == 'A' else 'A')
        y, amp = ev.deharm(t, y, conj)
        for k, c in list(zip(kinds, conj)) + [(k + 'ctl', c + P / 4) for k, c in zip(kinds, conj)]:
            if not (t.min() + 0.5 < c < t.max() - 0.5): continue
            r = ev.fit(t, y, c)
            if r is None: P_(f'   s{s} {k} at {c:.2f}: gap'); continue
            x, er, rms, n, cover, dchi = r
            cov = ''.join('1234'[i] for i in range(4) if cover[i])
            rows.append(dict(tic=tic, sector=s, kind=k, centre=c, tc=x[0], depth_ppt=1e3 * x[1], depth_err=1e3 * er[1], T14_h=24 * x[2],
                             tau_h=24 * x[3], rms_ppt=1e3 * rms, dchi2=dchi, contacts=cov, harmonic_ppt=1e3 * amp))
            P_(f'   s{s} {k:4s} window {c:.2f}: centre {x[0] - c:+.2f} d, depth {1e3 * x[1]:.1f} +- {1e3 * er[1]:.1f} ppt, T14 {24 * x[2]:.0f} h, '
               f'ingress {24 * x[3]:.0f} h, rms {1e3 * rms:.2f} ppt, Delta chi2 {dchi:.0f}, contacts {cov}')
pd.DataFrame(rows).to_csv(HERE + 'longbox-robust-events.csv', index=False, float_format='%.4f')
open(HERE + 'longbox-robust-events-output.txt', 'w').write('\n'.join(OUT) + '\n')

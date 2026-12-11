"""e cos omega of the faint giants from TESS's eclipse spacing, against Gaia DR4 (giant_tess.py's events).
For each star with TESS events seen at both conjunctions (scale above 3 sigma), the phase of B after A on the
ZTF + TESS period is the median over event pairs; e cos omega = (pi / 2)(phase - 0.5) to first order. DR4's phase of B
after A comes from its e and omega (the observed star's omega), with an error from 2,000 draws of its e and omega
errors. Also: the TESS depth scale at B over that at A, star by star (a colour error in the ZTF model would move them
apart; a normalisation error in the light curves would move them together).
Run from the repository root: python3 reviews/duet-findings/faint-giants/giant_tess_ecosw.py
Writes giant-tess-ecosw.csv and giant-tess-ecosw-output.txt here."""
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/faint-giants/'
OUT = []
def P_(s=''): print(s); OUT.append(str(s))
def ma(nu, e):
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2)); return (E - e * np.sin(E)) % (2 * np.pi)
def phase_B(e, w): return ((ma(1.5 * np.pi - w, e) - ma(np.pi / 2 - w, e)) / (2 * np.pi)) % 1

EV = pd.read_csv(HERE + 'giant-tess-events.csv'); S = pd.read_csv(HERE + 'giant-tess.csv').set_index('source_id')
T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
rows = []
for sid, g in EV.groupby('source_id'):
    ok = g[(g.scale > 3 * g.scale_err) & (g.shift_err > 0)]
    if not ((ok.kind == 'A').any() and (ok.kind == 'B').any()) or sid not in S.index or not np.isfinite(S.loc[sid, 'P_tess']): continue
    P = S.loc[sid, 'P_tess']; a = ok[ok.kind == 'A']; b = ok[ok.kind == 'B']
    ph = np.median([((tb - ta) / P) % 1 for ta in a.t_pred + a.shift_d for tb in b.t_pred + b.shift_d])
    err = np.hypot(a.shift_err.median(), b.shift_err.median()) / P
    t = T.loc[sid]; e = t.eccentricity; w = np.radians(t.arg_periastron)
    rng = np.random.default_rng(0)
    ee = np.clip(e + rng.normal(0, t.eccentricity_error if np.isfinite(t.eccentricity_error) else 0, 2000), 0, 0.95)
    ww = w + np.radians(rng.normal(0, t.arg_periastron_error if np.isfinite(t.arg_periastron_error) else 0, 2000))
    pred = phase_B(e, w); perr = np.std(((phase_B(ee, ww) - pred + 0.5) % 1) - 0.5)
    rows.append(dict(source_id=sid, P=P, e_dr4=e, e_dr4_err=t.eccentricity_error, ecosw_dr4=e * np.cos(w), phase_B=ph, phase_B_err=err,
                     phase_B_dr4=pred, phase_B_dr4_err=perr, ecosw_tess=np.pi / 2 * (ph - 0.5), ecosw_tess_err=np.pi / 2 * err,
                     scale_ratio_BA=S.loc[sid, 'B_scale'] / S.loc[sid, 'A_scale']))
d = pd.DataFrame(rows)
d['pull'] = (((d.phase_B - d.phase_B_dr4 + 0.5) % 1) - 0.5) / np.hypot(d.phase_B_err, d.phase_B_dr4_err)
P_(f'stars with TESS eclipses at both conjunctions: {len(d)}; e cos w error from TESS median {d.ecosw_tess_err.median():.4f} '
   f'against DR4\'s phase error converted, median {(np.pi / 2 * d.phase_B_dr4_err).median():.4f}')
P_(f'(TESS - DR4) phase of B / combined error: rms {np.sqrt(np.mean(d.pull ** 2)):.2f}, median |pull| {np.median(np.abs(d.pull)):.2f}, '
   f'beyond 2: {(np.abs(d.pull) > 2).sum()} (expected {0.0455 * len(d):.1f}), beyond 3: {(np.abs(d.pull) > 3).sum()}')
c = d[np.abs(d.ecosw_tess) < 0.01]
P_(f'|e cos w| < 0.01 from TESS: {len(c)} of {len(d)}; their DR4 e median {c.e_dr4.median():.3f} (16-84% {np.percentile(c.e_dr4, 16):.3f}-{np.percentile(c.e_dr4, 84):.3f}), '
   f'DR4 e over its error median {np.median(c.e_dr4 / c.e_dr4_err):.1f}')
x = d[np.abs(d.ecosw_tess) >= 0.01]
P_(f'eccentric by TESS (|e cos w| >= 0.01): {len(x)}: ' + ', '.join(f'{int(r.source_id)} ({r.ecosw_tess:+.4f} against DR4 {r.ecosw_dr4:+.3f})' for r in x.itertuples()))
r = d.scale_ratio_BA[np.isfinite(d.scale_ratio_BA)]
P_(f'TESS depth scale at B over A: median {r.median():.2f} (16-84% {np.percentile(r, 16):.2f}-{np.percentile(r, 84):.2f}, n {len(r)})')
P_(); P_(d.round(5).to_string(index=False))
d.to_csv(HERE + 'giant-tess-ecosw.csv', index=False, float_format='%.6g')
open(HERE + 'giant-tess-ecosw-output.txt', 'w').write('\n'.join(OUT) + '\n')

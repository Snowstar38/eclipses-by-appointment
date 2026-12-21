"""R3244: two-harmonic period scan of R3244's primary times: linear ephemeris + sin/cos at period Q and Q/2 (linear; the best single sinusoid is printed too),
Q from 30 to 2000 d. Source: cube (r3244-cube-times.csv, default) or qlp (r3244-model-events.csv); --drop EPOCH (0-3) leaves
one sector pair out. Run from the repository root:
  for a in cube qlp 'cube --drop 0' 'cube --drop 1' 'cube --drop 2' 'cube --drop 3'; do python3 reviews/duet-findings/triples/r3244_fourier.py $a; done > reviews/duet-findings/triples/r3244-fourier-output.txt"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
src = 'qlp' if 'qlp' in sys.argv else 'cube'
drop = int(sys.argv[sys.argv.index('--drop') + 1]) if '--drop' in sys.argv else None
if src == 'cube':
    c = pd.read_csv(os.path.join(HERE, 'r3244-cube-times.csv')); c = c[c.used == 1]; t = c.t_cube.values; err = c.err_min.values
else:
    c = pd.read_csv(os.path.join(HERE, 'r3244-model-events.csv')); c = c[c.kind == 'P']; t = c.t_mid.values; err = c.t_err_min.values
ep = np.select([c.sector < 5, c.sector < 40, c.sector < 80], [0, 1, 2], 3)
k = np.ones(len(t), bool) if drop is None else ep != drop
t = t[k]; n = c.cycle.values[k].astype(float); W = 1440 / np.hypot(err[k], 0.3)
y = t - np.polyval(np.polyfit(n, t, 1), n)
out = []
for Q in np.exp(np.linspace(np.log(30), np.log(2000), 20000)):
    ph = 2 * np.pi * (t - 2800) / Q
    X = np.column_stack([np.ones_like(t), n, np.sin(ph), np.cos(ph), np.sin(2 * ph), np.cos(2 * ph)]) * W[:, None]
    b, *_ = np.linalg.lstsq(X, y * W, rcond=None); r = y * W - X @ b
    b1, *_ = np.linalg.lstsq(X[:, :4], y * W, rcond=None); r1 = y * W - X[:, :4] @ b1
    out.append((Q, r @ r, 1440 * np.hypot(b[2], b[3]), 1440 * np.hypot(b[4], b[5]), r1 @ r1))
S = pd.DataFrame(out, columns=['Q', 'chi2', 'A_Q_min', 'A_Q2_min', 'chi2_one'])
loc = S[S.chi2 <= S.chi2.rolling(201, center=True, min_periods=1).min()].sort_values('chi2').head(5)
print(f'{src}{"" if drop is None else f" without epoch {drop}"}: {len(t)} primaries, dof {len(t) - 6}')
print(loc[['Q', 'chi2', 'A_Q_min', 'A_Q2_min']].to_string(index=False, float_format='%.2f'))
k = S.chi2_one.idxmin(); print(f'  best single sinusoid: Q {S.Q[k]:.2f} d, chi2 {S.chi2_one[k]:.2f} for {len(t) - 4}')

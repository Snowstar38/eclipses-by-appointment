"""The cool pairs that NEOWISE found hiding beside hotter stars (infrared/hidden_star.py), put to SPHEREx: is their primary eclipse deeper at longer waves here too?
One line per row: depth at 0.75-1.3 um and at 2.4-5 um over the tabled one (clocks.py's trapezoid), and the growth per e-fold of wavelength, against NEOWISE's 3.4 um over TESS.
Run from the repository root:  python3 reviews/duet-findings/spherex/hidden_pairs.py > reviews/duet-findings/spherex/hidden-pairs-output.txt   (after depths.py)"""
import os, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/'); T = pd.read_csv(C + 'targets.csv').set_index('row_id')
W = dict(R1231=2.9, R1116=2.8, R954=2.6, R948=2.4, R1238=2.3, R1549=2.1, R1087=2.0, R1128=2.0, R1286=2.0, R1251=1.8, R1717=1.8, R1081=1.8, R959=1.7, R1355=1.6, R967=1.6, R1320=1.5, R1593=1.5, R1391=1.5, R1230=1.4, R1173=1.4, R1266=1.2, R1595=1.8)
R = pd.read_parquet(C + 'ratio.parquet'); R = R[(R.neff > 2.5) & (R.sc < .12) & (R.x1.abs() < .45)].copy(); R['y'] = 1 - np.exp(R.r); R['s'] = np.maximum(R.sc, np.hypot(R.e / R.f.clip(1e-6), .01)) * np.sqrt(1 + 1 / R.neff); R['m'] = R.row_id.map(T.depth) * np.clip((.5 - R.x1.abs()) / .325, 0, 1); R = R[(R.m > 0) & (R.y.abs() < 6 * R.s + 3 * R.m)]
amp = lambda g: ((g.m * g.y / g.s ** 2).sum() / (g.m ** 2 / g.s ** 2).sum(), (g.m ** 2 / g.s ** 2).sum() ** -.5) if len(g) else (np.nan, np.nan)
O = []
for r, g in R.groupby('row_id'):
    a, b = amp(g[g.um < 1.3]), amp(g[g.um > 2.4]); q = np.log(b[0] / a[0]) if a[0] > 0 and b[0] > 0 else np.nan; O.append((r, len(g), *a, *b, q, np.hypot(a[1] / a[0], b[1] / b[0])))
z = pd.DataFrame(O, columns=['row_id', 'n', 'blue', 'blue_e', 'red', 'red_e', 'ln', 'ln_e']).set_index('row_id'); z.round(4).to_csv(D + '/two-colours.csv'); z['wise'] = pd.Series(W); h = z[z.wise.notna() & (z.ln_e < .6)]
print('hidden pairs with an eclipse caught in both halves of the spectrum:'); print(h.sort_values('wise', ascending=False).round(2).to_string()); w = 1 / h.ln_e ** 2
print(f'together: red over blue {np.exp((w * h.ln).sum() / w.sum()):.2f} (+- {w.sum() ** -.5 * 100:.0f}%), NEOWISE over TESS {np.exp((w * np.log(h.wise)).sum() / w.sum()):.2f}'); c = z[z.wise.isna() & (z.ln_e < .3)]; w = 1 / c.ln_e ** 2; print(f'{len(c)} other rows: middle {np.exp(c.ln.median()):.2f}')
c = z[(z.ln_e < .3) & (z.ln.abs() > 3.5 * z.ln_e)]; print('all rows whose depth changes with colour by 3.5 sigma:'); print(c.sort_values('ln').round(2).to_string())

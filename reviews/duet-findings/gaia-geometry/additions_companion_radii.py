"""R2/M2 of the December 19 additions' low-mass companions from additions-companion-fits.csv (fit_additions_companions.py), with the
companion-light correction and quality cuts of companion_radii.py (no TIC radius: the fitted host radius must be 0.6-1.6 Rsun instead, and b + k < 0.85, since without the TIC radius check grazing chords trade k against b).
Run: python3 additions_companion_radii.py > additions-companion-radii-output.txt"""
import os, csv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
d = list(csv.DictReader(open(os.path.join(HERE, 'additions-companion-fits.csv'))))
h, c, kB = 6.626e-34, 2.998e8, 1.381e-23
def bt(T):
    l = np.linspace(600e-9, 1000e-9, 300); return np.trapezoid(l / l**5 / (np.exp(h * c / (l * kB * T)) - 1), l)
def teff_md(m): return np.interp(m, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9], [2900, 3200, 3350, 3500, 3700, 3900, 4250, 4800, 5300])
def teff_ms(m): return float(np.interp(m, [0.6, 0.8, 1.0, 1.2, 1.4, 1.7], [3900, 4800, 5750, 6200, 6600, 7200]))
rows = []
for r in d:
    x = {k: (float(v) if k not in ('review_id', 'tic', 'tier') and v not in ('', 'None') else v) for k, v in r.items()}
    if x['contratio'] in ('', 'None'): x['contratio'] = np.nan
    k = x['k']
    for _ in range(5):
        f = k**2 * bt(teff_md(x['m2'])) / bt(teff_ms(x['m1'])); L = f / (1 + f); k = x['k'] / np.sqrt(1 - L)
    x['l2'] = L; x['k_final'] = k; x['R2'] = k * x['R1_dyn']; x['R2_over_M2'] = x['R2'] / x['m2']
    x['clean'] = (x['b'] + k < 0.85) and (x['k_err'] / x['k'] < 0.02) and (0.6 < x['R1_dyn'] < 1.6) and (0.08 < x['m2'] < 0.75) and (np.nan_to_num(x['contratio'], nan=1) < 0.2)
    rows.append(x)
C = [x for x in rows if x['clean']]
print(f"{len(rows)} fitted; {len(C)} clean (b + k < 0.85, k to 2%, fitted host radius 0.6-1.6 Rsun, M2 0.08-0.75, TIC contamination ratio < 0.2)")
print('companion light in TESS: median %.3f, max %.3f' % (np.median([x['l2'] for x in C]), max(x['l2'] for x in C)))
bins = [0.08, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75]
for lo, hi in zip(bins[:-1], bins[1:]):
    s = np.array([x['R2_over_M2'] for x in C if lo <= x['m2'] < hi])
    if len(s): print(f'M2 {lo:.2f}-{hi:.2f}: n={len(s):3d} median R2/M2 {np.median(s):.3f} (16-84% {np.percentile(s,16):.3f}-{np.percentile(s,84):.3f}), sem {1.2533*s.std()/np.sqrt(len(s)):.3f}')
s = np.array([x['R2_over_M2'] for x in C])
bs = [np.median(np.random.default_rng(i).choice(s, len(s))) for i in range(2000)]
print(f'all clean: median R2/M2 = {np.median(s):.3f} (95% {np.percentile(bs,2.5):.3f}-{np.percentile(bs,97.5):.3f}; 16-84% of rows {np.percentile(s,16):.3f}-{np.percentile(s,84):.3f})')
for lab, m in (('confirmed', 'confirmed'), ('probable', 'probable')):
    ss = np.array([x['R2_over_M2'] for x in C if x['tier'] == m]); print(f'  {lab}: n={len(ss)} median {np.median(ss):.3f}')
print('clean rows with R2/M2 > 1.6 or < 0.6:')
for x in sorted(C, key=lambda x: x['R2_over_M2']):
    if x['R2_over_M2'] > 1.6 or x['R2_over_M2'] < 0.6:
        print(f"  {x['review_id']} ({x['tier']}) TIC {x['tic']} P {x['P']:.3f} M2 {x['m2']:.3f} R2 {x['R2']:.3f} R2/M2 {x['R2_over_M2']:.2f} b {x['b']:.2f} k {x['k_final']:.3f} R1 {x['R1_dyn']:.2f} contratio {x['contratio']:.2f}")
print('lowest-mass clean companions:')
for x in sorted(C, key=lambda x: x['m2'])[:8]:
    print(f"  {x['review_id']} ({x['tier']}) TIC {x['tic']} P {x['P']:.3f} M2 {x['m2']:.3f} R2 {x['R2']:.3f} ({x['R2_over_M2']:.2f}) R1 {x['R1_dyn']:.2f} b {x['b']:.2f}")

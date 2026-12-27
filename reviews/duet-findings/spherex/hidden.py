"""Spectra of the red dwarfs that eclipse, from what vanishes when each goes behind its star.
Rows, sizes, masses and second-eclipse phases are those of masses/companions (the 356 clean ones; geometry of infrared/companion_glow.py).  In every image inside a second eclipse the missing share of the light, times the star's light at that colour and the
distance squared, is the hidden star's own absolute light; it is set against a single red dwarf of the same mass (library.npz, with Mann et al.'s 2019 mass-luminosity law for the 2.0-2.3 um magnitude).
Run from the repository root:  python3 reviews/duet-findings/spherex/hidden.py   (after survey.py, depths.py, library.py; writes hidden.csv, one line an image, hidden-stars.csv, one a star, hidden-spectrum.csv)"""
import os, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/'); sys.path.insert(0, D + '/../infrared'); import companion_glow as G
A = [-0.642, -0.208, -8.43e-4, 7.87e-3, 1.42e-4, -2.13e-4]      # Mann et al. 2019, log10 M = sum a_i (MK - 7.5)^i


def mk_of(M):
    g = np.arange(4., 11.5, .01); m = 10 ** sum(a * (g - 7.5) ** i for i, a in enumerate(A)); return np.interp(-np.asarray(M), -m, g)


L = np.load(D + '/library.npz')


def single(mk, um):
    """light at 10 pc (mJy) of a single star of that magnitude at each colour"""
    k, g, T = L['mk'], np.log(L['grid']), L['loglight']; mk = np.clip(mk, k[0], k[-1]); i = np.clip(((mk - k[0]) / .1).astype(int), 0, len(k) - 2); f = (mk - k[i]) / .1; u = np.log(um); j = np.clip(np.searchsorted(g, u) - 1, 0, len(g) - 2); h = (u - g[j]) / (g[j + 1] - g[j])
    return np.exp((1 - f) * ((1 - h) * T[i, j] + h * T[i, j + 1]) + f * ((1 - h) * T[i + 1, j] + h * T[i + 1, j + 1]))


def images():
    c = G.rows(); R = pd.read_parquet(C + 'ratio.parquet'); R = R[R.row_id.isin(c.index) & (R.neff > 2.5) & (R.sc < .08)]; O = []
    for r, g in R.groupby('row_id'):
        x = c.loc[r]; p, s, ph, p2 = G.shapes(x, g.t.values); k = (s > .5) & (p < .001); O.append(g[k].assign(cover=s[k], M2=x.M2, k=x.k, plx=x.parallax, P=x.P, e_use=x.e_use, ruwe=x.ruwe, sn=x.sn, off=((ph - p2 + .5) % 1 - .5)[k] * x.P * 24 / x.T14_h))
    d = pd.concat(O); d['mk'] = mk_of(d.M2.values); sc = np.maximum(d.sc, np.hypot(d.e / d.f.clip(1e-6), .01)); d['miss'] = (1 - np.exp(d.r)) / d.cover; d['err'] = sc * np.sqrt(1 + 1 / d.neff) / d.cover; F = np.exp(d.lp) * (100 / d.plx) ** 2 / 100
    F = np.exp(d.lp) * (10 / d.plx) ** 2 * 100 / 100; d['F2'] = d.miss * np.exp(d.lp) * (1000 / d.plx / 10) ** 2; d['F2e'] = d.err * np.exp(d.lp) * (1000 / d.plx / 10) ** 2; d['S'] = single(d.mk.values, d.um.values); d['want'] = d.S / (np.exp(d.lp) * (1000 / d.plx / 10) ** 2)
    return d


if __name__ == '__main__':
    d = images(); d['z'] = (d.miss - d.want) / d.err; print(len(d), 'images inside second eclipses of', d.row_id.nunique(), 'rows'); d = d[d.z.abs() < 6]
    a = lambda g: pd.Series(dict(n=len(g), ratio=(g.miss * g.want / g.err ** 2).sum() / (g.want ** 2 / g.err ** 2).sum(), e=(g.want ** 2 / g.err ** 2).sum() ** -.5, chi=(((g.miss - g.want) / g.err) ** 2).mean()))
    print('all together', a(d).round(3).to_dict()); print(d.groupby('det').apply(a).round(3).to_string()); print(d.groupby(pd.cut(d.M2, [0, .2, .3, .4, .5, .6, .8])).apply(a).round(3).to_string())
    s = d.groupby('row_id').apply(a).join(d.groupby('row_id')[['M2', 'mk', 'P', 'ruwe', 'e_use', 'sn', 'k']].first()); s['dmag'] = -2.5 * np.log10(s.ratio.clip(1e-3)); s.round(4).to_csv(D + '/hidden-stars.csv'); g = s[s.e < .1]; print(len(g), 'stars to 10%: median mag offset', round(g.dmag.median(), 3), 'scatter', round(1.4826 * np.median(np.abs(g.dmag - g.dmag.median())), 3)); print(g.sort_values('ratio').round(3).to_string())
    d.assign(miss=d.miss.round(5), err=d.err.round(5), want=d.want.round(5), um=d.um.round(4), t=d.t.round(4))[['row_id', 't', 'um', 'det', 'cover', 'miss', 'err', 'want', 'M2']].round(5).to_csv(D + '/hidden.csv', index=False)

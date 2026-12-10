"""R1446 (TIC 247095352, P 25.176123 d): is there a secondary eclipse where Gaia DR4 puts it?

DR4's SB1 (e 0.370 +- 0.014, w 158.4 +- 3.3 deg, P within 1e-5 of the eclipse period) puts the
secondary at phase 0.2835 (0.7165 if Gaia's star is the one eclipsed at secondary). QLP raw SAP
flux, every sector to 98, quality 0; each event within 1 d of its centre is divided by a straight
line through its points more than 0.5 d out. The primary is fitted with a trapezoid; at a trial
phase a fixed shape (the primary's, its length scaled by DR4's (1 + e sin w)/(1 - e sin w) where
stated) is fitted for depth, centre free within 0.1 d, errors by resampling whole events. The same
fixed-shape fit at 121 phases sets the scale of the light curve's own day-long wiggles.

usage: python3 r1446_secondary.py [repo-root=.]   (NumPy, SciPy; QLP from the public bucket)
"""
import importlib.util, os, sys
import numpy as np
from scipy.optimize import least_squares

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('q', os.path.join(here, '..', 'ffi-pixels', 'qlp_lc.py'))
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
TIC, P = 247095352, 25.176123

T, F = [], []
for s, p in q.sectors(TIC):
    d = q.read(p, cols=('TIME', 'SAP_FLUX', 'QUALITY'))
    ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    if ok.sum() < 100: continue
    T.append(d['TIME'][ok]); F.append(d['SAP_FLUX'][ok] / np.median(d['SAP_FLUX'][ok]))
t, f = np.concatenate(T), np.concatenate(F)

# primary centre: deepest point of a 1.5-d running-median-flattened fold
fl = f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t])
nb = 1000; idx = ((t / P) % 1 * nb).astype(int)
med = np.array([np.median(fl[idx == i]) if (idx == i).sum() > 3 else np.nan for i in range(nb)])
T0 = (np.nanargmin(med) + 0.5) / nb * P


def trap(dt, d, Tw, fr):
    a = np.abs(dt); h = Tw / 2; h2 = fr * h
    return 1 - d * np.clip((h - a) / max(h - h2, 1e-6), 0, 1)


def events(c0, inner=0.5, win=1.0):
    dt = (((t - T0) / P - c0 + 0.5) % 1 - 0.5) * P; cyc = np.round((t - T0) / P - c0); m = np.abs(dt) < max(win, 2 * inner)
    TT, FF, CC = [], [], []
    for n in np.unique(cyc[m]):
        a = m & (cyc == n); o = a & (np.abs(dt) > inner)
        if (o & (dt < 0)).sum() < 10 or (o & (dt > 0)).sum() < 10 or (a & (np.abs(dt) < inner / 2)).sum() < 5: continue
        pf = np.polyfit(dt[o], f[o], 1); TT.append(dt[a]); FF.append(f[a] / np.polyval(pf, dt[a])); CC.append(np.full(a.sum(), n))
    return np.concatenate(TT), np.concatenate(FF), np.concatenate(CC)


tt, ff, cc = events(0.0)
sig = 1.4826 * np.median(np.abs(ff - np.median(ff)))
p1 = min((least_squares(lambda p: (ff - trap(tt - p[3], p[0], p[1], p[2])) / sig, [0.03, 0.37, fr, 0],
                        bounds=([0, 0.1, 0, -0.2], [0.1, 1.0, 0.95, 0.2]), loss='soft_l1', f_scale=2) for fr in (0, .3, .6)),
         key=lambda r: r.cost).x
print(f'primary: depth {1e3 * p1[0]:.1f} ppt, T14 {24 * p1[1]:.2f} h, flat fraction {p1[2]:.2f}, {np.unique(cc).size} events')


def fixed(c, Tw):
    tt, ff, cc = events(c, inner=max(0.5, 0.75 * Tw))
    def go(sel):
        best = None
        for t0 in np.linspace(-0.1, 0.1, 21):
            mod = 1 - trap(tt[sel] - t0, 1, Tw, p1[2]); d = np.sum((1 - ff[sel]) * mod) / np.sum(mod * mod)
            ch = np.sum(((1 - ff[sel]) - d * mod) ** 2)
            if best is None or ch < best[0]: best = (ch, d)
        return best[1]
    d = go(np.arange(tt.size)); U = np.unique(cc); rng = np.random.default_rng(1)
    bs = [go(np.concatenate([np.where(cc == u)[0] for u in rng.choice(U, U.size)])) for _ in range(300)]
    return d, float(np.std(bs)), U.size


esw = 0.370 * np.sin(np.radians(158.36))
for c, Tw, lab in ((0.2835, p1[1] * (1 + esw) / (1 - esw), 'DR4, as published'), (0.7165, p1[1] * (1 - esw) / (1 + esw), 'DR4, w + 180'),
                   (0.8703, p1[1], 'DR4 join sec_phase'), (0.5, p1[1], 'half period')):
    d, sd, n = fixed(c, Tw)
    print(f'{lab:20s} phase {c:.4f}, T14 {24 * Tw:4.1f} h: depth {1e3 * d:+.1f} +- {1e3 * sd:.1f} ppt ({n} events)')
Z = np.array([(c, *fixed(c, p1[1])[:2]) for c in np.arange(0.03, 0.97, 0.0078)])
z = Z[:, 1] / Z[:, 2]
print(f'scan, primary shape at {len(Z)} phases: |z| > 3 at {(np.abs(z) > 3).sum()}, depth > 3 ppt at {(Z[:, 1] > 0.003).sum()}; '
      f'deepest {1e3 * Z[:, 1].max():.1f} ppt at {Z[np.argmax(Z[:, 1]), 0]:.3f}')

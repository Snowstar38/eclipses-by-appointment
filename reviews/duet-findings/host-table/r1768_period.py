"""R1768 (TIC 260689132): the eclipses repeat every 21.78 d, as a deep short eclipse and a shallower long one at
phase 0.84; the tabled 12.623433 d (and its 25.25-d alternative) fit neither.
Run from the repository root:  python3 reviews/duet-findings/host-table/r1768_period.py
Print goes to r1768-period-output.txt and the eclipse fits to r1768-events.csv next to this script.

Data: QLP light curves of every sector on MAST's public AWS bucket (19, 59, 73, 86), via timing/ruwe_all_sectors.py.
Each eclipse: trapezoid (centre, depth, T14, T23/T14) on a grid against a straight-line baseline outside +-0.35 d.
Then e cos w and e sin w from the secondary's phase and the duration ratio for an edge-on orbit, solved exactly on a
Keplerian orbit (equal impact parameters assumed, so e sin w is indicative). Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
HERE = os.path.dirname(os.path.abspath(__file__))
TIC, P_TAB, T0_TAB = 260689132, 12.623433, 3289.13834

T, F, S = [], [], []
for k in keys(TIC):
    d = load(k, raw=True)
    if d is None: continue
    T.append(d[0]); F.append(d[1]); S.append(np.full(len(d[0]), sector(k)))
t, f, s = map(np.concatenate, (T, F, S))
y = np.empty_like(f)
for sec in set(s):
    m = s == sec
    y[m] = f[m] / np.array([np.median(f[m][np.abs(t[m] - x) < 0.75]) for x in t[m]]) - 1
print(f"R1768 TIC {TIC}: QLP sectors {sorted(set(s))}, {len(t)} points")
for sec in sorted(set(s)):
    tt = t[s == sec]; g = np.where(np.diff(tt) > 0.3)[0]
    print(f"  s{sec}: {tt.min():.2f}-{tt.max():.2f}, gaps " + ", ".join(f"{tt[i]:.2f}-{tt[i + 1]:.2f}" for i in g))

low = np.where(y < -0.1)[0]
grp = np.split(low, np.where(np.diff(low) > 3)[0] + 1)
cands = [t[g][np.argmin(y[g])] for g in grp if len(g) >= 3]


def fit(c):
    m = np.abs(t - c) < 0.7; tt, ff = t[m], f[m]
    out = np.abs(tt - c) > 0.35
    cc = np.polyfit(tt[out] - c, ff[out], 1); yy = ff / np.polyval(cc, tt - c) - 1
    sig = np.std(yy[out]); best = (np.inf,)
    for tc in c + np.arange(-0.05, 0.05, 0.0005):
        for T14 in np.arange(0.1, 0.55, 0.004):
            for f23 in (0.0, 0.2, 0.4, 0.6):
                x = np.abs(tt - tc); h14, h23 = T14 / 2, f23 * T14 / 2
                sh = -np.where(x <= h23, 1, np.where(x >= h14, 0, (h14 - x) / max(h14 - h23, 1e-6)))
                d = np.sum(sh * yy) / np.sum(sh * sh); chi = np.sum((yy - d * sh) ** 2)
                if chi < best[0]: best = (chi, tc, d, T14, f23)
    return dict(sector=int(s[np.argmin(np.abs(t - c))]), tc=round(best[1], 4), depth_ppt=round(best[2] * 1e3, 1),
                T14_h=round(best[3] * 24, 2), T23_over_T14=best[4], n=int(m.sum()), rms_ppt=round(sig * 1e3, 1))


ev = pd.DataFrame([fit(c) for c in cands])
ev['kind'] = np.where(ev.depth_ppt > 330, 'deep', 'shallow')
print("\nEvery eclipse deeper than 10% (trapezoid fits):")
print(ev.to_string(index=False))
ev.to_csv(os.path.join(HERE, 'r1768-events.csv'), index=False)

dp = ev[ev.kind == 'deep'].tc.values
n = np.round((dp - dp[0]) / 21.78)
P, t0 = np.polyfit(n, dp, 1)
print(f"\nDeep eclipses: cycle numbers {n.astype(int).tolist()}, P = {P:.5f} d, T0 = {t0:.4f} BTJD, "
      f"residuals {np.round((dp - (t0 + P * n)) * 1440, 1).tolist()} min")
sh = ev[ev.kind == 'shallow'].tc.values
phs = ((sh - t0) / P) % 1
print(f"Shallow eclipses at phase {np.round(phs, 4).tolist()}; duration ratio shallow/deep "
      f"{ev[ev.kind == 'shallow'].T14_h.mean() / ev[ev.kind == 'deep'].T14_h.mean():.2f}")

print("\nAliases (every predicted deep or shallow eclipse that falls on data, and the mean dip there):")
for lab, PP in (('P = 21.782', P), ('P/2 = 10.891', P / 2), ('tabled 12.623433', P_TAB), ('tabled 2P = 25.246867', 2 * P_TAB)):
    ref = (t0, t0 + phs.mean() * P) if lab.startswith('P =') or lab.startswith('P/2') else (T0_TAB,)
    hits, miss = 0, 0
    for r0 in ref:
        for k in range(int(np.floor((t.min() - r0) / PP)), int(np.ceil((t.max() - r0) / PP)) + 1):
            tc = r0 + k * PP
            core = np.abs(t - tc) < 0.04
            if core.sum() < 3: continue
            if -np.mean(y[core]) > 0.1: hits += 1
            else: miss += 1
    print(f"  {lab:24s}: {hits} covered predictions with an eclipse, {miss} covered with none")


def kepler_conj(e, w):
    """phase from primary to secondary conjunction and the ratio of the conjunction speeds (edge-on)"""
    fp, fs = np.pi / 2 - w, 3 * np.pi / 2 - w
    def M(fv):
        E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(fv / 2)); return E - e * np.sin(E)
    dph = ((M(fs) - M(fp)) / (2 * np.pi)) % 1
    ratio = (1 + e * np.sin(w)) / (1 - e * np.sin(w))     # T_sec/T_prim = r_sec/r_prim = v_prim/v_sec (edge-on)
    return dph, ratio


target_ph, target_r = phs.mean(), ev[ev.kind == 'shallow'].T14_h.mean() / ev[ev.kind == 'deep'].T14_h.mean()
best = (np.inf,)
for e in np.arange(0, 0.95, 0.002):
    for w in np.radians(np.arange(0, 360, 0.5)):
        dph, r = kepler_conj(e, w)
        c = ((dph - target_ph) / 0.002) ** 2 + ((r - target_r) / 0.1) ** 2
        if c < best[0]: best = (c, e, w, dph, r)
_, e, w, dph, r = best
print(f"\nEdge-on Keplerian solution for the deep eclipse as primary: e = {e:.3f}, w = {np.degrees(w):.1f} deg "
      f"(e cos w = {e * np.cos(w):+.3f}, e sin w = {e * np.sin(w):+.3f}); gives phase {dph:.4f}, duration ratio {r:.2f}")
print(f"e cos w from the phase alone, first order: {(target_ph - 0.5) * np.pi / 2:+.3f}")

"""Expanded-search hosts with a Gaia DR3 astrometric ('Orbital') solution far longer than the eclipse
period: does the eclipse timing show that orbit's light-travel wobble?
Run from the repository root:  python3 reviews/duet-findings/expanded-search/astrometric_ltte.py R1842
(R1842 = TIC 240075581, 0.366 d, Gaia 281.1 d; R1850 = TIC 360951739, 1.313 d, Gaia 910.1 d.)
Event times are TESS-SPOC (barycentric in every sector; timing/time_offsets.py). Primary and
secondary centres share one period, with a phase offset for the secondaries. Timing errors come
from the scatter within each sector and eclipse kind (4-sigma clipping). A light-travel delay moves
primaries and secondaries together; starspots on a close pair move them in opposite directions."""
import json
import numpy as np
import sys
import pandas as pd
X = 'reviews/2026-11-24-expanded-search/'
row = pd.read_csv(X + 'host-stars.csv').set_index('review_id').loc[sys.argv[1] if len(sys.argv) > 1 else 'R1842']
d = json.load(open(X + row.evidence))
orb = [o for o in d['catalogues']['gaia_and_project_checks']['nss_two_body_orbit'] if o['nss_solution_type'] == 'Orbital'][0]
assert str(orb['source_id']) == str(row.gaia_dr3)
print(f"{row.name} TIC {row.tic}: eclipse period {row.period_days:.6f} d; Gaia DR3 {orb['nss_solution_type']} solution at {orb['period']:.1f} d on the same source")
ev = d['timing']['events']; eph = d['timing']['ephem']
P0, T0 = eph['period_days'], eph['epoch_btjd']
t = np.array([float(e['center_btjd']) for e in ev]); ph = np.array([float(e['phase']) for e in ev])
g = (ph > 0).astype(int)                      # 0 primary, 1 secondary
s = np.array([int(e['sector'][1:]) for e in ev])
E = np.round((t - T0) / P0 - ph) + ph
POUT = float(orb['period'])
DAY = 86400.

def design(extra):
    cols = [np.ones_like(t), E, g.astype(float)]
    if extra == 'ltte':
        w = 2 * np.pi * t / POUT; cols += [np.sin(w), np.cos(w)]
    if extra == 'sector':
        cols += [(s == S).astype(float) for S in sorted(set(s))[1:]]
    return np.vstack(cols).T

def wfit(A, keep, w):
    Aw = A[keep] * np.sqrt(w[keep])[:, None]
    c, *_ = np.linalg.lstsq(Aw, t[keep] * np.sqrt(w[keep]), rcond=None)
    res = t - A @ c
    return c, np.linalg.inv(Aw.T @ Aw), np.sum(w[keep] * res[keep]**2), res

A = design(None); keep = np.ones_like(t, bool)
for _ in range(5):
    c, *_ = np.linalg.lstsq(A[keep], t[keep], rcond=None); res = t - A @ c
    sig = np.zeros_like(t)
    for S in set(s):
        for k in (0, 1):
            m = (s == S) & (g == k); mk = m & keep
            sig[m] = 1.4826 * np.median(np.abs(res[mk] - np.median(res[mk])))
    keep = np.abs(res - np.median(res[keep])) < 4 * sig
w = 1 / sig**2
n = keep.sum()
print(f"events {len(t)} ({(g == 0).sum()} primaries, {(g == 1).sum()} secondaries), kept {n}; median per-event error {np.median(sig) * DAY:.0f} s; "
      f"span BTJD {t.min():.0f}-{t.max():.0f} ({(t.max() - t.min()) / POUT:.2f} of the 281-d orbit)")
c0, _, chi0, res0 = wfit(design(None), keep, w)
c1, cov1, chi1, _ = wfit(design('ltte'), keep, w)
cs, _, chis, _ = wfit(design('sector'), keep, w)
amp = np.hypot(c1[3], c1[4]) * DAY
print(f"linear ephemeris: P = {c0[1]:.8f} d, chi2 {chi0:.0f} for {n - 3} dof")
print(f"plus a Gaia-period light-travel term: amplitude {amp:.0f} s, chi2 {chi1:.0f} for {n - 5} dof")
print(f"plus a free offset per sector instead (3 parameters): chi2 {chis:.0f} for {n - 6} dof")
print("\nmean residual from the linear fit per sector (s):  primaries   secondaries   half-sum (common)   half-difference (opposite)")
for S in sorted(set(s)):
    m = [keep & (s == S) & (g == k) for k in (0, 1)]
    mu = [np.average(res0[x], weights=w[x]) * DAY for x in m]; er = [1 / np.sqrt(w[x].sum()) * DAY for x in m]
    hs, hd = (mu[0] + mu[1]) / 2, (mu[0] - mu[1]) / 2; eh = np.hypot(*er) / 2
    print(f"  s{S} (orbit phase {(np.mean(t[m[0]]) / POUT) % 1:.2f}):  {mu[0]:+6.1f} +- {er[0]:4.1f}   {mu[1]:+6.1f} +- {er[1]:4.1f}"
          f"   {hs:+6.1f} +- {eh:4.1f}   {hd:+6.1f} +- {eh:4.1f}")
print("\nwithin each sector, primary against secondary residuals of neighbouring events (same cycle):")
for S in sorted(set(s)):
    m = keep & (s == S)
    cyc = np.floor(E[m] + 1e-9); rp = {}; rs = {}
    for cc, rr, gg in zip(cyc, res0[m], g[m]):
        (rp if gg == 0 else rs)[cc] = rr
    k = sorted(set(rp) & set(rs))
    if len(k) > 5:
        a = np.array([rp[x] for x in k]); b = np.array([rs[x] for x in k])
        print(f"  s{S}: {len(k)} pairs, correlation {np.corrcoef(a, b)[0, 1]:+.2f}")
print("\nlight-travel amplitude a tertiary would give at Gaia's period (edge-on, s):")
for Mb in (1.0, 1.5, 2.0):
    row = []
    for m3 in (0.1, 0.3, 0.6, 1.0):
        a = ((Mb + m3) * (POUT / 365.25)**2)**(1 / 3); row.append(f"m3 {m3}: {a * m3 / (Mb + m3) * 499.0:.0f}")
    print(f"  binary {Mb} Msun: " + ', '.join(row))

A1 = design('ltte'); model = A1 @ c1 - design(None) @ np.r_[c1[:3]]
print("\nresiduals from the light-travel fit's own linear part, in 4-day bins (s): data, light-travel model, data - model")
lin = t - design(None) @ c1[:3]
for S in sorted(set(s)):
    m = keep & (s == S); tt = t[m]
    for lo in np.arange(tt.min(), tt.max(), 4.0):
        b = m & (t >= lo) & (t < lo + 4)
        if b.sum() >= 4:
            dm = np.average(lin[b], weights=w[b]) * DAY; mm = np.mean(model[b]) * DAY; e = 1 / np.sqrt(w[b].sum()) * DAY
            print(f"  s{S} BTJD {np.mean(t[b]):7.1f}  n {b.sum():3d}   {dm:+6.1f} +- {e:4.1f}   {mm:+6.1f}   {dm - mm:+6.1f}")
# free outer period: scan
print("\nscan of the outer period (circular light-travel term, chi2):")
best = None
for Pt in [60, 100, 150, 200, 250, POUT, 300, 400, 500, 700, 1000, 1500, 2000]:
    wv = 2 * np.pi * t / Pt; A = np.c_[design(None), np.sin(wv), np.cos(wv)]
    cc, _, ch, _ = wfit(A, keep, w)
    print(f"  {Pt:7.1f} d: chi2 {ch:6.0f}, amplitude {np.hypot(cc[3], cc[4]) * DAY:5.0f} s")

# a period change instead (parabola), same number of extra parameters minus one
cq, _, chq, _ = wfit(np.c_[design(None), E**2], keep, w)
print(f"\nparabola (steady period change) instead: chi2 {chq:.0f} for {n - 4} dof")
# fine scan with errors rescaled so the best fit has reduced chi2 1
grid = np.arange(60, 3000, 1.0); ch = []
for Pt in grid:
    wv = 2 * np.pi * t / Pt; cc, _, x, _ = wfit(np.c_[design(None), np.sin(wv), np.cos(wv)], keep, w); ch.append(x)
ch = np.array(ch); k = ch.min() / (n - 5); d2 = (ch - ch.min()) / k
ok = grid[d2 < 4]
print(f"fine scan: best outer period {grid[ch.argmin()]:.0f} d; with errors scaled by sqrt({k:.2f}), "
      f"periods within delta chi2 4: {ok.min():.0f}-{ok.max():.0f} d in {len(np.split(ok, np.where(np.diff(ok) > 1)[0] + 1))} ranges: "
      + ', '.join(f'{r.min():.0f}-{r.max():.0f}' for r in np.split(ok, np.where(np.diff(ok) > 1)[0] + 1)))
print(f"  Gaia's period: delta chi2 {np.interp(POUT, grid, d2):.1f}")
# mass function of the tertiary from the light-travel amplitude
asini = amp / 499.005                         # AU
f = asini**3 / (POUT / 365.25)**2
print(f"\nlight-travel a sin i = {asini:.3f} AU; tertiary mass function {f:.3f} Msun")
for Mb in (1.0, 1.5, 2.0):
    m = np.linspace(0.01, 5, 50000); m3 = m[np.argmin(np.abs(m**3 / (Mb + m)**2 - f))]
    print(f"  binary {Mb} Msun: minimum tertiary mass {m3:.2f} Msun")

print("\nleave one sector out (fine scan of the outer period, errors rescaled as above):")
for S in sorted(set(s)):
    kk = keep & (s != S); nn = kk.sum(); ch2 = []
    for Pt in grid:
        wv = 2 * np.pi * t / Pt
        A = np.c_[np.ones_like(t), E, g, np.sin(wv), np.cos(wv)]
        Aw = A[kk] * np.sqrt(w[kk])[:, None]; cc, *_ = np.linalg.lstsq(Aw, t[kk] * np.sqrt(w[kk]), rcond=None)
        ch2.append(np.sum(w[kk] * (t[kk] - A[kk] @ cc)**2))
    ch2 = np.array(ch2); kq = ch2.min() / (nn - 5); dd = (ch2 - ch2.min()) / kq
    A0 = np.c_[np.ones_like(t), E, g]; Aw = A0[kk] * np.sqrt(w[kk])[:, None]; cc, *_ = np.linalg.lstsq(Aw, t[kk] * np.sqrt(w[kk]), rcond=None)
    lin = np.sum(w[kk] * (t[kk] - A0[kk] @ cc)**2)
    okk = grid[dd < 4]
    print(f"  without s{S}: best {grid[ch2.argmin()]:.0f} d, chi2 {ch2.min():.0f} against {lin:.0f} linear; within delta chi2 4: "
          + ', '.join(f'{r.min():.0f}-{r.max():.0f}' for r in np.split(okk, np.where(np.diff(okk) > 1)[0] + 1))
          + f"; Gaia's period at delta chi2 {np.interp(POUT, grid, dd):.1f}")

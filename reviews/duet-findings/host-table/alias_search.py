"""Rows whose period the release says the data do not fix ('cycle count across gaps not fixed', 'P or an integer
multiple', 'P or 2P'): every period the TESS light curves allow.
Run from the repository root:  python3 reviews/duet-findings/host-table/alias_search.py
Print goes to alias-search-output.txt next to this script.

Light curves: one per sector (SPOC > TESS-SPOC > QLP) from MAST's public AWS bucket via timing/ruwe_all_sectors.py,
QUALITY = 0 cadences, divided by a 1.5-d running median. Eclipses: runs of 3+ points below 40% of the tabled depth,
timed at the lowest point. Primary-type eclipses are those within 15% of the deepest. Trial periods are the longest
primary-to-primary interval divided by n (P >= 1 d). A trial survives if every other primary-type eclipse falls within
0.04 d of its ephemeris and no predicted primary with data on both sides of the centre (+-0.04 d) is flat (mean dip below
a quarter of the primary depth). Shallower eclipses are listed with their phase on each surviving period.
Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
HERE = os.path.dirname(os.path.abspath(__file__))
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
ROWS = ['R1039', 'R1778']   # R1633 (r1633_period.py) and R1724 (r1724_aliases.py) need their own treatment

for rid in ROWS:
    r = H.loc[rid]; Pt, dep = float(r.adopted_period_days), float(r.depth_ppt) / 1e3
    best = {}
    for k in keys(int(r.tic)):
        pr = 0 if k.startswith('tess/') else (1 if 'tess-spoc' in k else 2)
        s = sector(k)
        if s not in best or pr < best[s][0]: best[s] = (pr, k)
    curves = []
    for s, (pr, k) in sorted(best.items()):
        d = load(k, raw=True)
        if d is None: continue
        t, f = d
        curves.append((s, t, f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t]) - 1))
    ev = []
    for s, t, y in curves:
        low = np.where(y < -0.4 * dep)[0]
        if not len(low): continue
        for g in np.split(low, np.where(np.diff(low) > 3)[0] + 1):
            if len(g) >= 3: ev.append((s, t[g][np.argmin(y[g])], -y[g].min()))
    ev = pd.DataFrame(ev, columns=['sector', 't', 'depth'])
    print(f"{rid} (TIC {int(r.tic)}): tabled P {Pt} d, depth {dep * 1e3:.0f} ppt; sectors "
          + ", ".join(f"s{s} {t.min():.1f}-{t.max():.1f}" for s, t, y in curves))
    print("  eclipses: " + ", ".join(f"s{a.sector} {a.t:.3f} ({a.depth * 1e3:.0f} ppt)" for a in ev.itertuples()))
    if not len(ev): print(); continue
    prim = ev[ev.depth > 0.85 * ev.depth.max()].t.values
    oth = ev[ev.depth <= 0.85 * ev.depth.max()]
    if len(prim) < 2:
        print("  one primary-type eclipse only: no period from TESS\n"); continue
    D = prim.max() - prim.min(); a0 = prim.min()
    ok = []
    for n in range(1, int(D) + 1):
        P = D / n
        if np.any(np.abs(((prim - a0) / P + 0.5) % 1 - 0.5) * P > 0.04): continue
        flat = 0
        for s, t, y in curves:
            for k in range(int(np.floor((t.min() - a0) / P)), int(np.ceil((t.max() - a0) / P)) + 1):
                tc = a0 + k * P
                L = (t > tc - 0.04) & (t <= tc); R = (t > tc) & (t < tc + 0.04)
                if L.sum() >= 2 and R.sum() >= 2 and -np.mean(y[L | R]) < 0.25 * ev.depth.max(): flat += 1
        if flat == 0:
            ph = (((oth.t.values - a0) / P) % 1).round(3).tolist()
            ok.append((round(P, 5), ph))
    print(f"  {len(prim)} primary-type eclipses spanning {D:.3f} d; surviving periods ({len(ok)}):")
    for P, ph in ok:
        mark = '  <- tabled' if abs(P / Pt - 1) < 2e-3 else ''
        print(f"    {P:10.5f} d" + (f"   shallower eclipses at phase {ph}" if ph else '') + mark)
    print()

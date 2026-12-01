"""Host rows flagged by sparse_rows_check.py ('missing eclipses: check' or 'every other eclipse missing', R1497 and
R1768 apart, which have their own scripts): every period the TESS light curves allow.
Run from the repository root:  python3 reviews/duet-findings/host-table/sparse_period_fix.py
Print goes to sparse-period-fix-output.txt, eclipses to sparse-period-fix-events.csv next to this script.

Light curves: one per sector (SPOC > TESS-SPOC > QLP) from MAST's public AWS bucket via timing/ruwe_all_sectors.py,
QUALITY = 0 cadences (QLP's SAP flux: its detrended flux removes some long eclipses), divided by a 1.5-d running
median on a 0.05-d grid. Eclipses: runs of 3+ points below 40% of the
deepest dip, each timed by the bisector at half its depth and kept only with data on both sides of the minimum.
Eclipses within 20% of the deepest are type A, the rest type B; where all are equally deep but their lengths differ
by more than 1.3 times they split by length (A the shorter), and where only one is deepest the types swap so that A is
seen at least twice. For R1737 the threshold is 20% of the deepest dip. For R978, R1037 and R1737, whose
eclipse types neither depth nor length separates, every period from 1 to 1000 d (log steps of 1e-5) is tried instead,
keeping those at which all eclipses fall at no more than two phases (each within 0.04 d) with no flat covered data at
either phase. Trial periods: the longest A-to-A interval divided by
n (P >= 1 d). A trial survives if every A falls within 0.03 d of its ephemeris, every B at one phase (within 0.03 d),
and no predicted A or B with at least 3 points on each side of its centre within a quarter of the eclipse length is
flat (mean dip below a quarter of that type's depth). Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
HERE = os.path.dirname(os.path.abspath(__file__))
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
ROWS = ['R978', 'R1037', 'R1643', 'R1680', 'R1697', 'R1737', 'R1785']
TOL = 0.03
TWO_PHASE = {'R978': 1000, 'R1037': 1000, 'R1737': 1000}   # eclipse types that depth and length do not separate
FRAC = {'R1737': 0.2}   # its shallower eclipses are a quarter of the deepest


def flat(t, f):
    g = np.arange(t.min(), t.max() + 0.05, 0.05)
    med = np.array([np.median(f[np.abs(t - x) < 0.75]) if np.any(np.abs(t - x) < 0.75) else np.nan for x in g])
    ok = np.isfinite(med)
    return f / np.interp(t, g[ok], med[ok]) - 1


def curves_for(tic):
    best = {}
    for k in keys(tic):
        pr = 0 if k.startswith('tess/') else (1 if 'tess-spoc' in k else 2)
        s = sector(k)
        if s not in best or pr < best[s][0]: best[s] = (pr, k)
    out = []
    for s, (pr, k) in sorted(best.items()):
        d = load(k, raw=True)
        if d is not None: out.append((s, ['spoc', 'tess-spoc', 'qlp'][pr], d[0], flat(*d)))
    return out


def events(curves, frac=0.4):
    deep = max(-np.percentile(y, 0.1) for s, p, t, y in curves)
    ev = []
    for s, p, t, y in curves:
        low = np.where(y < -frac * deep)[0]
        if not len(low): continue
        for g in np.split(low, np.where(np.diff(t[low]) > 0.1)[0] + 1):
            if len(g) < 3: continue
            m = g[np.argmin(y[g])]; d = -y[m]
            w = (np.abs(t - t[m]) < 1.0)
            tt, yy = t[w], y[w]
            below = tt[yy < -d / 2]
            if not len(below) or below.min() <= tt.min() or below.max() >= tt.max(): continue
            ev.append(dict(sector=s, product=p, t=round((below.min() + below.max()) / 2, 4), depth_ppt=round(d * 1e3, 1),
                           len_h=round((below.max() - below.min()) * 24, 2)))
    ev = pd.DataFrame(ev)
    if len(ev):     # one eclipse found twice (a run broken by a few points): keep the deeper
        ev = ev.sort_values('depth_ppt', ascending=False)
        keep = []
        for i, x in ev.iterrows():
            if all(abs(x.t - ev.loc[j, 't']) > 0.3 for j in keep): keep.append(i)
        ev = ev.loc[keep].sort_values('t').reset_index(drop=True)
        ev['type'] = np.where(ev.depth_ppt > 0.8 * ev.depth_ppt.max(), 'A', 'B')
        L = ev.len_h.values
        if (ev.type == 'A').all() and L.max() / L.min() > 1.3:      # equal depths, two durations: eccentric twins
            ev['type'] = np.where(L < np.sqrt(L.max() * L.min()), 'A', 'B')
        if (ev.type == 'A').sum() < 2 and (ev.type == 'B').sum() >= 2:  # time on the type seen more than once
            ev['type'] = ev.type.map({'A': 'B', 'B': 'A'})
    return ev


def covered_flat(curves, tc, half, depth):
    for s, p, t, y in curves:
        L = (t > tc - half) & (t <= tc); R = (t > tc) & (t < tc + half)
        if L.sum() >= 3 and R.sum() >= 3:
            return -np.mean(y[L | R]) < 0.25 * depth, -np.mean(y[L | R]) * 1e3
    return None, None


def two_phase(ev, cur, Pmax):
    """Every period (1 d to Pmax, log steps of 1e-5) at which the eclipses fall at no more than two phases (each
    within 0.04 d), with no flat covered data at either phase."""
    t = ev.t.values; dep = ev.depth_ppt.values / 1e3; ln = ev.len_h.values / 24
    hits = []
    for P in np.exp(np.arange(np.log(1.0), np.log(Pmax), 1e-5)):
        ph = np.sort(((t - t[0]) / P % 1) * P)
        gaps = np.diff(np.r_[ph, ph[0] + P])
        if (gaps > 0.04).sum() <= 2: hits.append(P)
    groups = np.split(np.array(hits), np.where(np.diff(np.log(hits)) > 2e-5)[0] + 1) if hits else []
    out = []
    for g in groups:
        P = float(np.median(g)); ph = ((t - t[0]) / P) % 1
        lab = np.zeros(len(t), int); ref = ph[np.argmax(dep)]
        lab[np.abs((ph - ref + 0.5) % 1 - 0.5) * P > 0.04] = 1
        bad = []
        for c in set(lab):
            m = lab == c
            phc = float(np.angle(np.mean(np.exp(2j * np.pi * ph[m]))) / 2 / np.pi % 1)
            dd, h = dep[m].min(), np.median(ln[m]) / 4
            for s, p, tt, yy in cur:
                for k in range(int(np.floor((tt.min() - t[0]) / P)) - 1, int(np.ceil((tt.max() - t[0]) / P)) + 1):
                    tc = t[0] + (k + phc) * P
                    if tc < tt.min() or tc > tt.max(): continue
                    f, d = covered_flat([(s, p, tt, yy)], tc, h, dd)
                    if f: bad.append(f"{tc:.3f}: {d:.1f} ppt")
        out.append((P, len(set(lab)), bad))
    return out


allev = []
for rid in ROWS:
    r = H.loc[rid]; Pt = float(r.adopted_period_days)
    cur = curves_for(int(r.tic)); ev = events(cur, FRAC.get(rid, 0.4))
    print(f"{rid} (TIC {int(r.tic)}): tabled P {Pt} d, epoch {r.adopted_epoch_btjd}; sectors "
          + ", ".join(f"s{s} {p} {t.min():.1f}-{t.max():.1f}" for s, p, t, y in cur))
    if not len(ev): print("  no eclipse\n"); continue
    ev.insert(0, 'review_id', rid); allev.append(ev)
    print("  eclipses: " + "; ".join(f"{a.type} s{a.sector} {a.t:.4f} ({a.depth_ppt:.0f} ppt, {a.len_h:.1f} h)" for a in ev.itertuples()))
    if rid in TWO_PHASE:
        res = two_phase(ev, cur, TWO_PHASE[rid])
        surv = [o for o in res if not o[2]]
        print(f"  periods from 1 to {TWO_PHASE[rid]} d with all eclipses at one or two phases: {len(res)}; with no flat data at either: {len(surv)}")
        for P, nph, bad in surv: print(f"    {P:10.4f} d ({nph} phase{'s' if nph > 1 else ''})")
        for P, nph, bad in res:
            if bad and (abs(P / Pt - 1) < 2e-3 or abs(P / Pt - 2) < 4e-3 or abs(P / Pt - 0.5) < 1e-3 or abs(P / Pt - 4) < 8e-3):
                print(f"    rejected {P:.4f} d: flat at " + "; ".join(bad[:4]))
        print(); continue
    A = ev[ev.type == 'A']; B = ev[ev.type == 'B']
    if len(A) < 2: print("  one type-A eclipse only: no period from TESS\n"); continue
    a = A.t.values; D = a.max() - a.min(); a0 = a.min()
    dA, dB = A.depth_ppt.median() / 1e3, (B.depth_ppt.median() / 1e3 if len(B) else None)
    hA = A.len_h.median() / 24 / 4; hB = (B.len_h.median() / 24 / 4 if len(B) else None)
    ok = []
    for n in range(1, int(D) + 1):
        P = D / n
        if np.any(np.abs(((a - a0) / P + 0.5) % 1 - 0.5) * P > TOL): continue
        phB = None
        if len(B):
            ph = ((B.t.values - a0) / P) % 1
            if np.ptp(ph) * P > TOL and np.ptp((ph + 0.5) % 1) * P > TOL: continue
            phB = float(np.median(ph))
        bad = []
        for s, p, t, y in cur:
            for k in range(int(np.floor((t.min() - a0) / P)) - 1, int(np.ceil((t.max() - a0) / P)) + 1):
                for tc, h, dd, lab in [(a0 + k * P, hA, dA, 'A')] + ([(a0 + (k + phB) * P, hB, dB, 'B')] if phB is not None else []):
                    if tc < t.min() or tc > t.max(): continue
                    f, dep = covered_flat([(s, p, t, y)], tc, h, dd)
                    if f: bad.append(f"{lab} {tc:.3f}: {dep:.1f} ppt")
        ok.append((P, phB, bad))
    surv = [o for o in ok if not o[2]]
    print(f"  {len(A)} type-A eclipses spanning {D:.3f} d; {len(ok)} periods fit the eclipse times, {len(surv)} survive the flat-data test:")
    for P, phB, bad in surv[:12]:
        mark = '  <- tabled' if abs(P / Pt - 1) < 2e-3 else ''
        print(f"    {P:10.5f} d" + (f"   type B at phase {phB:.4f}" if phB is not None else '') + mark)
    if len(surv) > 12: print(f"    ... down to {surv[-1][0]:.5f} d")
    if len(surv) == 1:
        P0 = surv[0][0]; n = np.round((a - a0) / P0); (P1, T1), cv = np.polyfit(n, a, 1, cov=True)
        res = (a - np.polyval([P1, T1], n)) * 1440
        line = (f"    linear ephemeris on the type-A eclipses: P = {P1:.5f} +- {max(np.sqrt(cv[0, 0]), 1e-5):.5f} d, "
                f"T0 = {T1:.4f}; residuals {', '.join(f'{x:+.1f}' for x in res)} min")
        if len(B):
            phb = ((B.t.values - T1) / P1) % 1; rl = B.len_h.median() / A.len_h.median()
            line += (f"\n    type B at phase {', '.join(f'{x:.4f}' for x in phb)}; length B/A {rl:.2f}, depth B/A "
                     f"{B.depth_ppt.median() / A.depth_ppt.median():.2f}; first order e cos w = {np.pi / 2 * (phb.mean() - 0.5):+.3f}, "
                     f"e sin w = {(rl - 1) / (rl + 1):+.2f}")
        print(line)
    near = [o for o in ok if abs(o[0] / Pt - 1) < 2e-3 or abs(o[0] / Pt - 2) < 4e-3 or abs(o[0] / Pt - 0.5) < 1e-3]
    for P, phB, bad in near:
        if bad: print(f"    rejected {P:.5f} d (near the tabled period or a factor of 2 from it): flat at " + "; ".join(bad[:4]))
    if not any(abs(o[0] / Pt - 1) < 2e-3 for o in ok):
        print(f"    the tabled {Pt} d does not fit the eclipse times")
    print()
pd.concat(allev).to_csv(os.path.join(HERE, 'sparse-period-fix-events.csv'), index=False)

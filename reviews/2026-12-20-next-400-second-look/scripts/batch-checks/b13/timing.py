"""Template timing of primaries and secondaries. python3 -I timing.py batch tic P T0 T14h [sec_phase sec_T14h] [det=2.0]
Template = binned fold of all events (iterated once). Prints each event and per-sector means, in minutes."""
import sys, math
import numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b13')
import tool
a = [v for v in sys.argv[1:] if '=' not in v]; kw = dict(v.split('=') for v in sys.argv[1:] if '=' in v)
batch, tic = a[0], a[1]; P, T0, T14 = float(a[2]), float(a[3]), float(a[4]) / 24
sp = float(a[5]) if len(a) > 5 else None; T14s = float(a[6]) / 24 if len(a) > 6 else T14
det = float(kw.get('det', 2.0))
t, f, s, g = tool.load(batch, tic)
seg = s * 100 + g
ph = tool.wrap((t - T0) / P)
msk = np.abs(ph) * P < 0.7 * T14
if sp is not None:
    msk |= np.abs(tool.wrap(ph - sp)) * P < 0.7 * T14s
y = f / tool.runmed(t, f, seg, det, msk) - 1
sig = tool.mad(y[~msk])
cad = np.median(np.diff(t))

def run(center_phase, W):
    Tc = T0 + center_phase * P
    n0 = int(np.floor((t.min() - Tc) / P)) - 1; n1 = int(np.ceil((t.max() - Tc) / P)) + 1
    shifts = {}
    for it in range(3):
        # template
        xs_all = []; ys_all = []
        for n in range(n0, n1 + 1):
            tn = Tc + n * P + shifts.get(n, 0.0)
            m = np.abs(t - tn) < 1.3 * W
            if m.sum() < 8:
                continue
            xs_all.append(t[m] - tn); ys_all.append(y[m])
        if not xs_all:
            return []
        X = np.concatenate(xs_all); Y = np.concatenate(ys_all)
        nb = max(12, int(2.6 * W / max(cad, 4 / 1440)))
        b, c = tool.fold_bins(X, Y, -1.3 * W, 1.3 * W, nb)
        cen = -1.3 * W + (np.arange(nb) + 0.5) * 2.6 * W / nb
        ok = np.isfinite(b)
        tpl = lambda x: np.interp(x, cen[ok], b[ok], left=0.0, right=0.0)
        base = np.nanmedian(b[np.abs(cen) > 0.75 * W]) if (np.abs(cen) > 0.75 * W).any() else 0.0
        out = []
        grid = np.arange(-40, 40.01, 0.25) / 1440
        for n in range(n0, n1 + 1):
            tn = Tc + n * P
            m = np.abs(t - tn) < 1.3 * W
            if m.sum() < 8:
                continue
            x = t[m] - tn; yy = y[m]
            inn = np.abs(x) < W / 2
            if inn.sum() * cad < 0.6 * W or ((x < -W / 2).sum() < 3) or ((x > W / 2).sum() < 3):
                continue
            # need both ingress and egress sampled
            if (np.abs(x + W / 2 * 0.7) < W * 0.25).sum() < 2 or (np.abs(x - W / 2 * 0.7) < W * 0.25).sum() < 2:
                continue
            chis = []; amps = []
            for dt in grid:
                M = np.vstack([np.ones_like(x), x, tpl(x - dt) - base]).T
                cf, *_ = np.linalg.lstsq(M, yy, rcond=None)
                chis.append(((yy - M @ cf) ** 2).sum()); amps.append(cf[2])
            chis = np.array(chis); j = int(np.argmin(chis))
            if j == 0 or j == len(grid) - 1:
                continue
            aa, bb, cc = chis[j - 1], chis[j], chis[j + 1]
            dt = grid[j] - 0.5 * (cc - aa) / (aa - 2 * bb + cc) * (grid[1] - grid[0])
            s2 = bb / max(len(x) - 4, 1)
            curv = (aa - 2 * bb + cc) / (grid[1] - grid[0]) ** 2
            et = math.sqrt(2 * s2 / curv) if curv > 0 else np.nan
            out.append((n, int(np.bincount(s[m]).argmax()), tn + dt, dt * 1440, et * 1440, amps[j]))
            shifts[n] = dt
    return out

for name, cph, W in [('primary', 0.0, T14)] + ([('secondary', sp, T14s)] if sp is not None else []):
    ev = run(cph, W)
    print(f'{tic} {name}: phase {cph}, P={P}, T0={T0}; scatter {sig*1e3:.2f} ppt')
    bysec = {}
    for n, sec, tc, dt, et, amp in ev:
        print(f'   n={n:5d} s{sec:3d} tc={tc:.5f} O-C={dt:+7.2f} +- {et:5.2f} min  amp {amp:.3f}')
        bysec.setdefault(sec, []).append((dt, max(et, 0.05)))
    for sec, v in sorted(bysec.items()):
        w = np.array([1 / e ** 2 for d, e in v]); d = np.array([d for d, e in v])
        mean = (w * d).sum() / w.sum(); err = 1 / math.sqrt(w.sum())
        sc = math.sqrt(max(((w * (d - mean) ** 2).sum() / max(len(v) - 1, 1)), 1)) if len(v) > 1 else 1
        print(f'  sector {sec}: mean O-C {mean:+.2f} +- {err*sc:.2f} min (n={len(v)}, scatter-scaled x{sc:.1f})')

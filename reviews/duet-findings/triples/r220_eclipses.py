"""R220 (TIC 442662494, 15.82 d): per-sector depth and duration of both eclipses on QLP SAP flux, and the two
eclipses' periods. Same method as r417_fading.py (stacked per sector, ingress fraction fixed at the median of the
per-sector free fits; per-event centres for the timing). Run from the repository root (network on first run):
  python3 reviews/duet-findings/triples/r220_eclipses.py > reviews/duet-findings/triples/r220-eclipses-output.txt
"""
import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0, 'reviews/duet-findings/triples'); sys.path.insert(0, 'reviews/duet-findings/timing')
import r417_fading as R

R.TIC, R.P0 = 442662494, 15.8202457
LC = R.load_qlp()
res = {}
for kind, tc0 in (('A', 1555.065), ('B', 1546.242)):
    f12 = np.median([R.fit_stack(R.events(t, f, R.P0, tc0), np.median(np.diff(t)))[0][2] for s, (t, f) in sorted(LC.items()) if R.events(t, f, R.P0, tc0)])
    print(f'Eclipse {kind} (ingress fraction {f12:.2f})')
    times = []
    for s, (t, f) in sorted(LC.items()):
        cad = np.median(np.diff(t)); evs = R.events(t, f, R.P0, tc0)
        if not evs: continue
        x, e, rms = R.fit_stack(evs, cad, f12)
        one = [R.fit_stack([v], cad, f12)[0] for v in evs]
        eT = max(e[1], np.std([o[1] for o in one], ddof=1) / np.sqrt(len(one)) if len(one) > 1 else 0)
        print(f'   s{s:3d} n={len(evs)}  depth {x[0]*100:.2f} %  T14 {x[1]*24:.3f} +- {eT*24:.3f} h')
        for n, tc, dt, y in evs:
            q, eq, _ = R.fit_stack([(n, tc, dt, y)], cad, f12)
            if np.isfinite(eq[2]): times.append((s, n, tc + q[2], max(eq[2], 1e-4)))
    a = np.array(times); W = 1 / a[:, 3]**2; M = np.vstack([np.ones(len(a)), a[:, 1]]).T
    C = np.linalg.inv(M.T @ (M * W[:, None])); c = C @ (M.T @ (W * a[:, 2])); r = a[:, 2] - M @ c
    chi = np.sum(W * r * r); sc = max(1, chi / (len(a) - 2)); res[kind] = (c[1], np.sqrt(C[1, 1] * sc))
    print(f'   P {c[1]:.7f} +- {np.sqrt(C[1,1]*sc):.7f} d, chi2 {chi:.1f} for {len(a)-2}; O-C (min): ' + ' '.join(f's{int(s)} {x*1440:+.1f}' for s, x in zip(a[:, 0], r)))
print(f"P_A - P_B = {(res['A'][0]-res['B'][0])*86400:+.1f} +- {np.hypot(res['A'][1], res['B'][1])*86400:.1f} s per cycle")

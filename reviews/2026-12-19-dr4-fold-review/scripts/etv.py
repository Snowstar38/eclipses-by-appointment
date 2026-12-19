"""Primary and secondary eclipse times of one star against its linear clock, and a sinusoid scan of the residuals.
python3 -I etv.py <tic> [...]"""
import sys, json, math
sys.path.insert(0, '/home/user/work')
import numpy as np
import eclib as E
D = '/home/user/data'

def times(tic):
    ch = json.load(open(f'{D}/choice.json'))[tic]['mode']
    R = json.load(open(f"{D}/res{'_pw' if ch == 'pw' else ''}/{tic}.json"))
    P, T0, T14, fin, depth = R['P'], R['T0'], R['T14_h'] / 24, R['fin'], R['depth_ppt'] / 1e3
    L = E.load_star(tic); o = np.argsort(L['t']); t, f, s, g = L['t'][o], L['f'][o], L['s'][o], L['g'][o]
    sf = R.get('secondary_fit'); out = {}
    ph = E.phase(t, P, T0); mask = np.abs(ph) * P < 0.75 * T14 + 0.01
    if sf:
        T2 = sf['T14_h'] / 24; dxs = ((ph - sf['phase'] + 0.5) % 1 - 0.5) * P; mask |= np.abs(dxs) < 0.75 * T2 + 0.01
    y, sig = E.detrend(t, f, g, mask, max(0.75, 3.5 * T14))
    def good(ev, Tw): return [e for e in ev if not e['edge'] and e['et'] < 0.25 * Tw and e['amp'] / e['eamp'] > 3 and 0.3 < e['amp'] < 3]
    ev = good(E.event_times(t, y, sig, P, T0, depth, T14, fin), T14)
    out['prim'] = np.array([(e['n'], e['tc'], max(e['et'], 2e-4)) for e in ev])
    if sf and sf['snr'] > 15:
        ev2 = good(E.event_times(t, y, sig, P, T0 + sf['phase'] * P, sf['depth_ppt'] / 1e3, T2, max(fin, 0.3)), T2)
        out['sec'] = np.array([(e['n'], e['tc'], max(e['et'], 2e-4)) for e in ev2])
    return R, out

def scan(n, tc, et, P0s):
    """Linear clock plus one sinusoid, least squares at each trial outer period."""
    w = 1 / et ** 2; best = []
    for Po in P0s:
        a = 2 * np.pi * tc / Po
        M = np.c_[np.ones(len(n)), n, np.sin(a), np.cos(a)] * np.sqrt(w)[:, None]
        co, res, rk, sv = np.linalg.lstsq(M, tc * np.sqrt(w), rcond=None)
        r = tc * np.sqrt(w) - M @ co; best.append((float(r @ r), Po, float(np.hypot(co[2], co[3]) * 1440)))
    return best

if __name__ == '__main__':
    for tic in sys.argv[1:]:
        R, T = times(tic)
        p = T['prim']; n, tc, et = p[:, 0], p[:, 1], p[:, 2]
        A = np.c_[np.ones(len(n)), n] / et[:, None]; co = np.linalg.lstsq(A, tc / et, rcond=None)[0]
        oc = (tc - (co[0] + co[1] * n)) * 1440; chi0 = float(np.sum(((tc - (co[0] + co[1] * n)) / et) ** 2))
        print(f"TIC {tic}: P {co[1]:.6f} d, {len(n)} primaries, O-C rms {np.std(oc):.1f} min, chi2 linear {chi0:.0f}")
        P0s = np.exp(np.linspace(np.log(25), np.log(3000), 4000)); b = sorted(scan(n, tc, et, P0s))[:1]
        allb = scan(n, tc, et, P0s); chis = np.array([x[0] for x in allb]); order = np.argsort(chis)
        picks = []
        for j in order:
            if all(abs(np.log(allb[j][1] / q[1])) > 0.05 for q in picks): picks.append(allb[j])
            if len(picks) == 5: break
        for c, Po, amp in picks: print(f"   sinusoid P_out {Po:8.1f} d  amplitude {amp:6.1f} min  chi2 {c:8.0f}  (dof {len(n) - 4})")
        if 'sec' in T and len(T['sec']) >= 4:
            q = T['sec']; phs = R['secondary_fit']['phase']
            oc2 = (q[:, 1] - (co[0] + co[1] * (q[:, 0] + phs))) * 1440
            # compare primary and secondary residuals sector by sector (same epochs)
            import collections
            def bysec(tt, oo):
                d = collections.defaultdict(list)
                for a_, b_ in zip(tt, oo): d[int(a_ // 27.4)].append(b_)
                return {k: float(np.median(v)) for k, v in d.items()}
            b1, b2 = bysec(tc, oc), bysec(q[:, 1], oc2 - np.median(oc2))
            common = sorted(set(b1) & set(b2))
            if len(common) >= 3:
                x = np.array([b1[k] for k in common]); y_ = np.array([b2[k] for k in common])
                print(f"   secondaries: {len(q)} timed; primary vs secondary residuals over {len(common)} epochs: correlation {np.corrcoef(x, y_)[0, 1]:+.2f}")
                print('   epoch (BTJD/27.4), primary O-C, secondary O-C (min):', [(k, round(b1[k]), round(b2[k])) for k in common])

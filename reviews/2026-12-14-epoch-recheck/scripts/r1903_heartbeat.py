"""R1903 (TIC 54228807): the eclipse sits on a tidal heartbeat. Divide the vetting agent's heartbeat
model (fitted with the eclipse masked, b10/54228807/hbfit.json, on the ptemplate.json phase grid) out
of the agent's cleaned light curve (lc_pclean.npy), then time the remaining eclipse against the
published epoch: free trapezoid with bootstrap over events, template symmetry centre, and the kit's
event timing with a centred template."""
import json, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'C:/Home/Opus 5.5/made/dr4-pervet-dec13/kit')
import r2lib
D = 'C:/Home/Opus 5.5/made/dr4-pervet-dec13/b10/54228807/'
P, T0 = 4.031986, 3416.6742
tp = json.load(open(D + 'ptemplate.json')); hb = json.load(open(D + 'hbfit.json'))['masked']
ph_grid = np.array(tp['phase']); model = np.array(hb['model']); model = model / np.median(model)
A = np.load(D + 'lc_pclean.npy'); T, F = A[0], A[2]
ok = np.isfinite(T) & np.isfinite(F); T, F = T[ok], F[ok]
ph = ((T - tp['T0']) / tp['P'] + 0.5) % 1 - 0.5
order = np.argsort(ph_grid)
m = np.interp(ph, ph_grid[order], model[order], period=1.0)
for lab, FD in (('heartbeat kept', F), ('heartbeat removed', F / m)):
    cyc = np.round((T - T0) / P); dt = T - T0 - cyc * P
    hw = 0.08; k = np.abs(dt) < 2.5 * hw
    def mdl(p, x):
        Dp, t14, t23, t0, L, s = p
        a = np.abs(x - t0); ramp = max(1e-6, (t14 - t23) / 2)
        return (L + s * x) * (1 - np.where(a < t23 / 2, Dp, np.where(a < t14 / 2, Dp * (t14 / 2 - a) / ramp, 0)))
    def fit(kk):
        best = None
        for c0 in (-0.01, 0, 0.01):
            r = least_squares(lambda p: mdl(p, dt[kk]) - FD[kk], [0.007, 0.14, 0.03, c0, 1, 0],
                              bounds=([0, 0.03, 0, -0.06, 0.9, -1], [0.1, 0.4, 0.4, 0.06, 1.1, 1]))
            if best is None or r.cost < best.cost: best = r
        return best
    b = fit(k); ev = np.unique(cyc[k]); rng = np.random.default_rng(4); bs = []
    for _ in range(80):
        pick = rng.choice(ev, len(ev)); mm = np.concatenate([np.where(k & (cyc == e))[0] for e in pick]); bs.append(fit(mm).x[3] * 1440)
    c, y = r2lib.template(T, FD, T0, P, hw, recentre=False)
    sym = r2lib.template_centre(c, y, hw) * 1440
    tc, ty = r2lib.template(T, FD, T0, P, hw, recentre=True)
    evs = r2lib.event_times(T, FD, T0, P, hw, tc, ty)
    n = np.array([e['n'] for e in evs], float); t = np.array([e['t'] for e in evs])
    sol = np.polyfit(n, t, 1)
    print(f"{lab:18s}: trapezoid {b.x[3]*1440:+6.2f} +- {np.std(bs):4.2f} min (depth {b.x[0]*1e3:.2f} ppt, T14 {b.x[1]*24:.2f} h, {len(ev)} ev); "
          f"symmetry centre {sym:+6.2f} min; centred event refit T0 {(sol[1]-T0)*1440:+6.2f} min ({len(evs)} ev)")

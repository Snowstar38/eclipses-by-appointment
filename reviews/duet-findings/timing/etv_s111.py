"""Sealed test of the R423 and R371 outer-orbit models with their sector-111 eclipses (timing/ffi-times-s111.csv).
Every model is fitted to the times before sector 111 only, exactly as in the scripts that made the forecasts, and
its prediction for each sector-111 eclipse is compared with the measured time; O - C is against the linear
ephemeris of those earlier times.
R423: triples/r423_rv_timing_joint.py is run as it stands (16 QLP + 7 FFI times, 30 s jitter, light-travel grid
P3 400-7300 d, e 0-0.6, with Gaia DR4's epoch velocities); its quadratic, the orbits the times alone allow
(delta chi2 < 4) and the orbits that fit times and velocities together are evaluated at the new time.
R371: the 30 times of triples/dr4_poor_orbits_timing.py (clean QLP + sector-110 FFI, 61 s jitter); quadratic,
circular light travel (P3 400-7300 d), free eccentric light travel (e 0-0.8 by 0.1, 24 periastron phases), and
Gaia DR4's poorly constrained outer orbit with its e and omega kept, its period stepped 3000-6000 d and the
periastron free; each family's forecast range over its fits within delta chi2 4 of its own best.
Needs numpy, pandas, scipy. Run from the repository root (about 4 min); output in timing/etv-s111-output.txt."""
import io, sys, contextlib, numpy as np, pandas as pd
D = 'reviews/duet-findings/'
new = pd.read_csv(D + 'timing/ffi-times-s111.csv')

# ---------- R423
ns = {'__file__': D + 'triples/r423_rv_timing_joint.py', '__name__': 'r423'}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(D + 'triples/r423_rv_timing_joint.py').read(), ns)
lin, X0, tt, st, E = ns['lin'], ns['X0'], ns['tt'], ns['st'], ns['E']
Q = np.column_stack([X0, E ** 2]); cq = np.linalg.lstsq(Q / st[:, None], tt / st, rcond=None)[0]
print(f'R423: {len(tt)} times before sector 111; {len(ns["allowed"])} light-travel orbits allowed by the times alone, '
      f'{len(ns["sv"])} fitting times and DR4 velocities together')
for _, q in new[new.rid == 'R423'].iterrows():
    x = q.t_mid_btjd; meas = (x - (lin[0] + lin[1] * q.cycle)) * 86400; s = np.hypot(q.err_s, 30)
    a_ = np.array([ns['oc_at'](r, x) for r in ns['allowed']]); b_ = np.array([ns['oc_at'](r, x) for _, r in ns['sv']])
    quad = (cq[0] + cq[1] * q.cycle + cq[2] * q.cycle ** 2 - (lin[0] + lin[1] * q.cycle)) * 86400
    print(f'   cycle {q.cycle} BTJD {x:.5f}: measured O - C {meas:+.0f} +- {q.err_s:.0f} s (with jitter {s:.0f})')
    print(f'      forecast: linear 0, quadratic {quad:+.0f}; times alone {a_.min():+.0f} to {a_.max():+.0f}; '
          f'times and velocities {b_.min():+.0f} to {b_.max():+.0f}')
    print(f'      within 2 sigma: {np.sum(np.abs(a_ - meas) < 2 * s)} of {len(a_)} times-alone orbits, '
          f'{np.sum(np.abs(b_ - meas) < 2 * s)} of {len(b_)} joint orbits; quadratic off by {(quad - meas) / s:+.1f} sigma')

# ---------- R371
ns2 = {'__name__': 'r371'}
src = open(D + 'triples/dr4_poor_orbits_timing.py').read().split("for rid in ['R371', 'R1386']:")[0]
exec(src, ns2)
t, err, cyc = None, None, None
a = pd.read_csv(D + 'timing/etv4-times.csv'); a = a[(a.rid == 'R371') & (a.clock == 'clean')]
f = pd.read_csv(D + 'timing/ffi-times.csv'); f = f[(f.rid == 'R371') & (f.sector > 100)]
t = np.r_[a.t_mid_btjd.values, f.t_mid_btjd.values]; cyc = np.r_[a.cycle.values, f.cycle.values].astype(float)
s = np.hypot(np.r_[a.err_s.values, f.err_s.values], 61.0) / 86400
c0 = np.mean(cyc); x = cyc - c0
n = new[new.rid == 'R371']; tn = n.t_mid_btjd.values; xn = n.cycle.values - c0; sn = np.hypot(n.err_s.values, 61.0)


def wls(X, y=t, w=s):
    c = np.linalg.lstsq(X / w[:, None], y / w, rcond=None)[0]; return c, np.sum(((y - X @ c) / w) ** 2)


L = np.column_stack([np.ones_like(x), x]); cl, chil = wls(L)
oc = lambda tm, xx: (tm - (cl[0] + cl[1] * xx)) * 86400
meas = oc(tn, xn)
print(f'\nR371: {len(t)} times before sector 111 (61 s jitter); line chi2 {chil:.1f}')
print('   measured O - C (s): ' + ', '.join(f'cycle {int(c)} {m:+.0f} +- {e:.0f}' for c, m, e in zip(n.cycle, meas, n.err_s)))
fam = {}
cqq, chq = wls(np.column_stack([L, x ** 2]))
fam['quadratic'] = [(chq, (np.column_stack([np.ones_like(xn), xn, xn ** 2]) @ cqq))]
kep = ns2['kep']


def basis(tm, P3, e, tp):
    Ea, nu = kep(tm, P3, e, tp); r = (1 - e * e) / (1 + e * np.cos(nu)); return r * np.sin(nu), r * np.cos(nu)


for P3 in np.geomspace(400, 7300, 60):
    ph = 2 * np.pi * t / P3; phn = 2 * np.pi * tn / P3
    c, ch = wls(np.column_stack([L, np.sin(ph), np.cos(ph)]))
    fam.setdefault('circular', []).append((ch, np.column_stack([np.ones_like(xn), xn, np.sin(phn), np.cos(phn)]) @ c, P3))
    for e in np.arange(0.1, 0.81, 0.1):
        for tp in np.linspace(0, P3, 24, endpoint=False):
            u1, u2 = basis(t, P3, e, tp); v1, v2 = basis(tn, P3, e, tp)
            c, ch = wls(np.column_stack([L, u1, u2]))
            fam.setdefault('eccentric', []).append((ch, np.column_stack([np.ones_like(xn), xn, v1, v2]) @ c, P3, e))
o = ns2['orb']; o = o[(o.review_id == 'R371') & (o.solution_type == 'OrbitalPoorlyConstrained')].iloc[0]
e4, w4, tp4 = o.eccentricity, np.radians(o.arg_periastron_deg), ns2['REF'] + o.t_periastron_gaia_d
for P3 in np.arange(3000, 6001, 100):
    for dt in np.arange(-400, 401, 20):
        d = ns2['delay'](t, P3, e4, w4, tp4 + dt); dn = ns2['delay'](tn, P3, e4, w4, tp4 + dt)
        c, ch = wls(np.column_stack([L, d]))
        fam.setdefault('DR4 e and omega', []).append((ch, np.column_stack([np.ones_like(xn), xn, dn]) @ c, P3))
dof = {'quadratic': len(t) - 3, 'circular': len(t) - 5, 'eccentric': len(t) - 7, 'DR4 e and omega': len(t) - 5}
for k, v in fam.items():
    cm = min(r[0] for r in v); ok = [r for r in v if r[0] < cm + 4]
    F = np.array([oc(r[1], xn) for r in ok])
    hit = np.mean(np.all(np.abs(F - meas) < 2 * sn, axis=1))
    rng = ', '.join(f'{F[:, i].min():+.0f} to {F[:, i].max():+.0f}' for i in range(len(xn)))
    ex = f'; P3 {min(r[2] for r in ok):.0f}-{max(r[2] for r in ok):.0f} d' if len(ok[0]) > 2 else ''
    print(f'   {k:16s}: best chi2 {cm:.1f} for {dof[k]}{ex}; forecast {rng} s; '
          f'{100 * hit:.0f}% of its {len(ok)} fits within 2 sigma of both new times'
          + ('' if len(ok) > 1 else f' (off by {", ".join(f"{(F[0, i] - meas[i]) / sn[i]:+.1f}" for i in range(len(xn)))} sigma)'))

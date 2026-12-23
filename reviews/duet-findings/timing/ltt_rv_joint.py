"""Eccentric light-travel grids through TESS sector means and ASAS-SN ground blocks (as timing/asassn/ltt_ground_ecc.py
loads them), with Gaia DR4's epoch velocities added: the velocities follow the eclipsed primary (the house's check on
R2923 and R2586: the inner orbit is fully there and its sign is the primary's), so the outer orbit that the eclipse times
imply moves them by the pair's dz/dt with no free scale.  Each trial (P3, e, omega, periastron phase on ltt_ground_ecc.py's
grid): O-C = c0 + c1 n + A z(t) solved linearly; velocities = gamma + K1 (sin, cos) at the eclipse phase (circular inner
orbit, linear) + A x dz/dt.  Velocity errors scaled by the inner-only fit's sqrt(chi2/dof).  Physical cut as
ltt_ground_ecc.py --phys (pair 2 Msun, m3 <= 2 m12, Mardling-Aarseth stable).  Reported: the best chi2 and the periods
within +4 of it for times + ground alone and with the velocities, the velocity cost of the times-only survivors, and the
survivors' TESS sector 112-114 primaries against the house ephemeris.
Rows and velocity files: R2923 (timing/r2923-dr4-epoch-rv.csv), R2586 (triples/r2586-dr4-epoch-rv.csv); BTJD = obs_time_rv - 1802.5.
Run from the repository root:  python3 reviews/duet-findings/timing/ltt_rv_joint.py R2923 > reviews/duet-findings/timing/ltt-rv-joint-r2923-output.txt"""
import os, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'asassn'))
import ltt_ground_ecc as L  # noqa: E402
ROW = sys.argv[1] if len(sys.argv) > 1 else 'R2923'
RVF = {'R2923': os.path.join(HERE, 'r2923-dr4-epoch-rv.csv'), 'R2586': os.path.join(HERE, '..', 'triples', 'r2586-dr4-epoch-rv.csv')}[ROW]
KMS = 1731.456837/8.3167      # (light-min per day) -> km/s
eph, groups, Y, S, N, KIND = L.load(ROW)
rv = pd.read_csv(RVF); rv = rv[rv.rv_validity_flag.astype(str).str.lower() == 'true']
tv = rv.obs_time_rv.values - 1802.5; vv = rv.radial_velocity.values; sv0 = rv.radial_velocity_error.values
ph = 2*np.pi*(tv - eph['t0'])/eph['p']
Xin = np.column_stack([np.ones_like(tv), np.sin(ph), np.cos(ph)])
c, *_ = np.linalg.lstsq(Xin/sv0[:, None], vv/sv0, rcond=None); chin = float(np.sum(((vv - Xin @ c)/sv0)**2))
SC = math.sqrt(max(1.0, chin/(len(tv) - 3))); sv = sv0*SC
allt = np.concatenate(groups); cnt = np.array([len(g) for g in groups]); idx = np.r_[0, np.cumsum(cnt)[:-1]]
M12, Q3MAX = 2.0, 2.0
L.PHYS = (M12, Q3MAX, eph['p'])


def proj(X, s):
    Q, _ = np.linalg.qr(X/s[:, None]); return Q


QT = proj(np.column_stack([np.ones_like(N), N]), S)      # timing nuisance space (line)
QV = proj(Xin, sv)                                       # velocity nuisance space (inner orbit)


def resid_after(Q, y):     # y: (..., n) already divided by sigma
    return y - (y @ Q) @ Q.T


yt = resid_after(QT, Y/S); yv = resid_after(QV, vv/sv)
rows = []
for p3 in L.P3S:
    Mt = np.mod(2*np.pi*(allt[None, :]/p3 - L.PHS[:, None]), 2*np.pi)
    Mv = np.mod(2*np.pi*(tv[None, :]/p3 - L.PHS[:, None]), 2*np.pi)
    for e in L.ES:
        Et, Ev = Mt.copy(), Mv.copy()
        for _ in range(30):
            Et = Et - (Et - e*np.sin(Et) - Mt)/(1 - e*np.cos(Et)); Ev = Ev - (Ev - e*np.sin(Ev) - Mv)/(1 - e*np.cos(Ev))
        nt = 2*np.arctan2(np.sqrt(1 + e)*np.sin(Et/2), np.sqrt(1 - e)*np.cos(Et/2))
        nv = 2*np.arctan2(np.sqrt(1 + e)*np.sin(Ev/2), np.sqrt(1 - e)*np.cos(Ev/2))
        rt = (1 - e*e)/(1 + e*np.cos(nt))
        for w in (L.WS if e > 0 else L.WS[:1]):
            zt = np.add.reduceat(rt*np.sin(nt + w), idx, axis=1)/cnt          # (phase, groups)
            zd = 2*np.pi/(p3*math.sqrt(1 - e*e))*(np.cos(nv + w) + e*math.cos(w))*KMS   # km/s per minute of A
            a = resid_after(QT, zt/S); b = resid_after(QV, zd/sv)
            # times only: best A per phase
            At = np.sum(a*yt, 1)/np.sum(a*a, 1); ct = np.sum((yt - At[:, None]*a)**2, 1)
            # joint: one A for both
            Aj = (np.sum(a*yt, 1) + np.sum(b*yv, 1))/(np.sum(a*a, 1) + np.sum(b*b, 1))
            cjt = np.sum((yt - Aj[:, None]*a)**2, 1); cjv = np.sum((yv - Aj[:, None]*b)**2, 1)
            cvt = np.sum((yv - At[:, None]*b)**2, 1)       # velocity chi2 of the times-only amplitude
            ok_t = L.feasible(np.abs(At), p3, e); ok_j = L.feasible(np.abs(Aj), p3, e)
            for k in range(len(L.PHS)):
                rows.append((p3, e, w, L.PHS[k], At[k], ct[k], cvt[k], bool(ok_t[k]), Aj[k], cjt[k], cjv[k], bool(ok_j[k])))
R = pd.DataFrame(rows, columns=['P3', 'e', 'w', 'ph', 'A_t', 'chi_t', 'chiv_of_t', 'ok_t', 'A_j', 'chi_jt', 'chi_jv', 'ok_j'])
R['chi_j'] = R.chi_jt + R.chi_jv
_, cl = None, float(np.sum(yt**2)); cv0 = float(np.sum(yv**2))
print(f'{ROW}: {int(np.sum(KIND == "tess"))} TESS sector means, {int(np.sum(KIND == "ground"))} ground blocks, {len(tv)} DR4 velocities '
      f'(errors x{SC:.2f}); line chi2 {cl:.1f}, velocities inner-only chi2 {cv0:.1f}')


def ranges(p):
    p = np.unique(p); out = []; s = p[0]; prev = p[0]
    for x in p[1:]:
        if x - prev > (20 if x <= 2000 else 100) + 1e-6: out.append((s, prev)); s = x
        prev = x
    out.append((s, prev)); return ', '.join(f'{a:.0f}' if a == b else f'{a:.0f}-{b:.0f}' for a, b in out)


T = R[R.ok_t]; bt = T.chi_t.min(); st = T[T.chi_t <= bt + 4]
print(f'times + ground (physical): best chi2 {bt:.1f} at P3 {T.loc[T.chi_t.idxmin(), "P3"]:.0f}; within +4: P3 {ranges(st.P3.values)}')
print(f'  those survivors cost the velocities chi2 {st.chiv_of_t.min():.1f}-{st.chiv_of_t.median():.1f}-{st.chiv_of_t.max():.1f} '
      f'(min/median/max; inner-only {cv0:.1f})')
for lo, hi in ((300, 500), (500, 700), (700, 1100), (1100, 2400), (2400, 8001)):
    g = st[(st.P3 >= lo) & (st.P3 < hi)]
    if len(g): print(f'    P3 {lo}-{hi}: {len(g)} trials, best velocity chi2 {g.chiv_of_t.min():.1f}')
J = R[R.ok_j]; bj = J.chi_j.min(); sj = J[J.chi_j <= bj + 4]; jb = J.loc[J.chi_j.idxmin()]
print(f'times + ground + velocities (physical): best chi2 {bj:.1f} (times {jb.chi_jt:.1f}, velocities {jb.chi_jv:.1f}) at P3 {jb.P3:.0f} '
      f'e {jb.e:.1f} A {jb.A_j:+.1f} min; within +4: P3 {ranges(sj.P3.values)}')
for lo, hi in ((300, 500), (500, 700), (700, 1100), (1100, 2400), (2400, 8001)):
    g = J[(J.P3 >= lo) & (J.P3 < hi)]
    if len(g): print(f'    P3 {lo}-{hi}: best joint chi2 {g.chi_j.min():.1f} (+{g.chi_j.min() - bj:.1f})')
# forecasts from the joint survivors
for s, t in L.SECTORS.items():
    n = round((t - eph['t0'])/eph['p']); tt = eph['t0'] + n*eph['p']
    vals = []
    for _, r in sj.iterrows():
        M = np.mod(2*np.pi*(tt/r.P3 - r.ph), 2*np.pi); E = M
        for _ in range(40): E = E - (E - r.e*np.sin(E) - M)/(1 - r.e*np.cos(E))
        nu = 2*np.arctan2(math.sqrt(1 + r.e)*np.sin(E/2), math.sqrt(1 - r.e)*np.cos(E/2))
        zz = (1 - r.e**2)/(1 + r.e*np.cos(nu))*np.sin(nu + r.w)
        Ea = L.kepler(np.mod(2*np.pi*(allt/r.P3 - r.ph), 2*np.pi), r.e)
        na = 2*np.arctan2(math.sqrt(1 + r.e)*np.sin(Ea/2), math.sqrt(1 - r.e)*np.cos(Ea/2))
        X = np.column_stack([np.ones_like(N), N]); zs = np.add.reduceat((1 - r.e**2)/(1 + r.e*np.cos(na))*np.sin(na + r.w), idx)/cnt
        c_, *_ = np.linalg.lstsq(X/S[:, None], (Y - r.A_j*zs)/S, rcond=None)
        vals.append(c_[0] + c_[1]*n + r.A_j*zz)
    print(f'  joint survivors put sector {s} primaries (BTJD ~{t:.0f}) at {min(vals):+.0f} to {max(vals):+.0f} min against T0 {eph["t0"]:.6f} + {eph["p"]:.7f} n')

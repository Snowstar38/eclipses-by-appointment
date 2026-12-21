"""TIC 143047115: which third bodies tilt the pair as measured (rebound WHFast, observer on +z, light travel included).
A random search, not a single best fit: three epochs of the eclipse geometry and six mid-times of 8-25 min cannot pin
an outer orbit, so the question asked is which (P2, m3, e2) cells hold ANY orientation and phase that fit, and what
those runs predict. Inner pair m1 1.3, m2 0.785 Msun (Gaia f(m), sin i = 1), P 13.8774 d, e 0.103, omega 247 deg, with
cos i at sector 36 (2021.21) set to geometry.py's value for r1 0.1646, r2 0.025. Outer body: P2 x m3 x e2 grid; outer
inclination, node, periastron and phase random (isotropic). Each run integrates back to 2014.6 and forward to 2031.
Conjunction-B instants are found on the sky (primary in front), delta = projected separation / a.
Data and chi2 terms (13 numbers):
  delta at sectors 63 and 100 (2; sector 36 is the starting value);
  the six mid-times, after a free line (4);
  period over the six TESS eclipses minus period over the Gaia window = +0.003417 +- 0.00096 d (1; Gaia DR4 SB1);
  conjunction-B time at the Gaia epoch against the TESS line = +2.2 +- 2.6 h (1; phase of the ellipsoidal wave in Gaia G);
  five Gaia G visits 4.8-6.8 h from conjunction B in 2015-2019 that show no deficit (5; 1.0 ppt each).
Kept: chi2 without the Gaia-period term < 21.0 (95% for 12): Gaia's period error may be underestimated, so that term is
reported per run (chi_gaiaP; 12.7 when the run gives no period difference) and counted per cell (also_gaiaP: chi_gaiaP < 4)
instead of being required. Reference without a third body: chi2 printed first.
Run from the repository root (about 6 minutes, 2 processes):
python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic143047115/nbody.py
Writes nbody-grid.csv (one row per cell) and nbody-kept.csv (every kept run with its predictions)."""
import os, sys, json, csv
import numpy as np, rebound
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from geometry import overlap
G = json.load(open(os.path.join(HERE, 'geometry.json'))); b = [r for r in G['fits_by_r2'] if r['r2'] == 0.025][0]; R1 = G['r1_adopted']; R2 = 0.025; L2 = b['L2']
M1, M2 = 1.3, 0.785; PD = 13.8773729; P1 = PD / 365.25; E1, OM1 = 0.10275, np.radians(246.84); A1 = ((M1 + M2) * P1 ** 2) ** (1 / 3); C = 63241.077
RC = (1 - E1 ** 2) / (1 - E1 * np.sin(OM1))
T = list(csv.DictReader(open(os.path.join(HERE, 'timing.csv'))))
N_T = np.array([int(r['cycle']) for r in T]) + 53; T_T = np.array([float(r['t_mid_model_btjd']) for r in T]); E_T = np.array([float(r['t_err_min']) for r in T]) / 1440
d_obs = np.array([b['delta_36'], b['delta_63'], b['delta_100']]); d_err = np.maximum([b['delta_63_err'], b['delta_100_err']], 0.0015)
N_G = np.arange(-174, -29, 12)                      # Gaia window, cycles from the first sector-36 eclipse (BTJD -131 .. 1869)
VIS = [(-153, 5.28, 0.87), (-62, -6.79, 0.24), (-49, -6.19, 0.22), (-36, -5.41, 0.69), (-36, 4.82, 1.04)]   # cycle, hours from the line, residual ppt (gaia-visits-near-eclipse.csv)
N_F = np.array([153, 154, 180, 206, 233, 259])      # 2027-01-03, 2027-01-17, then about 2028.0, 2029.0, 2030.0, 2031.0
DP_OBS, DP_ERR = 0.003417, 0.00096; TIE_OBS, TIE_ERR = 2.2 / 24, 2.6 / 24
VS = 2 * np.pi / PD * (1 - E1 * np.sin(OM1)) / np.sqrt(1 - E1 ** 2)      # a per day on the sky at conjunction B


def make(P2, m3, e2, inc2, Om2, om2, Ma2, sign=1):
    sim = rebound.Simulation(); sim.units = ('yr', 'AU', 'Msun'); sim.integrator = 'whfast'; sim.dt = sign * P1 / 40
    sim.add(m=M1); sim.add(m=M2, P=P1, e=E1, inc=np.arccos(d_obs[0] / RC), Omega=0, omega=OM1, f=np.radians(270) - OM1)
    if m3 > 0: sim.add(m=m3, P=P2, e=e2, inc=inc2, Omega=Om2, omega=om2, M=Ma2)
    sim.move_to_com(); return sim


def conj(sim, tg):
    """conjunction B nearest tg (yr): returns observed time (yr, light travel of the pair's centre removed) and delta"""
    p = sim.particles
    for _ in range(4):
        sim.integrate(tg); dx, dy = p[1].x - p[0].x, p[1].y - p[0].y; vx, vy = p[1].vx - p[0].vx, p[1].vy - p[0].vy
        step = -(dx * vx + dy * vy) / (vx * vx + vy * vy); tg += step
        if abs(step) < 2e-8: break
    sim.integrate(tg); dx, dy = p[1].x - p[0].x, p[1].y - p[0].y
    zc = (M1 * p[0].z + M2 * p[1].z) / (M1 + M2)
    return tg - zc / C, np.hypot(dx, dy) / A1, p[1].z - p[0].z


def run(par):
    fw = make(*par); bw = make(*par, sign=-1)
    if par[1] > 0:
        p = fw.particles; o1 = p[1].orbit(primary=p[0]); o2 = p[2].orbit(primary=fw.com(first=0, last=2))
        n1 = np.array([np.sin(o1.inc) * np.sin(o1.Omega), -np.sin(o1.inc) * np.cos(o1.Omega), np.cos(o1.inc)])
        n2 = np.array([np.sin(o2.inc) * np.sin(o2.Omega), -np.sin(o2.inc) * np.cos(o2.Omega), np.cos(o2.inc)]); imut = np.degrees(np.arccos(np.clip(n1 @ n2, -1, 1)))
    else: imut = 0.0
    Pc = P1; tf = {}; tb = {}
    ns = sorted(set(N_T) | set(N_F)); prev_n, prev_t = 0, 0.0
    for n in ns:
        t, d, z = conj(fw, prev_t + (n - prev_n) * Pc); tf[n] = (t * 365.25, d)
        if n > prev_n: Pc = (t - prev_t) / (n - prev_n) if prev_n or n > 0 else Pc
        prev_n, prev_t = n, t
    Pc = P1; prev_n, prev_t = 0, tf[0][0] / 365.25
    for n in sorted(set(N_G) | {v[0] for v in VIS}, reverse=True):
        t, d, z = conj(bw, prev_t + (n - prev_n) * Pc); tb[n] = (t * 365.25, d); Pc = (t - prev_t) / (n - prev_n); prev_n, prev_t = n, t
    # line through (observed - simulated) at the six TESS eclipses
    ts = np.array([tf[n][0] for n in N_T]); y = T_T - ts; A = np.array([np.ones(6), N_T]).T
    co, *_ = np.linalg.lstsq(A / E_T[:, None], y / E_T, rcond=None); chi_t = float(np.sum(((y - A @ co) / E_T) ** 2))
    chi_d = float(np.sum(((np.array([tf[N_T[2]][1], tf[N_T[4]][1]]) - d_obs[1:]) / d_err) ** 2))
    ls = np.polyfit(N_T, ts, 1); tg = np.array([tb[n][0] for n in N_G]); lg = np.polyfit(N_G, tg, 1)
    chi_p = ((ls[0] - lg[0] - DP_OBS) / DP_ERR) ** 2
    tie = np.mean(tg - np.polyval(ls, N_G)); chi_w = ((tie - TIE_OBS) / TIE_ERR) ** 2
    chi_v = 0.0
    for n, x, res in VIS:
        off = (tb[n][0] - np.polyval(ls, n)) * 24                   # eclipse later than the line by this many hours
        dep = L2 * overlap(np.array([np.hypot(tb[n][1], VS * (x - off) / 24)]), R1, R2)[0] * 1e3
        chi_v += ((-dep - res) / 1.0) ** 2
    fut = {}
    for n in N_F:
        d = tf[n][1]; fut[n] = (L2 * overlap(np.array([d]), R1, R2)[0] * 1e3, 2 * np.sqrt(max((R1 + R2) ** 2 - d * d, 0)) / VS * 24, (tf[n][0] + co[0] + co[1] * n - (np.polyval(np.polyfit(N_T, T_T, 1, w=1 / E_T), n))) * 1440)
    return dict(chi2=chi_t + chi_d + chi_p + chi_w + chi_v, chi_times=chi_t, chi_delta=chi_d, chi_gaiaP=chi_p, chi_wave=chi_w, chi_visits=chi_v, imut=imut,
                dP_d=ls[0] - lg[0], tie_h=tie * 24, delta_2015=tb[-153][1], fut=fut)


def cell(args):
    P2, m3, e2, N, seed = args; rng = np.random.default_rng(seed); keep = []; best = 1e9
    for _ in range(N):
        par = (P2, m3, e2, np.arccos(rng.uniform(-1, 1)), *rng.uniform(0, 2 * np.pi, 3))
        try: r = run(par)
        except Exception: continue
        best = min(best, r['chi2'] - r['chi_gaiaP'])
        if r['chi2'] - r['chi_gaiaP'] < 21.0: r['par'] = par; keep.append(r)
    return P2, m3, e2, N, best, keep


if __name__ == '__main__':
    import multiprocessing as mp
    os.nice(10)
    r0 = run((1.0, 0.0, 0.0, 0.1, 0, 0, 0)); print('no third body: chi2', {k: round(v, 1) for k, v in r0.items() if k.startswith('chi')}, flush=True)
    cells = [(P2, m3, e2, 400, int(P2 * 1000 + m3 * 10 + e2 * 7)) for P2 in (0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 9.0) for m3 in (0.2, 0.5, 1.0) for e2 in (0.0, 0.4)]
    rows, kept = [], []
    with mp.Pool(2) as pool:
        for P2, m3, e2, N, best, keep in pool.imap(cell, cells):
            mt = M1 + M2 + m3; a2 = (mt * P2 ** 2) ** (1 / 3)
            row = dict(P2_yr=P2, m3_msun=m3, e2=e2, tried=N, kept=len(keep), also_gaiaP=sum(k['chi_gaiaP'] < 4 for k in keep), chi2_min_without_gaiaP=round(best, 1), ltte_min=round(a2 * m3 / mt * 499.0 / 60, 1),
                       K_cm_kms=round(29.78 * a2 * m3 / mt / P2 / np.sqrt(1 - e2 ** 2), 1), sep_mas_at_1kpc=round(a2, 2))
            if keep:
                im = np.array([k['imut'] for k in keep]); row.update(imut_min=round(im.min()), imut_median=round(float(np.median(im))), imut_max=round(im.max()))
                for j, n in enumerate(N_F):
                    dep = np.array([k['fut'][n][0] for k in keep]); row[f'depth_n{n}_p05'] = round(float(np.percentile(dep, 5)), 2); row[f'depth_n{n}_med'] = round(float(np.median(dep)), 2); row[f'depth_n{n}_p95'] = round(float(np.percentile(dep, 95)), 2)
                dt = np.array([k['fut'][153][2] for k in keep]); row['dt153_min_p05'] = round(float(np.percentile(dt, 5)), 1); row['dt153_min_p95'] = round(float(np.percentile(dt, 95)), 1)
            rows.append(row); print(row, flush=True)
            for k in keep:
                kr = dict(P2_yr=P2, m3_msun=m3, e2=e2, inc2_deg=round(np.degrees(k['par'][3]), 1), node2_deg=round(np.degrees(k['par'][4]), 1), peri2_deg=round(np.degrees(k['par'][5]), 1), M2_deg=round(np.degrees(k['par'][6]), 1),
                          imut_deg=round(k['imut'], 1), **{c: round(k[c], 2) for c in ('chi2', 'chi_times', 'chi_delta', 'chi_gaiaP', 'chi_wave', 'chi_visits')}, dP_d=round(k['dP_d'], 5), tie_h=round(k['tie_h'], 2), delta_2015=round(k['delta_2015'], 4))
                for n in N_F: kr[f'depth_n{n}'] = round(k['fut'][n][0], 2); kr[f'T14_n{n}'] = round(k['fut'][n][1], 2); kr[f'dt_n{n}_min'] = round(k['fut'][n][2], 1)
                kept.append(kr)
    keys = list(rows[0]) + sorted({k for r in rows for k in r if k not in rows[0]}, key=lambda k: (k.startswith('dt'), k))
    with open(os.path.join(HERE, 'nbody-grid.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    if kept:
        with open(os.path.join(HERE, 'nbody-kept.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(kept[0])); w.writeheader(); w.writerows(kept)

"""Does R1602's out-of-eclipse light make its eclipse-duration drift? R1602 (TIC 343729156, 1.9957 d) varies by about 12 ppt
out of eclipse in step with the orbit (two unequal brightenings near phases 0.13 and 0.80, about 8.6 and 4.3 ppt above the
dimmest level near 0.45, the shape the same in 2019 and 2024), and its eclipse sits on a slope of that wave. The duration
fits divide each eclipse by a line through the points 0.65-1.6 T14 from its centre, so a wave that changed shape between
2019 and 2024 could move the fitted contacts.

For every SPOC, TESS-SPOC and QLP light curve of R1602 on MAST's bucket (QLP sectors 100 on left out, as in r1602_times.py),
the sector's trapezoid T14 (precession_budget.fitsec, ingress fraction and cadence as precession_cube.py) is fitted three ways:
  line      the duration survey's local line (precession_budget.events), as published
  quad      a local parabola through the points 0.65-3.0 T14 from each centre
  wave      the sector divided first by a Fourier series in orbital phase (harmonics 1-4, fitted to the points more than
            0.07 in phase from the eclipse), then the local line
and the drift is a weighted line through the T14s against time, per product.
Also printed: the wave's peak-to-peak and the slope it puts across the eclipse window, per sector.
Run from this folder: python3 r1602_baseline.py > r1602-baseline-output.txt (writes r1602-baseline.csv)"""
import sys, os, csv, math
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
for p in ('', '../ffi-pixels', '../novelty', '../timing'): sys.path.insert(0, os.path.join(H, p))
import precession_budget as PB, precession_cube as PC, ruwe_all_sectors as RA

K = 'R1602'


def fourier(ph, y, m, nh=4):
    A = np.vstack([np.ones_like(ph)] + [f(2 * np.pi * k * ph) for k in range(1, nh + 1) for f in (np.sin, np.cos)]).T
    b = np.linalg.lstsq(A[m], y[m], rcond=None)[0]
    return A @ b


def events_quad(t, fl, P, T0, T14):
    n0, n1 = math.ceil((t.min() - T0) / P - 0.1), math.floor((t.max() - T0) / P + 0.1)
    T, F, E = [], [], []
    for n in range(n0, n1 + 1):
        tc = T0 + n * P
        w = np.abs(t - tc) < 1.6 * T14; wide = np.abs(t - tc) < 3.0 * T14
        out = wide & (np.abs(t - tc) > 0.65 * T14)
        if w.sum() < 8 or out.sum() < 8 or (np.abs(t - tc) < 0.4 * T14).sum() < 2: continue
        c = np.polyfit(t[out] - tc, fl[out], 2)
        T.append(t[w] - tc); F.append(fl[w] / np.polyval(c, t[w] - tc))
        E.append(np.full(w.sum(), np.std(fl[out] / np.polyval(c, t[out] - tc)) + 1e-6))
    if not T: return None
    return np.concatenate(T), np.concatenate(F), np.concatenate(E), len(T)


def main():
    J = {j[0]: j for j in PC.targets()}
    _, tic, _, P, T0, T14, f, _, _ = J[K]
    rows = []
    for key in RA.keys(tic):
        pr, s = RA.product(key), RA.sector(key)
        if pr == 'qlp' and s >= 100: continue
        r = RA.load(key, raw=(pr == 'qlp'))
        if r is None: continue
        t, fl = r[0], r[1]
        g = np.isfinite(t) & np.isfinite(fl); t, fl = t[g], fl[g] / np.nanmedian(fl[g])
        c = 120 / 86400 if pr == 'spoc' else PC.cad(s)
        ph = ((t - T0) / P + 0.5) % 1 - 0.5
        m = np.abs(ph) > 0.07
        wave = fourier(ph, fl, m)
        gr = np.linspace(-0.5, 0.5, 1001); wg = fourier(gr, np.interp(gr, np.sort(ph), wave[np.argsort(ph)]), np.ones_like(gr, bool))
        p2p = (wg.max() - wg.min()) * 1e3
        sl = (np.interp(1.6 * T14 / P, gr, wg) - np.interp(-1.6 * T14 / P, gr, wg)) * 1e3
        res = {}
        for name, ev in (('line', PB.events(dict(TIME=t, SAP_FLUX=fl, QUALITY=np.zeros(len(t))), P, T0, T14, s)),
                         ('quad', events_quad(t, fl, P, T0, T14)),
                         ('wave', PB.events(dict(TIME=t, SAP_FLUX=fl / wave, QUALITY=np.zeros(len(t))), P, T0, T14, s))):
            fr = PB.fitsec(ev, T14, 0.025, f, c) if ev is not None else None
            res[name] = (fr[0][2] * 24, fr[1][2] * 24, fr[0][1] * 1e3) if fr is not None else None
        if res['line'] is None: continue
        rows.append(dict(product=pr, sector=s, t_mid=round(float(np.median(t)), 2), wave_p2p_ppt=round(p2p, 2), wave_slope_ppt=round(sl, 2),
                         **{f'{n}_{q}': (round(res[n][i], 4) if res[n] else '') for n in ('line', 'quad', 'wave') for i, q in enumerate(('T14_h', 'err_h', 'depth_ppt'))}))
    rows.sort(key=lambda z: (z['t_mid'], z['product']))
    with open(os.path.join(H, 'r1602-baseline.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f'{K} (TIC {tic}), P {P:.5f} d, T14 {T14*24:.2f} h; T14 in hours (error), depth in ppt')
    print('product     sector  wave p2p  slope across window   line                    quad                    wave')
    for z in rows:
        cell = lambda n: f'{z[n+"_T14_h"]:.3f} ({z[n+"_err_h"]:.3f}) {z[n+"_depth_ppt"]:5.1f}' if z[n + '_T14_h'] != '' else '      -        '
        print(f'{z["product"]:10s} {z["sector"]:4d}    {z["wave_p2p_ppt"]:6.1f}   {z["wave_slope_ppt"]:+6.2f}             {cell("line")}   {cell("quad")}   {cell("wave")}')
    print('\nDrift of T14 (minutes per year; weighted line, errors scaled by sqrt(reduced chi2) where above 1)')
    for prod in ('qlp', 'tess-spoc', 'all'):
        for n in ('line', 'quad', 'wave'):
            zz = [z for z in rows if (prod == 'all' or z['product'] == prod) and z[n + '_T14_h'] != '']
            if len(zz) < 3: continue
            x = np.array([z['t_mid'] for z in zz]) / 365.25; y = np.array([z[n + '_T14_h'] for z in zz]) * 60
            e = np.array([z[n + '_err_h'] for z in zz]) * 60; w = 1 / e ** 2
            A = np.vstack([np.ones_like(x), x - x.mean()]).T
            C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y)); ch = float(((y - A @ b) ** 2 * w).sum()); dof = len(y) - 2
            se = math.sqrt(C[1, 1] * max(1, ch / dof))
            print(f'  {prod:9s} {n:5s} {len(zz):3d} sectors  {b[1]:+6.2f} +- {se:4.2f} min/yr  ({b[1]/(T14*1440)*100:+.2f} %/yr)  chi2 {ch:.1f} for {dof}')


if __name__ == '__main__':
    main()

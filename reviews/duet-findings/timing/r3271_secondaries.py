"""R3271 (TIC 410837445): do the secondaries move with the primaries (a third body's light travel) or against them
(apsidal motion)?
r3271_times.py finds the primaries swinging by 17 min between 2019 and 2026 on the house's times. Here both eclipses
are timed on QLP's SAP flux for the sectors on MAST's public bucket (10, 11, 37, 38, 64, 65; QLP ends at 98 there),
quality 0. Each eclipse window (+-1.5 T14) is divided by a line fitted to its out-of-eclipse part; a trapezoid for each
eclipse type (depth, T14, ingress) is fitted to all windows of that type folded on the house's ephemeris (P, T0 of
reviews/2026-12-20-orbit-recheck/timing/stars/410837445.json; secondary phase from that file's secondary_fit), and
then only the centre is fitted per event (shape fixed), errors from the residual scatter. Per sector: weighted mean
O-C of primaries and of secondaries against the ephemeris (secondaries against T0 + (n + phase) P), and the
separation secondary minus primary. Light travel moves both alike (separation steady); apsidal motion moves them
oppositely (separation swings by twice the primaries' swing).
Run from the repository root:  python3 reviews/duet-findings/timing/r3271_secondaries.py > reviews/duet-findings/timing/r3271-secondaries-output.txt
Needs numpy, scipy, astropy. Downloads to ~/.cache/r3271-qlp."""
import os, json, urllib.request
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
TIC = 410837445
SECTORS = (10, 11, 37, 38, 64, 65)
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
CACHE = os.path.expanduser('~/.cache/r3271-qlp'); os.makedirs(CACHE, exist_ok=True)
D = json.load(open(os.path.join(ROOT, '2026-12-20-orbit-recheck', 'timing', 'stars', f'{TIC}.json')))
P, T0, T14 = D['P'], D['T0'], D['T14_h']/24
PH2 = D['secondary_fit']['phase']


def light():
    T, Y, S = [], [], []
    t16 = f'{TIC:016d}'
    for s in SECTORS:
        f = os.path.join(CACHE, f's{s}.fits')
        u = f'{B}s{s:04d}/{t16[0:4]}/{t16[4:8]}/{t16[8:12]}/{t16[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t16}_tess_v01_llc.fits'
        if not os.path.exists(f):
            try: urllib.request.urlretrieve(u, f)
            except Exception as ex: print(f'  sector {s}: no QLP file ({ex})'); continue
        d = fits.open(f)[1].data
        m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['SAP_FLUX'] > 0) & (d['QUALITY'] == 0)
        T.append(np.asarray(d['TIME'][m], float)); Y.append(np.asarray(d['SAP_FLUX'][m], float)/np.nanmedian(d['SAP_FLUX'][m]))
        S.append(np.full(m.sum(), s))
    return np.concatenate(T), np.concatenate(Y), np.concatenate(S)


def trap(x, tc, d, w, ti):
    a = np.abs(x - tc); f = np.zeros_like(x); ti = min(max(ti, 1e-3), w/2)
    f[a <= w/2 - ti] = d; g = (a > w/2 - ti) & (a < w/2); f[g] = d*(w/2 - a[g])/ti
    return 1 - f


def windows(t, y, s, phase):
    out = []
    n0 = np.floor((t.min() - T0)/P) - 1; n1 = np.ceil((t.max() - T0)/P) + 1
    for n in np.arange(n0, n1 + 1):
        c = T0 + (n + phase)*P
        m = np.abs(t - c) < 1.5*T14
        if m.sum() < 20: continue
        tt, yy = t[m], y[m]; oot = np.abs(tt - c) > 0.6*T14
        inn = np.abs(tt - c) < 0.4*T14
        if oot.sum() < 8 or inn.sum() < 4: continue
        if (tt[oot] < c).sum() < 3 or (tt[oot] > c).sum() < 3: continue
        yy = yy/np.polyval(np.polyfit(tt[oot] - c, yy[oot], 1), tt - c)
        out.append(dict(n=int(n), c=c, t=tt, y=yy, sector=int(np.median(s[m]))))
    return out


def shape(ws):
    x = np.concatenate([w['t'] - w['c'] for w in ws]); y = np.concatenate([w['y'] for w in ws])
    r = least_squares(lambda p: trap(x, *p) - y, [0.0, 0.05, T14, T14/4])
    return r.x


def time_events(ws, shp):
    _, d, wd, ti = shp; res = []
    for w in ws:
        f = lambda p: trap(w['t'] - w['c'], p[0], d, wd, ti) - w['y']
        best = None
        for dt0 in np.linspace(-0.03, 0.03, 7):
            r = least_squares(f, [dt0])
            if best is None or r.cost < best.cost: best = r
        sig = np.std(best.fun); J = best.jac
        jj = float((J.T @ J)[0, 0]); err = sig/np.sqrt(jj) if jj > 0 else np.inf
        res.append((w['sector'], w['n'], best.x[0]*1440, err*1440))
    return res


def main():
    t, y, s = light()
    print(f'R3271 (TIC {TIC}): QLP SAP sectors {sorted(set(s.tolist()))}; ephemeris P {P:.6f}, T0 {T0:.5f}, secondary phase {PH2:.4f}, T14 {T14*24:.2f} h')
    per = {}
    for lab, ph in (('primary', 0.0), ('secondary', PH2)):
        ws = windows(t, y, s, ph); shp = shape(ws)
        print(f'  {lab}: {len(ws)} windows; fold shape centre {shp[0]*1440:+.1f} min, depth {shp[1]*1e3:.1f} ppt, T14 {shp[2]*24:.2f} h, ingress {shp[3]*24:.2f} h')
        ev = time_events(ws, shp)
        ok = [e for e in ev if np.isfinite(e[3]) and e[3] < 20]
        per[lab] = {}
        for sec in sorted(set(e[0] for e in ok)):
            g = np.array([(e[2], e[3]) for e in ok if e[0] == sec])
            w = g[:, 1]**-2; m = np.sum(w*g[:, 0])/np.sum(w); err = np.sqrt(1/np.sum(w))
            sc = np.std(g[:, 0])/np.sqrt(len(g)) if len(g) > 1 else err
            per[lab][sec] = (m, max(err, sc), len(g))
            print(f'    s{sec:3d}: {len(g)} events, O-C {m:+6.1f} +- {max(err, sc):.1f} min  (events: {", ".join(f"{v:+.1f}" for v in g[:, 0])})')
    print('  per sector, secondary minus primary (min) and the mean of the two:')
    for sec in sorted(set(per['primary']) & set(per['secondary'])):
        p, s2 = per['primary'][sec], per['secondary'][sec]
        print(f'    s{sec:3d}: separation {s2[0] - p[0]:+6.1f} +- {np.hypot(p[1], s2[1]):.1f}   mean {(s2[0] + p[0])/2:+6.1f} +- {np.hypot(p[1], s2[1])/2:.1f}')
    # pair-level summary (2019, 2021, 2023)
    def wmean(v):
        w = np.array([1/x[1]**2 for x in v]); return np.sum(w*np.array([x[0] for x in v]))/np.sum(w), np.sqrt(1/np.sum(w))
    PAIRS = ((10, 11), (37, 38), (64, 65)); pm = {}
    for lab in ('primary', 'secondary'):
        pairs = []
        for a, b in PAIRS:
            v = [per[lab][k] for k in (a, b) if k in per[lab]]
            if not v: continue
            pm[(lab, a)] = wmean(v)
            pairs.append(f'{a}-{b} {pm[(lab, a)][0]:+.1f} +- {pm[(lab, a)][1]:.1f}')
        print(f'  {lab} by sector pair: ' + '; '.join(pairs))
    # change from 2019 (sectors 10-11) to 2021-23 (37-38 and 64-65 together)
    dif = {}
    for lab in ('primary', 'secondary'):
        late = wmean([pm[(lab, 37)], pm[(lab, 64)]]); early = pm[(lab, 10)]
        dif[lab] = (late[0] - early[0], np.hypot(late[1], early[1]))
    dp, ds = dif['primary'], dif['secondary']
    print(f'  2019 -> 2021-23: primaries move {dp[0]:+.1f} +- {dp[1]:.1f} min, secondaries {ds[0]:+.1f} +- {ds[1]:.1f} min')
    for lab, pred in (('light travel (secondaries move as the primaries)', dp[0]), ('apsidal motion (secondaries move against them)', -dp[0])):
        z = (ds[0] - pred)/np.hypot(ds[1], dp[1])
        print(f'    {lab}: predicted {pred:+.1f}, secondaries off it by {ds[0] - pred:+.1f} min ({z:+.1f} sigma)')


if __name__ == '__main__':
    main()

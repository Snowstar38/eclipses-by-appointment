"""December 20 additions whose eclipse times depart from a line (additions_dec20_etv_sweep.py): do the secondaries move
with the primaries (a third body's light travel) or against them (apsidal motion)?
Per star, the method of r3271_secondaries.py: QLP SAP flux of every sector up to 98 in which the house timed the star
(MAST's public bucket), quality 0; eclipse windows of +-1.5 T14 divided by a line through their out-of-eclipse part;
one trapezoid per eclipse type fitted to the folded windows (house P, T0, T14 and secondary phase from
reviews/2026-12-20-orbit-recheck/timing/stars/<TIC>.json), then each event's centre with the shape held; per-sector
weighted means (error the larger of formal and scatter/sqrt(n)). Then the secondary sector means against the
primary ones: sec = a pri + b. The primary sector means are also compared with the sweep's (additions-dec20-etv-sectors.csv). Light travel gives a = +1; apsidal motion moves the two eclipses oppositely (a < 0, -1
for a nearly circular orbit). Reported: a with its error, and chi2 with a held at +1 and at -1.
Run from the repository root:  python3 reviews/duet-findings/timing/additions_dec20_secondaries.py > reviews/duet-findings/timing/additions-dec20-secondaries-output.txt
Needs numpy, scipy, astropy. Downloads to ~/.cache/dec20-qlp."""
import os, json, urllib.request
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
CACHE = os.path.expanduser('~/.cache/dec20-qlp'); os.makedirs(CACHE, exist_ok=True)
STARS = [('R3164', 370237418), ('R3124', 327712844), ('R3197', 423276920), ('R2958', 54871511), ('R3072', 253525124),
         ('R3107', 309309297), ('R3143', 348761152), ('R3048', 204491943), ('R3091', 287148486), ('R3215', 454543162)]


def light(tic, sectors):
    T, Y, S = [], [], []
    t16 = f'{tic:016d}'
    for s in sectors:
        f = os.path.join(CACHE, f'{tic}_s{s}.fits')
        u = f'{B}s{s:04d}/{t16[0:4]}/{t16[4:8]}/{t16[8:12]}/{t16[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t16}_tess_v01_llc.fits'
        if not os.path.exists(f):
            try: urllib.request.urlretrieve(u, f)
            except Exception: continue
        try: d = fits.open(f)[1].data
        except Exception: continue
        m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['SAP_FLUX'] > 0) & (d['QUALITY'] == 0)
        if m.sum() < 50: continue
        T.append(np.asarray(d['TIME'][m], float)); Y.append(np.asarray(d['SAP_FLUX'][m], float)/np.nanmedian(d['SAP_FLUX'][m]))
        S.append(np.full(m.sum(), s))
    if not T: return None
    return np.concatenate(T), np.concatenate(Y), np.concatenate(S)


def trap(x, tc, d, w, ti):
    a = np.abs(x - tc); f = np.zeros_like(x); ti = min(max(ti, 1e-3), w/2)
    f[a <= w/2 - ti] = d; g = (a > w/2 - ti) & (a < w/2); f[g] = d*(w/2 - a[g])/ti
    return 1 - f


def windows(t, y, s, P, T0, T14, phase):
    out = []
    for n in np.arange(np.floor((t.min() - T0)/P) - 1, np.ceil((t.max() - T0)/P) + 2):
        c = T0 + (n + phase)*P
        m = np.abs(t - c) < 1.5*T14
        if m.sum() < 15: continue
        tt, yy = t[m], y[m]; oot = np.abs(tt - c) > 0.6*T14; inn = np.abs(tt - c) < 0.4*T14
        if oot.sum() < 6 or inn.sum() < 3 or (tt[oot] < c).sum() < 3 or (tt[oot] > c).sum() < 3: continue
        yy = yy/np.polyval(np.polyfit(tt[oot] - c, yy[oot], 1), tt - c)
        out.append(dict(c=c, t=tt, y=yy, sector=int(np.median(s[m]))))
    return out


def sector_times(ws, T14):
    x = np.concatenate([w['t'] - w['c'] for w in ws]); y = np.concatenate([w['y'] for w in ws])
    shp = least_squares(lambda p: trap(x, *p) - y, [0.0, 0.05, T14, T14/4]).x
    ev = []
    for w in ws:
        f = lambda p: trap(w['t'] - w['c'], p[0], *shp[1:]) - w['y']
        best = min((least_squares(f, [d0]) for d0 in np.linspace(-0.03, 0.03, 7)), key=lambda r: r.cost)
        jj = float((best.jac.T @ best.jac)[0, 0])
        if jj <= 0: continue
        err = np.std(best.fun)/np.sqrt(jj)*1440
        if err < 30: ev.append((w['sector'], best.x[0]*1440, err))
    out = {}
    for s in sorted(set(e[0] for e in ev)):
        g = np.array([(e[1], e[2]) for e in ev if e[0] == s]); w = g[:, 1]**-2
        m = np.sum(w*g[:, 0])/np.sum(w); err = np.sqrt(1/np.sum(w))
        if len(g) > 1: err = max(err, np.std(g[:, 0])/np.sqrt(len(g)))
        out[s] = (m, err, len(g))
    return shp, out


def main():
    import pandas as pd
    house = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'additions-dec20-etv-sectors.csv'))
    agree = []
    print('Secondaries against primaries for the December 20 timing departures (QLP SAP, sectors <= 98)')
    for name, tic in STARS:
        d = json.load(open(os.path.join(ROOT, '2026-12-20-orbit-recheck', 'timing', 'stars', f'{tic}.json')))
        P, T0, T14 = d['P'], d['T0'], d['T14_h']/24
        ph2 = (d.get('secondary_fit') or {}).get('phase')
        secs = sorted(set(int(e['sector']) for e in d['events'] if e.get('good') and int(e['sector']) <= 98))
        L = light(tic, secs)
        if L is None or ph2 is None: print(f'\n{name}: no light curve or no secondary'); continue
        t, y, s = L
        wp = windows(t, y, s, P, T0, T14, 0.0); wsec = windows(t, y, s, P, T0, T14, ph2)
        if len(wp) < 3 or len(wsec) < 3: print(f'\n{name}: too few windows'); continue
        sp, pp = sector_times(wp, T14); ss, ps = sector_times(wsec, T14)
        print(f'\n{name} (TIC {tic}): P {P:.5f}, secondary phase {ph2:.4f}; primary {sp[1]*1e3:.0f} ppt, secondary {ss[1]*1e3:.0f} ppt')
        for k in pp:
            g = house[(house.tic == tic) & (house.sector == k)]
            if len(g): agree.append(pp[k][0] - float(g.oc_min.values[0]))
        common = [k for k in pp if k in ps]
        for k in common:
            print(f'   s{k:3d}: primary {pp[k][0]:+6.1f} +- {pp[k][1]:.1f} ({pp[k][2]}), secondary {ps[k][0]:+6.1f} +- {ps[k][1]:.1f} ({ps[k][2]})')
        if len(common) < 3: print('   fewer than three sectors with both'); continue
        x = np.array([pp[k][0] for k in common]); ex = np.array([pp[k][1] for k in common])
        yv = np.array([ps[k][0] for k in common]); ey = np.array([ps[k][1] for k in common])
        def chi(a):
            e2 = ey**2 + (a*ex)**2; b = np.sum((yv - a*x)/e2)/np.sum(1/e2)
            return float(np.sum((yv - a*x - b)**2/e2))
        grid = np.linspace(-3, 3, 601); c = np.array([chi(a) for a in grid]); ab = grid[c.argmin()]
        ok = grid[c <= c.min() + 1]
        print(f'   secondary = a x primary + b over {len(common)} sectors (primary range {x.max() - x.min():.1f} min): '
              f'a {ab:+.2f} ({ok.min():+.2f} to {ok.max():+.2f}), chi2 {c.min():.1f}; at a = +1 (light travel) {chi(1.0):.1f}, '
              f'at a = -1 (apsidal) {chi(-1.0):.1f}, for {len(common) - 1} dof')
    a = np.array(agree)
    print(f'\nPrimary sector means here minus the house sweep\'s (additions-dec20-etv-sectors.csv): {len(a)} sectors, '
          f'median {np.median(a):+.2f} min, rms {np.sqrt(np.mean((a - np.median(a))**2)):.2f}, largest {np.abs(a - np.median(a)).max():.1f}')


if __name__ == '__main__':
    main()

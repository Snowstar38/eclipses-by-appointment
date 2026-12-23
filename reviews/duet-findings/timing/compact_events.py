"""Per-eclipse times from TESS's full-frame cubes for the catalogue rows whose Gaia DR4 outer orbit is compact (outer period
under twenty eclipse periods) and that no timing here has followed eclipse by eclipse: R1485 (TIC 357041465, 4.800 d; DR4
Orbital 78.59 d, i 91 +- 6 deg), R902 (TIC 292951454, 4.578 d; Orbital 47.73 d, i 75.5 +- 8.1 deg) and R1026 (TIC 155675618,
3.238 d; AstroSpectroSB1 58.38 d, e 0.33, i 93.4 +- 1.9 deg, significance 33), R2102 (TIC 60551295, 13.343 d; Orbital
363.50 d, i 99 +- 6 deg, significance 11.1) and R2964 (TIC 62321464, 3.698 d; DR4 outer period 99.35 d from the house's
census, significance 16.1) and R2260 (TIC 165597503, 10.665 d; Orbital 406.70 d, i 93.4 +- 1.9 deg, significance 33.5),
and R1738 (TIC 75323361, 11.093 d; Orbital 291.92 d, i 82.5 +- 2.6 deg, significance 12.1). The method is r1155_events.py's: each sector's
3x3 cube light curve (cube_retime.cube_lc), windows centred on the dip itself, one trapezoid per eclipse kind and camera, each
eclipse's centre fitted with that shape held; a kind whose trapezoid on a camera is under 2 ppt deep, and an event with no
finite error, is not timed. The primary epoch and the secondary's phase are found on the first sector by
folding at the tabled period (deepest 2-h bin; deepest bin more than 0.15 in phase from it). An event more than 60 min from
the median of its kind's events within two cycles is a window centred on the wrong dip and is dropped, worst first. Light
curves are cached in cube-lc-cache/ (not in the repo).
Run from the repository root (network):  python3 reviews/duet-findings/timing/compact_events.py R1485 [R902 R1026]
Writes reviews/duet-findings/timing/<row>-events.csv (name, kind, sector, cycle, btjd, err_min, camera, depth)."""
import os, sys, csv
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..', 'ffi-pixels'), os.path.join(HERE, '..', 'novelty'),
          os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts')):
    sys.path.insert(0, p)
argv = sys.argv; sys.argv = [argv[0]]
import cube_retime as CR  # noqa: E402
sys.argv = argv
from additions_dec20_secondaries import trap  # noqa: E402
CFG = {'R1485': (179.566042, -78.577528, 4.799513, [11, 12, 38, 39, 65, 66, 93]),
       'R902': (107.654329, 2.508532, 4.5779489, [7, 33, 87, 111]),
       'R1026': (281.689289, -25.885927, 3.237947, [92]),
       'R2102': (112.796968, -45.555171, 13.3430761, [35, 8, 61, 87, 89]),   # folded on 35: sector 8's gap hides a secondary
       'R2964': (79.64676, 24.589503, 3.69784208, [43, 44, 45, 71]),
       'R2260': (227.205532, 57.482647, 10.66497349, [49, 50, 76, 77, 16, 22, 23]),
       'R1738': (331.986875, -15.490722, 11.093299, [42, 92])}
HW, OUT = 0.45, 0.17
CACHE = os.environ.get("CUBE_CACHE", os.path.join(HERE, "cube-lc-cache"))
RA = DEC = P = T0 = PH2 = None


def get_lc(name, s):
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, f'{name}-s{s}.npz')
    if os.path.exists(fn):
        z = np.load(fn); return z['t'], z['f'], int(z['cam']), int(z['ccd'])
    r = CR.cube_lc(s, RA, DEC)
    if r is None: return None
    np.savez(fn, t=r[0], f=r[1], cam=r[2], ccd=r[3]); return r


def ephem_from(t, f, p):
    """Primary epoch (deepest 2-h phase bin) and secondary phase, on one sector folded at the tabled period."""
    nb = max(int(p * 12), 24); ph = ((t - t[0]) / p) % 1
    b = np.array([np.median(f[(ph >= i / nb) & (ph < (i + 1) / nb)]) if ((ph >= i / nb) & (ph < (i + 1) / nb)).sum() > 3 else np.nan
                  for i in range(nb)])
    i0 = int(np.nanargmin(b)); t0 = t[0] + (i0 + 0.5) / nb * p
    d = np.array([min(abs(i - i0), nb - abs(i - i0)) / nb for i in range(nb)])
    bb = np.where(d > 0.15, b, np.nan); i2 = int(np.nanargmin(bb))
    ph2 = ((i2 - i0) / nb) % 1
    return t0, ph2, (1 - b[i0]) * 1e3, (1 - b[i2]) * 1e3


def windows(t, f, s, cam):
    ws = []
    for n in range(int(np.floor((t.min() - T0)/P)) - 1, int(np.ceil((t.max() - T0)/P)) + 2):
        for kind, ph in (('pri', 0.0), ('sec', PH2)):
            c = T0 + (n + ph)*P; m = np.abs(t - c) < 0.4
            if m.sum() < 30: continue
            # the eclipses sit hours off any one ephemeris here, so each window is centred on the dip itself: the lowest
            # point of a 1-h running median within +-0.4 d of the tabled ephemeris
            tt, ff = t[m], f[m]; sm = np.array([np.median(ff[np.abs(tt - x) < 1/48]) for x in tt])
            c = tt[np.argmin(sm)]; m = np.abs(t - c) < HW
            if m.sum() < 30: continue
            x, y = t[m] - c, f[m]; o = np.abs(x) > OUT
            if (x[o] < 0).sum() < 10 or (x[o] > 0).sum() < 10 or (np.abs(x) < 0.12).sum() < 15: continue
            k = np.polyfit(x[o], y[o], 1); ws.append(dict(kind=kind, cycle=n, c=c, x=x, y=y/np.polyval(k, x), sector=s, cam=cam))
    return ws


def main(name):
    global RA, DEC, P, T0, PH2
    RA, DEC, P, SECTORS = CFG[name]
    ws = []; first = True
    for s in SECTORS:
        try: r = get_lc(name, s)
        except Exception as ex: print(f'sector {s}: cube failed {repr(ex)[:80]}'); continue
        if r is None: print(f'sector {s}: star not on a cube'); continue
        t, f, cam, ccd = r; print(f'sector {s}: camera {cam} CCD {ccd}, {len(t)} frames, BTJD {t.min():.2f}-{t.max():.2f}')
        if first:
            T0, PH2, d1, d2 = ephem_from(t, f, P); first = False
            print(f'  fold: primary epoch BTJD {T0:.4f}, secondary phase {PH2:.3f}, bin depths {d1:.1f} and {d2:.1f} ppt')
        ws += windows(t, f, s, cam)
    rows = []
    for kind in ('pri', 'sec'):
        for cam in sorted({w['cam'] for w in ws}):
            g = [w for w in ws if w['kind'] == kind and w['cam'] == cam]
            if not g: continue
            # first pass: shape on the windows as predicted; then re-centre each and refit the shape on the re-centred set
            sh = least_squares(lambda p: trap(np.concatenate([w['x'] for w in g]), *p) - np.concatenate([w['y'] for w in g]),
                               [0.0, 0.15, 0.2, 0.06]).x
            for it in range(2):
                cen = []
                for w in g:
                    fr = lambda p: trap(w['x'], p[0], *sh[1:]) - w['y']
                    b = min((least_squares(fr, [d0]) for d0 in np.linspace(-0.08, 0.08, 9)), key=lambda q: q.cost); cen.append(b)
                xs = np.concatenate([w['x'] - b.x[0] for w, b in zip(g, cen)]); ys = np.concatenate([w['y'] for w in g])
                sh = least_squares(lambda p: trap(xs, *p) - ys, sh).x; sh[0] = 0.0
            print(f'  {kind} camera {cam}: {len(g)} eclipses, trapezoid depth {sh[1]*1e3:.1f} ppt, T14 {sh[2]*24:.2f} h, ingress {sh[3]*24:.2f} h')
            if sh[1] < 0.002:   # a kind this shallow on a camera is noise, not an eclipse (R2964's secondaries)
                print(f'  {kind} camera {cam}: depth {sh[1]*1e3:.1f} ppt, under 2 ppt: not timed'); continue
            for w, b in zip(g, cen):
                jj = float((b.jac.T @ b.jac)[0, 0]); err = np.std(b.fun)/np.sqrt(jj)*1440 if jj > 0 else np.inf
                if not np.isfinite(err): continue
                rows.append(dict(kind=kind, sector=w['sector'], cycle=w['cycle'], btjd=w['c'] + b.x[0], err_min=err, camera=cam,
                                 depth=sh[1]))
    rows.sort(key=lambda r: r['btjd'])
    # a window centred on the wrong dip (a gap edge or a systematic) lands hours off; drop any event more than 60 min from the
    # median of the same kind's events within two cycles of it
    oc = lambda r: (r['btjd'] - (T0 + (r['cycle'] + (PH2 if r['kind'] == 'sec' else 0))*P))*1440
    while True:   # drop the worst offender, then look again, so one bad event cannot condemn its neighbour
        dev = []
        for r in rows:
            nb = [oc(q) for q in rows if q is not r and q['kind'] == r['kind'] and abs(q['cycle'] - r['cycle']) <= 2]
            dev.append(abs(oc(r) - np.median(nb)) if nb else 0.0)
        if not dev or max(dev) <= 60: break
        j = int(np.argmax(dev)); r = rows.pop(j)
        print(f"  dropped {r['kind']} s{r['sector']} n{r['cycle']}: {dev[j]:.0f} min from its neighbours")
    for r in rows:
        oc = (r['btjd'] - (T0 + (r['cycle'] + (PH2 if r['kind'] == 'sec' else 0))*P))*1440
        print(f"  {r['kind']} s{r['sector']} n{r['cycle']:4d} camera {r['camera']} BTJD {r['btjd']:.5f} +- {r['err_min']:.2f} min, O-C {oc:+8.1f} min (tabled P)")
    with open(os.path.join(HERE, f'{name.lower()}-events.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'kind', 'sector', 'cycle', 'btjd', 'err_min', 'camera', 'depth'])
        for r in rows: w.writerow([name, r['kind'], r['sector'], r['cycle'], f"{r['btjd']:.6f}", f"{r['err_min']:.2f}", r['camera'], f"{r['depth']:.4f}"])


if __name__ == '__main__':
    for nm in sys.argv[1:] or ['R1485']:
        print(f'=== {nm}'); main(nm)

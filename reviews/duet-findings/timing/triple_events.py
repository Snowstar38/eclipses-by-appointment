"""Per-eclipse times, primaries and secondaries, for the December 20 timing triples whose secondaries swing further
than their primaries (R3164, R3124; additions-dec20-secondaries-output.txt), for three-body fits.
Method of additions_dec20_secondaries.py (QLP SAP flux, quality 0, every sector up to 98 the house timed; eclipse
windows of +-1.5 T14 divided by a line through their out-of-eclipse part; one trapezoid per eclipse type fitted to the
folded windows, then each event's centre with the shape held), but each event kept: absolute BTJD mid-time and its
formal error (residual rms / sqrt(J^T J)). Events whose window is cut by a gap (fewer than 3 points on either side
or in the middle third) are dropped by the window test. Sectors past 98 (no QLP on the bucket) come from the
full-frame cubes (cube_retime.cube_lc: 3x3 aperture at the cube WCS position, cube times moved to the star), with their
own trapezoid shape per eclipse type (the aperture dilutes differently).
Run from the repository root:  python3 reviews/duet-findings/timing/triple_events.py R3164 > ...  (or R3124)
Writes reviews/duet-findings/timing/<name>-events.csv (name, kind, sector, cycle, btjd, err_min)."""
import os, sys, json, csv
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from additions_dec20_secondaries import light, trap, windows, ROOT
STARS = {'R3164': 370237418, 'R3124': 327712844, 'R2215': 137544508}
DEC19 = {'R2215'}   # December 19 additions: ephemeris from the fold review's phot.json, QLP clock-fault sectors left out
BADCLOCK = {14, 15, 80, 83, 85}
CUBES = {'R3124': [101, 102, 103, 104]}   # 2026 sectors past QLP on the bucket: full-frame cubes


def events(ws, T14, P, T0, kind, phase):
    x = np.concatenate([w['t'] - w['c'] for w in ws]); y = np.concatenate([w['y'] for w in ws])
    shp = least_squares(lambda p: trap(x, *p) - y, [0.0, 0.05, T14, T14/4]).x
    out = []
    for w in ws:
        f = lambda p: trap(w['t'] - w['c'], p[0], *shp[1:]) - w['y']
        best = min((least_squares(f, [d0]) for d0 in np.linspace(-0.03, 0.03, 7)), key=lambda r: r.cost)
        jj = float((best.jac.T @ best.jac)[0, 0])
        if jj <= 0: continue
        err = np.std(best.fun)/np.sqrt(jj)*1440
        if err >= 30: continue
        n = int(round((w['c'] - T0)/P - phase))
        out.append(dict(kind=kind, sector=w['sector'], cycle=n, btjd=w['c'] + best.x[0], err_min=err,
                        oc_min=best.x[0]*1440))
    return shp, out


def main(name):
    tic = STARS[name]
    if name in DEC19:
        d = json.load(open(os.path.join(ROOT, '2026-12-19-dr4-fold-review', 'stars', str(tic), 'phot.json')))
        P, T0, T14 = d['P'], d['T0'], d['T14_h']/24; ph2 = d['secondary_fit']['phase']
        secs = sorted(set(int(s) for s in d['sectors_data'] if int(s) <= 98) - BADCLOCK)
    else:
        d = json.load(open(os.path.join(ROOT, '2026-12-20-orbit-recheck', 'timing', 'stars', f'{tic}.json')))
        P, T0, T14 = d['P'], d['T0'], d['T14_h']/24; ph2 = d['secondary_fit']['phase']
        secs = sorted(set(int(e['sector']) for e in d['events'] if e.get('good') and int(e['sector']) <= 98)
                      | set(int(s) for s in d['sectors_with_eclipse'] if int(s) <= 98))
    t, y, s = light(tic, secs)
    sp, ep = events(windows(t, y, s, P, T0, T14, 0.0), T14, P, T0, 'pri', 0.0)
    ss, es = events(windows(t, y, s, P, T0, T14, ph2), T14, P, T0, 'sec', ph2)
    print(f'{name} (TIC {tic}): house P {P:.6f} T0 {T0:.5f} secondary phase {ph2:.4f}; sectors {secs}')
    print(f'  primary trapezoid depth {sp[1]*1e3:.0f} ppt width {sp[2]*24:.2f} h; secondary {ss[1]*1e3:.0f} ppt {ss[2]*24:.2f} h')
    if CUBES.get(name):
        argv, sys.argv = sys.argv, [sys.argv[0]]
        import cube_retime as CR
        sys.argv = argv
        h = pd.read_csv(os.path.join(ROOT, '..', 'catalogue', 'systems-table.csv')); h = h[h.row_id == name].iloc[0]
        T, Y, S = [], [], []
        for c in CUBES[name]:
            r = CR.cube_lc(c, h.ra_deg, h.dec_deg)
            if r is None: continue
            T.append(r[0]); Y.append(r[1]); S.append(np.full(len(r[0]), c))
        t, y, s = np.concatenate(T), np.concatenate(Y), np.concatenate(S)
        cp, cep = events(windows(t, y, s, P, T0, T14, 0.0), T14, P, T0, 'pri', 0.0)
        cs, ces = events(windows(t, y, s, P, T0, T14, ph2), T14, P, T0, 'sec', ph2)
        print(f'  cube sectors {CUBES[name]}: primary trapezoid depth {cp[1]*1e3:.0f} ppt width {cp[2]*24:.2f} h; secondary {cs[1]*1e3:.0f} ppt {cs[2]*24:.2f} h')
        ep += cep; es += ces
    rows = sorted(ep + es, key=lambda r: r['btjd'])
    for r in rows:
        print(f"  {r['kind']} s{r['sector']:3d} n{r['cycle']:5d} {r['btjd']:.5f} O-C {r['oc_min']:+7.1f} +- {r['err_min']:.1f} min")
    with open(os.path.join(HERE, f'{name.lower()}-events.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'kind', 'sector', 'cycle', 'btjd', 'err_min'])
        for r in rows: w.writerow([name, r['kind'], r['sector'], r['cycle'], f"{r['btjd']:.6f}", f"{r['err_min']:.2f}"])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'R3164')

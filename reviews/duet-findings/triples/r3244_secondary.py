"""R3244 (TIC 234331676): the secondary eclipse's offset from the midpoint of its two neighbouring primaries, per sector
pair, as an independent check of the house's trapezoid timings. Method: every QLP secondary window of r3244_model.py
(SAP flux, quality 0, sector clock corrections); a per-window straight baseline solved linearly at each trial offset;
the secondary's shape is the physical occultation of r3241_model.flux with r3244-model-best.json's radii, surface-
brightness ratio and each pair's |cos i| (esw 0; --esw sets it), its depth scaled freely, one depth per pair. The
neighbouring primaries come from a quadratic through that pair's cube times (r3244-cube-times.csv, used == 1), so the
offset is free of the pair's own timing curve. Offset scanned -6..0 h in 1-min steps; error from the delta-chi2 = 1
profile after rescaling chi2/dof to 1, and the larger of that and a leave-one-window-out jackknife.
e cos w to first order = (pi/2) (offset / P), offset in days.
Run from the repository root:
  python3 reviews/duet-findings/triples/r3244_secondary.py > reviews/duet-findings/triples/r3244-secondary-output.txt
  python3 reviews/duet-findings/triples/r3244_secondary.py --esw 0.07 >> reviews/duet-findings/triples/r3244-secondary-output.txt"""
import os, sys, math, json, argparse
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3244_model as RM
M = RM.M
ap = argparse.ArgumentParser(); ap.add_argument('--esw', type=float, default=0.0); a = ap.parse_args()
B = json.load(open(os.path.join(HERE, 'r3244-model-best.json')))
cube = pd.read_csv(os.path.join(HERE, 'r3244-cube-times.csv')); cube = cube[cube.used == 1]
ev = [e for e in M.load() if e['kind'] == 'S']
OFF = np.arange(-6*60, 1)/1440.0
print(f'R3244 secondary offsets from mid-primaries (template, esw {a.esw}); P {M.P:.6f} d')
print(' pair    year     n_win  offset_h   err_h   jack_h  e cos w   depth_ppt  dchi2_vs_none  chi2/dof')
res = []
for k, g in enumerate(M.GROUPS):
    W = [e for e in ev if e['sector'] in g]
    cc = cube[cube.sector.isin(g)]
    q = np.polyfit(cc.cycle.values, cc.t_cube.values - M.T0 - cc.cycle.values*M.P, 2)
    tp = lambda n: M.T0 + n*M.P + np.polyval(q, n)
    mids = [0.5*(tp(e['cycle']) + tp(e['cycle'] + 1)) for e in W]
    ci = B['cos_i'][k]; ecw = -0.023
    sig = 1.5e-3

    def chi_at(off, use):
        A_rows, y_all, cols = [], [], 2*len(use) + 1
        for j, i in enumerate(use):
            e = W[i]; dt = e['t'] - mids[i] - off
            tmpl = M.flux(dt, 'S', ci, ecw, a.esw, B['r1'], B['r2'], B['J'], B['L3'], e['cad']) - 1.0
            X = np.zeros((len(dt), cols)); X[:, 2*j] = 1; X[:, 2*j + 1] = e['t'] - e['t'].mean(); X[:, -1] = tmpl
            A_rows.append(X); y_all.append(e['y'])
        X = np.vstack(A_rows); y = np.concatenate(y_all)
        c, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ c
        return float(np.sum((r/sig)**2)), c[-1], len(y) - cols

    allw = list(range(len(W)))
    prof = np.array([chi_at(o, allw)[0] for o in OFF])
    ib = int(np.argmin(prof)); best = OFF[ib]; chi, scale, dof = chi_at(best, allw)
    # null: no secondary
    Xn = []; yn = []
    for j, e in enumerate(W):
        X = np.zeros((len(e['t']), 2*len(W))); X[:, 2*j] = 1; X[:, 2*j + 1] = e['t'] - e['t'].mean(); Xn.append(X); yn.append(e['y'])
    Xn = np.vstack(Xn); yn = np.concatenate(yn); cn, *_ = np.linalg.lstsq(Xn, yn, rcond=None)
    chin = float(np.sum(((yn - Xn @ cn)/sig)**2))
    red = chi/dof; pr = (prof - chi)/red
    inside = OFF[pr <= 1.0]; err = (inside.max() - inside.min())/2
    jk = []
    for drop in allw:
        use = [i for i in allw if i != drop]
        pp = [chi_at(o, use)[0] for o in OFF[max(0, ib - 120):ib + 121]]
        jk.append(OFF[max(0, ib - 120) + int(np.argmin(pp))])
    jk = np.array(jk); n = len(jk); jerr = math.sqrt((n - 1)/n*np.sum((jk - jk.mean())**2))
    depth = -scale*(M.flux(np.array([0.0]), 'S', ci, ecw, a.esw, B['r1'], B['r2'], B['J'], B['L3'], 1e-4)[0] - 1)*1e3
    ecosw = math.pi/2*best/M.P
    yr = [2018.64, 2020.65, 2023.65, 2025.64][k]
    res.append(dict(pair=f'{g[0]}-{g[1]}', year=yr, n=len(W), off_h=best*24, err_h=max(err, jerr)*24, ecosw=ecosw))
    print(f' {g[0]:>3}-{g[1]:<3} {yr:.2f}  {len(W):5d}  {best*24:8.2f}  {err*24:6.2f}  {jerr*24:6.2f}  {ecosw:8.4f}  {depth:8.2f}  {(chin - chi)/red:10.0f}  {red:8.2f}')
r = pd.DataFrame(res); w = 1/r.err_h**2
s = np.polyfit(r.year, r.off_h, 1, w=np.sqrt(w))
print(f' weighted line: {s[0]:+.3f} h/yr, so {s[0]*(r.year.max() - r.year.min()):+.2f} h over {r.year.max() - r.year.min():.1f} yr')

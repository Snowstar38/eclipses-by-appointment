"""R2347 (TIC 234527336): ASAS-SN's own points, timed with primaries and secondaries apart.
Data: r2347-asassn-sp3.csv (ASAS-SN Sky Patrol V3, 3-pixel aperture, 5,198 g points 2017.7-2026.9 and 846 V points
2014.4-2018.7; pulled by the house). Kept: quality 0 or 4, flux error under 1.5 mJy. Each camera, band and half-year is
divided by its median out of eclipse (points more than 0.35 d from any predicted eclipse), and its errors are scaled to
the robust scatter of those points; points more than 5 robust sigma off out of eclipse are dropped.
Reference: the three-body solution with the 3-min floor (r2347-nbody-asassn-floor.json, P2 233.7 d), which gives every
primary's and secondary's conjunction time and the pair's |cos i| at it. Eclipse shape: r2347_model.py's two limb-darkened
spheres with the g-band surface-brightness ratio and third light of that fit (J_g 0.909, L3_g 0.074; V the same), e cos w
on the line through r2347_model.py's three epochs, e sin w -0.004.
Per half-year (and per kind): time shift against the reference on a 1-min grid, with one depth scale for the half-year
(fitted linearly). Errors: chi2 scaled to the half-year's reduced chi2, and 60 injections (the reference eclipses at the
fitted shift and scale, added to the half-year's out-of-eclipse residuals drawn at random) for the spread.
Modes: (none) the half-year table; --windows the same in windows centred on the TESS-era epochs; --fold the folded points.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_asassn_points.py > reviews/duet-findings/triples/r2347-asassn-points-output.txt
Writes r2347-asassn-points.csv. Needs numpy, scipy, pandas, rebound."""
import os, sys, json, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_asassn as A
import r2347_model as M

BEST = A.BEST
FL = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
X, (JG, L3G, _) = FL['x'], FL['nuis']
P = A.LINE_P; T0 = A.LINE_T0
EPT = np.array([2087.0, 3183.0, 3906.0]); EPE = np.array([e[1] for e in BEST['epochs']])
ECW_LINE = np.polyfit(EPT, EPE, 1)
ESW = -0.004
WIN = 0.35            # d either side of a conjunction counted as "in window" (eclipses last <= 0.26 d)


def yr(t): return 2014.936 + t/365.25


def load():
    d = pd.read_csv(os.path.join(HERE, 'r2347-asassn-sp3.csv'), comment='#')
    d = d[d.quality.isin([0, 4]) & (d.flux_err < 1.5) & np.isfinite(d.flux)].copy()
    d['t'] = d.bjd - 2457000.0
    return d.sort_values('t').reset_index(drop=True)


def events(tmin, tmax):
    n = np.arange(math.floor((tmin - T0)/P) - 1, math.ceil((tmax - T0)/P) + 2)
    ts = np.r_[T0 + n*P, T0 + (n + 0.5733)*P]; ks = np.r_[['P']*len(n), ['S']*len(n)]
    o = np.argsort(ts); ts, ks = ts[o], ks[o]
    r = A.at(X, ts, ks)
    return pd.DataFrame(dict(nominal=ts, kind=ks, t=r[0], ci=np.abs(r[1])))


def assign(d, ev):
    """nearest predicted event (by kind) for each point"""
    tt = ev.t.values; j = np.clip(np.searchsorted(tt, d.t.values), 1, len(tt) - 1)
    j = np.where(np.abs(d.t.values - tt[j - 1]) < np.abs(d.t.values - tt[j]), j - 1, j)
    d['ev'] = j; d['dt'] = d.t.values - tt[j]; d['kind'] = ev.kind.values[j]; d['ci'] = ev.ci.values[j]
    return d


def normalise(d):
    d['half'] = np.floor(yr(d.t.values)*2)/2
    d['y'] = np.nan; d['e'] = np.nan
    for _, g in d.groupby(['band', 'camera', 'half']):
        oot = np.abs(g.dt) > WIN
        if oot.sum() < 8: continue
        med = np.median(g.flux[oot]); y = g.flux/med
        rs = 1.4826*np.median(np.abs(y[oot] - 1)); fe = g.flux_err/med
        sc = max(rs/np.median(fe[oot]), 1.0)
        d.loc[g.index, 'y'] = y; d.loc[g.index, 'e'] = fe*sc
    d = d[np.isfinite(d.y)]
    bad = (np.abs(d.dt) > WIN) & (np.abs(d.y - 1) > 5*d.e)
    return d[~bad].copy()


GRID = np.arange(-0.5, 0.5001, 0.0005)
_TAB = {}


def table(j, kind, ci, t):
    """loss of event j on GRID (cached): r2347_model's shape at that event's |cos i| and e cos w"""
    if j not in _TAB:
        _TAB[j] = 1 - M.flux(GRID, kind, ci, np.polyval(ECW_LINE, t), ESW, BEST['r1'], BEST['r2'], JG, L3G, 0.001)
    return _TAB[j]


def template(dt, ev, kind, ci, t):
    """eclipse loss (1 - flux) of the reference geometry, per point"""
    out = np.zeros(len(dt))
    for j in np.unique(ev):
        m = ev == j; k = np.argmax(m)
        out[m] = np.interp(dt[m], GRID, table(j, kind[k], ci[k], t[k]), left=0.0, right=0.0)
    return out


SH = np.arange(-150, 151, 1.0)


def scan(g, which=('P', 'S'), y=None):
    """chi2 against shift (min) with a free depth scale; returns chi2 array, best shift, best scale"""
    m = g.kind.isin(which).values & (np.abs(g.dt.values) < WIN + 0.11)
    dt, kind, ci, t, e, evj = g.dt.values[m], g.kind.values[m], g.ci.values[m], g.t.values[m], g.e.values[m], g.ev.values[m]
    yy = (g.y.values if y is None else y)[m]
    c2 = np.empty(len(SH)); sc = np.empty(len(SH))
    for i, s in enumerate(SH):
        L = template(dt - s/1440, evj, kind, ci, t)
        w = 1/e**2; den = np.sum(w*L*L)
        a = np.sum(w*L*(1 - yy))/den if den > 0 else 0.0
        c2[i] = np.sum(w*(1 - yy - a*L)**2); sc[i] = a
    i = int(np.argmin(c2))
    return c2, SH[i], sc[i], int(np.sum(template(dt - SH[i]/1440, evj, kind, ci, t) > 0.005))


def errors(c2, n):
    """1-sigma half-width from chi2 scaled to its reduced value"""
    red = max(c2.min()/max(n - 2, 1), 1.0); dc = (c2 - c2.min())/red
    ok = SH[dc <= 1.0]
    return (ok.max() - ok.min())/2 if len(ok) else np.nan


def inject(g, which, s0, a0, rng, n=60):
    m = np.abs(g.dt.values) < WIN + 0.11
    res = (g.y.values - 1)[np.abs(g.dt.values) > WIN]; err = g.e.values[np.abs(g.dt.values) > WIN]
    z = res/err
    L = template(g.dt.values - s0/1440, g.ev.values, g.kind.values, g.ci.values, g.t.values)
    out = []
    for _ in range(n):
        y = np.ones(len(g)); y[m] = 1 - a0*L[m] + rng.choice(z, m.sum())*g.e.values[m]
        out.append(scan(g, which, y)[1])
    return np.std(out), np.mean(out)


if __name__ == '__main__':
    d = load()
    ev = events(d.t.min(), d.t.max())
    d = normalise(assign(d, ev))
    print(f'{len(d)} points kept (g {np.sum(d.band == "g")}, V {np.sum(d.band == "V")}); '
          f'{np.sum(np.abs(d.dt) < 0.13)} within 0.13 d of a predicted eclipse')
    print(f'reference: 3-min-floor three-body fit, P2 {X[5]:.1f} d; J_g {JG:.3f}, L3_g {L3G:.3f}; e cos w line {ECW_LINE[0]*365.25:+.5f}/yr\n')
    rng = np.random.default_rng(2347)
    rows = []
    if '--cosi' in sys.argv: rows = None
    else: print('half   kind   n_in  shift (min)  scan err  inj sd  inj mean   scale    |cos i|')
    for h, g in (d.groupby('half') if rows is not None else []):
        g = g.copy()
        if g.band.iloc[0] == 'V' and h > 2018.6: pass
        for which, lab in ((('P', 'S'), 'both'), (('P',), 'P'), (('S',), 'S')):
            c2, s, a, nin = scan(g, which)
            if nin < 4: continue
            m = g.kind.isin(which).values & (np.abs(g.dt.values) < WIN + 0.11)
            se = errors(c2, m.sum())
            isd, imu = inject(g, which, s, a, rng) if nin >= 4 else (np.nan, np.nan)
            ci = np.median(g.ci[np.abs(g.dt) < 0.13]) if (np.abs(g.dt) < 0.13).any() else np.nan
            edge = abs(s) >= SH.max() - 1
            print(f'{h:.1f}  {lab:5s}  {nin:4d}   {s:+7.0f}{"*" if edge else " "}     {se:6.1f}   {isd:6.1f}  {imu:+7.1f}   {a:6.3f}   {ci:.4f}')
            rows.append(dict(half=h, kind=lab, n_in=nin, shift_min=s, scan_err=se, inj_sd=isd, inj_mean=imu, scale=a, cos_i=ci, edge=edge))
    if rows is not None: pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r2347-asassn-points.csv'), index=False, float_format='%.4f')


CIG = np.arange(0.0, 0.0951, 0.0005)


def cosi_scan(g, c0):
    """chi2 against the pair's |cos i| (one value for the half-year, both kinds), times at the reference plus c0 minutes,
    depth from the g-band J and third light of the reference fit (no free scale)"""
    m = np.abs(g.dt.values - c0/1440) < WIN
    dt, kind, t, e, y = g.dt.values[m] - c0/1440, g.kind.values[m], g.t.values[m], g.e.values[m], g.y.values[m]
    c2 = []
    for ci in CIG:
        L = np.zeros(len(dt))
        for k in ('P', 'S'):
            mk = kind == k
            if mk.any():
                L[mk] = 1 - M.flux(dt[mk], k, ci, float(np.polyval(ECW_LINE, np.median(t))), ESW, BEST['r1'], BEST['r2'], JG, L3G, 0.001)
        c2.append(np.sum(((1 - y) - L)**2/e**2))
    c2 = np.array(c2); red = max(c2.min()/max(m.sum() - 1, 1), 1.0); dc = (c2 - c2.min())/red
    ok = CIG[dc <= 1.0]; i = int(np.argmin(c2))
    nin = int(np.sum(np.abs(dt) < 0.13))
    return CIG[i], ok.min(), ok.max(), nin, c2[-1] - c2.min()


if __name__ == '__main__' and '--cosi' in sys.argv:
    # the reference's shifts in 2020.5-2025.5 average about +7 min; that constant is applied
    c0 = float(sys.argv[sys.argv.index('--cosi') + 1]) if len(sys.argv) > sys.argv.index('--cosi') + 1 else 7.0
    print(f'\n|cos i| per half-year from the points (both kinds; times at the reference {c0:+.0f} min; g-band J and third light of the reference)')
    print('half    date     n_in   |cos i| (1-sigma)        reference |cos i|   chi2(no eclipse) - min')
    for h, g in d.groupby('half'):
        if h < 2018.5: continue
        b, lo, hi, nin, dno = cosi_scan(g, c0)
        mi = np.abs(g.dt) < 0.13
        ref = np.median(g.ci[mi]) if mi.any() else np.nan
        tm = np.median(yr(g.t[mi])) if mi.any() else np.nan
        print(f'{h:.1f}  {tm:8.2f}   {nin:4d}   {b:.4f} ({lo:.4f}-{hi:.4f})      {ref:.4f}          {dno:7.1f}')

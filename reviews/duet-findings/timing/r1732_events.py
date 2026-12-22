"""R1732 (TIC 47056924, 20.53-d eccentric pair of near-twin eclipses): every eclipse TESS caught, timed one by one.
QLP raw SAP flux (sectors 8, 35, 62, 89 on MAST's bucket; the detrended flux can bite into 4-6-h eclipses) and the
sector 99 full-frame cube (cube_retime.cube_lc: 3x3 aperture, cube times moved to the star). Each event:
the flux minimum is found within +-0.75 d of the mean-period prediction (the eclipses swing by hours), a line fitted to the
flux 0.2-0.6 d either side divides it out, and a template made from the 200-s sectors 62 and 89 (primaries and secondaries
separately, each event aligned on its own fit, three passes) is shifted and scaled to it, averaged over the sector's
exposure. Mid-time error from the chi2 curvature with the residual rms. Reports each event's O-C against a line through
the primaries, the secondary's phase after the preceding primary (e cos w ~ (pi/2)(phase - 0.5)), and each event's
width at half depth. Network (MAST's public bucket); numpy, pandas, astropy.
Run from the repository root: python3 reviews/duet-findings/timing/r1732_events.py > reviews/duet-findings/timing/r1732-events-output.txt"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
TIC = 47056924; P0 = 20.53251325558552; T0 = 6.878972374415337; SP = 0.4325
KEYS = {s: f'mast/hlsp/qlp/s{s:04d}/0000/0000/4705/6924/hlsp_qlp_tess_ffi_s{s:04d}-0000000047056924_tess_v01_llc.fits' for s in (8, 35, 62, 89)}
CAD = {8: 30/1440, 35: 10/1440, 62: 200/86400, 89: 200/86400, 99: 200/86400}
CUBES = (99,)
HW = 0.6


def cut(t, f, tc):
    """window about tc, minimum located, local line divided out; returns (dt from minimum, flux, t_min) or None"""
    m = np.abs(t - tc) < 0.75
    if m.sum() < 20: return None
    tt, ff = t[m], f[m]
    k = max(3, int(round(0.04/np.median(np.diff(tt)))))
    sm = np.convolve(ff, np.ones(k)/k, mode='same'); i = np.argmin(sm[k:-k]) + k; tm = tt[i]
    w = np.abs(t - tm) < HW
    tt, ff = t[w], f[w]
    oot = (np.abs(tt - tm) > 0.2)
    if (tt[oot] < tm).sum() < 3 or (tt[oot] > tm).sum() < 3 or (np.abs(tt - tm) < 0.1).sum() < 3: return None
    c = np.polyfit(tt[oot] - tm, ff[oot], 1)
    return tt - tm, ff/np.polyval(c, tt - tm), tm


def model(x, tx, ty, cad):
    return np.mean([np.interp(x + u, tx, ty, left=0, right=0) for u in cad*np.linspace(-0.5, 0.5, 7)], axis=0)


def fit(dt, y, tx, ty, cad):
    sh = np.linspace(-0.06, 0.06, 241); chi = []
    for s in sh:
        mo = model(dt - s, tx, ty, cad); A = np.c_[mo, np.ones_like(dt)]
        c, *_ = np.linalg.lstsq(A, y, rcond=None); chi.append(np.sum((y - A @ c)**2))
    chi = np.array(chi); j = int(np.argmin(chi)); j = min(max(j, 2), len(sh) - 3)
    a, b, _ = np.polyfit(sh[j-2:j+3], chi[j-2:j+3], 2)
    s0 = -b/(2*a); rms2 = chi.min()/(len(dt) - 3)
    mo = model(dt - s0, tx, ty, cad); A = np.c_[mo, np.ones_like(dt)]; c, *_ = np.linalg.lstsq(A, y, rcond=None)
    return s0, np.sqrt(rms2/a), c[0]


def build(stack):
    x = np.concatenate([d for d, _ in stack]); y = np.concatenate([f for _, f in stack])
    e = np.linspace(-HW, HW, 289); xc = 0.5*(e[1:] + e[:-1]); v = np.array([np.median(y[(x >= e[i]) & (x < e[i+1])]) if ((x >= e[i]) & (x < e[i+1])).sum() >= 3 else np.nan for i in range(len(xc))])
    ok = np.isfinite(v); return xc[ok], v[ok] - 1.0


def width(tx, ty):
    d = -ty.min(); m = ty < -0.5*d; return (tx[m].max() - tx[m].min())*24, d


def main():
    lc = {}
    for s, k in KEYS.items():
        r = R.load(k, raw=True)
        if r is not None: lc[s] = r
    # sector 99 (no QLP on the bucket): the full-frame cube, 3x3 aperture at the cube WCS position (cube_retime.cube_lc)
    import pandas as pd
    argv, sys.argv = sys.argv, [sys.argv[0]]
    import cube_retime as CR
    sys.argv = argv
    h = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'catalogue', 'systems-table.csv'))
    h = h[h.row_id == 'R1732'].iloc[0]
    for s in CUBES:
        r = CR.cube_lc(s, h.ra_deg, h.dec_deg)
        if r is not None: lc[s] = (r[0], r[1])
    ev = []
    for s, (t, f) in lc.items():
        for kind, off in (('pri', 0.0), ('sec', SP)):
            for n in range(int(np.ceil((t.min() - T0)/P0 - off - 0.05)), int(np.floor((t.max() - T0)/P0 - off + 0.05)) + 1):
                c = cut(t, f, T0 + (n + off)*P0)
                if c is not None: ev.append(dict(sector=s, kind=kind, cycle=n, dt=c[0], y=c[1], tm=c[2]))
    tmpl = {}
    for kind in ('pri', 'sec'):
        st = [(e['dt'], e['y']) for e in ev if e['kind'] == kind and e['sector'] in (62, 89)]
        tx, ty = build(st)
        for _ in range(3):
            st = []
            for e in ev:
                if e['kind'] != kind or e['sector'] not in (62, 89): continue
                s0, _, _ = fit(e['dt'], e['y'], tx, ty, CAD[e['sector']]); st.append((e['dt'] - s0, e['y']))
            tx, ty = build(st)
        tmpl[kind] = (tx, ty)
    rows = []
    for e in ev:
        tx, ty = tmpl[e['kind']]
        s0, err, sc = fit(e['dt'], e['y'], tx, ty, CAD[e['sector']])
        rows.append((e['sector'], e['kind'], e['cycle'], e['tm'] + s0, err, sc))
    rows.sort(key=lambda r: r[3])
    pri = [r for r in rows if r[1] == 'pri']
    n = np.array([r[2] for r in pri]); tt = np.array([r[3] for r in pri]); ee = np.array([r[4] for r in pri])
    c = np.polyfit(n, tt, 1, w=1/ee); P, t0 = c
    print(f'templates (200-s sectors): primary width {width(*tmpl["pri"])[0]:.2f} h, depth {width(*tmpl["pri"])[1]*1000:.0f} ppt; '
          f'secondary {width(*tmpl["sec"])[0]:.2f} h, {width(*tmpl["sec"])[1]*1000:.0f} ppt')
    print(f'line through the {len(pri)} primaries: P {P:.5f} d, T0 {t0:.4f}; O-C below against it (secondaries against it + phase)')
    print(f'{"sector":>6} {"kind":>4} {"cycle":>5} {"BTJD":>11} {"err_min":>7} {"O-C_min":>8} {"phase":>7} {"scale":>5}')
    out = []
    for s, kind, cyc, tm, err, sc in rows:
        ph = ((tm - t0)/P) % 1.0
        oc = (tm - (t0 + cyc*P))*1440 if kind == 'pri' else np.nan
        out.append((s, kind, cyc, tm, err*1440, oc, ph, sc))
        print(f'{s:>6} {kind:>4} {cyc:>5} {tm:11.5f} {err*1440:7.2f} {oc:8.1f} {ph:7.4f} {sc:5.2f}')
    print('\nsecondary phase after the preceding primary in the same sector (e cos w ~ (pi/2)(phase - 0.5)):')
    for s in sorted(lc):
        pp = [o for o in out if o[0] == s and o[1] == 'pri']; ss = [o for o in out if o[0] == s and o[1] == 'sec']
        for x in ss:
            prev = [p for p in pp if p[3] < x[3]]
            ref = prev[-1] if prev else (min(pp, key=lambda p: abs(p[3] - x[3])) if pp else None)
            if ref is None: continue
            ph = ((x[3] - ref[3])/P) % 1.0
            print(f'  sector {s}: secondary cycle {x[2]} at {ph:.4f} of the period after the primary at BTJD {ref[3]:.3f} (e cos w {np.pi/2*(ph - 0.5):+.4f})')
    import csv
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r1732-events.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['sector', 'kind', 'cycle', 'btjd', 'err_min', 'oc_min', 'phase', 'depth_scale'])
        for o in out: w.writerow([o[0], o[1], o[2], f'{o[3]:.6f}', f'{o[4]:.2f}', f'{o[5]:.2f}', f'{o[6]:.5f}', f'{o[7]:.3f}'])


if __name__ == '__main__' and len(sys.argv) == 1:
    main()


def estimates(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r1732-events-output.txt')):
    """Order-of-magnitude reading of the measured numbers (run after main): e sin w from the two eclipses' widths
    (D_sec/D_pri ~ (1 - e sin w)/(1 + e sin w)), the apsidal rate from the drift of e cos w with e held, and the
    quadrupole relations for a third body on a coplanar orbit: apsidal period U ~ (4/3)(P2^2/P1)(M/m3)(1-e2^2)^1.5
    and a dynamical timing amplitude ~ (1/2 pi)(m3/M)(P1^2/P2)(1-e2^2)^-1.5, e2 taken as 0."""
    P1 = 20.533; r = 2.80/4.00; esw = (1 - r)/(1 + r)
    ecw0, ecw1, yrs = -0.1475, -0.0805, (3723.279 - 2265.542)/365.25
    e = np.hypot(esw, 0.5*(ecw0 + ecw1)); wdot = (ecw1 - ecw0)/yrs/esw
    U = 2*np.pi/wdot
    print(f'\nestimates: |e sin w| {esw:.3f} from the widths, e {e:.2f}; e cos w moves {ecw1 - ecw0:+.3f} in {yrs:.1f} yr -> '
          f'dw/dt {np.degrees(wdot):.1f} deg/yr, apsidal period {U:.0f} yr (GR and tides for a 20.5-d pair: centuries or more)')
    for q in (0.2, 1/3, 0.5):
        P2 = np.sqrt(U*365.25*P1*0.75*q)
        A = (1/(2*np.pi))*q*P1**2/P2*1440
        print(f'  m3/M {q:.2f}: third body on P2 ~ {P2:.0f} d; dynamical timing amplitude ~ {A:.0f} min')


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'estimates':
    estimates()

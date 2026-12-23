"""R1732 (TIC 47056924): do the two eclipses' widths follow the periastron turn of the three-body solution?
r1732_nbody.py fits the eleven eclipse times with one width datum (the 200-s sectors' primary/secondary width ratio 1.43);
in its best solution (r1732-nbody-best.json) the pair's periastron turns from 217 to 246 deg over 2018-2025, which changes
the stars' sky speed at each conjunction, so each eclipse's width (~ 1/speed) should change by sector. Here every event of
timing/r1732_events.py (same light curves, windows and 200-s templates) is fitted again with the template stretched in time
by a factor k as well as shifted and scaled (exposure averaged; k on a grid 0.80-1.25, refined by a parabola; error from
the chi2 curvature with the residual rms), and each event's k is set against the model's width at that conjunction relative
to the mean over the template sectors 62 and 89 of the same kind. The model's width is chord/speed: the speed v and the
stars' separation r at conjunction come from the integration (both orbits edge-on there), and the chord is
sqrt(1 - b^2) with b = c r for one constant c = cos i / (R1 + R2) for the pair's actual small tilt, fitted (c = 0 is width
~ 1/v alone, which r1732_nbody.py's width datum assumes). Then the same widths against tilted outer orbits: the pair at sky
inclination cos i 0.01-0.045, the outer normal at mutual j 0-10 deg and 12 azimuths, the width sqrt(RS^2 - y^2)/|vx| at each
event's conjunction (y the stars' sky offset across the orbit), RS fitted per configuration.
Run from the repository root (network):  python3 reviews/duet-findings/triples/r1732_widths.py > reviews/duet-findings/triples/r1732-widths-output.txt"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TIM = os.path.join(HERE, '..', 'timing')
sys.path.insert(0, TIM); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = [argv[0], 'x']   # r1732_events runs its main only when called without arguments
import r1732_events as RE   # noqa: E402
import r1732_nbody as N     # noqa: E402
sys.argv = argv


def events():
    import pandas as pd
    lc = {}
    for s, k in RE.KEYS.items():
        r = RE.R.load(k, raw=True)
        if r is not None: lc[s] = r
    a2, sys.argv = sys.argv, [sys.argv[0]]
    import cube_retime as CR
    sys.argv = a2
    h = pd.read_csv(os.path.join(HERE, '..', '..', '..', 'catalogue', 'systems-table.csv')); h = h[h.row_id == 'R1732'].iloc[0]
    for s in RE.CUBES:
        r = CR.cube_lc(s, h.ra_deg, h.dec_deg)
        if r is not None: lc[s] = (r[0], r[1])
    ev = []
    for s, (t, f) in lc.items():
        for kind, off in (('pri', 0.0), ('sec', RE.SP)):
            for n in range(int(np.ceil((t.min() - RE.T0)/RE.P0 - off - 0.05)), int(np.floor((t.max() - RE.T0)/RE.P0 - off + 0.05)) + 1):
                c = RE.cut(t, f, RE.T0 + (n + off)*RE.P0)
                if c is not None: ev.append(dict(sector=s, kind=kind, cycle=n, dt=c[0], y=c[1], tm=c[2]))
    tmpl = {}
    for kind in ('pri', 'sec'):
        st = [(e['dt'], e['y']) for e in ev if e['kind'] == kind and e['sector'] in (62, 89)]
        tx, ty = RE.build(st)
        for _ in range(3):
            st = []
            for e in ev:
                if e['kind'] != kind or e['sector'] not in (62, 89): continue
                s0, _, _ = RE.fit(e['dt'], e['y'], tx, ty, RE.CAD[e['sector']]); st.append((e['dt'] - s0, e['y']))
            tx, ty = RE.build(st)
        tmpl[kind] = (tx, ty)
    return ev, tmpl


def stretch_fit(e, tx, ty):
    cad = RE.CAD[e['sector']]; ks = np.arange(0.80, 1.2501, 0.005); chi = []
    for k in ks:
        s0, _, _ = RE.fit(e['dt'], e['y'], tx*k, ty, cad)
        mo = RE.model(e['dt'] - s0, tx*k, ty, cad); A = np.c_[mo, np.ones_like(mo)]
        c, *_ = np.linalg.lstsq(A, e['y'], rcond=None); chi.append(np.sum((e['y'] - A @ c)**2))
    chi = np.array(chi); j = int(np.clip(np.argmin(chi), 2, len(ks) - 3))
    a, b, _ = np.polyfit(ks[j-2:j+3], chi[j-2:j+3], 2); k0 = -b/(2*a)
    rms2 = chi.min()/(len(e['dt']) - 4)
    return k0, math.sqrt(rms2/a) if a > 0 else np.inf


def conj_r(sim, a, b, dt=0.25):
    """r1732_nbody.conj, also returning the stars' separation |z| along the line of sight at conjunction (au)"""
    out = []; sim.integrate(a, exact_finish_time=1); t = a; s0 = N.state(sim)
    while t < b:
        sim.integrate(t + dt, exact_finish_time=1); s1 = N.state(sim)
        if np.sign(s0[0]) != np.sign(s1[0]):
            u = s0[0]/(s0[0] - s1[0]); f = lambda k: s0[k] + u*(s1[k] - s0[k])
            out.append((t + u*dt - f(3)/N.C, 'P' if f(2) > 0 else 'S', abs(f(1)), abs(f(2))))
        t += dt; s0 = s1
    return out


def main():
    ev, tmpl = events()
    best = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))['p']
    sim = N.build(best); conj = []
    for a, b in N.windows(np.array([e['tm'] for e in ev])): conj += conj_r(sim, a, b)
    rows = []
    for e in ev:
        tx, ty = tmpl[e['kind']]; k, ek = stretch_fit(e, tx, ty)
        kk = 'P' if e['kind'] == 'pri' else 'S'
        m = min((c for c in conj if c[1] == kk), key=lambda c: abs(c[0] - e['tm']))
        rows.append(dict(sector=e['sector'], kind=e['kind'], tm=e['tm'], k=k, ek=ek, v=m[2], r=m[3], dtm=(m[0] - e['tm'])*1440))

    def setmod(c):
        for kind in ('pri', 'sec'):
            wd = lambda r: math.sqrt(max(1e-9, 1 - (c*r['r'])**2))/r['v']
            ref = np.mean([wd(r) for r in rows if r['kind'] == kind and r['sector'] in (62, 89)])
            for r in rows:
                if r['kind'] == kind: r['kmod'] = wd(r)/ref
        return sum(((r['k'] - r['kmod'])/r['ek'])**2 for r in rows)
    rmax = max(r['r'] for r in rows); cs = np.linspace(0, 0.995/rmax, 400); ch = [setmod(c) for c in cs]
    print(f"chord term: chi2 {ch[0]:.1f} at c = 0 (width ~ 1/v); scanned b = c r up to 0.995")
    c0 = cs[int(np.argmin(ch))]; setmod(c0)
    bP = np.mean([c0*r['r'] for r in rows if r['kind'] == 'pri']); bS = np.mean([c0*r['r'] for r in rows if r['kind'] == 'sec'])
    print(f"best c: impact parameter b {bP:.3f} at the primaries and {bS:.3f} at the secondaries (in units of R1 + R2), chi2 {min(ch):.1f}")
    print("R1732: each eclipse's width against the 200-s template of its kind (stretch k), and the three-body solution's")
    print("v(ref)/v at that conjunction (ref: mean over sectors 62 and 89); width at half depth = k x template (4.00 h pri, 2.80 h sec)")
    print(f"{'sector':>6} {'kind':>4} {'BTJD':>10} {'k':>7} {'err':>6} {'model':>7} {'k-model':>8} {'sigma':>6}")
    chi = {'pri': 0.0, 'sec': 0.0}; chi0 = {'pri': 0.0, 'sec': 0.0}; n = {'pri': 0, 'sec': 0}
    for r in sorted(rows, key=lambda r: r['tm']):
        z = (r['k'] - r['kmod'])/r['ek']; z0 = (r['k'] - 1)/r['ek']
        chi[r['kind']] += z*z; chi0[r['kind']] += z0*z0; n[r['kind']] += 1
        print(f"{r['sector']:>6} {r['kind']:>4} {r['tm']:10.3f} {r['k']:7.4f} {r['ek']:6.4f} {r['kmod']:7.4f} {r['k'] - r['kmod']:+8.4f} {z:+6.1f}")
    for kind in ('pri', 'sec'):
        print(f"{kind}: chi2 {chi[kind]:.1f} for {n[kind]} events against the model's widths, {chi0[kind]:.1f} against constant widths (k = 1)")
    print(f"all: model {chi['pri'] + chi['sec']:.1f}, constant {chi0['pri'] + chi0['sec']:.1f} for {n['pri'] + n['sec']} events")
    sec_ = {}
    for s in sorted({r['sector'] for r in rows}):
        p = [r for r in rows if r['sector'] == s and r['kind'] == 'pri']; q = [r for r in rows if r['sector'] == s and r['kind'] == 'sec']
        if p and q:
            kp, ks_ = np.mean([r['k'] for r in p]), np.mean([r['k'] for r in q])
            mp, ms = np.mean([r['kmod'] for r in p]), np.mean([r['kmod'] for r in q])
            ep = math.sqrt(sum(r['ek']**2 for r in p))/len(p); es = math.sqrt(sum(r['ek']**2 for r in q))/len(q)
            print(f"  sector {s}: primary/secondary width ratio {4.00*kp/(2.80*ks_):.3f} +- {4.00*kp/(2.80*ks_)*math.hypot(ep/kp, es/ks_):.3f}; "
                  f"model {4.00*mp/(2.80*ms):.3f}")
    tilt_scan(rows, best)




def _tilt_one(a):
    """one tilted configuration: widths ~ sqrt(RS^2 - y^2)/|vx| at each event's conjunction (y the sky offset across the
    orbit, vx the sky speed), for the inner orbit at sky inclination i1 and the outer normal at mutual j, azimuth psi"""
    import types
    i1, j, psi, evs, best = a
    E = types.SimpleNamespace(G=N.G, M1=N.M1, M2=N.M2, EP=N.EP)
    import compact_shape as CS
    n1 = np.array([0.0, -math.sin(i1), math.cos(i1)]); e1 = np.array([1.0, 0.0, 0.0]); e2 = np.cross(n1, e1)
    jr, pr = math.radians(j), math.radians(psi)
    n2 = math.cos(jr)*n1 + math.sin(jr)*(math.cos(pr)*e1 + math.sin(pr)*e2)
    sim, _ = CS.build(E, best, i1, n2); out = []
    for tm, kind in evs:
        t = tm - 0.8; sim.integrate(t, exact_finish_time=1); s0 = N.state(sim); got = None
        while t < tm + 0.8:
            sim.integrate(t + 0.01, exact_finish_time=1); s1 = N.state(sim)
            if np.sign(s0[0]) != np.sign(s1[0]):
                u = s0[0]/(s0[0] - s1[0]); f = lambda k: s0[k] + u*(s1[k] - s0[k])
                if ('P' if f(2) > 0 else 'S') == kind: got = (abs(f(4)), abs(f(1))); break
            t += 0.01; s0 = s1
        out.append(got)
    return i1, j, psi, out


def tilt_scan(rows, best):
    """chi2 of the eleven widths for tilted outer orbits; RS (au) and the template reference fitted per configuration"""
    import multiprocessing as mp
    evs = [(r['tm'], 'P' if r['kind'] == 'pri' else 'S') for r in rows]
    a1 = ((N.M1 + N.M2)*(best[0]/365.25)**2)**(1/3)
    jobs = []
    for cosi in (0.01, 0.02, 0.03, 0.045):
        for j in (0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0):
            for psi in (range(0, 360, 30) if j > 0 else [0]):
                jobs.append((math.acos(cosi), j, psi, evs, best))
    with mp.Pool(4) as pool: res = pool.map(_tilt_one, jobs)
    K = np.array([r['k'] for r in rows]); EK = np.array([r['ek'] for r in rows]); kinds = [r['kind'] for r in rows]
    tmpl = np.array([r['sector'] in (62, 89) for r in rows])
    table = []
    for i1, j, psi, out in res:
        if any(o is None for o in out): continue
        y = np.array([o[0] for o in out]); v = np.array([o[1] for o in out]); bestc = (np.inf, None)
        for RS in np.linspace(y.max()*1.01, y.max()*4, 120):
            w = np.sqrt(RS*RS - y*y)/v; km = np.empty_like(w)
            for kd in ('pri', 'sec'):
                m = np.array([k == kd for k in kinds]); km[m] = w[m]/w[m & tmpl].mean()
            c2 = float((((K - km)/EK)**2).sum())
            if c2 < bestc[0]: bestc = (c2, RS)
        table.append(dict(cosi=math.cos(i1), j=j, psi=psi, chi2=bestc[0], RS_rsun=bestc[1]*215.032 if bestc[1] else None,
                          b=float(y.mean()/bestc[1]) if bestc[1] else None))
    print(f"\ntilted outer orbit (the coplanar solution's elements; pair a = {a1*215.032:.1f} Rsun): best chi2 of the 11 widths over the")
    print("radius sum, for each mutual inclination j (12 azimuths) and the pair's sky inclination (cos i at the epoch)")
    for cosi in (0.01, 0.02, 0.03, 0.045):
        line = []
        for j in (0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0):
            g = [t for t in table if abs(t['cosi'] - cosi) < 1e-9 and t['j'] == j]
            if g: line.append(f"j {j:g}: {min(t['chi2'] for t in g):6.1f}")
        print(f"  cos i {cosi:.3f}: " + '; '.join(line))
    b = min(table, key=lambda t: t['chi2'])
    print(f"best: cos i {b['cosi']:.3f}, j {b['j']:g}, psi {b['psi']}, chi2 {b['chi2']:.1f}, R1+R2 {b['RS_rsun']:.2f} Rsun, mean b {b['b']:.2f}")
    return table


if __name__ == '__main__':
    main()

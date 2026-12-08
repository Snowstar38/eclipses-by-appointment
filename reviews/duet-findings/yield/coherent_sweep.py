"""The orbit-coherent conjunction test (shallow_leads_coherent.py) run over every giant beyond the circularisation edge
that the long-box searches took (giant-long-box.csv, 401; giant-long-box-rest.csv, 377): one time shift common to all
of Gaia's conjunctions A and B, the inverse-variance mean box depth over every covered event, maximised over the shift,
against the same statistic at random orbital phases of the same light curve.

Tide: harmonics 1-2 of Gaia's period, one shape, per-sector scale and quadratic, both conjunction windows masked
(and refitted with the random phase's windows masked for each draw). Random phases keep min(1.5 D/P + hw/P, 0.2) of a
period from both conjunctions. Search half-width 0.75 D + 2 n sigma_P (at least
1.5 d), shift step 0.1 d; box of the central duration D. 40 random phases per star at first; stars whose statistic
beats all 40 get 120 more. Known eclipsers (the long-box finds, the table's rows and the six giants eclipsing at both conjunctions)
are kept as positive controls.

Run from the repository root (network; numpy, pandas, astropy, tess-point): python3 reviews/duet-findings/yield/coherent_sweep.py [workers]
Writes coherent-sweep.csv (one row per star, appended as it goes) and coherent-sweep-output.txt (summary).
Further modes: summary; calibrate (the statistic at conjunctions moved a quarter period, 60 stars; coherent-sweep-fake025.csv);
width (depth against box width at the best shift; coherent-sweep-width.csv); calibration-summary (coherent-sweep-calibration-output.txt);
tide4 (tide order 4 for the known, FAP-0 and quarter-phase sets; coherent-sweep-tide4.csv, coherent-sweep-tide4-output.txt)."""
import importlib.util, os, sys, multiprocessing as mp
import numpy as np, pandas as pd

HERE = 'reviews/duet-findings/yield/'
OUTCSV = HERE + 'coherent-sweep.csv'
KNOWN = {331825104: 'long-box find', 196915110: 'long-box find', 399188408: 'long-box find', 236899970: 'eclipsing giant',
         126448292: 'both conjunctions', 142761762: 'both conjunctions', 231922372: 'both conjunctions',
         283695353: 'both conjunctions', 310212446: 'both conjunctions', 321441717: 'both conjunctions',
         233530521: 'eclipsing giant', 143328896: 'eclipsing giant', 220635855: 'eclipsing giant', 422151460: 'shallow-lead candidate',
         294257329: 'catalogued', 324424395: 'catalogued', 280051953: 'catalogued', 313617927: 'catalogued',
         188908998: 'R712', 369760020: 'F038', 313323494: 'eclipsing giant'}


def mod():
    spec = importlib.util.spec_from_file_location('slc', HERE + 'shallow_leads_coherent.py')
    m = importlib.util.module_from_spec(spec); a = sys.argv; sys.argv = a[:1]; spec.loader.exec_module(m); sys.argv = a
    return m


def fast_stat(slt, T, F, S, cen, P, D, hw, mhw, phi, N=2, step=0.1):
    """shallow_leads_coherent.statistic, vectorised: events pre-sliced, box depths for every shift at once."""
    ts = {k: cen[k] + phi*P for k in ('A', 'B')}
    R, _, _ = slt.tide_fit(T, F, S, ts['A'], P, [(ts['A'], mhw + hw), (ts['B'], mhw + hw)], N)
    shifts = np.arange(-hw, hw + 1e-9, step)
    num = np.zeros(len(shifts)); den = np.zeros(len(shifts)); cnt = np.zeros(len(shifts)); ev = []
    for k, c0 in ts.items():
        for n in np.arange(np.round((T.min() - c0)/P) - 1, np.round((T.max() - c0)/P) + 2):
            c = c0 + n*P; m = np.abs(T - c) < D/2 + 1.5 + hw
            if m.sum() < 40: continue
            ev.append((k, T[m], R[m], S[m]))
    if not ev: return -np.inf, 0.0, []
    dep = np.full((len(ev), len(shifts)), np.nan); err = np.full((len(ev), len(shifts)), np.nan)
    for i, (k, t, y, s) in enumerate(ev):
        sec = np.bincount(s).argmax(); keep = s == sec; t, y = t[keep], y[keep]
        c = ts[k] + np.round((t.mean() - ts[k])/P)*P + shifts[:, None]          # (nshift, 1)
        x = t[None, :] - c; sel = np.abs(x) < D/2 + 1.5; inb = sel & (np.abs(x) < D/2)
        ok = (inb.sum(1) >= 0.6*D*48) & ((sel & (x < -D/2)).sum(1) >= 15) & ((sel & (x > D/2)).sum(1) >= 15)
        if not ok.any(): continue
        w = sel.astype(float); b = -inb.astype(float); Y = y[None, :]
        cols = [w, w*x, b]
        M = np.array([[np.sum(cols[a]*cols[bb], 1) if a == 0 or bb == 0 else np.sum(cols[a]*cols[bb]*w, 1) for bb in range(3)] for a in range(3)])
        V = np.array([np.sum(cols[a]*Y*(w if a else 1), 1) for a in range(3)])
        M = np.moveaxis(M, 2, 0); V = V.T
        q = np.full((len(shifts), 3), np.nan)
        q[ok] = np.linalg.solve(M[ok], V[ok][..., None])[..., 0]
        res = Y - (q[:, 0:1] + q[:, 1:2]*x - q[:, 2:3]*inb)
        out = sel & ~inb; nout = out.sum(1)
        sd = np.sqrt(np.sum(np.where(out, res, 0)**2, 1)/np.maximum(nout, 1) - (np.sum(np.where(out, res, 0), 1)/np.maximum(nout, 1))**2)
        dep[i, ok] = q[ok, 2]; err[i, ok] = (sd/np.sqrt(np.maximum(inb.sum(1), 1)/4))[ok]
        ev[i] = (k, t, y, s[keep])
    best = (-np.inf, 0.0, [])
    for j in range(len(shifts)):
        ok = np.isfinite(dep[:, j])
        if ok.sum() < 2: continue
        d = dep[ok, j]; e = np.maximum(err[ok, j], np.median(err[ok, j])); w = 1/e**2
        z = np.sum(w*d)/np.sum(w)*np.sqrt(np.sum(w))
        if z > best[0]: best = (z, shifts[j], [(ev[i][0], int(np.bincount(ev[i][3]).argmax()), dep[i, j], err[i, j]) for i in np.where(ok)[0]])
    return best


def one(tic, fake=0.0, N=2):
    slc = mod(); slt = slc.slt
    try:
        g = pd.read_csv(slt.ROWS).set_index('tic'); ge = pd.read_csv(slt.GE).set_index('tic')
        r = g.loc[tic]; e = ge.loc[tic]
        if not np.isfinite(r.t_periastron): return dict(tic=tic, note='no periastron time')
        P = r.period; R2 = max(e.M2, 0.08)**0.8; D = P/np.pi*np.arcsin(min(1, (e.R1 + R2)/e.a_Rsun))
        cen = {k: v + fake*r.period for k, v in slt.centres(r).items()}
        T, F, S = [], [], []
        for s in slt.sectors(r):
            if s > 98: continue
            z = slt.glb.load(tic, s)
            if z is None: continue
            T.append(z[0]); F.append(z[1]); S.append(np.full(len(z[0]), s))
        if not T: return dict(tic=tic, note='no light curve')
        T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
        n = abs(round((np.median(T) - cen['A'])/P)); hw = max(1.5, 0.75*D + 2*n*r.period_error); mhw = D/2 + 0.5
        if D + 2*hw + 2*mhw > 0.45*P: hw = max(0.5, (0.45*P - D - 2*mhw)/2)
        z0, dl0, dd0 = fast_stat(slt, T, F, S, cen, P, D, hw, mhw, 0.0, N)
        if not np.isfinite(z0): return dict(tic=tic, note='no covered events', P=P, D_h=24*D)
        rng = np.random.default_rng(tic % 2**32)
        phB = ((cen['B'] - cen['A'])/P) % 1
        excl = min(1.5*D/P + hw/P, 0.2)
        def draws(k):
            out = []; tries = 0
            while len(out) < k and tries < 50*k:
                tries += 1; phi = rng.uniform(0, 1)
                if min(abs((phi - p + 0.5) % 1 - 0.5) for p in (0.0, phB)) < excl: continue
                out.append(fast_stat(slt, T, F, S, cen, P, D, hw, mhw, phi, N)[0])
            return np.array(out)
        zs = draws(40)
        if np.all(zs < z0): zs = np.concatenate([zs, draws(120)])
        zs = zs[np.isfinite(zs)]
        A = [x for x in dd0 if x[0] == 'A']; B = [x for x in dd0 if x[0] == 'B']
        return dict(tic=tic, P=P, e=r.eccentricity, sig=r.significance, R1=e.R1, M2=e.M2, D_h=24*D, hw=hw,
                    sectors=' '.join(str(s) for s in sorted(set(S.tolist()))), z0=z0, shift=dl0,
                    nA=len(A), nB=len(B), depthA=' '.join(f'{1e3*x[2]:.1f}' for x in A), depthB=' '.join(f'{1e3*x[2]:.1f}' for x in B),
                    ndraw=len(zs), fap=float(np.mean(zs >= z0)) if len(zs) else np.nan,
                    z50=float(np.median(zs)) if len(zs) else np.nan, zmax=float(zs.max()) if len(zs) else np.nan,
                    known=KNOWN.get(tic, ''), note='')
    except Exception as ex:
        return dict(tic=tic, note=f'error {type(ex).__name__}: {ex}'[:120])


def main():
    W = int(sys.argv[1]) if sys.argv[1:] else 4
    a = pd.read_csv(HERE + 'giant-long-box.csv').assign(set='long-box')
    b = pd.read_csv(HERE + 'giant-long-box-rest.csv').assign(set='rest')
    tics = list(dict.fromkeys(list(a.tic) + list(b.tic)))
    done = set(pd.read_csv(OUTCSV).tic) if os.path.exists(OUTCSV) else set()
    todo = [t for t in tics if t not in done]
    print(f'{len(tics)} stars, {len(todo)} to do', flush=True)
    with mp.Pool(W) as pool:
        for i, row in enumerate(pool.imap_unordered(one, todo)):
            pd.DataFrame([row]).to_csv(OUTCSV, mode='a', header=not os.path.exists(OUTCSV), index=False, float_format='%.4f')
            if i % 20 == 0: print(i, row.get('tic'), row.get('fap'), row.get('note'), flush=True)


def summary():
    d = pd.read_csv(OUTCSV).drop_duplicates('tic', keep='last')
    d['known'] = d.known.fillna('')
    for c in ('P', 'e', 'sig', 'R1', 'M2', 'D_h', 'hw', 'z0', 'shift', 'ndraw', 'fap', 'z50', 'zmax'): d[c] = pd.to_numeric(d[c], errors='coerce')
    ok = d[d.z0.notna() & np.isfinite(d.z0)]
    L = [f'{len(d)} stars; {len(ok)} with covered events at their conjunctions']
    for lab, q in (('known eclipsers', ok[ok.known != '']), ('the rest', ok[ok.known == ''])):
        L.append(f'{lab}: {len(q)}; FAP 0 in {np.sum(q.fap == 0)}, <= 0.025 in {np.sum(q.fap <= 0.025)}, <= 0.05 in {np.sum(q.fap <= 0.05)}')
    L.append('known eclipsers:')
    for r in ok[ok.known != ''].sort_values('fap').itertuples():
        L.append(f'  TIC {r.tic} ({r.known}): FAP {r.fap:.3f} of {r.ndraw}, z {r.z0:.1f} (draws median {r.z50:.1f}, max {r.zmax:.1f}), shift {r.shift:+.2f} d, A [{r.depthA}] B [{r.depthB}] ppt')
    L.append('others with FAP <= 0.025:')
    for r in ok[(ok.known == '') & (ok.fap <= 0.025)].sort_values(['fap', 'z0'], ascending=[True, False]).itertuples():
        L.append(f'  TIC {r.tic}: P {r.P:.3f} d, e {r.e:.3f}, sig {r.sig:.1f}, R1 {r.R1:.1f}, M2 {r.M2:.2f}, D {r.D_h:.0f} h; FAP {r.fap:.3f} of {r.ndraw}, '
                 f'z {r.z0:.1f} (median {r.z50:.1f}, max {r.zmax:.1f}), shift {r.shift:+.2f} d, A [{r.depthA}] B [{r.depthB}] ppt; sectors {r.sectors}')
    L.append(f'expected false alarms at FAP <= 0.025 among {np.sum(ok.known == "")}: {0.025*np.sum(ok.known == ""):.1f}')
    open(HERE + 'coherent-sweep-output.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))




def width_profile(tic, fake=0.0, N=2):
    """Mean event depth at the best common shift for boxes of 0.5, 1 and 2 times the central duration D.
    A flat-bottomed eclipse of duration ~D keeps its depth at 0.5 D and roughly halves at 2 D; a broad tidal or
    red-noise dip does not halve. Returns (r05, r2) = depth(0.5 D)/depth(D), depth(2 D)/depth(D)."""
    slc = mod(); slt = slc.slt
    g = pd.read_csv(slt.ROWS).set_index('tic'); ge = pd.read_csv(slt.GE).set_index('tic')
    r = g.loc[tic]; e = ge.loc[tic]; P = r.period
    R2 = max(e.M2, 0.08)**0.8; D = P/np.pi*np.arcsin(min(1, (e.R1 + R2)/e.a_Rsun))
    cen = {k: v + fake*P for k, v in slt.centres(r).items()}
    T, F, S = [], [], []
    for s in slt.sectors(r):
        if s > 98: continue
        z = slt.glb.load(tic, s)
        if z is not None: T.append(z[0]); F.append(z[1]); S.append(np.full(len(z[0]), s))
    T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
    n = abs(round((np.median(T) - cen['A'])/P)); hw = max(1.5, 0.75*D + 2*n*r.period_error); mhw = D/2 + 0.5
    if D + 2*hw + 2*mhw > 0.45*P: hw = max(0.5, (0.45*P - D - 2*mhw)/2)
    z0, dl, dd = fast_stat(slt, T, F, S, cen, P, D, hw, mhw, 0.0, N)
    R, _, _ = slt.tide_fit(T, F, S, cen['A'], P, [(cen['A'], mhw + hw), (cen['B'], mhw + hw)], N)
    out = {}
    for f in (0.5, 1.0, 2.0):
        W = f*D; ds, ws = [], []
        for k in ('A', 'B'):
            for m in np.arange(np.round((T.min() - cen[k])/P) - 1, np.round((T.max() - cen[k])/P) + 2):
                c = cen[k] + m*P + dl; sel = np.abs(T - c) < W/2 + 1.5
                if sel.sum() < 40: continue
                sec = np.bincount(S[sel]).argmax(); sel &= S == sec; tt, yy = T[sel], R[sel]; inb = np.abs(tt - c) < W/2
                cin = np.abs(tt - c) < D/2   # coverage judged on the eclipse itself
                if cin.sum() < 0.6*D*48 or (tt < c - W/2).sum() < 15 or (tt > c + W/2).sum() < 15: continue
                A = np.vstack([np.ones_like(tt), tt - c, -inb.astype(float)]).T
                q, *_ = np.linalg.lstsq(A, yy, rcond=None); res = yy - A @ q
                ds.append(q[2]); ws.append(1/max(np.std(res[~inb])**2/(inb.sum()/4), 1e-12))
        out[f] = np.sum(np.array(ds)*ws)/np.sum(ws) if ds else np.nan
    return z0, dl, out[0.5]/out[1.0], out[2.0]/out[1.0], out[1.0]


def _fake_one(t): return one(int(t), fake=0.25)


def calibrate(workers=4):
    """Same statistic with the conjunctions moved a quarter period on, for 60 stars drawn from the sweep's unknowns."""
    import multiprocessing as mp
    d = pd.read_csv(OUTCSV); d['fap'] = pd.to_numeric(d.fap, errors='coerce')
    o = d[d.known.isna() & d.fap.notna()].sample(60, random_state=3)
    with mp.Pool(workers) as p: rows = p.map(_fake_one, o.tic)
    r = pd.DataFrame(rows); r.to_csv(HERE + 'coherent-sweep-fake025.csv', index=False)
    return r, o


def _width_job(j):
    try: return (j[0], j[2]) + width_profile(int(j[0]), j[1])
    except Exception: return (j[0], j[2], np.nan, np.nan, np.nan, np.nan, np.nan)


def width(workers=4):
    import multiprocessing as mp
    d = pd.read_csv(OUTCSV); d['fap'] = pd.to_numeric(d.fap, errors='coerce'); d['known'] = d.known.fillna('')
    fk = pd.read_csv(HERE + 'coherent-sweep-fake025.csv'); fk['fap'] = pd.to_numeric(fk.fap, errors='coerce')
    jobs = ([(t, 0.0, 'known') for t in d[(d.known != '') & d.fap.notna()].tic]
            + [(t, 0.0, 'other FAP 0') for t in d[(d.known == '') & (d.fap == 0)].tic]
            + [(t, 0.25, 'fake FAP<=0.025') for t in fk[fk.fap <= 0.025].tic]
            + [(t, 0.25, 'fake all') for t in fk[fk.fap > 0.025].tic])
    with mp.Pool(workers) as p: rows = p.map(_width_job, jobs)
    r = pd.DataFrame(rows, columns=['tic', 'set', 'z0', 'shift', 'r05', 'r2', 'depth_ppt']); r['depth_ppt'] *= 1e3
    r.to_csv(HERE + 'coherent-sweep-width.csv', index=False, float_format='%.4f')


def calibration_summary():
    """Reads the sweep, the quarter-phase run and the width run; writes coherent-sweep-calibration-output.txt."""
    d = pd.read_csv(OUTCSV).drop_duplicates('tic', keep='last'); d['fap'] = pd.to_numeric(d.fap, errors='coerce'); d['known'] = d.known.fillna('')
    fk = pd.read_csv(HERE + 'coherent-sweep-fake025.csv'); fk['fap'] = pd.to_numeric(fk.fap, errors='coerce')
    o = d[d.tic.isin(fk.tic)]
    ok = d[d.fap.notna()]; u = ok[ok.known == '']; k = ok[ok.known != '']
    L = ['Nominal FAP of the orbit-coherent statistic (tide order 2) against a quarter-phase reference']
    L.append(f'known eclipsers: {len(k)}; FAP 0 {np.sum(k.fap == 0)}, <= 0.025 {np.sum(k.fap <= 0.025)}')
    L.append(f'others: {len(u)}; FAP 0 {np.sum(u.fap == 0)} ({np.mean(u.fap == 0):.3f}), <= 0.025 {np.sum(u.fap <= 0.025)} ({np.mean(u.fap <= 0.025):.3f})')
    fv = fk[fk.fap.notna()]
    L.append(f'quarter-phase reference, {len(fv)} of those stars: FAP 0 {np.mean(fv.fap == 0):.3f}, <= 0.025 {np.mean(fv.fap <= 0.025):.3f}')
    L.append(f'same stars at the true conjunctions: FAP 0 {np.mean(o.fap == 0):.3f}, <= 0.025 {np.mean(o.fap <= 0.025):.3f}')
    L.append(f'expected FAP-0 false alarms among the others at the quarter-phase rate: {np.mean(fv.fap == 0)*len(u):.0f}')
    w = pd.read_csv(HERE + 'coherent-sweep-width.csv')
    w['ecl'] = (w.r05 > 0.8) & (w.r2 < 0.75) & (w.depth_ppt > 0)
    L.append('box-width profile at the best shift (eclipse-like: depth(0.5D)/depth(D) > 0.8, depth(2D)/depth(D) < 0.75):')
    for s, g in w.groupby('set'):
        L.append(f'  {s}: {int(g.ecl.sum())} of {len(g)}; median r05 {g.r05.median():.2f}, r2 {g.r2.median():.2f}')
    open(HERE + 'coherent-sweep-calibration-output.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


def _t4(j): return dict(one(int(j[0]), fake=j[1], N=4), set=j[2])


def tide4(workers=4):
    """Reruns the statistic at tide order 4 for the known eclipsers, the FAP-0 others and the quarter-phase references."""
    import multiprocessing as mp
    d = pd.read_csv(OUTCSV).drop_duplicates('tic', keep='last'); d['fap'] = pd.to_numeric(d.fap, errors='coerce'); d['known'] = d.known.fillna('')
    fk = pd.read_csv(HERE + 'coherent-sweep-fake025.csv'); fk['fap'] = pd.to_numeric(fk.fap, errors='coerce')
    jobs = ([(t, 0.0, 'known') for t in d[(d.known != '') & d.fap.notna()].tic]
            + [(t, 0.0, 'other FAP 0') for t in d[(d.known == '') & (d.fap == 0)].tic]
            + [(t, 0.25, 'quarter-phase') for t in fk[fk.fap.notna()].tic])
    with mp.Pool(workers) as p: rows = p.map(_t4, jobs)
    pd.DataFrame(rows).to_csv(HERE + 'coherent-sweep-tide4.csv', index=False)


def tide4_summary():
    d = pd.read_csv(OUTCSV).drop_duplicates('tic', keep='last'); fk = pd.read_csv(HERE + 'coherent-sweep-fake025.csv')
    r = pd.read_csv(HERE + 'coherent-sweep-tide4.csv')
    two = pd.concat([d.assign(set2='true'), fk.assign(set2='quarter-phase')])
    r['set2'] = np.where(r.set == 'quarter-phase', 'quarter-phase', 'true')
    m = r.merge(two[['tic', 'set2', 'fap', 'shift', 'z0']], on=['tic', 'set2'], suffixes=('4', '2'))
    for c in ('fap4', 'fap2', 'shift4', 'shift2'): m[c] = pd.to_numeric(m[c], errors='coerce')
    m['dshift'] = (m.shift4 - m.shift2).abs()
    m['both'] = (m.fap2 <= 0.025) & (m.fap4 <= 0.025) & (m.dshift <= 0.3)
    L = ['Orbit-coherent statistic at tide orders 2 and 4: FAP <= 0.025 at both and best shifts within 0.3 d']
    for s, g in m.groupby('set'):
        g2 = g[g.fap2 <= 0.025]
        L.append(f'{s}: {len(g)} rerun; of {len(g2)} at FAP2 <= 0.025, {int(g2.both.sum())} pass both')
    L.append('others passing both:')
    for x in m[(m.set == 'other FAP 0') & m.both].sort_values('fap4').itertuples():
        L.append(f'  TIC {x.tic}: P {x.P:.3f} d, e {x.e:.3f}, D {x.D_h:.0f} h, FAP4 {x.fap4:.3f}, shifts {x.shift2:+.2f}/{x.shift4:+.2f} d, A [{x.depthA}] B [{x.depthB}] ppt; sectors {x.sectors}')
    L.append('known eclipsers failing:')
    for x in m[(m.set == 'known') & ~m.both].itertuples():
        L.append(f'  TIC {x.tic}: FAP2 {x.fap2:.3f} FAP4 {x.fap4:.3f}, shifts {x.shift2:+.2f}/{x.shift4:+.2f} d')
    open(HERE + 'coherent-sweep-tide4-output.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['tide4']: tide4(); tide4_summary()
    elif a == ['tide4-summary']: tide4_summary()
    elif a == ['summary']: summary()
    elif a == ['calibrate']: calibrate(); calibration_summary()
    elif a == ['width']: width(); calibration_summary()
    elif a == ['calibration-summary']: calibration_summary()
    else: main()

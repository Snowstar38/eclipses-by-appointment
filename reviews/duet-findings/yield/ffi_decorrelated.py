"""The 2026 FFI conjunction test of leads_ffi_test.py and coherent_ffi_2026.py with the cube's systematics regressed out.

FFI-cube aperture photometry carries steps, ramps and glitches of tens to hundreds of ppt that the per-sector tide and
the box statistic do not hold. Here the aperture flux (radius 1.6 px, as leads_ffi_test.cube_lc) is regressed, before
the tide, on the first NPC principal components of the background-subtracted, median-normalised light of the cutout's
pixels 5 px or more from the star (where an eclipse of the star does not reach), fitted jointly with leads_ffi_test.py's
per-sector tide (quadratic and harmonics 1-2 of the period) with both conjunction windows masked; the box and the random
positions are leads_ffi_test.py's. Glitches: 30-min bins whose step from the previous bin exceeds 8 MADs of the steps are
dropped.

Sets: the five known eclipsing giants and the 23 leads of leads_ffi_test.py, and the 117 order-2 stars of
coherent_ffi_2026.py as the null.

Run from the repository root:
  python3 reviews/duet-findings/yield/ffi_decorrelated.py star TIC SET SHIFT   (one star per process)
  python3 reviews/duet-findings/yield/ffi_decorrelated.py summary
Needs numpy, pandas, astropy, tess-point; network (FFI cube byte ranges). Writes ffi-decorrelated.csv and
ffi-decorrelated-output.txt."""
import importlib.util, os, sys
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('lft', HERE + 'leads_ffi_test.py')
lft = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(lft); sys.argv = a_
TC, slt = lft.TC, lft.slt
NPC = 5
ROWS = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'ffi-decorrelated-rows')
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)


def lc(tic, s, cam, ccd, col, row, masked):
    try: d = TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
    except Exception: return None
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; r = np.hypot(yy - yc, xx - xc); ap = r <= 1.6; bk = r >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg, axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; q = d.get('DQUALITY', d.get('QUALITY'))
    ok = (q == 0) & np.isfinite(fl) & (fl > 0) & np.all(np.isfinite(f[bk]), axis=0)
    if ok.sum() < 200: return None
    t, y = t[ok], fl[ok]/np.median(fl[ok]) - 1
    X = (f[bk][:, ok] - bkg[ok]); X = X/np.maximum(np.median(np.abs(X), axis=1), 1e-3)[:, None]
    b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); k = nb > 0
    tb, yb = np.bincount(b, t)[k]/nb[k], np.bincount(b, y)[k]/nb[k]
    Xb = np.array([np.bincount(b, x)[k]/nb[k] for x in X])
    Xb = Xb - Xb.mean(1, keepdims=True)
    U, S_, Vt = np.linalg.svd(Xb, full_matrices=False); pcs = Vt[:NPC]
    d_ = np.diff(yb, prepend=yb[0]); mad = 1.4826*np.median(np.abs(d_ - np.median(d_))); g = np.abs(d_) < 8*mad + np.abs(np.median(d_))
    return tb[g], yb[g], pcs[:, g]


def star(tic, kind, shift, dA='', dB=''):
    g = pd.read_csv(slt.ROWS).set_index('tic'); ge = pd.read_csv(slt.GE).set_index('tic')
    r = g.loc[tic]; e = ge.loc[tic]
    P = r.period; R2 = max(e.M2, 0.08)**0.8; D = P/np.pi*np.arcsin(min(1, (e.R1 + R2)/e.a_Rsun))
    cen = {k: v + shift for k, v in slt.centres(r).items() if k in ('A', 'B')}
    o = s2p(tic, r.ra, r.dec); rows = []
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        if not 98 < s <= lft.SMAX: continue
        def masked(t, sg=0.):
            m = np.zeros(len(t), bool)
            for c0 in cen.values():
                x = ((t - c0)/P + 0.5) % 1 - 0.5; m |= np.abs(x*P) <= D/2 + 0.5 + 2*abs((t.mean() - c0)/P)*r.period_error
            return m
        z = lc(tic, int(s), int(cam), int(ccd), float(col), float(row), masked)
        if z is None: P_(f'TIC {tic} s{s}: no cube photometry'); continue
        t, y, pcs = z
        ev = []
        for k, c0 in cen.items():
            for n in range(int(np.floor((t.min() - c0)/P)) - 1, int(np.ceil((t.max() - c0)/P)) + 2):
                c = c0 + n*P; sig = abs(n)*r.period_error
                if t.min() - D < c < t.max() + D: ev.append((k, c, sig))
        sg = max([z_[2] for z_ in ev] + [0.0])
        ph = 2*np.pi*(t - cen['A'])/P
        m = np.ones(len(t), bool)
        for c0 in cen.values():
            x = ((t - c0)/P + 0.5) % 1 - 0.5; m &= np.abs(x*P) > D/2 + 0.5 + 2*sg
        H = np.vstack([np.ones_like(t), t - t.mean(), (t - t.mean())**2] + [f(j*ph) for j in (1, 2) for f in (np.cos, np.sin)] + list(pcs)).T
        if m.sum() < 100: P_(f'TIC {tic} s{s}: too little out-of-conjunction light'); continue
        cf, *_ = np.linalg.lstsq(H[m], y[m], rcond=None); R = y - H @ cf
        far = lambda c: min(abs(((c - c0)/P + 0.5) % 1 - 0.5)*P for c0 in cen.values()) > D + 2*sg
        rnd = np.array([lft.box(t, R, c, D) for c in np.arange(t.min() + D/2 + 1.5, t.max() - D/2 - 1.5, 0.25) if far(c)])
        rnd = rnd[np.isfinite(rnd)]
        if len(rnd) < 10: P_(f'TIC {tic} s{s}: too few random boxes ({len(rnd)})'); continue
        sd = np.std(rnd)
        for k, c, sgi in ev:
            dep = lft.box(t, R, c, D)
            if not np.isfinite(dep): continue
            exp = lft.mdepth(dA if k == 'A' else dB)
            rows.append(dict(tic=tic, set=kind, sector=int(s), kind=k, t_pred=c, sig_t=sgi, D_h=24*D, depth=1e3*dep, sd=1e3*sd,
                             z=dep/sd, fap=float(np.mean(rnd >= dep)), nrand=len(rnd), expected=exp, rms=1e3*np.std(R[m])))
            P_(f'TIC {tic} ({kind}) s{s} {k} at {c:.2f}: {1e3*dep:+.2f} ppt, sd {1e3*sd:.2f}, z {dep/sd:+.1f}, FAP {np.mean(rnd >= dep):.3f}; '
               f'in-sample {exp:.1f}; rms {1e3*np.std(R[m]):.2f}')
    os.makedirs(ROWS, exist_ok=True)
    if rows: pd.DataFrame(rows).to_csv(f'{ROWS}/{tic}.csv', index=False, float_format='%.4f')
    open(f'{ROWS}/{tic}.log', 'w').write('\n'.join(OUT) + '\n')


def stars():
    out = [(t, k, sh, dA, dB) for t, sh, dA, dB, k in lft.stars()]
    spec2 = importlib.util.spec_from_file_location('cf', HERE + 'coherent_ffi_2026.py')
    cf = importlib.util.module_from_spec(spec2); a = sys.argv; sys.argv = a[:1]; spec2.loader.exec_module(cf); sys.argv = a
    out += [(t, k, sh, dA, dB) for t, sh, dA, dB, k in cf.others()]
    return out


def summary():
    fs = sorted(f for f in os.listdir(ROWS) if f.endswith('.csv'))
    df = pd.concat([pd.read_csv(os.path.join(ROWS, f)) for f in fs]); df.to_csv(HERE + 'ffi-decorrelated.csv', index=False, float_format='%.4f')
    old = pd.concat([pd.read_csv(HERE + 'leads-ffi-test.csv'), pd.read_csv(HERE + 'coherent-ffi-2026.csv')])
    P_(f'events {len(df)}; median out-of-conjunction rms {df.rms.median():.2f} ppt; median random-box sd {df.sd.median():.2f} ppt '
       f'against {old.sd.median():.2f} without the regression')
    res = []
    for (tic, st), g_ in df.groupby(['tic', 'set']):
        w = 1/g_.sd**2; mdp = np.sum(w*g_.depth)/np.sum(w); res.append((st, tic, len(g_), mdp, mdp*np.sqrt(np.sum(w)), np.nanmean(g_.expected)))
    r = pd.DataFrame(res, columns=['set', 'tic', 'n', 'depth', 'z', 'expected'])
    for st, g_ in r.groupby('set'):
        P_(f'{st}: {len(g_)} stars; positive {int((g_.z > 0).sum())}; z >= 3 in {int((g_.z >= 3).sum())}, z >= 2 in {int((g_.z >= 2).sum())}, '
           f'z <= -2 in {int((g_.z <= -2).sum())}, z <= -3 in {int((g_.z <= -3).sum())}; median z {g_.z.median():+.1f}; '
           f'median depth / in-sample {np.nanmedian(g_.depth/g_.expected):+.2f}')
        for x in g_.sort_values('z', ascending=False).itertuples():
            P_(f'   TIC {x.tic}: {x.n} events, {x.depth:+.2f} ppt, z {x.z:+.1f}, in-sample {x.expected:.1f}')
    open(HERE + 'ffi-decorrelated-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for t, k, sh, dA, dB in stars(): print(t, k, sh)
    elif sys.argv[1] == 'star':
        tic = int(sys.argv[2]); st = [x for x in stars() if x[0] == tic and x[1] == sys.argv[3]][0]
        star(tic, st[1], st[2], st[3], st[4])
    else: summary()

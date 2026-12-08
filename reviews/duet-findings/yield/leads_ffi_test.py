"""Out-of-sample test of the orbit-coherent sweep's 23 leads (coherent_sweep.py tide4: FAP <= 0.025 at tide orders 2 and 4,
best shifts within 0.3 d) on the TESS sectors after the QLP light curves end (99-110), read from the FFI cubes.

The sweep's light curves stop at sector 98, so every conjunction in sectors 99-110 is a prediction made before the data
were looked at: Gaia's conjunction times (main-search rows, t_periastron + 389.0) moved by the star's coherent shift (the
mean of its tide-order-2 and -4 shifts), on Gaia's period. The 18 known eclipsing giants of the sweep, at their order-2
shifts, are the positive control.
Light: aperture photometry on 15 x 15 pixel FFI-cube cutouts (novelty/tess_cube.py; radius 1.6 px at tess-point's position,
background the median of pixels 5 px or more away; dr4_lead_predictions.cube), quality 0, 30-min bins. Tide: per sector,
harmonics 1-2 of Gaia's period and a quadratic in time, with both conjunctions masked (D/2 + 0.5 d + the timing error).
At each predicted conjunction inside the data, a box of the central duration D (as in the sweep) centred on the prediction
on a linear baseline over +-(D/2 + 1.5 d), at least 60% of the box and of each side covered. Its noise: the same box at
every other position in the sector (step 0.25 d, clear of both conjunctions by D), whose spread gives z = depth / sd and
whose fraction at least as deep gives the event's false-alarm probability. Expected depth: the mean of the sweep's
in-sample depths of that kind (positive ones). A star's out-of-sample score is the inverse-variance mean depth over its
events and its z.

Run from the repository root: python3 reviews/duet-findings/yield/leads_ffi_test.py
Needs numpy, pandas, astropy, tess-point; network (FFI cube byte ranges from MAST's public bucket).
Writes leads-ffi-test.csv and leads-ffi-test-output.txt."""
import importlib.util, os, sys, warnings
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
spec = importlib.util.spec_from_file_location('slt', HERE + 'shallow_leads_tide.py')
slt = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(slt); sys.argv = a_
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
SMAX = 110


def cube_lc(tic, s, cam, ccd, col, row):
    try: d = TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
    except Exception: return None
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; r = np.hypot(yy - yc, xx - xc); ap = r <= 1.6; bk = r >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg, axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; q = d.get('DQUALITY', d.get('QUALITY'))
    ok = (q == 0) & np.isfinite(fl) & (fl > 0)
    if ok.sum() < 200: return None
    t, y = t[ok], fl[ok]/np.median(fl[ok]) - 1
    b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); k = nb > 0
    t, y = np.bincount(b, t)[k]/nb[k], np.bincount(b, y)[k]/nb[k]
    r_ = y - np.median(y); mad = 1.4826*np.median(np.abs(r_)); m = np.abs(r_) < 8*mad
    return t[m], y[m]


def box(t, y, c, D):
    sel = np.abs(t - c) < D/2 + 1.5; tt, yy = t[sel], y[sel]; x = tt - c; inb = np.abs(x) < D/2
    need = 0.6*48
    if inb.sum() < need*D or (x < -D/2).sum() < need*1.5 or (x > D/2).sum() < need*1.5: return np.nan
    A = np.vstack([np.ones_like(x), x, -inb.astype(float)]).T
    cf, *_ = np.linalg.lstsq(A, yy, rcond=None); return cf[2]


def stars():
    d2 = pd.read_csv(HERE + 'coherent-sweep.csv').drop_duplicates('tic', keep='last')
    d4 = pd.read_csv(HERE + 'coherent-sweep-tide4.csv')
    d4 = d4[d4.set != 'quarter-phase']
    m = d4.merge(d2[['tic', 'fap', 'shift']], on='tic', suffixes=('4', '2'))
    for c in ('fap4', 'fap2', 'shift4', 'shift2'): m[c] = pd.to_numeric(m[c], errors='coerce')
    lead = m[(m.set == 'other FAP 0') & (m.fap2 <= 0.025) & (m.fap4 <= 0.025) & ((m.shift4 - m.shift2).abs() <= 0.3)]
    known = d2[d2.known.fillna('') != '']
    out = [(int(x.tic), 0.5*(x.shift2 + x.shift4), x.depthA, x.depthB, 'lead') for x in lead.itertuples()]
    out += [(int(x.tic), float(x['shift']), x.depthA, x.depthB, 'known') for _, x in known.iterrows()]
    return out


def mdepth(sx):
    v = [float(z) for z in str(sx).split() if z != 'nan'] if isinstance(sx, str) else []
    v = [z for z in v if z > 0]
    return np.mean(v) if v else np.nan


def main():
    g = pd.read_csv(slt.ROWS).set_index('tic'); ge = pd.read_csv(slt.GE).set_index('tic')
    rows = []
    for tic, shift, dA, dB, kind in stars():
        r = g.loc[tic]; e = ge.loc[tic]
        P = r.period; R2 = max(e.M2, 0.08)**0.8; D = P/np.pi*np.arcsin(min(1, (e.R1 + R2)/e.a_Rsun))
        cen = {k: v + shift for k, v in slt.centres(r).items() if k in ('A', 'B')}
        o = s2p(tic, r.ra, r.dec)
        for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
            if not 98 < s <= SMAX: continue
            lc = cube_lc(tic, int(s), int(cam), int(ccd), float(col), float(row))
            if lc is None: P_(f'TIC {tic} s{s}: no cube photometry'); continue
            t, y = lc
            # predicted events in this sector and their timing error
            ev = []
            for k, c0 in cen.items():
                for n in range(int(np.floor((t.min() - c0)/P)) - 1, int(np.ceil((t.max() - c0)/P)) + 2):
                    c = c0 + n*P; sig = abs(n)*r.period_error
                    if t.min() - D < c < t.max() + D: ev.append((k, c, sig))
            # tide: harmonics 1-2 + quadratic, conjunctions masked
            ph = 2*np.pi*(t - cen['A'])/P
            m = np.ones(len(t), bool)
            for k, c0 in cen.items():
                x = ((t - c0)/P + 0.5) % 1 - 0.5
                sg = max([z[2] for z in ev] + [0.0])
                m &= np.abs(x*P) > D/2 + 0.5 + 2*sg
            H = np.vstack([np.ones_like(t), t - t.mean(), (t - t.mean())**2] + [f(j*ph) for j in (1, 2) for f in (np.cos, np.sin)]).T
            if m.sum() < 100: P_(f'TIC {tic} s{s}: too little out-of-conjunction light'); continue
            cf, *_ = np.linalg.lstsq(H[m], y[m], rcond=None); R = y - H @ cf
            # random positions
            far = lambda c: min(abs(((c - c0)/P + 0.5) % 1 - 0.5)*P for c0 in cen.values()) > D + 2*max([z[2] for z in ev] + [0.0])
            rnd = np.array([box(t, R, c, D) for c in np.arange(t.min() + D/2 + 1.5, t.max() - D/2 - 1.5, 0.25) if far(c)])
            rnd = rnd[np.isfinite(rnd)]
            if len(rnd) < 10: P_(f'TIC {tic} s{s}: too few random boxes ({len(rnd)})'); continue
            sd = np.std(rnd)
            for k, c, sg in ev:
                dep = box(t, R, c, D)
                if not np.isfinite(dep): continue
                exp = mdepth(dA if k == 'A' else dB)
                rows.append(dict(tic=tic, set=kind, sector=int(s), kind=k, t_pred=c, sig_t=sg, D_h=24*D, depth=1e3*dep, sd=1e3*sd,
                                 z=dep/sd, fap=float(np.mean(rnd >= dep)), nrand=len(rnd), expected=exp))
                P_(f'TIC {tic} ({kind}) s{s} {k} at {c:.2f} (+-{sg:.2f}): {1e3*dep:+.2f} ppt, sd {1e3*sd:.2f}, z {dep/sd:+.1f}, '
                   f'FAP {np.mean(rnd >= dep):.3f} ({len(rnd)}); in-sample {exp:.1f} ppt')
    df = pd.DataFrame(rows); df.to_csv(HERE + 'leads-ffi-test.csv', index=False, float_format='%.4f')
    summary(df)


def summary(df=None):
    if df is None: df = pd.read_csv(HERE + 'leads-ffi-test.csv')
    P_('per star (inverse-variance mean over events in sectors 99-110):')
    res = []
    for (tic, st), g_ in df.groupby(['tic', 'set']):
        w = 1/g_.sd**2; mdp = np.sum(w*g_.depth)/np.sum(w); sz = mdp*np.sqrt(np.sum(w))
        ex = np.nanmean(g_.expected)
        res.append((st, tic, len(g_), mdp, sz, ex))
        P_(f'  {st} TIC {tic}: {len(g_)} events ({" ".join(f"{k}s{s}" for k, s in zip(g_.kind, g_.sector))}), mean {mdp:+.2f} ppt, z {sz:+.1f}; '
           f'in-sample {ex:.1f} ppt; per-event FAP {" ".join(f"{x:.2f}" for x in g_.fap)}')
    r = pd.DataFrame(res, columns=['set', 'tic', 'n', 'depth', 'z', 'expected'])
    for st, g_ in r.groupby('set'):
        P_(f'{st}: {len(g_)} stars with events in sectors 99-{SMAX}; z >= 3 in {int((g_.z >= 3).sum())}, z >= 2 in {int((g_.z >= 2).sum())}, '
           f'z <= -2 in {int((g_.z <= -2).sum())}; median z {g_.z.median():+.1f}; depth at least half the in-sample depth with z >= 2 in '
           f'{int(((g_.z >= 2) & (g_.depth >= 0.5*g_.expected)).sum())}')
    open(HERE + 'leads-ffi-test-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    summary() if sys.argv[1:] == ['summary'] else main()

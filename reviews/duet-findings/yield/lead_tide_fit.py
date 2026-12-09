"""A coherent-sweep lead's conjunctions read against an eccentric equilibrium-tide model built from Gaia's orbit.

Light: QLP SAP flux, every sector 1-98 that tess-point lists and the bucket holds (giant_long_box.load, 30-min bins).
Model, fitted to all sectors at once: per-sector quadratic in time, plus orbital terms from Gaia's elements (P, e, omega,
T_p + 389.0, moved by the star's coherent shift): the equilibrium tide (a/r)^3 (3 sin^2(nu + omega) - 1), its octupole
(a/r)^4 sin(nu + omega) (5 sin^2(nu + omega) - 3), reflection (a/r)^2 cos(nu + omega)-like phase term (a/r)^2 sin(nu + omega),
and beaming cos(nu + omega) + e cos(omega), all with free coefficients (i = 90 deg; signs free). Points within
D/2 + 0.5 d of either conjunction are masked in the fit (D the sweep's central duration). The residuals are then
stacked in time from each conjunction (0.1-d bins) and a box of duration D centred on it is fitted to the stack and to
each event; controls are the same at A + P/4 and B + P/4, and a null spread comes from the box at 200 random orbital
phases away from both conjunctions (same stacking, same mask and refit).

Run from the repository root: python3 reviews/duet-findings/yield/lead_tide_fit.py TIC [TIC ...]
Writes lead-tide-fit-output.txt (appends a block per star; rerunning a star replaces its block) and
lead-tide-fit-TIC.png (in $TMPDIR). Needs numpy, pandas, astropy, tess-point, matplotlib; network."""
import importlib.util, os, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
OUTF = HERE + 'lead-tide-fit-output.txt'


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    a = sys.argv; sys.argv = a[:1]; spec.loader.exec_module(m); sys.argv = a; return m


cle = _mod('cle', HERE + 'coherent_lead_events.py')
lft = _mod('lft', HERE + 'leads_ffi_test.py'); slt = lft.slt; glb = slt.glb


def nu_of_t(t, P, e, tp):
    M = 2*np.pi*((t - tp)/P % 1); E = M.copy()
    for _ in range(30): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2)); r = 1 - e*np.cos(E)
    return nu, r


def orbital_terms(t, P, e, w, tp):
    nu, r = nu_of_t(t, P, e, tp); u = nu + w; ar = 1/r
    s = np.sin(u)
    return np.vstack([ar**3*(3*s**2 - 1), ar**4*s*(5*s**2 - 3), ar**2*s, np.cos(u) + e*np.cos(w)]).T


def star(tic):
    from tess_stars2px import tess_stars2px_function_entry as s2p
    shift = dict(cle.leads()).get(tic, 0.0)
    g = pd.read_csv(slt.ROWS).set_index('tic').loc[tic]
    if isinstance(g, pd.DataFrame): g = g.iloc[0]
    t4 = pd.read_csv(HERE + 'coherent-sweep-tide4.csv').set_index('tic').loc[tic]
    if isinstance(t4, pd.DataFrame): t4 = t4.iloc[0]
    P, e, w = float(g.period), float(g.eccentricity), np.radians(float(g.arg_periastron))
    tp = float(g.t_periastron) + 389.0 + shift; D = float(t4.D_h)/24
    cen = slt.centres(g); ref = {'A': cen['A'] + shift, 'B': cen['B'] + shift}
    out = s2p(tic, g.ra, g.dec); secs = {}
    for s in sorted(set(int(x) for x in out[3] if 0 < x <= 98)):
        lc = glb.load(tic, s)
        if lc is not None and len(lc[0]) > 200: secs[s] = lc
    return dict(tic=tic, P=P, e=e, w=w, tp=tp, D=D, ref=ref, secs=secs, g=g)


def dphase(t, c, P): return ((t - c) + P/2) % P - P/2


def fit(S, extra_masks=()):
    T = np.concatenate([v[0] for v in S['secs'].values()]); Y = np.concatenate([v[1] for v in S['secs'].values()])
    sid = np.concatenate([np.full(len(v[0]), i) for i, v in enumerate(S['secs'].values())])
    P, D = S['P'], S['D']
    mask = np.ones(len(T), bool)
    for c in list(S['ref'].values()) + list(extra_masks): mask &= np.abs(dphase(T, c, P)) > D/2 + 0.5
    ns = sid.max() + 1; cols = []
    for i in range(ns):
        k = sid == i; tm = T[k].mean() if k.any() else 0
        for p in range(3): cols.append(np.where(k, (T - tm)**p, 0.0))
    X = np.hstack([np.vstack(cols).T, orbital_terms(T, P, S['e'], S['w'], S['tp'])])
    c, *_ = np.linalg.lstsq(X[mask], Y[mask], rcond=None)
    return T, Y - X @ c, c[-4:]*1e3


def boxdepth(T, R, c, P, D):
    x = dphase(T, c, P); inb = np.abs(x) < D/2; ring = (np.abs(x) > D/2) & (np.abs(x) < D/2 + 1.0)
    if inb.sum() < 10 or ring.sum() < 10: return np.nan
    return (np.mean(R[ring]) - np.mean(R[inb]))*1e3


def per_event(T, R, c, P, D):
    n = np.round((T - c)/P); out = []
    for k in np.unique(n):
        sel = n == k; x = T[sel] - (c + k*P)
        inb = np.abs(x) < D/2; ring = (np.abs(x) > D/2) & (np.abs(x) < D/2 + 1.0)
        if inb.sum() >= 0.6*48*D and ring.sum() >= 20:
            out.append((int(k), (np.mean(R[sel][ring]) - np.mean(R[sel][inb]))*1e3, np.std(R[sel][ring])*1e3/np.sqrt(inb.sum())))
    return out


def main(tic):
    S = star(tic); P, D = S['P'], S['D']; L = []
    def P_(s): print(s, flush=True); L.append(s)
    T, R, coef = fit(S)
    P_(f"TIC {tic}: P {P:.4f} d, e {S['e']:.3f}, omega {np.degrees(S['w']):.1f}, D {D*24:.1f} h, shift {S['tp'] - float(S['g'].t_periastron) - 389.0:+.2f} d; "
       f"{len(S['secs'])} QLP sectors ({' '.join(str(s) for s in S['secs'])})")
    P_(f"  orbital terms (ppt): tide {coef[0]:+.3f}, octupole {coef[1]:+.3f}, (a/r)^2 sin {coef[2]:+.3f}, beaming {coef[3]:+.3f}")
    res = {}
    for k in ('A', 'B'):
        for lab, c in ((k, S['ref'][k]), (k + '+P/4', S['ref'][k] + P/4)):
            if lab.endswith('P/4'):
                T2, R2, _ = fit(S, extra_masks=[c])
            else: T2, R2 = T, R
            d = boxdepth(T2, R2, c, P, D); ev = per_event(T2, R2, c, P, D); res[lab] = (d, ev, T2, R2, c)
            evs = ' '.join(f'{v:.2f}' for _, v, _ in ev)
            P_(f"  {lab:6s}: stacked box {d:+.3f} ppt; {len(ev)} events: {evs}")
    rng = np.random.default_rng(7); nulls = []
    for _ in range(200):
        c = S['ref']['A'] + rng.uniform(0, P)
        if min(abs(dphase(c, S['ref'][k], P)) for k in 'AB') < D + 1: continue
        T2, R2, _ = fit(S, extra_masks=[c]); nulls.append(boxdepth(T2, R2, c, P, D))
    nulls = np.array([v for v in nulls if np.isfinite(v)])
    sd = 1.4826*np.median(np.abs(nulls - np.median(nulls)))
    for k in ('A', 'B', 'A+P/4', 'B+P/4'):
        d = res[k][0]; P_(f"  {k}: z {d/sd:+.1f} against {len(nulls)} random phases (null median {np.median(nulls):+.3f}, sd {sd:.3f} ppt; "
                          f"fraction at least as deep {np.mean(nulls >= d):.3f})")
    plot(tic, S, res)
    txt = open(OUTF).read().split('\n') if os.path.exists(OUTF) else []
    blocks, cur = [], []
    for ln in txt:
        if ln.startswith('TIC ') and cur: blocks.append(cur); cur = []
        if ln: cur.append(ln)
    if cur: blocks.append(cur)
    blocks = [b for b in blocks if not b[0].startswith(f'TIC {tic}:')] + [L]
    open(OUTF, 'w').write('\n'.join('\n'.join(b) for b in blocks) + '\n')


def plot(tic, S, res):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    P, D = S['P'], S['D']
    fig, ax = plt.subplots(1, 4, figsize=(16, 3.2))
    for a, k in zip(ax, ('A', 'B', 'A+P/4', 'B+P/4')):
        d, ev, T2, R2, c = res[k]; x = dphase(T2, c, P); w = np.abs(x) < 4
        if w.sum() < 10: a.set_title(f'{k}: no data', fontsize=9); continue
        b = np.round(x[w]/0.1).astype(int); u = np.unique(b)
        med = [np.mean(R2[w][b == i])*1e3 for i in u]
        a.plot(x[w], R2[w]*1e3, ',', color='0.7'); a.plot(u*0.1, med, 'k.-', ms=3)
        a.axvspan(-D/2, D/2, alpha=0.15); a.set_ylim(np.nanpercentile(med, 1) - 1, np.nanpercentile(med, 99) + 1)
        a.set_title(f'{k}: box {d:+.2f} ppt', fontsize=9)
    fig.suptitle(f'TIC {tic}: QLP SAP minus sector quadratics and Gaia-orbit tide model, stacked (days; ppt)', fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(os.environ.get('TMPDIR', '/tmp'), f'lead-tide-fit-{tic}.png'), dpi=80); plt.close(fig)


if __name__ == '__main__':
    for t in sys.argv[1:]: main(int(t))

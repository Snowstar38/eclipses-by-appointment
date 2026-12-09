"""FFI-cube look at one coherent-sweep lead's conjunctions in every sector (1-110), systematics regressed out.

Light: ffi_decorrelated.lc (aperture radius 1.6 px; five principal components of the cutout's outer pixels), fitted
per sector with a quadratic, harmonics 1-2 of Gaia's period and the components, both conjunction windows masked
(+-(D/2 + 0.5 d) of the coherent-shifted predictions). Writes lead-ffi-look-TIC.png (in $TMPDIR) (residuals within +-4 d of each
covered conjunction) and prints a box depth on a linear baseline per event, as coherent_lead_events.py does.

Run from the repository root: python3 reviews/duet-findings/yield/lead_ffi_look.py TIC
Needs numpy, pandas, astropy, tess-point, matplotlib; network (FFI cube byte ranges)."""
import os, importlib.util, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    a = sys.argv; sys.argv = a[:1]; spec.loader.exec_module(m); sys.argv = a; return m


fd = _mod('fd', HERE + 'ffi_decorrelated.py'); ltf = _mod('ltf', HERE + 'lead_tide_fit.py')


def main(tic, smin=1, smax=110):
    from tess_stars2px import tess_stars2px_function_entry as s2p

    g = pd.read_csv(fd.slt.ROWS).set_index('tic').loc[tic]
    if isinstance(g, pd.DataFrame): g = g.iloc[0]
    shift = dict(ltf.cle.leads()).get(tic, 0.0)
    t4 = pd.read_csv(HERE + 'coherent-sweep-tide4.csv').set_index('tic').loc[tic]
    if isinstance(t4, pd.DataFrame): t4 = t4.iloc[0]
    P = float(g.period); D = float(t4.D_h)/24
    cen = fd.slt.centres(g); ref = {'A': cen['A'] + shift, 'B': cen['B'] + shift}
    o = s2p(tic, g.ra, g.dec); panels = []
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        s = int(s)
        if not smin <= s <= smax: continue
        z = fd.lc(tic, s, int(cam), int(ccd), float(col), float(row), None)
        if z is None: print(f's{s}: no cube light'); continue
        t, y, pcs = z; ph = 2*np.pi*t/P; m = np.ones(len(t), bool)
        for c in ref.values(): m &= np.abs(ltf.dphase(t, c, P)) > D/2 + 0.5
        H = np.vstack([np.ones_like(t), t - t.mean(), (t - t.mean())**2] + [f(j*ph) for j in (1, 2) for f in (np.cos, np.sin)] + list(pcs)).T
        cf, *_ = np.linalg.lstsq(H[m], y[m], rcond=None); R = y - H @ cf
        print(f's{s} cam{cam} ccd{ccd}: rms {1e3*np.std(R[m]):.2f} ppt, {len(t)} bins')
        for k, c0 in ref.items():
            n = np.round((t - c0)/P)
            for nn in np.unique(n):
                c = c0 + nn*P; w = np.abs(t - c) < 4
                if w.sum() < 30 or not (t.min() - D/2 < c < t.max() + D/2): continue
                x = t[w] - c; inb = np.abs(x) < D/2; ring = (np.abs(x) > D/2) & (np.abs(x) < D/2 + 1.5)
                d = (np.mean(R[w][ring]) - np.mean(R[w][inb]))*1e3 if inb.sum() > 5 and ring.sum() > 5 else np.nan
                print(f'   {k} at {c:.3f}: box {d:+.2f} ppt ({inb.sum()} in, {ring.sum()} ring)')
                panels.append((s, k, c, x, R[w]))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    n = len(panels); nc = min(4, n); nr = int(np.ceil(n/nc))
    fig, ax = plt.subplots(nr, nc, figsize=(4*nc, 2.6*nr), squeeze=False)
    for a, (s, k, c, x, r) in zip(ax.flat, panels):
        a.plot(x, r*1e3, '.', ms=2, color='k'); a.axvspan(-D/2, D/2, color='C1' if k == 'A' else 'C0', alpha=0.2)
        a.set_title(f's{s} {k} {c:.2f}', fontsize=8); a.tick_params(labelsize=6)
    for a in list(ax.flat)[n:]: a.axis('off')
    fig.suptitle(f'TIC {tic} FFI decorrelated, days from predicted conjunction (ppt)', fontsize=9); fig.tight_layout()
    fig.savefig(os.path.join(os.environ.get('TMPDIR', '/tmp'), f'lead-ffi-look-{tic}.png'), dpi=80)


if __name__ == '__main__':
    main(int(sys.argv[1]))

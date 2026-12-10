"""TIC 412108761: does a long or absent detrending window deepen the TESS dips toward Gaia DR4's 22-29 mmag night?

Gaia DR4 epoch photometry has one night at the B phase of the one-clock ephemeris (BTJD 1652.43-1653.00, 0.68-1.25 d
before the B centre) that reads 22-29 mmag faint in G, BP and RP (reviews/2026-12-10-errata-run107-asks/). If TESS
under-reads a ~2-d event because of detrending, the light with no detrending should show it.

Light: QLP SAP flux for sectors 11-98 (giant_long_box.load: quality 0, 30-min bins, divided by the sector median,
8-MAD clip) and FFI-cube aperture photometry for 99-110 (leads_ffi_test.cube_lc). No other detrending.
Per event (ephemeris T0 3086.2297 + 59.68953 E, A at phase 0.4998): mean of the central 60% of a 48-h box against
baselines of degree 0, 1, 2 fitted outside +-(D/2 + 0.3 d) and inside +-(D/2 + W) for W = 3, 5, 8 d and the whole
sector. Per sector: the spread of 0.57-d means about the sector median (the Gaia night's length), their maximum,
and the mean over BTJD offsets -1.25 to -0.43 d from each covered B centre (Gaia's phase).

Run from the repository root:
  python3 reviews/duet-findings/yield/tic412108761_wide.py   (writes tic412108761-wide-output.txt)
Needs numpy, astropy, tess-point; network (QLP and FFI cubes from MAST's public bucket)."""
import importlib.util, sys, numpy as np, warnings
warnings.filterwarnings('ignore')
H = 'reviews/duet-findings/yield/'
OUT = H + 'tic412108761-wide-output.txt'


def _mod(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s)
    a = sys.argv; sys.argv = a[:1]; s.loader.exec_module(m); sys.argv = a; return m


TIC, RA, DEC = 412108761, 219.207120, -54.464833
T0, P, D, PHA = 3086.2297, 59.68953, 2.0, 0.4998
GAIA = (-1.25, -0.43)


def main():
    lft = _mod('lft', H + 'leads_ffi_test.py'); glb = lft.slt.glb
    from tess_stars2px import tess_stars2px_function_entry as s2p
    o = s2p(TIC, RA, DEC); L = []
    p = lambda s='': L.append(s) or print(s)
    p(f'TIC {TIC}: ephemeris B {T0} + {P} E, A at phase {PHA}; box 48 h, depth = mean of central 60% below baseline (ppt)')
    p('baseline columns: W = 3, 5, 8 d, whole sector; each at degree 0 / 1 / 2')
    allw = []
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        s = int(s)
        if s <= 0 or s > lft.SMAX: continue
        lc = glb.load(TIC, s) if s <= 98 else lft.cube_lc(TIC, s, cam, ccd, col, row)
        if lc is None or len(lc[0]) < 100: continue
        t, y = lc[0], lc[1] - np.median(lc[1]); src = 'QLP SAP' if s <= 98 else 'FFI cube'
        for ph, k in ((0.0, 'B'), (PHA, 'A')):
            n = np.round((t.mean() - T0 - ph*P)/P); c = T0 + (n + ph)*P
            if not (t.min() - 0.3 < c < t.max() + 0.3): continue
            inb = np.abs(t - c) < 0.6*D/2; res = []
            for W in (3, 5, 8, 99):
                w = (np.abs(t - c) < D/2 + W) & (np.abs(t - c) > D/2 + 0.3)
                for deg in (0, 1, 2):
                    if w.sum() < 20 or inb.sum() < 5: res.append(np.nan); continue
                    res.append(1e3*np.mean(np.polyval(np.polyfit(t[w] - c, y[w], deg), t[inb] - c) - y[inb]))
            p(f's{s:3d} {src:8s} {k} centre {c:.2f} n_in {inb.sum():3d}: ' + ' '.join(f'{v:+5.1f}' for v in res))
        w = []
        for a in np.arange(t.min(), t.max() - 0.57, 0.05):
            m = (t >= a) & (t < a + 0.57)
            if m.sum() >= 15: w.append(-1e3*y[m].mean())
        w = np.array(w); allw += list(w)
        n = np.round((t.mean() - T0)/P); c = T0 + n*P; m = (t - c >= GAIA[0]) & (t - c < GAIA[1])
        g = f'{-1e3*y[m].mean():+.1f} ppt fainter than median ({m.sum()} points)' if m.sum() > 10 else 'not covered'
        p(f'      0.57-d means: sd {w.std():.1f}, max {w.max():+.1f} ppt, share >= 20 ppt {np.mean(w >= 20):.3f}; at Gaia\'s B phase: {g}')
    allw = np.array(allw)
    p(f'all sectors: {len(allw)} 0.57-d windows, max {allw.max():+.1f} ppt, share >= 20 ppt {np.mean(allw >= 20):.4f}')
    open(OUT, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()

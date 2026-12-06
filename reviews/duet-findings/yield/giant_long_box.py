"""Long boxes at Gaia's conjunctions for the main search's circularised giants.

The appointment search's longest box is 14 h, and beyond the circularisation edge (R1/R_L >= 0.265 at M1 = 1.4 Msun,
circularisation/giant-edge.csv) a giant's eclipse lasts a day or more. This searches those giants again with boxes of
0.5-1.2 times the central duration (P/pi) arcsin((R1 + R2)/a), clipped to 0.6-4 d, on QLP SAP flux (30-min bins,
a quadratic baseline over +-(D/2 + 2 d), as in tic195525295_events.py), after a P/2 harmonic (the ellipsoidal light,
which dims at both conjunctions) is fitted against a cubic over each sector and taken out.

Targets: giants in giant-edge.csv with 0.265 <= R1/R_L <= 1, Gaia significance >= 15, not found, not period-free,
not catalogued, model depth >= 2 ppt (main-search-yield.csv), ranked by the isotropic chance (R1 + R2)/a with
R2 = M2^0.8 (M2 Gaia's minimum). Conjunction A from Gaia's P, t_periastron, e, omega (as ellipsoidal_main.py);
B half a period on for e < 0.1, else from omega + 180. Window half-width: 2 x hypot(P/(pi sig), n sigma_P), at
least 1.5 d and at most P/4 (the conjunction of a near-circular orbit is fixed by the velocity curve's phase, about
P/(2 pi sig), even when t_periastron and omega are not). Control: the same windows shifted by P/4.

A kind (A or B) is a candidate when two or more of its windows hold a box deeper than 1 ppt and than every
control box of the star, and those boxes keep one period within 3 sigma_P of Gaia's; the control windows are
scored the same way against the conjunction boxes, so their count is the false-alarm count.

Run from the repository root: python3 reviews/duet-findings/yield/giant_long_box.py [N]  (or `summary [N]` to redo the
summary from the saved giant-long-box-events.csv)
Needs numpy, pandas, astropy, tess-point. QLP files from the public bucket at their standard paths (sectors <= 98).
Writes giant-long-box-events.csv, giant-long-box.csv and giant-long-box-output.txt.
"""
import os, sys, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
from astropy.io import fits
from tess_stars2px import tess_stars2px_function_entry as s2p

HERE = 'reviews/duet-findings/yield/'
GE = 'reviews/duet-findings/circularisation/giant-edge.csv'
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-giant-long'); os.makedirs(LCD, exist_ok=True)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def targets(n):
    ge = pd.read_csv(GE)
    y = pd.read_csv(HERE + 'main-search-yield.csv')[['tic', 'depth_ppt', 'G']]
    g = pd.read_csv(ROWS)[['tic', 'period', 'period_error', 't_periastron', 't_periastron_error', 'eccentricity',
                           'arg_periastron', 'significance', 'ra', 'dec', 'source_id']]
    d = ge[(ge.fill >= 0.265) & (ge.fill <= 1) & ~ge.found & ~ge.periodfree & ~ge.catalogued & (ge.gaia_sig >= 15)]
    d = d.merge(y, on='tic').merge(g, on='tic')
    d = d[(d.depth_ppt >= 2) & d.t_periastron.notna()].copy()
    R2 = d.M2.clip(lower=0.08) ** 0.8
    d['pgeo'] = (d.R1 + R2) / d.a_Rsun
    d['dur_d'] = d.P / np.pi * np.arcsin(((d.R1 + R2) / d.a_Rsun).clip(upper=1))
    return d.sort_values('pgeo', ascending=False).head(n)


def conj(r, kind):
    e = float(r.eccentricity) if np.isfinite(r.eccentricity) else 0.
    w = np.radians(float(r.arg_periastron) if np.isfinite(r.arg_periastron) else 90.)
    nuA = np.pi / 2 - w
    def t_of(nu):
        E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu / 2)); M = E - e * np.sin(E)
        return r.t_periastron + 389.0 + M / (2 * np.pi) * r.P
    tA = t_of(nuA)
    if kind == 'A': return tA
    return tA + r.P / 2 if e < 0.1 else t_of(nuA + np.pi)


def url(tic, s):
    t = f'{tic:016d}'
    return f'{BUCKET}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'


def load(tic, s):
    p = f'{LCD}/{tic}_s{s:03d}.npz'
    if os.path.exists(p):
        z = np.load(p); return (z['t'], z['y']) if len(z['t']) else None
    f = p.replace('.npz', '.fits')
    try:
        urllib.request.urlretrieve(url(tic, s), f)
        d = fits.open(f)[1].data
        m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
        t = np.array(d['TIME'][m], float); y = np.array(d['SAP_FLUX'][m], float)
    except Exception:
        t = y = np.array([])
    finally:
        if os.path.exists(f): os.remove(f)
    if len(t) > 50:
        b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
        t, y = np.bincount(b, t)[ok] / nb[ok], np.bincount(b, y)[ok] / nb[ok]
        y = y / np.median(y) - 1
        r = y - np.median(y); mad = 1.4826 * np.median(np.abs(r)); k = np.abs(r) < 8 * mad
        t, y = t[k], y[k]
    else:
        t = y = np.array([])
    np.savez(p, t=t, y=y)
    return (t, y) if len(t) else None


def boxfit(t, y, t0, D):
    x = t - t0; inb = (np.abs(x) < D / 2).astype(float)
    A = np.vstack([np.ones_like(x), x, x * x, -inb]).T
    c, *_ = np.linalg.lstsq(A, y, rcond=None); r = y - A @ c; s2 = np.sum(r ** 2) / max(len(y) - 4, 1)
    c0, *_ = np.linalg.lstsq(A[:, :3], y, rcond=None); r0 = y - A[:, :3] @ c0
    return c[3], (np.sum(r0 ** 2) - np.sum(r ** 2)) / s2


def scan(t, y, Ds, step=0.05):
    """best box depth (ppt) and its duration at each centre; NaN where coverage is poor"""
    cs = np.arange(t.min() + 0.3, t.max() - 0.3, step)
    dep = np.full(len(cs), np.nan); dd = np.full(len(cs), np.nan); gain = np.full(len(cs), np.nan)
    dt = np.median(np.diff(t))
    for i, c in enumerate(cs):
        for D in Ds:
            sel = np.abs(t - c) < D / 2 + 2.0; tt = t[sel]
            nin = np.sum(np.abs(tt - c) < D / 2)
            if nin < 0.6 * D / dt or np.sum(tt - c < -D / 2) < 24 or np.sum(tt - c > D / 2) < 24: continue
            d_, g_ = boxfit(tt, y[sel], c, D)
            if np.isnan(gain[i]) or g_ * np.sign(d_) > gain[i] * np.sign(dep[i]):
                dep[i], dd[i], gain[i] = d_ * 1e3, D, g_
    return cs, dep, dd, gain


def one(r):
    tic = int(r.tic)
    try:
        res = s2p(tic, float(r.ra), float(r.dec))
        secs = sorted(set(int(x) for x in res[3] if int(x) <= 98))
    except Exception:
        secs = []
    D0 = float(np.clip(r.dur_d, 0.6, 4.0))
    Ds = np.unique(np.clip(D0 * np.array([0.5, 0.7, 0.85, 1.0, 1.2]), 0.6, 4.0))
    ev = []
    for s in secs:
        L = load(tic, s)
        if L is None: continue
        t, y = L
        # take out the ellipsoidal light (P/2 harmonic) against a cubic, so the dimming at both conjunctions is not a box
        x = (t - t.mean()) / 10; ph = 4 * np.pi * t / r.P
        A = np.vstack([np.ones_like(x), x, x ** 2, x ** 3, np.cos(ph), np.sin(ph)]).T
        c, *_ = np.linalg.lstsq(A, y, rcond=None); y = y - A[:, 4:] @ c[4:]
        ell = 1e3 * np.hypot(c[4], c[5])
        cs, dep, dd, gain = scan(t, y, Ds)
        tm = t.mean()
        for kind in 'AB':
            tc0 = conj(r, kind)
            n = np.round((tm - tc0) / r.P); tc = tc0 + n * r.P
            sig_c = np.hypot(r.P / (np.pi * max(r.significance, 1)), abs(n) * r.period_error)
            hw = float(np.clip(2 * sig_c, 1.5, r.P / 4))
            for lab, c in (('', tc), ('ctl', tc + r.P / 4)):
                m = (np.abs(cs - c) < hw) & np.isfinite(dep)
                if m.sum() < 0.6 * (2 * hw / 0.05): continue
                j = np.flatnonzero(m)[np.nanargmax(dep[m])]
                ev.append(dict(tic=tic, sector=s, ell_ppt=ell, kind=kind + lab, tc=tc + (r.P / 4 if lab else 0), hw=hw, n=int(n),
                               t=cs[j], depth=dep[j], dur=dd[j], gain=gain[j]))
    return tic, ev


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    q = targets(n)
    P_(f'{len(q)} circularised giants beyond the edge (main search, unfound, depth >= 2 ppt), isotropic eclipse chance summed {q.pgeo.sum():.1f}; '
       f'median central duration {24 * q.dur_d.median():.0f} h')
    with cf.ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(one, [r for _, r in q.iterrows()]))
    E = pd.DataFrame([e for v in res.values() for e in v])
    E.to_csv(HERE + 'giant-long-box-events.csv', index=False, float_format='%.4f')
    summarize(q, E)


KNOWN = {294257329: 'H022 known', 324424395: 'F022 known', 280051953: 'Q079 known', 313617927: 'H042 known',
         188908998: 'R712 plausible', 1535458: 'Q005 plausible', 196915110: 'T020 refuted', 24196402: 'Q007 refuted'}


def hits(ek, thr, P, perr):
    """boxes deeper than thr that keep one period within 3 sigma_P of Gaia's (plus half a day over the span)"""
    h = ek[ek.depth > thr]
    if len(h) < 2: return False, np.nan
    ns = np.round((h.t.values - h.t.values[0]) / P)
    if np.ptp(ns) == 0: return False, np.nan
    Pf = np.polyfit(ns, h.t.values, 1)[0]
    return abs(Pf - P) < 3 * max(perr, 0.01) + 0.5 / np.ptp(ns), Pf


def summarize(q, E):
    """A kind is a candidate when two or more of its boxes are deeper than 1 ppt and than every box of the other
    set (conjunction windows against the quarter-period control windows, and the control against the conjunctions),
    on one period. The rule is symmetric, so the control's count is the false-alarm count."""
    rows = []
    for _, r in q.iterrows():
        e = E[E.tic == r.tic]
        out = dict(tic=int(r.tic), source_id=r.source_id, G=round(r.G, 2), P=r.P, e=r.eccentricity, sig=round(r.significance, 1),
                   R1=round(r.R1, 1), M2=round(r.M2, 2), pgeo=round(r.pgeo, 3), dur_h=round(24 * r.dur_d, 1), model_depth=round(r.depth_ppt, 1),
                   nsec=e.sector.nunique() if len(e) else 0, table=KNOWN.get(int(r.tic), ''))
        if not len(e): rows.append(out); continue
        conj, ctl = e[e.kind.isin(['A', 'B'])], e[e.kind.isin(['Actl', 'Bctl'])]
        for k, other in (('A', ctl), ('B', ctl), ('Actl', conj), ('Bctl', conj)):
            ek = e[e.kind == k]
            thr = max(other.depth.max() if len(other) else 1.0, 1.0)
            ok, Pf = hits(ek, thr, r.P, r.period_error)
            out['depths_' + k] = ' '.join(f'{x:.1f}' for x in ek.depth); out['cand_' + k] = ok; out['P_' + k] = Pf
        out['cand'] = ''.join(k for k in 'AB' if out['cand_' + k]); out['cand_ctl'] = ''.join(k for k in ('Actl', 'Bctl') if out['cand_' + k])
        rows.append(out)
    d = pd.DataFrame(rows)
    d.to_csv(HERE + 'giant-long-box.csv', index=False)
    pd.set_option('display.width', 300); pd.set_option('display.max_columns', 40); pd.set_option('display.max_colwidth', 60)
    c = d[(d.cand.fillna('') != '') | (d.cand_ctl.fillna('') != '')]
    P_(c[['tic', 'G', 'P', 'sig', 'R1', 'M2', 'dur_h', 'model_depth', 'nsec', 'depths_A', 'depths_B', 'cand', 'cand_ctl', 'table']].to_string(index=False))
    P_(f"\nwith light curves: {(d.nsec > 0).sum()} of {len(d)} (isotropic chance {q[q.tic.isin(d[d.nsec > 0].tic)].pgeo.sum():.1f}); "
       f"stars with a candidate kind at the conjunctions: {(d.cand.fillna('') != '').sum()}, at the quarter-period control: {(d.cand_ctl.fillna('') != '').sum()}; "
       f"stars with both conjunctions: {(d.cand.fillna('') == 'AB').sum()}, control both: {(d.cand_ctl.fillna('') == 'ActlBctl').sum()}")
    open(HERE + 'giant-long-box-output.txt', 'w').write('\n'.join(OUT) + '\n')


def summary_only():
    q = targets(int(sys.argv[2]) if len(sys.argv) > 2 else 401)
    P_(f'{len(q)} circularised giants beyond the edge (main search, unfound, depth >= 2 ppt), isotropic eclipse chance summed {q.pgeo.sum():.1f}; '
       f'median central duration {24 * q.dur_d.median():.0f} h')
    summarize(q, pd.read_csv(HERE + 'giant-long-box-events.csv'))


if __name__ == '__main__':
    summary_only() if len(sys.argv) > 1 and sys.argv[1] == 'summary' else main()

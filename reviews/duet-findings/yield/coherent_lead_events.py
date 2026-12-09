"""Event-level review of the orbit-coherent sweep's 23 leads (coherent_sweep.py tide4: FAP <= 0.025 at tide orders 2
and 4, best shifts within 0.3 d).

Each conjunction A and B of Gaia's orbit (main-search rows; times from shallow_leads_tide.centres, moved by the star's
coherent shift, the mean of its tide-order-2 and -4 shifts) is read in every TESS sector that covers it: QLP SAP flux
for sectors 1-98 (giant_long_box.load, 30-min bins) and FFI-cube aperture photometry for 99-110 (leads_ffi_test.cube_lc).
Per event: the light within +-(D/2 + 3 d) of the predicted time, a quadratic baseline fitted outside +-(D/2 + 0.3 d),
and a box of the central duration D centred on the prediction (depth, with the rms of the baseline residuals over
sqrt(points in the box) as its error), plus the same box at a quarter period on (control) and the box's depth
anywhere in the sector away from both conjunctions (null spread, step 0.25 d). An event is a dip when depth >= 3
null-sd and >= 3 formal sigma; a gap (no points within D/4 of the predicted centre) or a sector edge inside the
window is flagged, since the sweep's deepest leads owe their scores to edge ramps.

Run from the repository root:
  python3 reviews/duet-findings/yield/coherent_lead_events.py run TIC   (one star; its rows go to a scratch file that
                                                                       summary gathers; writes coherent-lead-events-TIC.png in $TMPDIR)
  python3 reviews/duet-findings/yield/coherent_lead_events.py list      (the 23 TICs)
  python3 reviews/duet-findings/yield/coherent_lead_events.py others    (the sweep's 117 other stars at FAP <= 0.025;
                                                                       run reads them too; summary gathers leads only)
  python3 reviews/duet-findings/yield/coherent_lead_events.py summary   (coherent-lead-events.csv, coherent-lead-events-output.txt)
Needs numpy, pandas, astropy, tess-point, matplotlib; network (QLP and FFI cubes from MAST's public bucket)."""
import importlib.util, os, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    a = sys.argv; sys.argv = a[:1]; spec.loader.exec_module(m); sys.argv = a; return m


CSV = HERE + 'coherent-lead-events.csv'
TMP = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'coherent-lead-events')


def leads():
    lft = _mod('lft', HERE + 'leads_ffi_test.py')
    return [(t, sh) for t, sh, _, _, k in lft.stars() if k == 'lead']


def star_shift(tic):
    """(coherent shift, central duration in days): a lead's mean order-2/4 shift; any other swept star's order-2 shift"""
    sw = pd.read_csv(HERE + 'coherent-sweep.csv').drop_duplicates('tic', keep='last').set_index('tic')
    L = dict(leads()); D = float(sw.loc[tic, 'D_h'])/24
    return (L[tic] if tic in L else float(sw.loc[tic, 'shift'])), D


def others():
    """the sweep's other stars at order-2 FAP <= 0.025 (not known eclipsers, not leads), most significant first"""
    d = pd.read_csv(HERE + 'coherent-sweep.csv').drop_duplicates('tic', keep='last')
    d['fap'] = pd.to_numeric(d.fap, errors='coerce'); L = {t for t, _ in leads()}
    o = d[(d.known.fillna('') == '') & (d.fap <= 0.025) & ~d.tic.isin(L)]
    return [int(t) for t in o.sort_values(['fap', 'z0'], ascending=[True, False]).tic]


def run(tic):
    lft = _mod('lft', HERE + 'leads_ffi_test.py'); slt = lft.slt; glb = slt.glb
    from tess_stars2px import tess_stars2px_function_entry as s2p
    shift, D = star_shift(tic)
    g = pd.read_csv(slt.ROWS).set_index('tic').loc[tic]
    if isinstance(g, pd.DataFrame): g = g.iloc[0]
    P = float(g.period)
    cen = slt.centres(g); ref = {k: cen[k] + shift for k in ('A', 'B')}
    out = s2p(tic, g.ra, g.dec)
    data = {}
    for s, cam, ccd, col, row in zip(out[3], out[4], out[5], out[6], out[7]):
        s = int(s)
        if s <= 0 or s > lft.SMAX: continue
        if s <= 98: lc = glb.load(tic, s); src = 'QLP'
        else: lc = lft.cube_lc(tic, s, cam, ccd, col, row); src = 'FFI'
        if lc is not None and len(lc[0]) > 100: data[s] = (lc[0], lc[1], src)
    rows, panels = [], []
    for s, (t, y, src) in sorted(data.items()):
        for k in ('A', 'B'):
            n0 = np.ceil((t.min() - D/2 - 3 - ref[k])/P); n1 = np.floor((t.max() + D/2 + 3 - ref[k])/P)
            for n in np.arange(n0, n1 + 1):
                c = ref[k] + n*P
                if not (t.min() - D/2 < c < t.max() + D/2): continue
                r = event(t, y, c, D, P, ref)
                r.update(tic=tic, sector=s, src=src, kind=k, cycle=int(n), t_pred=round(c, 4), D_h=round(D*24, 1))
                rows.append(r); panels.append((s, k, c, t, y, r))
    os.makedirs(TMP, exist_ok=True); pd.DataFrame(rows).to_csv(f'{TMP}/{tic}.csv', index=False)
    plot(tic, P, D, panels)
    for r in rows:
        print(r['sector'], r['src'], r['kind'], r['t_pred'], f"depth {r['depth']:.2f} +- {r['err']:.2f} null {r['null_sd']:.2f} "
              f"ctl {r['ctl']:.2f} gap {r['gap']} edge {r['edge']}")


def event(t, y, c, D, P, ref):
    w = np.abs(t - c) < D/2 + 3; tt, yy = t[w], y[w]; x = tt - c
    out_ = np.abs(x) > D/2 + 0.3; inb = np.abs(x) < D/2
    res = dict(depth=np.nan, err=np.nan, null_sd=np.nan, ctl=np.nan, gap=True, edge=False, n_in=int(inb.sum()))
    res['edge'] = bool((x.min() > -(D/2 + 1)) or (x.max() < D/2 + 1) or (np.diff(tt).max() > 1.0 if len(tt) > 1 else True))
    res['gap'] = bool(inb.sum() < 4 or np.abs(x).min() > D/4)
    if out_.sum() < 20 or inb.sum() < 4: return res
    cf = np.polyfit(x[out_], yy[out_], 2); r = yy - np.polyval(cf, x)
    rms = np.std(r[out_]); res['depth'] = -np.mean(r[inb])*1e3; res['err'] = rms/np.sqrt(inb.sum())*1e3
    # free centre: the same box and baseline with its centre stepped over +-1 d (0.05 d)
    best = (np.nan, np.nan)
    for dc in np.arange(-1, 1.001, 0.05):
        xx = x - dc; o = np.abs(xx) > D/2 + 0.3; ib = np.abs(xx) < D/2
        if o.sum() < 20 or ib.sum() < 0.6*48*D: continue
        cc2 = np.polyfit(xx[o], yy[o], 2); dd = -np.mean((yy - np.polyval(cc2, xx))[ib])*1e3
        if not np.isfinite(best[1]) or dd > best[1]: best = (dc, dd)
    res['dt_best'], res['depth_best'] = round(float(best[0]), 2) if np.isfinite(best[0]) else np.nan, best[1]
    # null: same procedure at other positions in the sector, away from both conjunctions
    nd = []
    for cc in np.arange(t.min() + D/2 + 3, t.max() - D/2 - 3, 0.25):
        far = all(np.abs(((cc - ref[k]) + P/2) % P - P/2) > D for k in ('A', 'B'))
        if not far: continue
        ww = np.abs(t - cc) < D/2 + 3; xx = t[ww] - cc; o = np.abs(xx) > D/2 + 0.3; ib = np.abs(xx) < D/2
        if o.sum() < 20 or ib.sum() < 0.6*48*D: continue
        cc2 = np.polyfit(xx[o], y[ww][o], 2); nd.append(-np.mean((y[ww] - np.polyval(cc2, xx))[ib])*1e3)
    if len(nd) >= 5: res['null_sd'] = 1.4826*np.median(np.abs(np.array(nd) - np.median(nd)))
    res['n_null'] = len(nd)
    cq = c + P/4; ww = np.abs(t - cq) < D/2 + 3; xx = t[ww] - cq; o = np.abs(xx) > D/2 + 0.3; ib = np.abs(xx) < D/2
    if o.sum() >= 20 and ib.sum() >= 4:
        cc2 = np.polyfit(xx[o], y[ww][o], 2); res['ctl'] = -np.mean((y[ww] - np.polyval(cc2, xx))[ib])*1e3
    return res


def plot(tic, P, D, panels):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    if not panels: return
    n = len(panels); nc = min(4, n); nr = int(np.ceil(n/nc))
    fig, ax = plt.subplots(nr, nc, figsize=(4*nc, 2.6*nr), squeeze=False)
    for a, (s, k, c, t, y, r) in zip(ax.flat, panels):
        w = np.abs(t - c) < D/2 + 3
        a.plot(t[w] - c, y[w]*1e3, '.', ms=2, color='k')
        a.axvspan(-D/2, D/2, color='C1' if k == 'A' else 'C0', alpha=0.2)
        if np.isfinite(r.get('dt_best', np.nan)):
            a.axvline(r['dt_best'] - D/2, color='r', lw=0.6); a.axvline(r['dt_best'] + D/2, color='r', lw=0.6)
        a.set_title(f"s{s} {k} d={r['depth']:.1f}±{r['null_sd']:.1f}", fontsize=8); a.tick_params(labelsize=6)
    for a in list(ax.flat)[n:]: a.axis('off')
    fig.suptitle(f'TIC {tic}  P={P:.3f} d  D={D*24:.0f} h  (days from predicted conjunction; ppt)', fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(os.environ.get('TMPDIR', '/tmp'), f'coherent-lead-events-{tic}.png'), dpi=80); plt.close(fig)


def summary():
    order = [t for t, _ in leads()]
    parts = [pd.read_csv(f'{TMP}/{t}.csv') for t in order if os.path.exists(f'{TMP}/{t}.csv')]
    if parts: pd.concat(parts).to_csv(CSV, index=False)
    d = pd.read_csv(CSV); out = []
    def P_(s): print(s); out.append(s)
    for tic, g in d.groupby('tic', sort=False):
        ok = g[~g.gap & np.isfinite(g.depth)]
        clean = ok[~ok.edge]
        s = []
        for k in ('A', 'B'):
            q = clean[clean.kind == k]
            if len(q):
                dips = ((q.depth >= 3*q.null_sd) & (q.depth >= 3*q.err)).sum()
                s.append(f"{k}: {len(q)} clean events, {dips} dips, depths " + ' '.join(f'{v:.1f}' for v in q.depth)
                         + ' (null sd ' + ' '.join(f'{v:.1f}' for v in q.null_sd) + ')')
            else: s.append(f'{k}: no clean events')
        P_(f'TIC {tic}: ' + '; '.join(s))
    open(HERE + 'coherent-lead-events-output.txt', 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(int(sys.argv[2]))
    elif sys.argv[1] == 'list': print(' '.join(str(t) for t, _ in leads()))
    elif sys.argv[1] == 'others': print(' '.join(str(t) for t in others()))
    else: summary()

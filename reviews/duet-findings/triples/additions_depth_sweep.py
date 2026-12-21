"""Eclipse depths of the 2026-12-19/20 additions across TESS epochs: which eclipses switch on or fade?
For every addition with a tabled duration and two or more QLP sectors to 98, each sector's primaries (and, where a
secondary phase is tabled, its secondaries) are fitted with an exposure-averaged trapezoid as in
additions_duration_sweep.py.  Each sector's primary depth is divided by the median ratio (depth / star's median depth)
of all stars in the same sector and camera, which removes QLP's sector-wide dilution changes (sectors 96-103 read
~0.8x).  A star is flagged when its calibrated primary depths disagree between epochs (sectors within 60 d) at
p < 1e-4 and by more than 20%, with per-sector noise taken from sectors less than 40 d apart.
Dilution control: dilution scales primary and secondary depths by the same factor; a changing inclination does not.
The script reports the secondary/primary depth ratio per epoch where both are measured.
python3 additions_depth_sweep.py  -> additions-depth-sweep.csv, additions-depth-sweep-output.txt
(downloads about 3 GB of QLP light curves to ~/.cache/eba-qlp-sweep)"""
import csv, os, sys, numpy as np, multiprocessing as mp, warnings, urllib.request, concurrent.futures as cf
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
from scipy.stats import chi2 as C2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.expanduser('~/.cache/eba-qlp-sweep')
REV = os.path.join(HERE, '..', '..')
def load(table, sectors_from=None):
    R = list(csv.DictReader(open(os.path.join(REV, table), encoding='utf-8')))
    if sectors_from:
        SEC = {r['tic']: r['sectors_data'] for r in csv.DictReader(open(os.path.join(REV, sectors_from), encoding='utf-8'))}
        for r in R: r['sectors'] = SEC.get(r['tic'], '')
    return R
TABLES = [('2026-12-19-dr4-adjudication/host-stars.csv', None),
          ('2026-12-20-orbit-recheck/host-stars.csv', '2026-12-20-orbit-recheck/timing/phot.csv'),
          ('2026-12-20-second-look-screen/host-stars.csv', 'duet-findings/triples/additions-dec20b-sectors.csv')]
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
def get(j):
    tic, s = j; p = f'{CACHE}/{tic}-{s}.fits'
    if os.path.exists(p): return
    t = f'{tic:016d}'
    for v in ('v01', 'v02'):
        try:
            open(p, 'wb').write(urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits', timeout=60).read()); return
        except Exception: pass
def exptime(s): return 1800/86400 if s <= 26 else (600/86400 if s <= 55 else 200/86400)
SUB = np.linspace(-0.4, 0.4, 5)
def trap(x, tc, dep, T14, Tf):
    a = np.abs(x-tc); z = np.ones_like(x); z[a <= Tf/2] = 1-dep; m = (a > Tf/2) & (a < T14/2)
    z[m] = 1-dep*(T14/2-a[m])/max((T14-Tf)/2, 1e-5); return z
def model(x, p, ex):
    xs = (x[:, None]+SUB[None, :]*ex).ravel(); return trap(xs, *p[:4]).reshape(len(x), len(SUB)).mean(1)*(p[4]+p[5]*x)
def fit(x, yy, D, ex):
    w = np.abs(x) < 1.5*D
    if w.sum() < 15 or np.sum(np.abs(x) < D/2) < 8: return None
    if np.sum((x > -D/2) & (x < -D/6)) < 3 or np.sum((x < D/2) & (x > D/6)) < 3: return None
    try:
        rr = least_squares(lambda p: yy[w]-model(x[w], p, ex), [0, 0.02, D, D*0.3, 1, 0],
                           bounds=([-0.3*D, 0, 0.3*D, 0, 0.9, -1], [0.3*D, 0.9, 2*D, 1.5*D, 1.1, 1]))
        s2 = np.sum(rr.fun**2)/max(w.sum()-6, 1); e = np.sqrt(np.abs(np.diag(np.linalg.pinv(rr.jac.T@rr.jac)*s2)))
    except Exception: return None
    return rr.x[1]*1e3, e[1]*1e3, rr.x[2]*24
def star(r):
    tic = int(r['tic']); P = float(r['period_days']); T0 = float(r['epoch_btjd']); D = float(r['duration_h'])/24
    ph2 = float(r['secondary_phase']) if r.get('secondary_phase') else None
    out = []
    for s in [int(s) for s in r['sectors'].split('|') if s and int(s) <= 98]:
        try:
            h = fits.open(f'{CACHE}/{tic}-{s}.fits'); d = h[1].data; cam = int(h[0].header.get('CAMERA', 0))
            ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
            t = d['TIME'][ok]; y = d['SAP_FLUX'][ok]/np.nanmedian(d['SAP_FLUX'][ok])
        except Exception: continue
        if len(t) < 100: continue
        x = t-(T0+np.round((t-T0)/P)*P); m = np.abs(x) > 0.8*D+0.05
        if ph2 is not None:
            x2 = t-(T0+ph2*P)-np.round((t-T0-ph2*P)/P)*P; m &= np.abs(x2) > 0.8*D+0.05
        if m.sum() < 50: continue
        k = max(int((3*D)/np.median(np.diff(t))) | 1, 5)
        yy = y/np.interp(t, t[m], median_filter(y[m], k, mode='nearest'))
        f1 = fit(x, yy, D, exptime(s))
        if f1 is None: continue
        f2 = fit(x2, yy, D, exptime(s)) if ph2 is not None else None
        out.append(dict(sector=s, cam=cam, t=float(np.mean(t)), d1=f1[0], e1=f1[1], T14=f1[2],
                        d2=f2[0] if f2 else np.nan, e2=f2[1] if f2 else np.nan))
    return r['review_id'], tic, P, out
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
def yr(t): return 2014.0+(t+2457000-2456658.5)/365.25
if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    rows = []
    for tb, sf in TABLES:
        rows += [r for r in load(tb, sf) if r.get('duration_h') and len([s for s in r['sectors'].split('|') if s and int(s) <= 98]) >= 2]
    with cf.ThreadPoolExecutor(48) as ex:
        list(ex.map(get, [(int(r['tic']), int(s)) for r in rows for s in r['sectors'].split('|') if s and int(s) <= 98]))
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(star, rows, chunksize=8)
    say(len(res), 'stars,', sum(len(o) for *_, o in res), 'sector fits')
    # sector+camera dilution calibration from stars with clear primaries
    rat = {}
    for rid, tic, P, o in res:
        g = [a for a in o if a['d1'] > 3*a['e1'] and a['d1'] > 3]
        if len(g) < 2: continue
        md = np.median([a['d1'] for a in g])
        for a in g: rat.setdefault((a['sector'], a['cam']), []).append(a['d1']/md)
    CAL = {k: (np.median(v) if len(v) >= 5 else 1.0) for k, v in rat.items()}
    say('sector-camera scale factors (n>=5):', len([1 for v in rat.values() if len(v) >= 5]),
        '| range %.2f-%.2f' % (min(CAL.values()), max(CAL.values())))
    ss = sorted({k[0] for k in CAL})
    say('median scale by sector: '+' '.join(f"{s}:{np.median([CAL[k] for k in CAL if k[0]==s]):.2f}" for s in ss))
    for rid, tic, P, o in res:
        for a in o:
            c = CAL.get((a['sector'], a['cam']), 1.0); a['c1'] = a['d1']/c; a['ce1'] = a['e1']/c; a['c2'] = a['d2']/c; a['ce2'] = a['e2']/c
    # noise scale from sectors < 40 d apart
    z = []; rel = []
    for rid, tic, P, o in res:
        o = sorted([a for a in o if a['c1'] > 3*a['ce1']], key=lambda a: a['t'])
        for a, b in zip(o, o[1:]):
            if b['t']-a['t'] < 40:
                z.append((b['c1']-a['c1'])/np.hypot(a['ce1'], b['ce1'])); rel.append((b['c1']-a['c1'])/((a['c1']+b['c1'])/2))
    z = np.array(z); rel = np.array(rel)
    SC = 1.4826*np.median(np.abs(z)); FL = 1.4826*np.median(np.abs(rel))/np.sqrt(2)
    say('adjacent pairs', len(z), 'robust sd of z %.2f' % SC, 'per-sector fractional floor %.3f' % FL)
    out = []
    for rid, tic, P, o in res:
        o = sorted([a for a in o if a['ce1'] < 0.5*max(a['c1'], 1)], key=lambda a: a['t'])
        if len(o) < 2: continue
        ep = [[o[0]]]
        for a in o[1:]: (ep[-1].append(a) if a['t']-ep[-1][-1]['t'] < 60 else ep.append([a]))
        if len(ep) < 2: continue
        E = []
        for g in ep:
            D1 = np.array([a['c1'] for a in g]); e = np.hypot(np.array([a['ce1'] for a in g])*SC, FL*np.abs(D1))
            w = 1/e**2; m = np.sum(D1*w)/w.sum()
            d2 = np.array([a['c2'] for a in g]); e2 = np.array([a['ce2'] for a in g]); k = np.isfinite(d2) & (e2 > 0)
            m2 = np.sum(d2[k]/e2[k]**2)/np.sum(1/e2[k]**2) if k.any() else np.nan
            s2 = 1/np.sqrt(np.sum(1/(e2[k]*SC)**2)) if k.any() else np.nan
            E.append((np.mean([a['t'] for a in g]), m, 1/np.sqrt(w.sum()), np.median([a['T14'] for a in g]), m2, s2, '+'.join(str(a['sector']) for a in g)))
        Ea = np.array([e[:6] for e in E], float); w = 1/Ea[:, 2]**2; mu = np.sum(Ea[:, 1]*w)/w.sum()
        chi = np.sum(((Ea[:, 1]-mu)/Ea[:, 2])**2); dof = len(E)-1
        span = (Ea[:, 1].max()-Ea[:, 1].min())/max(mu, 1e-3)
        out.append((rid, tic, P, len(E), chi/dof, span, E, C2.sf(chi, dof)))
    out.sort(key=lambda a: a[7])
    say('stars with >=2 epochs', len(out))
    sig = [a for a in out if a[7] < 1e-4 and a[5] > 0.2]
    say('significant (p<1e-4, span>20%):', len(sig))
    for a in sig:
        say(f"{a[0]} TIC {a[1]} P {a[2]:.4f} chi2/dof {a[4]:.1f} span {a[5]*100:.0f}% | " +
            ' '.join(f"{yr(e[0]):.1f}[{e[6]}]:{e[1]:.1f}+-{e[2]:.1f}ppt/{e[3]:.2f}h" + (f"/sec{e[4]:.1f}+-{e[5]:.1f}" if np.isfinite(e[4]) else '') for e in a[6]))
    with open(os.path.join(HERE, 'additions-depth-sweep.csv'), 'w', newline='') as fo:
        W = csv.writer(fo); W.writerow(['review_id', 'tic', 'period_days', 'epochs', 'chi2_per_dof', 'p_value', 'depth_span_frac',
                                        'year[sectors]|primary_ppt|err|T14_h|secondary_ppt|err'])
        for a in out:
            W.writerow([a[0], a[1], round(a[2], 6), a[3], round(a[4], 2), '%.2e' % a[7], round(a[5], 3),
                        ' '.join(f"{yr(e[0]):.2f}[{e[6]}]|{e[1]:.2f}|{e[2]:.2f}|{e[3]:.2f}|{e[4]:.2f}|{e[5]:.2f}" for e in a[6])])
    open(os.path.join(HERE, 'additions-depth-sweep-output.txt'), 'w').write('\n'.join(OUT)+'\n')

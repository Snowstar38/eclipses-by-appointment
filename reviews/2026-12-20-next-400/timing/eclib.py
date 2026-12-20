"""Eclipse measurement on QLP light curves with numpy alone: masked detrending,
period scan, trapezoid template, individual eclipse times, linear ephemeris, odd/even, secondary search."""
import math,csv,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'queue.csv').open(encoding='utf-8-sig') as h:
    BATCH={r['tic']:r['batch'] for r in csv.DictReader(h)}
def load_star(tic):
    """Load the time-corrected and orbit-normalized QLP series. No downloads."""
    t=str(tic)
    with np.load(ROOT/'curves'/(BATCH[t]+'.npz'),allow_pickle=False) as data:
        L={k:data[t+'_'+k] for k in ('t','f','s','g')}
        L['meta']={int(k):v for k,v in json.loads(str(data[t+'_meta'])).items()}
    return L

def detrend(t, f, g, mask, W):
    """Divide by a trend of medians of unmasked points in windows of width W spaced W/3, linearly interpolated,
    per segment. Returns detrended flux and a per-point scatter estimate."""
    out = np.ones_like(f); sig = np.zeros_like(f)
    for k in np.unique(g):
        i = np.where(g == k)[0]; tt, ff, mm = t[i], f[i], ~mask[i]
        if mm.sum() < 10:
            out[i] = ff / np.median(ff); sig[i] = np.std(ff)+1e-9; continue
        nodes = np.arange(tt[0], tt[-1] + W / 3, W / 3)
        tu, fu = tt[mm], ff[mm]
        lo = np.searchsorted(tu, nodes - W / 2); hi = np.searchsorted(tu, nodes + W / 2)
        val = np.array([np.median(fu[a:b]) if b - a >= 5 else np.nan for a, b in zip(lo, hi)])
        good = np.isfinite(val)
        if good.sum() < 2:
            tr = np.full(len(tt), np.median(fu))
        else:
            tr = np.interp(tt, nodes[good], val[good])
        out[i] = ff / tr
        r = out[i][mm] - 1
        sig[i] = 1.4826 * np.median(np.abs(r - np.median(r))) + 1e-9
    return out, sig


def trap(x, T14, fin):
    """Unit-depth trapezoid: x = time from centre, T14 = full duration, fin = ingress fraction of T14/2 (0..1)."""
    h = T14 / 2; tin = h * (1 - fin)
    a = np.abs(x)
    y = np.where(a <= tin, 1.0, np.where(a >= h, 0.0, (h - a) / max(h - tin, 1e-9)))
    return y


def phase(t, P, T0):
    return ((t - T0) / P + 0.5) % 1 - 0.5


def box_scan(t, y, w, periods, dur):
    """For each trial period: best boxcar depth S/N over phase (box width dur). Returns snr, depth, T0 arrays."""
    snr = np.zeros(len(periods)); dep = np.zeros(len(periods)); t0 = np.zeros(len(periods))
    tref = t.min(); r = (1 - y) * w
    for k, P in enumerate(periods):
        nb = int(min(4000, max(30, round(3 * P / dur))))
        b = np.floor(((t - tref) / P % 1) * nb).astype(int) % nb
        sw = np.bincount(b, w, nb); sr = np.bincount(b, r, nb)
        kk = max(1, int(round(nb * dur / P)))
        cw = np.cumsum(np.r_[sw, sw[:kk]]); cr = np.cumsum(np.r_[sr, sr[:kk]])
        W = cw[kk:kk + nb] - cw[:nb]; R = cr[kk:kk + nb] - cr[:nb]
        with np.errstate(divide='ignore', invalid='ignore'):
            d = np.where(W > 0, R / W, 0); s = np.where(W > 0, R / np.sqrt(W), 0)
        j = int(np.argmax(s)); snr[k] = s[j]; dep[k] = d[j]
        t0[k] = tref + ((j + 1 + kk / 2.) / nb) * P
    return snr, dep, t0


def nelder(fun, x0, step, it=250):
    n = len(x0); sim = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * step[i] for i in range(n)]
    fv = [fun(s) for s in sim]
    for _ in range(it):
        o = np.argsort(fv); sim = [sim[i] for i in o]; fv = [fv[i] for i in o]
        if abs(fv[-1] - fv[0]) < 1e-10 * (abs(fv[0]) + 1e-12): break
        c = np.mean(sim[:-1], axis=0); xr = c + (c - sim[-1]); fr = fun(xr)
        if fr < fv[0]:
            xe = c + 2 * (c - sim[-1]); fe = fun(xe)
            if fe < fr: sim[-1], fv[-1] = xe, fe
            else: sim[-1], fv[-1] = xr, fr
        elif fr < fv[-2]: sim[-1], fv[-1] = xr, fr
        else:
            xc = c + 0.5 * (sim[-1] - c); fc = fun(xc)
            if fc < fv[-1]: sim[-1], fv[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    sim[i] = sim[0] + 0.5 * (sim[i] - sim[0]); fv[i] = fun(sim[i])
    o = int(np.argmin(fv)); return sim[o], fv[o]


def fit_trap(x, y, w, depth0, T140):
    """Trapezoid fit to folded data near eclipse (x in days from centre). Returns depth, T14, fin, centre, chi2."""
    def chi(p):
        d, T14, fin, c, b = p
        if T14 <= 0.005 or fin < 0.02 or fin > 1 or d <= 0: return 1e30
        m = b - d * trap(x - c, T14, fin)
        return float(np.sum(w * (y - m) ** 2))
    best = None
    for fin0 in (0.3, 0.95):
        p, v = nelder(chi, [depth0, T140, fin0, 0.0, 1.0], [depth0 * 0.3, T140 * 0.3, 0.2, T140 * 0.1, depth0 * 0.1])
        if best is None or v < best[1]: best = (p, v)
    return best


def event_times(t, y, sig, P, T0, depth, T14, fin, tmin_cov=0.6):
    """Fit each covered eclipse with the fixed template: centre time, depth scale. Returns list of dicts."""
    ev = []
    n0 = int(np.floor((t.min() - T0) / P)); n1 = int(np.ceil((t.max() - T0) / P))
    dts = np.linspace(-0.4 * T14, 0.4 * T14, 81)
    cad = np.median(np.diff(t)[np.diff(t) < 0.1]) if len(t) > 2 else 0.007
    for n in range(n0, n1 + 1):
        tc = T0 + n * P
        a = np.searchsorted(t, tc - 1.5 * T14 - 0.1); b = np.searchsorted(t, tc + 1.5 * T14 + 0.1)
        if b - a < 8: continue
        tt, yy, ss = t[a:b], y[a:b], sig[a:b]
        ine = np.abs(tt - tc) < T14 / 2
        dloc = np.diff(tt); dloc = dloc[dloc < 0.1]
        cad_loc = float(np.median(dloc)) if len(dloc) else cad   # the cadence of this sector (30, 10 or 3.3 min binned to 10)
        need = T14 / cad_loc
        if ine.sum() < max(3, tmin_cov * need): continue
        if (tt < tc - T14 / 2).sum() < 3 or (tt > tc + T14 / 2).sum() < 3: continue
        w = 1 / ss ** 2
        # Simultaneously solve at all 81 trial offsets.
        m = depth * trap(tt[None,:] - tc - dts[:,None], T14, fin)
        S = w.sum(); Sm = (w*m).sum(axis=1); Smm = (w*m*m).sum(axis=1)
        Sy = (w*yy).sum(); Smy = (w*m*yy).sum(axis=1)
        det = S*Smm-Sm*Sm
        ok = det > 0
        den = np.where(ok,det,1)
        amp = np.where(ok,(Sm*Sy-S*Smy)/den,0)
        c = (Sy+amp*Sm)/S
        eamp = np.where(ok,np.sqrt(S/den),1e9)
        resid = yy[None,:] - c[:,None] + amp[:,None]*m
        chi = np.where(ok,(w*resid**2).sum(axis=1),1e30)
        k = int(np.argmin(chi))
        dof = max(1, len(tt) - 3); red = max(1.0, chi[k] / dof)
        # parabola around the minimum for the time error
        if 0 < k < len(dts) - 1:
            x0, x1, x2 = dts[k - 1:k + 2]; c0, c1, c2 = chi[k - 1:k + 2]
            den = (c0 - 2 * c1 + c2)
            if den > 0:
                dtb = x1 - 0.5 * (x2 - x0) / 2 * (c2 - c0) / den
                et = (x2 - x1) * math.sqrt(2 * red / den)
            else: dtb, et = dts[k], T14
            edge = False
        else: dtb, et, edge = dts[k], T14, True
        ev.append(dict(n=n, tc=float(tc + dtb), et=float(et), amp=float(amp[k]), eamp=float(eamp[k] * math.sqrt(red)), npt=int(ine.sum()), edge=edge,
                       sector=None))
    return ev


def linfit(n, tc, et):
    w = 1 / np.asarray(et) ** 2; n = np.asarray(n, float); tc = np.asarray(tc)
    nm = np.sum(w * n) / np.sum(w)
    x = n - nm
    P = np.sum(w * x * tc) / np.sum(w * x * x); Tm = np.sum(w * tc) / np.sum(w)
    r = tc - (Tm + P * x); chi2 = float(np.sum(w * r * r)); dof = max(1, len(n) - 2)
    sc = math.sqrt(max(1.0, chi2 / dof))
    eP = sc / math.sqrt(np.sum(w * x * x)); eT = sc / math.sqrt(np.sum(w))
    return dict(P=float(P), eP=float(eP), nref=float(nm), Tm=float(Tm), eT=float(eT), chi2=chi2, dof=dof, rms_min=float(np.sqrt(np.mean(r * r)) * 1440),
                resid=r)

"""Eclipse measurement on QLP light curves with numpy alone: FITS table reader, masked detrending,
period scan, trapezoid template, individual eclipse times, linear ephemeris, odd/even, secondary search."""
import os, glob, math, json
import numpy as np

QLP = '/home/user/data/qlp'
FFI = '/home/user/data/ffi'
SZ = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}
DT = {'D': '>f8', 'E': '>f4', 'J': '>i4', 'K': '>i8', 'I': '>i2', 'B': 'u1'}


def _hdr(d, off):
    h = {}
    while True:
        blk = d[off:off + 2880]; off += 2880
        if len(blk) < 2880: raise ValueError('truncated FITS')
        end = False
        for i in range(0, 2880, 80):
            c = blk[i:i + 80].decode('ascii', 'replace')
            if c[:8] == 'END     ': end = True
            if c[8:10] == '= ':
                v = c[10:].split('/')[0].strip()
                h[c[:8].strip()] = v.strip("'").strip() if v.startswith("'") else v
        if end: break
    return h, off


def read_table(path):
    """Primary header and the first binary table of a FITS file as a dict of float arrays."""
    d = open(path, 'rb').read()
    h0, o = _hdr(d, 0)
    h1, o1 = _hdr(d, o)
    nrow, rowlen, nf = int(h1['NAXIS2']), int(h1['NAXIS1']), int(h1['TFIELDS'])
    arr = np.frombuffer(d[o1:o1 + nrow * rowlen], np.uint8).reshape(nrow, rowlen)
    off, out = 0, {}
    for i in range(1, nf + 1):
        f = h1[f'TFORM{i}']; num = int(''.join(ch for ch in f if ch.isdigit()) or 1); t = f.strip('0123456789')[0]
        if num == 1 and t in DT:
            out[h1[f'TTYPE{i}']] = np.frombuffer(arr[:, off:off + SZ[t]].tobytes(), DT[t]).astype(float)
        off += SZ[t] * num
    return h0, h1, out


def load_star(tic, binmin=10.0):
    """All QLP sectors of a TIC: time (BTJD), flux normalised per orbit, sector, segment index. Cadences faster than
    binmin minutes are averaged to binmin."""
    T, F, S, G, X, Y = [], [], [], [], [], []
    meta = {}
    seg = 0
    for p in sorted(glob.glob(f'{QLP}/{tic}/s*.fits')):
        try: h0, h1, c = read_table(p)
        except Exception: continue
        s = int(os.path.basename(p)[1:5])
        if 'TIME' not in c or 'SAP_FLUX' not in c: continue
        t, f, q = c['TIME'], c['SAP_FLUX'], c.get('QUALITY', np.zeros(len(c['TIME'])))
        orb = c.get('ORBITID', np.zeros(len(t)))
        ok = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
        if ok.sum() < 50: continue
        meta[s] = dict(cam=int(h0.get('CAMERA', 0)), ccd=int(h0.get('CCD', 0)), ra=float(h0.get('RA_OBJ', 'nan')), dec=float(h0.get('DEC_OBJ', 'nan')),
                       x=float(np.nanmedian(c['SAP_X'][ok])) if 'SAP_X' in c else None, y=float(np.nanmedian(c['SAP_Y'][ok])) if 'SAP_Y' in c else None,
                       tmag=float(h0.get('TESSMAG', 'nan')))
        t, f, orb = t[ok], f[ok], orb[ok]
        dt = np.median(np.diff(t)) * 1440
        if dt < binmin * 0.8:
            k = int(round(binmin / dt))
            # bin by time index so gaps do not smear
            idx = np.floor((t - t[0]) / (binmin / 1440.)).astype(int)
            u, inv, cnt = np.unique(idx, return_inverse=True, return_counts=True)
            tb = np.bincount(inv, t) / cnt; fb = np.bincount(inv, f) / cnt; ob = np.round(np.bincount(inv, orb) / cnt)
            keep = cnt >= max(1, k // 2)
            t, f, orb = tb[keep], fb[keep], ob[keep]
        # split into segments at orbit changes and at gaps over 0.5 d
        brk = np.where((np.diff(orb) != 0) | (np.diff(t) > 0.5))[0] + 1
        for a, b in zip(np.r_[0, brk], np.r_[brk, len(t)]):
            if b - a < 30: continue
            m = np.median(f[a:b])
            T.append(t[a:b]); F.append(f[a:b] / m); S.append(np.full(b - a, s)); G.append(np.full(b - a, seg)); seg += 1
    # sectors with no QLP file on the mirror: our own aperture photometry from the full-frame cubes (ffi.py)
    for p in sorted(glob.glob(f'{FFI}/{tic}/s*.npz')):
        s = int(os.path.basename(p)[1:5])
        if s in meta: continue
        try: z = np.load(p)
        except Exception: continue
        t, f, bk = z['t'].astype(float), z['ap'].astype(float), z['bkg'].astype(float)
        ok = ffi_clean(t, f, bk, z['ok'])
        if ok.sum() < 200: continue
        meta[s] = dict(cam=int(z['cam']), ccd=int(z['ccd']), ra=None, dec=None, x=float(z['col']) + 0.5, y=float(z['row']) + 0.5, tmag=None, src='ffi')
        t, f = t[ok], f[ok]
        dt = np.median(np.diff(t)) * 1440
        if dt < binmin * 0.8:
            k = int(round(binmin / dt))
            idx = np.floor((t - t[0]) / (binmin / 1440.)).astype(int)
            u, inv, cnt = np.unique(idx, return_inverse=True, return_counts=True)
            tb = np.bincount(inv, t) / cnt; fb = np.bincount(inv, f) / cnt
            keep = cnt >= max(1, k // 2); t, f = tb[keep], fb[keep]
        brk = np.where(np.diff(t) > 0.5)[0] + 1
        for a, b in zip(np.r_[0, brk], np.r_[brk, len(t)]):
            if b - a < 30: continue
            m = np.median(f[a:b])
            T.append(t[a:b]); F.append(f[a:b] / m); S.append(np.full(b - a, s)); G.append(np.full(b - a, seg)); seg += 1
    if not T: return None
    return dict(t=np.concatenate(T), f=np.concatenate(F), s=np.concatenate(S).astype(int), g=np.concatenate(G).astype(int), meta=meta)


def detrend(t, f, g, mask, W):
    """Divide by a trend of medians of unmasked points in windows of width W spaced W/3, linearly interpolated,
    per segment. Returns detrended flux and a per-point scatter estimate."""
    out = np.ones_like(f); sig = np.zeros_like(f)
    for k in np.unique(g):
        i = np.where(g == k)[0]; tt, ff, mm = t[i], f[i], ~mask[i]
        if mm.sum() < 10:
            out[i] = ff / np.median(ff); sig[i] = np.std(ff); continue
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
        chi = np.empty(len(dts)); amp = np.empty(len(dts)); eamp = np.empty(len(dts))
        for k, dt in enumerate(dts):
            m = trap(tt - tc - dt, T14, fin) * depth
            # y = c - A*m ; linear LSQ for c, A
            S = np.sum(w); Sm = np.sum(w * m); Smm = np.sum(w * m * m); Sy = np.sum(w * yy); Smy = np.sum(w * m * yy)
            det = S * Smm - Sm * Sm
            if det <= 0: chi[k] = 1e30; amp[k] = 0; eamp[k] = 1e9; continue
            A = (Sm * Sy - S * Smy) / det; c = (Sy + A * Sm) / S
            r = yy - (c - A * m); chi[k] = np.sum(w * r * r); amp[k] = A; eamp[k] = math.sqrt(S / det)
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


def conj_time(P, e, om, Tp, which):
    nu = (math.pi / 2 if which == 'A' else 3 * math.pi / 2) - om
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    M = (E - e * np.sin(E)) % (2 * math.pi)
    return Tp + M / (2 * math.pi) * P


def gaia_tie(g, PT, ePT, T0, rng):
    """TESS period against the Gaia DR4 orbit, and the eclipse phase against the orbit's two conjunctions at the
    Gaia epoch, with a Monte Carlo over the catalogued errors of P, e, omega, T_periastron taken as independent
    (the covariance table is not used here, which widens the phase errors for near-circular orbits)."""
    def fl(k, d=math.nan):
        try: return float(g[k])
        except Exception: return d
    P, sP = fl('period'), fl('period_error'); e, se = fl('eccentricity', 0.0), fl('eccentricity_error', 0.0)
    om, som = math.radians(fl('arg_periastron', 0.0)), math.radians(fl('arg_periastron_error', 0.0))
    Tp, sTp = fl('t_periastron') + 936.875, fl('t_periastron_error')
    for v in ('e', 'se', 'om', 'som'):
        pass
    if not math.isfinite(e): e = 0.0
    if not math.isfinite(se): se = 0.0
    if not math.isfinite(om): om = 0.0
    if not math.isfinite(som): som = 0.0
    res = dict(sol=g.get('nss_solution_type'), P_gaia=P, eP_gaia=sP, e=e, ee=se, omega_deg=math.degrees(om), eomega_deg=math.degrees(som), Tp_btjd=Tp, eTp=sTp)
    if not (math.isfinite(P) and math.isfinite(sP)): return res
    res['dP_sigma'] = (PT - P) / math.hypot(sP, ePT)
    res['dP_rel'] = (PT - P) / P
    if not (math.isfinite(Tp) and math.isfinite(sTp)): return res
    N = 4000
    d = np.c_[rng.normal(P, sP, N), np.abs(rng.normal(e, se, N)), rng.normal(om, som, N), rng.normal(Tp, sTp, N)]
    d = d[d[:, 1] < 0.98]
    ncyc = round((Tp - T0) / PT); Tecl = T0 + ncyc * PT
    for which in ('A', 'B'):
        tc0 = conj_time(P, e, om, Tp, which); m = round((Tecl - tc0) / P)
        dphi0 = (Tecl - (tc0 + m * P)) / PT
        tcs = conj_time(d[:, 0], d[:, 1], d[:, 2], d[:, 3], which) + m * d[:, 0]
        dp = (Tecl - tcs) / PT; dp = dphi0 + ((dp - dphi0 + 0.5) % 1 - 0.5)
        lo, hi = np.percentile(dp, [15.87, 84.13]); sg = float((hi - lo) / 2)
        res[f'dphi_{which}'] = float(dphi0); res[f'sig_{which}'] = sg; res[f'z_{which}'] = float(abs(dphi0) / sg) if sg > 0 else None
    # phase error expected from the velocity curve alone: 1/(2 pi K/sigma_K) cycles, plus sigma_e/pi for the eccentric shift
    S = fl('significance')
    if math.isfinite(S) and S > 0:
        res['significance'] = S; res['sig_est'] = float(math.hypot(1 / (2 * math.pi * S), se / math.pi))
        w = 'A' if abs(res['dphi_A']) <= abs(res['dphi_B']) else 'B'
        res['conj'] = w; res['z_est'] = float(abs(res[f'dphi_{w}']) / res['sig_est'])
    return res


def bary_delay(t_btjd, ra, dec):
    """Light-travel delay (days) from the observer near Earth to the barycentre for a star at ra, dec (deg): the
    low-precision solar position gives it to about a second, enough for the difference between two directions."""
    n = np.asarray(t_btjd, float) + 2457000.0 - 2451545.0
    L = np.radians(280.460 + 0.9856474 * n); g = np.radians(357.528 + 0.9856003 * n)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.020) * np.sin(2 * g)
    R = 1.00014 - 0.01671 * np.cos(g) - 0.00014 * np.cos(2 * g)
    eps = math.radians(23.4393)
    a, d = math.radians(ra), math.radians(dec)
    x, y, z = math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d)
    ye = y * math.cos(eps) + z * math.sin(eps)                    # ecliptic x, y of the star
    return -R * 499.004784 / 86400.0 * (x * np.cos(lam) + ye * np.sin(lam))


def ffi_clean(t, f, bk, ok0):
    """Frames of a full-frame aperture light curve to keep: unflagged, not within 0.03 d of a missing
    frame (pointing excursions around momentum dumps leak past the flags), background not jumping against its
    running median, and no strong scattered light."""
    ok = ok0 & np.isfinite(t) & np.isfinite(f) & (f > 0) & np.isfinite(bk)
    if ok.sum() < 200: return ok
    cad = np.median(np.diff(t[np.isfinite(t)]))
    tg = t[np.isfinite(t)]; d = np.diff(tg); j = np.where(d > 2.5 * cad)[0]
    tb = list(tg[j]) + list(tg[j + 1])
    if tb:
        tb = np.sort(np.array(tb)); k = np.searchsorted(tb, t)
        near = np.minimum(np.abs(t - tb[np.clip(k - 1, 0, len(tb) - 1)]), np.abs(t - tb[np.clip(k, 0, len(tb) - 1)]))
        ok &= ~(near < 0.03)
    if ok.sum() < 200: return ok
    i = np.where(ok)[0]; b = bk[i]; n = len(b); h = 50
    pad = np.r_[b[h:0:-1], b, b[-2:-h - 2:-1]]
    win = np.lib.stride_tricks.sliding_window_view(pad, 2 * h + 1)[:n]
    med = np.median(win, axis=1); r = b - med; mad = 1.4826 * np.median(np.abs(r)) + 1e-6
    bad = (np.abs(r) > 6 * mad) & (np.abs(r) > 0.03 * np.abs(np.median(b)) + 0.5)
    bad |= b > 2.5 * np.median(b) + 1.0
    ok[i[bad]] = False
    ok &= f > 0.2 * np.median(f[ok])
    return ok

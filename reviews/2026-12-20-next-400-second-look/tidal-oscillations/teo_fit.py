"""Is the oscillation at exactly N times the orbital frequency, and locked to periastron?  Eight candidates.

Data: teo_data.curves(tic): every simple-aperture light curve of every sector 1-111 that holds the star (SPOC 2-min binned
to 10 min, TESS-SPOC, QLP SAP with its clock corrected, own 3x3 cube photometry where a sector has no product); per sector
the product with the lowest noise near N/P is used (products.csv lists them all, with PDCSAP for comparison).
Model per sector: Legendre polynomial per contiguous piece (degree 3; 2 below 5 d; 1 below 2 d) + Fourier series at
k = 1..K of the orbital frequency (K = max(N + 8, 20)); for TIC 455246424 the eclipses are masked.
1. Orbit: a template (the series without harmonic N and its multiples and without any other harmonic flagged as standing out:
   above 5 sigma and 2.5 times both neighbours, k > 3; only harmonics above 3 sigma are kept) is built from
   the sector with most points, then from all sectors; each half-sector (each sector if a half is shorter than 1.3 P) is
   fitted for a time shift tau of that template (scale, polynomials and sinusoids at the excluded harmonics free); a
   weighted line through tau against cycle number gives the photometric period and epoch; errors are scaled by
   sqrt(chi2/dof) when that exceeds 1; if it exceeds 2 the shifts do not follow one period and Gaia's is kept. The adopted
   period is the most precise of Gaia DR4, photometric, and (TIC 455246424) the house's eclipse ephemeris.
2. Pulsation: per sector, a sinusoid of free frequency near N/P with every other harmonic free; amplitude (corrected for
   exposure smearing), frequency, phase at the sector's mean time; errors from the residual amplitude spectrum within
   0.7 c/d (sigma_A = median/1.177, sigma_phase = sigma_A/A, sigma_f = sqrt(6) sigma_A/(pi T A)). Coherent frequency:
   chi2(f) of the sector phases (0.005-cycle floor) on a fine comb; every minimum within delta chi2 < 9 of the best and
   within 4 sigma of the mean per-sector frequency is listed (the cycle count is unique if there is one).
3. Test: ratio = f_puls * P_orb - N with error; and the phase of harmonic N in each sector with the time origin at the
   photometric ephemeris (psi_eph) and at that sector's own measured template shift (psi_loc): a line through psi
   against time gives the drift relative to the orbit over the baseline.
4. Heartbeat: Kumar et al. (1995) tidal-distortion shape S (1 - 3 sin^2 i sin^2(nu + omega)) (a/r)^3 fitted to the
   template's Fourier coefficients (harmonics kept only); gives the photometric periastron phase, e, omega, and the
   share of harmonic N that the equilibrium tide itself supplies.
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/tidal-oscillations/teo_fit.py [TIC ...]
Writes results.csv, sectors.csv, harmonics.csv, products.csv, combs.csv, fit-output.txt beside this script."""
import os, sys, json, math
import numpy as np, pandas as pd
from numpy.polynomial import legendre
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import teo_data as D

ECL = {455246424: dict(P=5.455399924, Perr=5.44e-06, T0=3695.5333013, half=0.14, sec=0.19388)}   # house's R3411 eclipse ephemeris
EXTRA = {455246424: [2.066]}   # non-harmonic mode named by the first round: fitted beside the series


def pieces(t, gap=0.5):
    i = np.where(np.diff(t) > gap)[0] + 1
    return np.split(np.arange(len(t)), i)


def polycols(t):
    cols = []
    for idx in pieces(t):
        if len(idx) < 5: deg = 0
        else:
            L = t[idx[-1]] - t[idx[0]]; deg = 3 if L > 5 else (2 if L > 2 else 1)
        x = np.zeros(len(t)); a, b = t[idx[0]], t[idx[-1]]
        xx = 2*(t[idx] - a)/max(b - a, 1e-6) - 1
        for d in range(deg + 1):
            c = np.zeros(len(t)); c[idx] = legendre.legval(xx, [0]*d + [1]); cols.append(c)
    return np.array(cols).T


def harmcols(t, P, T0, ks):
    ph = 2*np.pi*np.outer((t - T0)/P, ks)
    return np.hstack([np.cos(ph), np.sin(ph)])      # columns: cos k..., sin k...


def sincols(t, fs, tref):
    ph = 2*np.pi*np.outer(t - tref, fs)
    return np.hstack([np.cos(ph), np.sin(ph)]) if len(fs) else np.zeros((len(t), 0))


def lsq(A, y):
    c, *_ = np.linalg.lstsq(A, y, rcond=None); return c, y - A @ c


def clean(t, f, tic):
    """5-sigma clip about a 0.3-d running median; drop the eclipses of 455246424"""
    o = np.argsort(t); t, f = t[o], f[o]
    if tic in ECL:
        e = ECL[tic]; ph = ((t - e['T0'])/e['P'] + 0.5) % 1 - 0.5; ph2 = ((t - e['T0'])/e['P'] - e['sec'] + 0.5) % 1 - 0.5
        m = (np.abs(ph)*e['P'] > e['half']) & (np.abs(ph2)*e['P'] > e['half']); t, f = t[m], f[m]
    n = max(5, int(0.3/np.median(np.diff(t)))) | 1
    pad = np.pad(f, n//2, mode='edge'); med = np.median(np.lib.stride_tricks.sliding_window_view(pad, n), axis=1)
    r = f - med; s = 1.4826*np.median(np.abs(r - np.median(r)))
    m = np.abs(r) < 5*s
    # drop the first 0.25 d after each long gap (scattered-light and thermal ramps)
    for idx in pieces(t, 0.8):
        m[idx[t[idx] < t[idx[0]] + 0.25]] = False
    return t[m], f[m]


def noise_amp(t, r, f0, half=0.7, n=141):
    fs = np.linspace(max(f0 - half, 0.05), f0 + half, n)
    A = np.abs(np.exp(-2j*np.pi*np.outer(fs, t - t.mean())) @ r)*2/len(t)
    return np.median(A)/1.177


def smear(f, cad): return np.sinc(f*cad)      # np.sinc(x) = sin(pi x)/(pi x)


def template(coef, ks, keep):
    K = len(ks); a, b = coef[:K], coef[K:]
    return {int(k): complex(a[i], -b[i]) for i, k in enumerate(ks) if k in keep}      # a cos + b sin = Re[(a - ib) e^{i th}]


def tval(tmpl, phase):
    out = np.zeros(len(phase))
    for k, c in tmpl.items(): out += (c*np.exp(2j*np.pi*k*phase)).real
    return out


def kumar(phase, S, inc, om, e, php, C=0.0):
    M = 2*np.pi*(phase - php); E = M.copy()
    for _ in range(40): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return S*(1 - 3*np.sin(inc)**2*np.sin(nu + om)**2)/(1 - e*np.cos(E))**3 + C


def kumar_fit(tmpl, sig, e0, om0):
    ks = sorted(tmpl); ph = np.arange(1024)/1024.0
    obs = np.array([tmpl[k] for k in ks]); w = 1/np.array([sig[k] for k in ks])

    def coefs(p):
        m = kumar(ph, *p); F = np.fft.rfft(m)/len(ph)*2
        return np.array([F[k] for k in ks])       # m = Re sum F_k e^{2 pi i k ph}

    def res(p):
        d = (coefs(p) - obs)*w; return np.concatenate([d.real, d.imag])
    best = None; amp = max(abs(obs).max(), 1e-5); starts = []
    for e in sorted({min(max(e0, 0.05), 0.8), 0.15, 0.3, 0.45, 0.6}):
        for om in np.radians(np.arange(0, 360, 30)):
            for inc in np.radians([35, 60, 85]):
                for php in np.arange(0, 1, 0.125):
                    for S in (amp/3, -amp/3):
                        p0 = [S, inc, om, e, php]; r0 = res(p0)
                        # best linear scale for this shape
                        m0 = (coefs(p0)*w); o0 = obs*w; a = (m0.conj() @ o0).real/max((m0.conj() @ m0).real, 1e-30)
                        if a <= 0: continue
                        p0[0] = float(np.clip(S*a, -0.9, 0.9)); starts.append((np.sum(res(p0)**2), p0))
    starts.sort(key=lambda x: x[0])
    for _, p0 in starts[:10]:
        try:
            r = least_squares(res, p0, bounds=([-1, 0.05, -10, 0.01, -2], [1, np.pi/2, 10, 0.9, 3]), max_nfev=150)
        except Exception: continue
        if best is None or r.cost < best.cost: best = r
    p = best.x; chi2 = 2*best.cost; F = np.fft.rfft(kumar(ph, *p))/len(ph)*2
    return dict(S=p[0], inc=np.degrees(p[1]), om=np.degrees(p[2]) % 360, e=p[3], php=p[4] % 1, chi2=chi2, dof=2*len(ks) - 5, F=F)


def analyse(tic, out):
    ra, dec, PG, PGe, eG, eGe, omG, omGe, TpG, TpGe = D.STARS[tic]; N = D.NCLAIM[tic]
    K = max(N + 8, 20); ks = np.arange(1, K + 1); extra = EXTRA.get(tic, [])
    P = ECL[tic]['P'] if tic in ECL else PG
    # every product in every sector at fixed N/P: amplitude, noise near N/P; the quietest simple-aperture product is used
    pro = []; cur = D.curves(tic); cand_lc = {}
    for (s, pr), (t, f, meta) in sorted(cur.items()):
        for name, ff in [(pr, f)] + ([(pr + '-pdc', meta['pdc'])] if 'pdc' in meta else []):
            m = np.isfinite(ff); t2, f2 = t[m], ff[m]
            if pr == 'spoc': t2, f2 = D.binned(t2, f2, 600/86400.)
            t2, f2 = clean(t2, f2, tic)
            if len(t2) < 150: continue
            T00 = float(t2.mean())
            Mall = np.hstack([polycols(t2), harmcols(t2, P, T00, ks), sincols(t2, extra, T00)]); npol = polycols(t2).shape[1]
            ca, r_ = lsq(Mall, f2); iN = int(np.where(ks == N)[0][0]); a, b = ca[npol + iN], ca[npol + K + iN]; cad = float(np.median(np.diff(t2)))
            pro.append(dict(tic=tic, sector=s, product=name, n=len(t2), amp_ppt=1e3*math.hypot(a, b)/smear(N/P, cad), amp_err_ppt=1e3*noise_amp(t2, r_, N/P),
                            crowdsap=meta.get('crowdsap'), used=False))
            if not name.endswith('-pdc'): cand_lc[(s, name)] = (t2, f2, name, cad, pro[-1]['amp_err_ppt'], len(pro) - 1)
    lc = {}
    for s in sorted({k[0] for k in cand_lc}):
        b = min((v for k, v in cand_lc.items() if k[0] == s), key=lambda v: v[4]); lc[s] = b[:4]; pro[b[5]]['used'] = True
    secs = sorted(lc)
    big = max(secs, key=lambda s: len(lc[s][0])); T0 = round(float(np.mean(lc[big][0])), 3)
    if tic in ECL: T0 = ECL[tic]['T0']
    P_err = np.nan; teo = {N}; eph = None; orbit_seen = True

    def design(s, kk, P_, T0_):
        t = lc[s][0]; return np.hstack([polycols(t), harmcols(t, P_, T0_, kk), sincols(t, extra, T0_)]), polycols(t).shape[1]

    def global_fit(use, P_, T0_):
        """all sectors in `use`: polynomials per sector, one harmonic series; returns coef (cos.., sin..), per-k sigma"""
        blocks = [polycols(lc[s][0]) for s in use]; npoly = [b.shape[1] for b in blocks]; tot = sum(npoly)
        rows = []; off = 0
        for s, b in zip(use, blocks):
            t = lc[s][0]; A = np.zeros((len(t), tot + 2*K + 2*len(extra))); A[:, off:off + b.shape[1]] = b; off += b.shape[1]
            A[:, tot:tot + 2*K] = harmcols(t, P_, T0_, ks); A[:, tot + 2*K:] = sincols(t, extra, T0_); rows.append(A)
        A = np.vstack(rows); y = np.concatenate([lc[s][1] for s in use]); tt = np.concatenate([lc[s][0] for s in use])
        c, r = lsq(A, y); coef = c[tot:tot + 2*K]
        sig = {}
        for k in ks:
            fs = (k + np.array([-0.5, -0.37, 0.37, 0.5]))/P_
            a = np.abs(np.exp(-2j*np.pi*np.outer(fs, tt - tt.mean())) @ r)*2/len(tt); sig[int(k)] = float(np.median(a)/1.177)
        return coef, sig, r

    def shifts(tmpl, P_, T0_):
        """template shift per half-sector"""
        rows = []
        fsin = [k/P_ for k in sorted(teo)] + list(extra)
        for s in secs:
            t, f, pr, cad = lc[s]
            pc = pieces(t, 0.8); gi = [np.concatenate(pc[:max(1, len(pc)//2)]), np.concatenate(pc[max(1, len(pc)//2):])] if len(pc) > 1 else [np.arange(len(t))]
            if min(t[g[-1]] - t[g[0]] for g in gi) < 1.3*P_: gi = [np.arange(len(t))]
            for g in gi:
                tt, ff = t[g], f[g]
                if tt[-1] - tt[0] < 1.1*P_: continue
                M = np.hstack([polycols(tt), sincols(tt, fsin, T0_)]); Q, _ = np.linalg.qr(M); yp = ff - Q @ (Q.T @ ff)
                taus = np.linspace(-0.35, 0.35, 281)*P_; chi = np.empty(len(taus)); sc = np.empty(len(taus))
                for j, tau in enumerate(taus):
                    m = tval(tmpl, (tt - T0_ - tau)/P_); mp = m - Q @ (Q.T @ m); a = (mp @ yp)/(mp @ mp)
                    chi[j] = np.sum((yp - a*mp)**2); sc[j] = a
                j = int(np.argmin(chi))
                if j < 2 or j > len(taus) - 3: continue
                q = np.polyfit(taus[j - 2:j + 3], chi[j - 2:j + 3], 2)
                if q[0] <= 0: continue
                tau0 = -q[1]/(2*q[0]); rms2 = chi[j]/(len(tt) - M.shape[1] - 2)
                # red noise: scale the white-noise error by the ratio of the scatter of 2-h means to the white expectation
                nb = max(1, int(round(0.0833/np.median(np.diff(tt))))); res = yp - sc[j]*(tval(tmpl, (tt - T0_ - taus[j])/P_) - Q @ (Q.T @ tval(tmpl, (tt - T0_ - taus[j])/P_)))
                rb = res[:len(res)//nb*nb].reshape(-1, nb).mean(axis=1); red = max(1.0, np.std(rb)*np.sqrt(nb)/np.sqrt(rms2))
                rows.append(dict(sector=s, t=float(tt.mean()), tau=float(tau0), err=float(np.sqrt(rms2/q[0])*red), scale=float(sc[j]), dchi=float(np.median(chi) - chi[j]), rms2=float(rms2)))
        return pd.DataFrame(rows)

    # ---- orbit: bootstrap from the richest sector, then all
    use = [big]
    for it in range(4):
        coef, sig, _ = global_fit(use, P, T0)
        amp = {int(k): math.hypot(coef[i], coef[K + i]) for i, k in enumerate(ks)}
        if it >= 1:
            teo = {N}
            for k in ks[1:-1]:
                k = int(k)
                if k != N and abs(k - N) > 0 and amp[k] > 5*sig[k] and amp[k] > 2.5*max(amp[k - 1] if k - 1 != N else 0, amp[k + 1] if k + 1 != N else 0) and k > 3:
                    teo.add(k)
        keep = {int(k) for k in ks if int(k) not in teo and int(k) % N and amp[int(k)] > 3*sig[int(k)]}
        tmpl = template(coef, ks, keep)
        if not tmpl:
            if it == 0: use = secs; continue
            orbit_seen = False; break
        sh = shifts(tmpl, P, T0)
        if os.environ.get('TEO_DEBUG'): print(it, sorted(tmpl), sh.to_string() if len(sh) else 'no shifts')
        sh = sh[(sh.scale > 0.3) & (sh.scale < 3)] if len(sh) else sh
        if len(sh) < 2: orbit_seen = len(sh) > 0; break
        n = np.round((sh.t - T0)/P).values; w = 1/np.maximum(sh.err.values, 1e-4)**2
        A = np.vstack([np.ones(len(n)), n - np.average(n, weights=w)]).T
        cov = np.linalg.inv(A.T @ (A*w[:, None])); c = cov @ (A.T @ (w*sh.tau.values))
        chi2 = float(np.sum(w*(sh.tau.values - A @ c)**2)); dof = len(n) - 2
        scl = max(1.0, math.sqrt(chi2/dof)) if dof > 0 else 1.0
        nbar = np.average(n, weights=w)
        eph = dict(P=P + c[1], P_err=math.sqrt(cov[1, 1])*scl, T0=T0 + c[0] - c[1]*nbar, a_err=math.sqrt(cov[0, 0])*scl, nbar=float(nbar), chi2=chi2, dof=dof, n=len(n), scl=scl)
        P, T0, P_err = eph['P'], eph['T0'], eph['P_err']
        use = secs
    sh_final = sh if 'sh' in dir() else pd.DataFrame()
    P_phot, P_phot_err = (P, P_err) if eph else (np.nan, np.nan)
    # adopted orbital period: the more precise of photometric and Gaia (eclipse ephemeris for 455246424)
    cand = [('Gaia DR4', PG, PGe)]
    # a photometric period is trusted only if the template shifts agree with a line (error scale <= 2)
    if eph and np.isfinite(P_err) and len(sh_final) >= 2 and eph['scl'] <= 2: cand.append(('photometric', P_phot, P_phot_err))
    if tic in ECL: cand.append(('eclipses (R3411)', ECL[tic]['P'], ECL[tic]['Perr']))
    src, Pad, Pad_err = min(cand, key=lambda c: c[2])
    if src != 'photometric':
        P = Pad
        if not eph: T0 = T0
    coef, sig, resid = global_fit(secs, P, T0)
    amp = {int(k): math.hypot(coef[i], coef[K + i]) for i, k in enumerate(ks)}
    tmpl_all = template(coef, ks, set(int(k) for k in ks))
    keep = {int(k) for k in ks if int(k) not in teo and int(k) % N}
    tmpl = template(coef, ks, keep)

    def eph_err(t):      # error of the predicted feature time at t (d)
        if src == 'photometric': return math.sqrt(eph['a_err']**2 + (eph['P_err']*((t - T0)/P - eph['nbar']))**2)
        tmid = np.mean([lc[s][0].mean() for s in secs]); return abs(t - tmid)/P*Pad_err

    # ---- Kumar heartbeat fit
    kf = None
    hb = {k: tmpl[k] for k in tmpl if k <= K}
    if len(hb) >= 4:
        try: kf = kumar_fit(hb, {k: max(sig[k], 1e-6) for k in hb}, eG, math.radians(omG))
        except Exception as e: out.append(f'  Kumar fit failed: {e}')
    # ---- pulsation per sector
    rows = []; f0 = N/P
    for s in secs:
        t, f, pr, cad = lc[s]; T = t[-1] - t[0]; tref = float(t.mean())
        kk = np.array([k for k in ks if k != N]); M = np.hstack([polycols(t), harmcols(t, P, T0, kk), sincols(t, extra, T0)])
        Q, _ = np.linalg.qr(M); yp = f - Q @ (Q.T @ f)
        fgrid = f0 + np.linspace(-1.5, 1.5, 241)/T; chi = np.empty(len(fgrid)); sol = []
        for j, fr in enumerate(fgrid):
            S = sincols(t, [fr], tref); Sp = S - Q @ (Q.T @ S); c, r = lsq(Sp, yp); chi[j] = r @ r; sol.append(c)
        j = int(np.argmin(chi)); jj = min(max(j, 2), len(fgrid) - 3)
        q = np.polyfit(fgrid[jj - 2:jj + 3], chi[jj - 2:jj + 3], 2); fbest = -q[1]/(2*q[0]) if q[0] > 0 and 2 <= j <= len(fgrid) - 3 else fgrid[j]
        S = sincols(t, [fbest], tref); Sp = S - Q @ (Q.T @ S); c, r = lsq(Sp, yp)
        A = math.hypot(*c); sA = noise_amp(t, r, fbest); phi = math.atan2(c[1], c[0])     # A cos(2 pi f (t - tref) - phi)
        # fixed at N/P, phase referred to the ephemeris: A cos(2 pi N (t - T0)/P - phiN)
        Mall = np.hstack([polycols(t), harmcols(t, P, T0, ks), sincols(t, extra, T0)]); npol = polycols(t).shape[1]
        ca, ra_ = lsq(Mall, f); iN = int(np.where(ks == N)[0][0]); a, b = ca[npol + iN], ca[npol + K + iN]
        AN = math.hypot(a, b); phN = math.degrees(math.atan2(b, a)) % 360
        st = sh_final[sh_final.sector == s] if len(sh_final) else pd.DataFrame()
        if len(st):
            w = 1/st.err.values**2; tau = float(np.sum(w*st.tau.values)/w.sum()); tau_e = float(1/math.sqrt(w.sum()))
            # shifts were measured against the ephemeris of the last pass: recompute against the final (P, T0)
        else: tau, tau_e = np.nan, np.nan
        harm_s = {int(k): math.hypot(ca[npol + i], ca[npol + K + i]) for i, k in enumerate(ks)}
        rows.append(dict(tic=tic, sector=s, product=pr, n=len(t), t_mid=tref, span_d=T, cadence_min=cad*1440,
                         f_free=fbest, f_free_err=math.sqrt(6)*sA/(math.pi*T*A), amp_free_ppt=1e3*A/smear(fbest, cad),
                         amp_ppt=1e3*AN/smear(f0, cad), amp_err_ppt=1e3*sA, phase_free_cyc=(phi/(2*math.pi)) % 1, phase_err_cyc=sA/A/(2*math.pi),
                         psi_eph_deg=phN, psi_err_deg=math.degrees(sA/AN) if AN > 0 else np.nan, eph_err_deg=360*N*eph_err(tref)/P,
                         tau_d=tau, tau_err_d=tau_e, **{f'h{k}': 1e3*harm_s[k] for k in sorted(teo - {N})},
                         hNm1=1e3*harm_s.get(N - 1, np.nan), hNp1=1e3*harm_s.get(N + 1, np.nan)))
    R = pd.DataFrame(rows)
    # final shifts against the adopted ephemeris (for psi_loc)
    if orbit_seen and len(tmpl):
        shf = shifts({k: v for k, v in tmpl.items() if amp[k] > 3*sig[k]}, P, T0)
        shf = shf[(shf.scale > 0.3) & (shf.scale < 3)] if len(shf) else shf
        for i, r in R.iterrows():
            st = shf[shf.sector == r.sector] if len(shf) else []
            if len(st):
                w = 1/st.err.values**2; R.loc[i, 'tau_d'] = float(np.sum(w*st.tau.values)/w.sum()); R.loc[i, 'tau_err_d'] = float(1/math.sqrt(w.sum()))
            else: R.loc[i, 'tau_d'] = np.nan; R.loc[i, 'tau_err_d'] = np.nan
    else: shf = pd.DataFrame()
    R['psi_loc_deg'] = (R.psi_eph_deg - 360*N*R.tau_d/P) % 360
    R['psi_loc_err_deg'] = np.hypot(R.psi_err_deg, 360*N*R.tau_err_d/P)
    # ---- coherent pulsation frequency: comb
    ok = R[(R.amp_free_ppt > 4*R.amp_err_ppt)]
    wf = 1/ok.f_free_err**2; fbar = float(np.sum(wf*ok.f_free)/wf.sum()); fbar_e = float(1/math.sqrt(wf.sum()))
    sp = np.hypot(ok.phase_err_cyc.values, 0.005); tt = ok.t_mid.values; ph = ok.phase_free_cyc.values; fr = ok.f_free.values
    base = tt.max() - tt.min()
    combs = []
    if len(ok) >= 2 and base > 40:
        fg = np.arange(fbar - 5*max(fbar_e, 2e-5), fbar + 5*max(fbar_e, 2e-5), 0.02/base)
        tr = np.average(tt, weights=1/sp**2)

        def chi_f(f_):
            # A cos(2 pi f (t - t_s) - 2 pi ph_s): a coherent signal has ph_s = ph0 - f (t_s - tr)
            d = ph[None, :] + np.outer(f_, tt - tr); z = np.exp(2j*np.pi*d); wv = 1/sp**2
            ph0 = np.angle((z*wv).sum(axis=1))/(2*np.pi); r = (d - ph0[:, None] + 0.5) % 1 - 0.5
            return (r**2*wv).sum(axis=1), ph0
        chi, _ = chi_f(fg)
        mins = [j for j in range(1, len(fg) - 1) if chi[j] < chi[j - 1] and chi[j] <= chi[j + 1]]
        best = min(mins, key=lambda j: chi[j]) if mins else int(np.argmin(chi))
        for j in mins:
            if chi[j] < chi[best] + 9 and abs(fg[j] - fbar) < 4*fbar_e:
                jj = min(max(j, 2), len(fg) - 3); q = np.polyfit(fg[jj - 2:jj + 3], chi[jj - 2:jj + 3], 2)
                fj = -q[1]/(2*q[0]); dof = max(len(ok) - 2, 1); scl = max(1.0, math.sqrt(chi[j]/dof)) if len(ok) > 2 else 1.0
                combs.append(dict(tic=tic, f=fj, f_err=scl/math.sqrt(q[0]), chi2=float(chi[j]), dof=len(ok) - 2, ratio_minus_N=fj*Pad - N))
        combs.sort(key=lambda c: c['chi2'])
    if combs:
        nearest = min(combs, key=lambda c: abs(c['ratio_minus_N']))
        fp, fp_e, unique = combs[0]['f'], combs[0]['f_err'], len(combs) == 1
    else:
        nearest = None; fp, fp_e, unique = fbar, fbar_e, True
    # ---- the test
    ratio = fp*Pad - N; ratio_e = N*math.hypot(fp_e/fp, Pad_err/Pad)
    rat_sec = fbar*Pad - N; rat_sec_e = N*math.hypot(fbar_e/fbar, Pad_err/Pad)

    def drift(col, ecol, extra_slope=0.0):
        g = R[np.isfinite(R[col]) & np.isfinite(R[ecol]) & (R.amp_ppt > 4*R.amp_err_ppt)]
        if len(g) < 2: return np.nan, np.nan, np.nan, np.nan, 0
        z = np.exp(1j*np.radians(g[col].values)); w = 1/np.maximum(g[ecol].values, 0.5)**2
        m0 = np.degrees(np.angle((z*w).sum())); d = (g[col].values - m0 + 180) % 360 - 180
        x = (g.t_mid.values - np.average(g.t_mid.values, weights=w))
        A = np.vstack([np.ones(len(x)), x]).T; cov = np.linalg.inv(A.T @ (A*w[:, None])); c = cov @ (A.T @ (w*d))
        chi2 = float(np.sum(w*(d - A @ c)**2)); dof = len(x) - 2; scl = max(1.0, math.sqrt(chi2/dof)) if dof > 0 else 1.0
        B = g.t_mid.max() - g.t_mid.min()
        return c[1]*B, math.hypot(math.sqrt(cov[1, 1])*scl*B, extra_slope*B), (m0 + c[0]) % 360, float(np.sqrt(np.average((d - d.mean())**2))), len(g)
    slope_eph = 360*N*Pad_err/Pad**2       # deg per day from the period error
    dr_eph = drift('psi_eph_deg', 'psi_err_deg', slope_eph); dr_loc = drift('psi_loc_deg', 'psi_loc_err_deg')
    # ---- periastron phase
    if kf:
        php = kf['php']; hbN = abs(kf['F'][N]) if N < len(kf['F']) else 0.0
        R['psi_peri_deg'] = (R.psi_eph_deg - 360*N*php) % 360; R['psi_loc_peri_deg'] = (R.psi_loc_deg - 360*N*php) % 360
    else: php, hbN = np.nan, np.nan
    # Gaia periastron propagated to the photometric epoch (phase of T_p on the adopted ephemeris, with its error)
    ncyc = (T0 - (D.TREF + TpG))/PG; gphase = (-(T0 - (D.TREF + TpG))/Pad) % 1; gphase_e = math.hypot(TpGe/Pad, abs(ncyc)*math.hypot(PGe, Pad_err)/Pad)
    npk = math.sqrt(1 + eG)/(1 - eG)**1.5
    e2 = eG**2; ps = (1 + 7.5*e2 + 5.625*e2**2 + 0.3125*e2**3)/((1 + 3*e2 + 0.375*e2**2)*(1 - e2)**1.5)
    others = sorted(teo - {N})
    res = dict(tic=tic, N=N, sectors=' '.join(str(s) for s in secs), n_sectors=len(secs), baseline_d=round(base, 1),
               P_gaia=PG, P_gaia_err=PGe, P_phot=P_phot, P_phot_err=P_phot_err, P_adopted=Pad, P_adopted_err=Pad_err, P_source=src,
               T0_btjd=T0, f_puls=fp, f_puls_err=fp_e, count_unique=unique, n_comb=len(combs), f_sector_mean=fbar, f_sector_mean_err=fbar_e,
               ratio_minus_N=ratio, ratio_err=ratio_e, ratio_sigma=ratio/ratio_e, ratio_sector=rat_sec, ratio_sector_err=rat_sec_e,
               comb_nearest_ratio=nearest['ratio_minus_N'] if nearest else np.nan, comb_nearest_chi2=nearest['chi2'] if nearest else np.nan,
               drift_eph_deg=dr_eph[0], drift_eph_err=dr_eph[1], psi_eph_mean=dr_eph[2], psi_eph_rms=dr_eph[3],
               drift_loc_deg=dr_loc[0], drift_loc_err=dr_loc[1], psi_loc_rms=dr_loc[3], n_loc=dr_loc[4],
               amp_min_ppt=R.amp_ppt.min(), amp_max_ppt=R.amp_ppt.max(), other_harmonics=' '.join(f'{k}:{1e3*amp[k]:.2f}' for k in others),
               hb_e=kf['e'] if kf else np.nan, hb_omega=kf['om'] if kf else np.nan, hb_inc=kf['inc'] if kf else np.nan, hb_S_ppt=1e3*kf['S'] if kf else np.nan,
               hb_chi2=kf['chi2'] if kf else np.nan, hb_dof=kf['dof'] if kf else np.nan, peri_phase=php, hb_harmonic_N_ppt=1e3*hbN,
               gaia_peri_phase=gphase, gaia_peri_phase_err=gphase_e, e_gaia=eG, omega_gaia=omG, N_peak_forcing=npk, pseudo_sync_ratio=ps,
               harmonic_N_all_ppt=1e3*amp[N], harmonic_N_sig_ppt=1e3*sig[N])
    out.append(f"\nTIC {tic}  N = {N}  sectors {res['sectors']}  ({', '.join(f's{s}:{lc[s][2]}' for s in secs)})")
    out.append(f"  orbit: Gaia {PG:.6f} +- {PGe:.6f}; photometric {P_phot:.6f} +- {P_phot_err:.6f}"
               + (f" ({eph['n']} shifts, chi2 {eph['chi2']:.1f}/{eph['dof']}, errors x{eph['scl']:.2f})" if eph else ' (none)')
               + f"; adopted {src} {Pad:.7f} +- {Pad_err:.7f}; photometric - Gaia = {(P_phot - PG)/math.hypot(PGe, P_phot_err) if eph else np.nan:+.2f} sigma")
    if len(shf): out.append('  template shifts (sector, mean BTJD, tau min, err min, scale): ' + '; '.join(f"s{int(r.sector)} {r.t:.1f} {r.tau*1440:+.0f} {r.err*1440:.0f} {r.scale:.2f}" for r in shf.itertuples()))
    out.append(f"  pulsation: per-sector mean f {fbar:.6f} +- {fbar_e:.6f} c/d; coherent f {fp:.7f} +- {fp_e:.7f} ({'unique count' if unique else str(len(combs)) + ' comb teeth allowed'})")
    for c in combs[:12]: out.append(f"     comb f {c['f']:.7f} +- {c['f_err']:.7f}  chi2 {c['chi2']:.1f}/{c['dof']}  f*P - N = {c['ratio_minus_N']:+.5f}")
    out.append(f"  test: f_puls * P - N = {ratio:+.5f} +- {ratio_e:.5f} ({ratio/ratio_e:+.2f} sigma); per-sector frequencies only: {rat_sec:+.5f} +- {rat_sec_e:.5f}")
    out.append(f"  phase of harmonic N against the ephemeris: drift {dr_eph[0]:+.1f} +- {dr_eph[1]:.1f} deg over {base:.0f} d (rms about the mean {dr_eph[3]:.1f} deg); against each sector's own heartbeat: {dr_loc[0]:+.1f} +- {dr_loc[1]:.1f} deg (rms {dr_loc[3]:.1f}, {dr_loc[4]} sectors)")
    if kf: out.append(f"  heartbeat (Kumar): S {1e3*kf['S']:+.2f} ppt, i {kf['inc']:.0f}, omega {kf['om']:.0f}, e {kf['e']:.3f}, periastron phase {php:.4f} (Gaia T_p propagated: {gphase:.3f} +- {gphase_e:.3f}), chi2 {kf['chi2']:.0f}/{kf['dof']}; its harmonic {N}: {1e3*hbN:.3f} ppt against {1e3*amp[N]:.3f} observed")
    out.append(f"  forcing peak N ~ {npk:.1f} (e = {eG:.2f}); pseudo-synchronous rotation at {ps:.2f} f_orb; other harmonics standing out: {res['other_harmonics'] or 'none'}")
    out.append('  harmonic amplitudes, all sectors (k: ppt / sigma): ' + ' '.join(f"{k}:{1e3*amp[int(k)]:.2f}/{1e3*sig[int(k)]:.2f}" for k in ks))
    cols = 'sector product n amp_ppt amp_err_ppt f_free f_free_err psi_eph_deg psi_err_deg eph_err_deg psi_loc_deg psi_loc_err_deg hNm1 hNp1'.split()
    out.append(R[cols].to_string(index=False, float_format=lambda x: f'{x:.5f}' if abs(x) < 10 else f'{x:.1f}'))
    H = pd.DataFrame([dict(tic=tic, k=int(k), amp_ppt=1e3*amp[int(k)], sigma_ppt=1e3*sig[int(k)], phase_deg=math.degrees(math.atan2(coef[K + i], coef[i])) % 360,
                           kumar_ppt=1e3*abs(kf['F'][int(k)]) if kf and int(k) < len(kf['F']) else np.nan, flagged=int(k) in teo) for i, k in enumerate(ks)])
    return res, R, H, pd.DataFrame(pro), pd.DataFrame(combs)


if __name__ == '__main__':
    tics = [int(x) for x in sys.argv[1:]] or list(D.STARS)
    out = []; RES = []; SEC = []; HAR = []; PRO = []; COM = []
    for tic in tics:
        res, R, H, Pr, C = analyse(tic, out); RES.append(res); SEC.append(R); HAR.append(H); PRO.append(Pr); COM.append(C)
        print('\n'.join(out[-40:]), flush=True) if len(tics) == 1 else print(f'done {tic}', flush=True)
    tag = '' if len(tics) == len(D.STARS) else '-part'
    pd.DataFrame(RES).to_csv(os.path.join(HERE, f'results{tag}.csv'), index=False, float_format='%.8g')
    pd.concat(SEC).to_csv(os.path.join(HERE, f'sectors{tag}.csv'), index=False, float_format='%.8g')
    pd.concat(HAR).to_csv(os.path.join(HERE, f'harmonics{tag}.csv'), index=False, float_format='%.5g')
    pd.concat(PRO).to_csv(os.path.join(HERE, f'products{tag}.csv'), index=False, float_format='%.6g')
    pd.concat(COM).to_csv(os.path.join(HERE, f'combs{tag}.csv'), index=False, float_format='%.9g')
    open(os.path.join(HERE, f'fit-output{tag}.txt'), 'w').write('\n'.join(out) + '\n')

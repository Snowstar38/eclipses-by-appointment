"""The heartbeat-yield model's eleven likeliest dwarf-host orbits (heartbeat-candidates.csv), searched in TESS at
Gaia's periastron.

Light curves: every SPOC 2-min, TESS-SPOC and QLP light curve on MAST's public bucket (timing/ruwe_all_sectors.py
keys()); per sector the best product (SPOC > TESS-SPOC > QLP), PDCSAP for SPOC products and SAP flux for QLP (QLP's
detrended flux removes multi-day signals); quality 0; 30-min bins.
Model: the equilibrium tide of heartbeat_yield.py, dF/F = S [1 - 3 sin^2 i sin^2(nu + omega)] / (r/a)^3, on Gaia's
P, e, omega and periastron (DR3 t_periastron counts from J2016.0 = BTJD 389.0). Each periastron passage the light
curve covers gets a window of +-0.3 P with its own quadratic baseline (eclipse points, more than 5 MAD below it, dropped); S is shared. The periastron time may move within
3 sigma of Gaia's propagated error (up to 41 steps), and sin^2 i takes 0.1-1.0. The signal is the best fit's
peak-to-peak (signed: a positive S is a brightening at periastron for sin^2 i < 1/3 and a dip for edge-on orbits; the
shape's sign is fixed by i). The noise: the same search with the periastron moved to 60 random phases at least 0.2 P
from Gaia's (the spread of their best peak-to-peaks, and the fraction that beat the real one).
HD 193389 (a known heartbeat, Table 3 of the paper) is the calibrator.
Run from the repository root (network: stpubdata):
  python3 reviews/duet-findings/heartbeats/heartbeat_candidates_tess.py > reviews/duet-findings/heartbeats/heartbeat-candidates-tess-output.txt
Needs numpy, pandas, astropy. Writes heartbeats/heartbeat-candidates-tess.csv; with argument heartbeat-candidates-next it searches the next twelve
by model amplitude and writes heartbeat-candidates-next-tess.csv."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R
R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'heartbeats')
H = 'reviews/duet-findings/heartbeats/'
LIST = sys.argv[1] if len(sys.argv) > 1 else 'heartbeat-candidates'  # or heartbeat-candidates-next (the next twelve SB/eccentric dwarfs)
cand = pd.read_csv(H + LIST + '.csv', dtype={'tic': str})
rows = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', dtype={'tic': str, 'source_id': str})
rng = np.random.default_rng(316)

def kepler_nu(t, P, Tp, e):
    M = 2 * np.pi * ((t - Tp) / P); E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))

def shape(t, P, Tp, e, w, s2i):
    nu = kepler_nu(t, P, Tp, e); r = (1 - e ** 2) / (1 + e * np.cos(nu))
    return (1 - 3 * s2i * np.sin(nu + w) ** 2) / r ** 3

def p2p(P, e, w, s2i):
    t = np.linspace(0, P, 4000); h = shape(t, P, 0, e, w, s2i); return h.max() - h.min()

def load_lcs(tic):
    best = {}
    for k in R.keys(int(tic)):
        s, p = R.sector(k), R.product(k)
        if p == 'qlp' and (s in (14, 15) or s >= 100):
            continue
        rank = ['spoc', 'tess-spoc', 'qlp'].index(p)
        if s not in best or rank < best[s][0]:
            best[s] = (rank, k)
    out = []
    for s, (rank, k) in sorted(best.items()):
        try:
            r = R.load(k, raw=(R.product(k) == 'qlp'))
        except Exception:
            r = None
        if r is None:
            continue
        t, f = r[:2]
        b = np.floor((t - t.min()) / (30 / 1440)); df = pd.DataFrame(dict(b=b, t=t, f=f)).groupby('b').mean()
        out.append((s, R.product(k), df.t.values, df.f.values))
    return out

def windows(lcs, P, Tp0):
    """passages with at least 25% of a +-0.3 P window and data within 0.05 P of periastron; eclipse points clipped"""
    W = []
    for s, prod, t, f in lcs:
        n0, n1 = np.ceil((t.min() - Tp0) / P - 0.3), np.floor((t.max() - Tp0) / P + 0.3)
        for n in np.arange(n0, n1 + 1):
            tc = Tp0 + n * P; m = np.abs(t - tc) < 0.3 * P
            if m.sum() * (30 / 1440) < 0.25 * 0.6 * P or not (np.abs(t[m] - tc) < 0.05 * P).any():
                continue
            tt, ff = t[m], f[m] / np.median(f[m]) - 1
            for _ in range(5):   # eclipses: points more than 5 MAD below a quadratic are dropped
                x = (tt - tc) / P; r = ff - np.polyval(np.polyfit(x, ff, 2), x); mad = 1.4826 * np.median(np.abs(r - np.median(r)))
                k = r > -5 * mad
                if k.all(): break
                tt, ff = tt[k], ff[k]
            W.append(dict(sector=s, prod=prod, n=int(n), t=tt, y=ff, tc=tc))
    return W

def prep(W, P):
    """per window, the projector that removes a quadratic baseline, and the baseline-free light"""
    for d in W:
        if 'Q' not in d:
            x = (d['t'] - d['tc']) / P; B = np.vstack([np.ones_like(x), x, x ** 2]).T
            Qm, _ = np.linalg.qr(B); d['Q'] = Qm; d['yr'] = d['y'] - Qm @ (Qm.T @ d['y'])
    r = np.concatenate([d['yr'] for d in W])
    return 1.4826 * np.median(np.abs(r - np.median(r)))

def fit(W, P, Tp, e, w, s2i, sig):
    """S shared by all windows, a quadratic baseline per window (projected out)"""
    num = den = 0.0
    for d in W:
        h = shape(d['t'], P, Tp, e, w, s2i); hr = h - d['Q'] @ (d['Q'].T @ h)
        num += hr @ d['yr']; den += hr @ hr
    return num / den, sig / np.sqrt(den)

def search(W, P, Tp, e, w, sTp):
    best = None; sig = prep(W, P)
    for dT in np.linspace(-3 * sTp, 3 * sTp, max(7, min(41, int(6 * sTp / 0.02) + 1))):
        for s2i in (0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0):
            S, eS = fit(W, P, Tp + dT, e, w, s2i, sig)
            z = S / eS
            if best is None or abs(z) > abs(best[2]):
                best = (S, eS, z, dT, s2i)
    S, eS, z, dT, s2i = best
    return dict(S=S, eS=eS, z=z, dT=dT, s2i=s2i, ptp=1e3 * S * p2p(P, e, w, s2i) * np.sign(1))

out = []
for _, c in cand.iterrows():
    g = rows[rows.tic == c.tic].iloc[0]
    P, e, w = float(g.period), float(g.eccentricity), np.radians(float(g.arg_periastron))
    Tp = 389.0 + float(g.t_periastron); sP, sT = float(g.period_error), float(g.t_periastron_error)
    lcs = load_lcs(c.tic)
    nmid = np.mean([(np.mean(t) - Tp) / P for _, _, t, _ in lcs]) if lcs else 0
    sTp = max(np.hypot(sT, abs(nmid) * sP), 0.02)
    W = windows(lcs, P, Tp)
    label = c.known if isinstance(c.known, str) else ''
    if not W:
        print(f"TIC {c.tic} {label}: no periastron passage covered ({len(lcs)} sectors)"); continue
    r = search(W, P, Tp, e, w, sTp)
    nulls = []
    for _ in range(60):
        off = rng.uniform(0.2, 0.8) * P
        Wn = windows(lcs, P, Tp + off)
        if Wn:
            nulls.append(search(Wn, P, Tp + off, e, w, sTp)['ptp'])
    nulls = np.array(nulls); fa = np.mean(np.abs(nulls) >= abs(r['ptp']))
    nsd = 1.4826 * np.median(np.abs(nulls - np.median(nulls)))
    out.append(dict(tic=c.tic, known=label, sol=g.nss_solution_type, P=P, e=e, n_passages=len(W), sectors=' '.join(sorted({str(d['sector']) for d in W})),
                    sigma_Tp_d=sTp, model_amp_med_ppt=c.amp_med_ppt, p_gt2=c.p_gt2, ptp_ppt=r['ptp'], z=r['z'], dT_d=r['dT'], sin2i=r['s2i'],
                    null_sd_ppt=nsd, false_alarm=fa))
    print(f"TIC {c.tic} {label} ({g.nss_solution_type}, P {P:.3f} d, e {e:.3f}; model median {c.amp_med_ppt:.1f} ppt, P(>2 ppt) {c.p_gt2:.2f}): "
          f"{len(W)} passages in s{out[-1]['sectors']}; best peak-to-peak {r['ptp']:+.2f} ppt (S/sigma {r['z']:+.1f}) at dT {r['dT']:+.2f} d "
          f"(Gaia sigma {sTp:.2f} d), sin^2 i {r['s2i']}; random phases: spread {nsd:.2f} ppt, {fa:.2f} as large", flush=True)
pd.DataFrame(out).to_csv(H + LIST + '-tess.csv', index=False, float_format='%.4f')

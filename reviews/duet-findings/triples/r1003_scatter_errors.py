"""R1003's 2026 eclipse times with errors calibrated on their own intra-sector scatter.

Formal trapezoid mid-time errors can run low (errata, Fable 5); the scatter of one sector's
times about a fixed period measures that directly, since no slow term (ETV, light travel,
period error) acts inside one sector. For the 19 deep 2026 events (depth > 50 ppt) this
fits one common period with a free offset per sector, takes each sector's inflation
sqrt(chi2/dof) (floored at 1), and with the inflated errors reports: one linear ephemeris,
the sector means, each sector's local period (a line per sector), and the limit on a fourth body at 8-17 d (sinusoid at each trial P4 on
a linear ephemeris; 95% limit = amplitude + 2 sigma; leading-order dynamical ETV amplitude
(m4/M) P_in^2 / (2 pi P4)).
usage: python3 r1003_scatter_errors.py triples/fable-r1003/r1003_events_clock_corrected.csv
"""
import math
import sys
import numpy as np

P_IN, M = 2.8788352, 2.0


def wls(B, y, w):
    C = np.linalg.inv(B.T @ (B * w[:, None])); c = C @ B.T @ (w * y)
    return c, C, float(((y - B @ c) ** 2 * w).sum())


def main(path):
    rows = [l.strip().split(",") for l in open(path) if l.strip()]
    h = rows[0]; rows = [dict(zip(h, r)) for r in rows[1:]]
    rows = [r for r in rows if float(r["depth_ppt"]) > 50]
    sec = np.array([int(r["sector"]) for r in rows]); t = np.array([float(r["t_btjd"]) for r in rows])
    E = np.array([int(r["epoch"]) for r in rows]); sig = np.array([float(r["sigma_d"]) for r in rows]) * 86400
    y = (t - t[0]) * 86400; Ec = E - E.mean()
    secs = sorted(set(sec))
    w0 = 1 / sig ** 2
    c, C, c2 = wls(np.column_stack([Ec] + [(sec == s).astype(float) for s in secs]), y, w0)
    res = y - np.column_stack([Ec] + [(sec == s).astype(float) for s in secs]) @ c
    infl = {}
    print(f"{len(t)} deep events in sectors {[int(x) for x in secs]}; common period, one offset per sector (formal errors): chi2 {c2:.1f} for {len(t)-1-len(secs)} dof")
    for s in secs:
        m = sec == s; n = m.sum()
        chi = float((res[m] ** 2 * w0[m]).sum()); f = math.sqrt(chi / (n - 1))
        infl[s] = max(f, 1.0)
        print(f"  s{s}: {n} events, formal median {np.median(sig[m]):.0f} s, intra-sector rms {res[m].std(ddof=1):.0f} s, inflation {f:.2f}")
    pool = math.sqrt(sum(float((res[sec == s] ** 2 * w0[sec == s]).sum()) for s in secs) / (len(t) - len(secs) - 1))
    print(f"  pooled inflation {pool:.2f}")
    sg = sig * np.array([infl[s] for s in sec]); w = 1 / sg ** 2
    B = np.column_stack([np.ones_like(Ec), Ec])
    for lab, ww in (("formal", w0), ("scatter-calibrated", w)):
        cl, Cl, c2l = wls(B, y, ww)
        print(f"one linear ephemeris, {lab} errors: chi2 {c2l:.1f} for {len(t)-2} dof; P = {cl[1]/86400:.7f} +- {math.sqrt(Cl[1,1])/86400:.7f} d; tabled 2.878458 d is {(cl[1]/86400-2.878458)/(math.sqrt(Cl[1,1])/86400):.0f} sigma off")
    cl, Cl, _ = wls(B, y, w); r = y - B @ cl
    print("sector means about that ephemeris (scatter-calibrated):")
    for s in secs:
        m = sec == s; mu = float((r[m] * w[m]).sum() / w[m].sum()); e = 1 / math.sqrt(w[m].sum())
        print(f"  s{s}: {mu:+6.1f} +- {e:4.1f} s")
    print("local period in each sector (a line per sector, its error scaled by that sector's scatter about the line), minus the mean P:")
    loc = []
    for s_ in secs:
        m = sec == s_; Bm = np.column_stack([np.ones(m.sum()), Ec[m] - Ec[m].mean()])
        cm, Cm, chim = wls(Bm, y[m], w0[m]); fm = max(1.0, math.sqrt(chim / (m.sum() - 2)))
        loc.append((s_, cm[1] - cl[1], math.sqrt(Cm[1, 1]) * fm, fm))
    wl = np.array([1 / x[2] ** 2 for x in loc]); vl = np.array([x[1] for x in loc]); mu = (vl * wl).sum() / wl.sum()
    for s_, v, e, fm in loc:
        print(f"  s{s_}: {v:+6.1f} +- {e:4.1f} s per cycle (scatter about the line {fm:.2f} x formal)")
    print(f"  chi2 of the local periods about their weighted mean: {((vl - mu) ** 2 * wl).sum():.1f} for {len(loc) - 1}")
    m = sec == secs[-1]
    for k in np.where(m)[0]:
        mm = m.copy(); mm[k] = False; Bm = np.column_stack([np.ones(mm.sum()), Ec[mm] - Ec[mm].mean()])
        cm, Cm, chim = wls(Bm, y[mm], w0[mm])
        print(f"    s{secs[-1]} without epoch {E[k]}: {cm[1] - cl[1]:+6.1f} s per cycle")
    print("largest change of local period that Gaia's 206.6-d tertiary can make between s100 and s101 (27 d apart; circular, edge-on):")
    for m3 in (0.23, 0.86):
        a = ((M + m3) * (206.6 / 365.25) ** 2) ** (1 / 3) * m3 / (M + m3)             # inner pair's orbit about the barycentre, au
        K = 2 * math.pi * a * 1.495979e8 / (206.6 * 86400); dv = 2 * K * math.sin(math.pi * 27 / 206.6)
        print(f"  m3 {m3} Msun: systemic K {K:.1f} km/s, change up to {dv:.1f} km/s, {dv / 299792.458 * P_IN * 86400:.1f} s per cycle")
    ups = []; best = (1e9, 0)
    for P4 in np.arange(8, 17.001, 0.05):
        Bs = np.column_stack([B, np.sin(2*np.pi*t/P4), np.cos(2*np.pi*t/P4)])
        c4, C4, c24 = wls(Bs, y, w); s = max(c24 / (len(t) - 4), 1.0)
        ups.append(math.hypot(c4[2], c4[3]) + 2 * math.sqrt(max(C4[2, 2], C4[3, 3]) * s)); best = min(best, (c24, P4))
    lim = max(ups)
    print(f"8-17 d: best P4 {best[1]:.2f} d (chi2 {best[0]:.1f} for {len(t)-4}); 95% amplitude limit {np.median(ups):.0f} s (median), {lim:.0f} s (worst)")
    for P4 in (8, 12, 17):
        m4 = lim / 86400 * 2 * math.pi * P4 / P_IN ** 2 * M
        print(f"  P4 = {P4:2d} d: m4 < {m4:.4f} Msun ({m4*1047.6:.0f} Jupiter masses)")


if __name__ == "__main__":
    main(sys.argv[1])

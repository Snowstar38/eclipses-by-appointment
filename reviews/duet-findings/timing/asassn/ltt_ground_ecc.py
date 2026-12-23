r"""Eccentric light-travel fits through TESS sector means and ASAS-SN ground blocks.

The circular fits (heldout_ltt_fits.py, and the house's combine.py with the ground
blocks) leave R2586, R2923 and R1121 open at long outer periods and exclude the
short ones. A circular orbit cannot make a fast turn: R2586's eclipses held
within 3 min for six years and then jumped 12-16 min in early 2026, which is what
an eccentric outer orbit near periastron does. This fits

    O-C = c0 + c1 n + A [ (1 - e^2) / (1 + e cos v) sin(v + w) + e sin w ]

on a grid of P3, e, w and periastron phase, c0, c1 and A linear. Each ground
block's model is the mean over the eclipses that went into it (house file
asassn-eclipse-epochs.csv), a TESS sector mean is a single epoch. Errors as the
house quotes them. The ground times are measured against the same ephemeris
(house ephem.py, which snaps sector means onto the eclipse grid).

The ground block times are ASAS-SN Sky Patrol V3 g and V photometry timed with a
fixed Gaussian kernel (sigma = T14/4) by the house (errata, 2026-12-23); blocks
flagged used = False there are left out here too.

With --phys every trial is required to be physical for a pair of 2 Msun: the
minimum third-body mass the amplitude implies (i3 = 90 deg) at most twice the
pair's, and the triple stable on the Mardling-Aarseth (2001) criterion. Those
cuts only remove trials; the dynamical (non-light-travel) delay scale is printed
for each short-period trial that survives, since a pure light-travel model is
incomplete where it is comparable.

    python ltt_ground_ecc.py [--phys] [R2586 R2923 R1121]

Writes ltt-ground-ecc.csv (per row and trial P3: best chi2 circular and
eccentric) and prints allowed ranges and forecasts for TESS sectors 112-114.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ephem import ephemeris, CAT  # noqa: E402

TIMES = os.path.join(HERE, "asassn-times.csv")
EPOCHS = os.path.join(HERE, "asassn-eclipse-epochs.csv")
P3S = np.r_[np.arange(300, 2000, 20), np.arange(2000, 8001, 100)]
ES = np.r_[0.0, np.arange(0.1, 0.91, 0.1)]
WS = np.radians(np.arange(0, 360, 15))
PHS = np.arange(0, 1, 0.02)
SECTORS = {112: 4396.0, 113: 4423.4, 114: 4450.8}


def kepler(M, e):
    E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def shape(t, p3, e, w, ph):
    """LTT shape (unit A) at times t for periastron at phase ph of t=0."""
    M = 2 * np.pi * (t / p3 - ph)
    E = kepler(np.mod(M, 2 * np.pi), e)
    v = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e * e) / (1 + e * np.cos(v)) * np.sin(v + w) + e * np.sin(w)


def load(row):
    e = ephemeris(row)
    oc_t = (e["t"] - (e["t0"] + e["p"] * e["n"])) * 1440.0
    g = pd.read_csv(TIMES)
    g = g[(g.row == row) & g.used]
    ep = pd.read_csv(EPOCHS)
    groups = [np.array([v]) for v in e["t"]]
    for b, bl in zip(g.band, g.block):
        groups.append(ep[(ep.row == row) & (ep.band == b) & (ep.block == bl)].btjd.values)
    y = np.r_[oc_t, g.oc_min.values]
    s = np.r_[e["s"], g.err_min.values]
    tt = np.r_[e["t"], g.btjd_eff.values]
    n = np.round((tt - e["t0"]) / e["p"] * 60) / 60
    kind = np.r_[["tess"] * len(oc_t), ["ground"] * len(g)]
    return e, groups, y, s, n, kind


PHYS = None          # (M12, q3max) when the physical cut is on
AU_MIN = 8.3167      # light-minutes per au


def m3_from_A(A, p3, m12):
    """Minimum third-body mass (i3 = 90 deg) for light-travel half-amplitude A (min)."""
    f = (A / AU_MIN) ** 3 / (p3 / 365.25) ** 2
    m3 = np.maximum(f, 1e-3) * 1.0
    for _ in range(60):
        m3 = (f * (m12 + m3) ** 2) ** (1 / 3)
    return m3


def ma_ok(m3, p3, e, m12, p1):
    """Mardling-Aarseth (2001) stability with the inner and outer periods."""
    ain = (m12 * (p1 / 365.25) ** 2) ** (1 / 3)
    aout = ((m12 + m3) * (p3 / 365.25) ** 2) ** (1 / 3)
    q = m3 / m12
    lim = 2.8 * (1 + q) ** 0.4 * (1 + e) ** 0.4 * (1 - e) ** -1.2
    return aout / ain > lim


def feasible(A, p3, e):
    m12, q3max, p1 = PHYS
    m3 = m3_from_A(A, p3, m12)
    return (m3 <= q3max * m12) & ma_ok(m3, p3, e, m12, p1)


def fit_grid(groups, y, s, n, sel):
    """Best chi2 per (P3, e) over w and phase (vectorised over phase)."""
    gsel = [i for i in range(len(groups)) if sel[i]]
    gg = [groups[i] for i in gsel]
    idx = np.r_[[0], np.cumsum([len(g) for g in gg])][:-1]
    cnt = np.array([len(g) for g in gg])
    allt = np.concatenate(gg)
    ys, ss, ns = y[sel], s[sel], n[sel]
    W = 1 / ss
    X0 = np.column_stack([np.ones_like(ns), ns]) * W[:, None]
    yw = ys * W
    # project out the line: residual space
    Q, _ = np.linalg.qr(X0)
    yr = yw - Q @ (Q.T @ yw)
    chi_line = float(yr @ yr)
    res = {}
    M0 = 2 * np.pi * (allt[None, :] / 1.0)
    for p3 in P3S:
        Mb = 2 * np.pi * (allt[None, :] / p3 - PHS[:, None])
        Mb = np.mod(Mb, 2 * np.pi)
        for e in ES:
            E = Mb.copy()
            for _ in range(30):
                E = E - (E - e * np.sin(E) - Mb) / (1 - e * np.cos(E))
            v = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
            r = (1 - e * e) / (1 + e * np.cos(v))
            ws = WS if e > 0 else WS[:1]
            for w in ws:
                f = r * np.sin(v + w) + e * np.sin(w)
                col = np.add.reduceat(f, idx, axis=1) / cnt[None, :]
                cw = col * W[None, :]
                cr = cw - (cw @ Q) @ Q.T
                num = cr @ yr
                den = np.einsum("ij,ij->i", cr, cr)
                chi = chi_line - num ** 2 / den
                if PHYS is not None:
                    A = np.abs(num / den)
                    chi = np.where(feasible(A, p3, e), chi, np.inf)
                j = int(np.argmin(chi))
                key = (p3, round(e, 2))
                if chi[j] < res.get(key, (np.inf,))[0]:
                    X = np.column_stack([X0, cw[j]])
                    c, *_ = np.linalg.lstsq(X, yw, rcond=None)
                    res[key] = (float(chi[j]), c, w, PHS[j])
    return res


def forecast(e, p3, ec, w, ph, c, tq):
    n = np.round((tq - e["t0"]) / e["p"])
    return c[0] + c[1] * n + c[2] * shape(tq, p3, ec, w, ph)


def summarise(row, res, label, e):
    chis = {k: v[0] for k, v in res.items()}
    cm = min(chis.values())
    kb = min(chis, key=chis.get)
    circ = {k[0]: v for k, v in chis.items() if k[1] == 0.0}
    ecc = {}
    for (p3, ec), v in chis.items():
        ecc[p3] = min(ecc.get(p3, np.inf), v)
    ok_e = sorted(p for p, v in ecc.items() if v < cm + 4)
    ok_c = sorted(p for p, v in circ.items() if v < min(circ.values()) + 4)
    print(f"  {label}: best chi2 {cm:.1f} at P3 {kb[0]:.0f} d e {kb[1]:.1f} "
          f"(w {np.degrees(res[kb][2]):.0f}, A {res[kb][1][2]:+.1f} min); circular best "
          f"{min(circ.values()):.1f}")
    print(f"     eccentric within +4: P3 {runs(ok_e)}")
    print(f"     circular  within +4 of circular best: P3 {runs(ok_c)}")
    return cm, ecc, circ


def runs(ps):
    if not ps:
        return "none"
    o, a, prev = [], ps[0], ps[0]
    for q in ps[1:]:
        if q - prev > (20 if prev < 2000 else 100) + 1e-6:
            o.append((a, prev))
            a = q
        prev = q
    o.append((a, prev))
    return ", ".join(f"{x:.0f}-{y:.0f}" if x != y else f"{x:.0f}" for x, y in o)


def main():
    global PHYS
    args = sys.argv[1:]
    phys = "--phys" in args
    rows = [a for a in args if not a.startswith("--")] or ["R2586", "R2923", "R1121"]
    out = []
    for row in rows:
        e, groups, y, s, n, kind = load(row)
        PHYS = (2.0, 2.0, e["p"]) if phys else None
        print(f"{row} (TIC {int(CAT.loc[row].tic)}, T0 {e['t0']:.6f} BTJD, P {e['p']:.7f} d): "
              f"{(kind == 'tess').sum()} TESS sector means, {(kind == 'ground').sum()} ground blocks")
        dof_j = len(y) - 7
        rt = fit_grid(groups, y, s, n, kind == "tess")
        cmt, ecct, circt = summarise(row, rt, f"TESS only ({(kind == 'tess').sum() - 7} dof eccentric)", e)
        rj = fit_grid(groups, y, s, n, np.ones(len(y), bool))
        cmj, eccj, circj = summarise(row, rj, f"TESS + ground ({dof_j} dof eccentric)", e)
        # held-out: what the eccentric TESS-only solutions within +4 say about the ground
        ok = [k for k, v in rt.items() if v[0] < cmt + 4]
        gi = np.where(kind == "ground")[0]
        idx = np.r_[[0], np.cumsum([len(g) for g in groups])]
        allt = np.concatenate(groups)
        hc = []
        for k in ok:
            chi, c, w, ph = rt[k]
            f = shape(allt, k[0], k[1], w, ph)
            pred = np.array([c[0] + c[1] * n[i] + c[2] * f[idx[i]:idx[i + 1]].mean() for i in gi])
            hc.append(np.sum(((pred - y[gi]) / s[gi]) ** 2))
        hc = np.array(hc)
        print(f"     TESS-only eccentric solutions within +4 ({len(ok)}) predict the ground blocks at chi2 "
              f"{hc.min():.1f}-{np.median(hc):.1f}-{hc.max():.1f} (min/median/max) for {len(gi)}")
        # each short joint island: its eccentricities and the dynamical-delay scale
        for p3 in sorted({k[0] for k, v in rj.items() if v[0] < cmj + 4 and k[0] < 2000}):
            ks = [k for k, v in rj.items() if k[0] == p3 and v[0] < cmj + 4]
            for k in ks:
                A = abs(rj[k][1][2]); m3 = m3_from_A(A, p3, 2.0)
                dyn = 1440 / (2 * np.pi) * m3 / (2.0 + m3) * e["p"] ** 2 / p3 * (1 - k[1] ** 2) ** -1.5
                print(f"       short island P3 {p3:.0f} e {k[1]:.1f}: chi2 {rj[k][0]:.1f}, A {A:.1f} min, "
                      f"m3 >= {m3:.2f} Msun (M12 2), dynamical scale ~{dyn:.0f} min")
        # forecasts from joint solutions within +4
        okj = [k for k, v in rj.items() if v[0] < cmj + 4]
        fc = {}
        for sec, tq in SECTORS.items():
            vals = [forecast(e, k[0], k[1], rj[k][2], rj[k][3], rj[k][1], np.array([tq]))[0] for k in okj]
            fc[sec] = (min(vals), max(vals))
        print("     joint solutions within +4 put primaries (min, against this ephemeris) at: " +
              "; ".join(f"s{k} {a:+.0f} to {b:+.0f}" for k, (a, b) in fc.items()))
        # what the data say near DR4 or short periods
        for p3 in sorted(eccj):
            out.append(dict(row=row, p3_d=p3, chi2_tess_ecc=round(ecct.get(p3, np.inf), 2),
                            chi2_tess_circ=round(circt.get(p3, np.inf), 2), chi2_joint_ecc=round(eccj.get(p3, np.inf), 2),
                            chi2_joint_circ=round(circj.get(p3, np.inf), 2)))
        print()
    pd.DataFrame(out).to_csv(os.path.join(HERE, "ltt-ground-ecc%s.csv" % ("-phys" if phys else "")), index=False)


if __name__ == "__main__":
    main()

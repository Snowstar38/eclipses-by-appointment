"""Orbit fits to Gaia DR4 epoch radial velocities at a fixed photometric period.

    python giant_rv.py <label> <P_d> [--t0 BTJD] [--front giant|dark]

Reads <label>.csv (fetch_rv.py output) and keeps epochs with rv_validity_flag true or
rv_invalid_reason 8 (emission lines seen in that transit; the velocity itself is given).
Fits, by linear least squares, a circular orbit v = g + a cos(2 pi t/P) + b sin(2 pi t/P)
at the given period, then a Keplerian on a grid of e and omega (the other terms linear),
and reports K, gamma, rms, chi-squared and the mass function
    f(M) = P K^3 (1 - e^2)^1.5 / (2 pi G)
for each, with bootstrap errors on K and f(M). A Lomb-Scargle scan over 2 d to twice the
baseline says where the velocities themselves put the period. With --t0, the time the
primary's velocity crosses gamma rising (the primary in front of its companion) and
falling (the primary behind) are compared with the eclipse epoch: --front giant expects
the rising crossing at the eclipse, --front dark the falling one. Gaia's obs_time_rv is
BJD - 2455197.5, TESS BTJD is BJD - 2457000, so BTJD = obs_time_rv - 1802.5.
"""
import csv, sys
import numpy as np

G_SI = 6.674e-11; MSUN = 1.989e30; DAY = 86400.0
lab = sys.argv[1]; P = float(sys.argv[2])
a = sys.argv[3:]
T0 = float(a[a.index("--t0") + 1]) if "--t0" in a else None
FRONT = a[a.index("--front") + 1] if "--front" in a else None

rows = list(csv.DictReader(open(f"{lab}.csv", newline="")))
ok = [r for r in rows if str(r["rv_validity_flag"]).strip().lower() in ("true", "1", "t") or str(r.get("rv_invalid_reason", "")).strip() == "8"]
t = np.array([float(r["obs_time_rv"]) for r in ok]) - 1802.5
v = np.array([float(r["radial_velocity"]) for r in ok])
e = np.array([float(r["radial_velocity_error"]) for r in ok])
w = 1.0 / e**2
print(f"{lab}: {len(ok)} valid epochs of {len(rows)}, BTJD {t.min():.1f} to {t.max():.1f}, "
      f"median error {np.median(e):.1f} km/s, raw rms {v.std():.1f} km/s")


def fmass(P, K, ecc):
    return P * DAY * (K * 1e3) ** 3 * (1 - ecc**2) ** 1.5 / (2 * np.pi * G_SI) / MSUN


def circ(t, v, w, P):
    ph = 2 * np.pi * t / P
    A = np.vstack([np.ones_like(t), np.cos(ph), np.sin(ph)]).T
    sw = np.sqrt(w)
    c, *_ = np.linalg.lstsq(A * sw[:, None], v * sw, rcond=None)
    m = A @ c
    return c, m


def kepler_E(M, ecc):
    E = M.copy()
    for _ in range(50):
        E = E - (E - ecc * np.sin(E) - M) / (1 - ecc * np.cos(E))
    return E


def kep_design(t, P, ecc, om, tp):
    M = 2 * np.pi * ((t - tp) / P % 1.0)
    E = kepler_E(M, ecc)
    nu = 2 * np.arctan2(np.sqrt(1 + ecc) * np.sin(E / 2), np.sqrt(1 - ecc) * np.cos(E / 2))
    return np.cos(nu + om) + ecc * np.cos(om)


def kep(t, v, w, P):
    best = None
    sw = np.sqrt(w)
    for ecc in np.arange(0.0, 0.81, 0.05):
        for om in np.arange(0, 2 * np.pi, np.pi / 12):
            for tp in np.linspace(0, P, 24, endpoint=False):
                f = kep_design(t, P, ecc, om, tp)
                A = np.vstack([np.ones_like(t), f]).T
                c, *_ = np.linalg.lstsq(A * sw[:, None], v * sw, rcond=None)
                m = A @ c
                chi = np.sum(w * (v - m) ** 2)
                if best is None or chi < best[0]:
                    best = (chi, ecc, om, tp, c, m)
    return best


c, m = circ(t, v, w, P)
K = np.hypot(c[1], c[2]); gam = c[0]
chi = np.sum(w * (v - m) ** 2); rms = np.sqrt(np.mean((v - m) ** 2))
chi0 = np.sum(w * (v - np.average(v, weights=w)) ** 2)
# bootstrap on residuals
rng = np.random.default_rng(1); Ks = []
for _ in range(400):
    i = rng.integers(0, len(t), len(t))
    cc, _ = circ(t[i], v[i], w[i], P)
    Ks.append(np.hypot(cc[1], cc[2]))
Ks = np.array(Ks)
print(f"circular at P {P:.4f} d: K {K:.2f} +- {Ks.std():.2f} km/s, gamma {gam:.2f}, rms {rms:.1f} km/s, "
      f"chi2 {chi:.0f} for {len(t) - 3} dof (constant: {chi0:.0f}); f(M) {fmass(P, K, 0):.2f} "
      f"[{fmass(P, np.percentile(Ks, 16), 0):.2f}, {fmass(P, np.percentile(Ks, 84), 0):.2f}] Msun")

bchi, ecc, om, tp, kc, km = kep(t, v, w, P)
Kk = abs(kc[1])
print(f"Keplerian at P {P:.4f} d: e {ecc:.2f}, omega {np.degrees(om):.0f} deg, K {Kk:.2f} km/s, gamma {kc[0]:.2f}, "
      f"rms {np.sqrt(np.mean((v - km) ** 2)):.1f}, chi2 {bchi:.0f} for {len(t) - 5} dof; f(M) {fmass(P, Kk, ecc):.2f} Msun "
      f"(chi2 drop from circular {chi - bchi:.0f})")

# where the velocities put the period
from astropy.timeseries import LombScargle
fmin, fmax = 1 / (2 * (t.max() - t.min())), 1 / 2.0
freq = np.linspace(fmin, fmax, 200000)
pw = LombScargle(t, v, e).power(freq)
j = np.argsort(pw)[::-1]
peaks = []
for k in j:
    p = 1 / freq[k]
    if all(abs(p - q) / q > 0.02 for q, _ in peaks):
        peaks.append((p, pw[k]))
    if len(peaks) == 5:
        break
pP = LombScargle(t, v, e).power(np.array([1 / P]))[0]
print("Lomb-Scargle top peaks (P d, power): " + ", ".join(f"{p:.3f} ({q:.2f})" for p, q in peaks) + f"; at P_phot: {pP:.2f}")

if T0 is not None:
    # circular model v = gam + K sin(2 pi (t - tr)/P), rising crossing at tr
    tr = (np.arctan2(-c[1], c[2]) * P / (2 * np.pi)) % P   # solves a cos + b sin = K sin(ph - ph_r)
    # check sign: derivative at tr must be positive
    ph = 2 * np.pi * tr / P
    if -c[1] * np.sin(ph) + c[2] * np.cos(ph) < 0:
        tr = (tr + P / 2) % P
    tf = (tr + P / 2) % P
    def nearest(tc):
        n = np.round((T0 - tc) / P)
        return tc + n * P
    dr = T0 - nearest(tr); df = T0 - nearest(tf)
    print(f"eclipse epoch BTJD {T0:.2f}: rising crossing (primary in front) {dr:+.2f} d away ({dr / P:+.3f} cycles), "
          f"falling crossing (primary behind) {df:+.2f} d away ({df / P:+.3f} cycles); expected {FRONT or '?'} in front")
    # Keplerian conjunctions: v = gamma + K (cos(nu + omega) + e cos omega) with K = kc[1]; a negative
    # K means the fitted omega is half a turn off, so fold that into omega. The primary is in front
    # (inferior conjunction) at nu + omega = 3 pi / 2 and behind at pi / 2.
    omk = om if kc[1] >= 0 else om + np.pi
    def tconj(nu):
        E = 2 * np.arctan2(np.sqrt(1 - ecc) * np.sin(nu / 2), np.sqrt(1 + ecc) * np.cos(nu / 2))
        M = E - ecc * np.sin(E)
        return tp + (M / (2 * np.pi)) * P
    ti = tconj(1.5 * np.pi - omk); ts = tconj(0.5 * np.pi - omk)
    di = T0 - nearest(ti); ds = T0 - nearest(ts)
    print(f"Keplerian (e {ecc:.2f}): primary in front {di:+.2f} d from the eclipse epoch ({di / P:+.3f} cycles), "
          f"behind {ds:+.2f} d ({ds / P:+.3f} cycles)")
    # phase of each epoch for the record
    with open(f"{lab}_fit.csv", "w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["btjd", "phase_from_eclipse", "rv", "err", "model_circ"])
        for ti, vi, ei, mi in zip(t, v, e, m):
            wr.writerow([f"{ti:.4f}", f"{((ti - T0) / P) % 1:.3f}", f"{vi:.2f}", f"{ei:.2f}", f"{mi:.2f}"])

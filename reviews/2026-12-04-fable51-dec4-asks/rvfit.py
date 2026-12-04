"""Keplerian fits to Gaia DR4 epoch radial velocities, against the DR3 SB1 elements.

    python rvfit.py rv/ids.csv gaia_tap.txt [--all] > rvfit.txt

With --all, epochs flagged invalid are fitted too (rvfit_all.csv).

For each label in ids.csv, reads rv/<label>.csv (fetch_rv.py output, valid epochs only) and
the DR3 nss_two_body_orbit row printed in gaia_tap.txt. Fits three models by least squares:
(A) P, e, omega fixed at DR3, free K, gamma, T0; (B) all of P, e, omega, K, gamma, T0 free,
started from DR3; (C) a circular orbit with free P, K, gamma, T0. Prints K1 from each beside
DR3's, the rms of the residuals against the median epoch error, the largest residual in
sigma, and the chi-square of a constant velocity for reference. Writes rvfit.csv."""
import ast, csv, os, sys
import numpy as np
from scipy.optimize import least_squares

IDS, TAPTXT = sys.argv[1], sys.argv[2]
ALL = "--all" in sys.argv  # use every epoch with a finite velocity, flagged or not
HERE = os.path.dirname(os.path.abspath(__file__))
labels = [l.split(",")[0] for l in open(IDS) if l.strip()]

# DR3 elements from the gaia_tap.txt dump
dr3 = {}
sect = None
for line in open(TAPTXT, encoding="utf-8"):
    line = line.rstrip("\n")
    if line and not line.startswith(" ") and not line.startswith("="):
        sect = line.strip()
    elif sect == "gaiadr3.nss_two_body_orbit" and line.strip().startswith("["):
        lab, _, d = line.strip().partition("] ")
        dr3[lab[1:]] = ast.literal_eval(d)


def kepler(M, e):
    E = M.copy()
    for _ in range(50):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def model(t, P, e, w, K, g, T0):
    M = 2 * np.pi * ((t - T0) / P % 1.0)
    E = kepler(M, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return g + K * (np.cos(nu + w) + e * np.cos(w))


def fit(t, v, s, P, e, w, K, g, T0, free):
    p0 = dict(P=P, e=e, w=w, K=K, g=g, T0=T0)
    names = [n for n in ("P", "e", "w", "K", "g", "T0") if n in free]

    def resid(x):
        p = dict(p0); p.update(zip(names, x))
        if not (0 <= p["e"] < 0.95) or p["K"] < 0:
            return np.full_like(t, 1e3)
        return (v - model(t, p["P"], p["e"], p["w"], p["K"], p["g"], p["T0"])) / s

    best = None
    # several starting phases, the only multimodal parameter in the fixed-element fit
    for ph in np.linspace(0, 1, 9, endpoint=False):
        p0["T0"] = T0 + ph * P
        x0 = [p0[n] for n in names]
        r = least_squares(resid, x0, method="lm" if len(t) > len(x0) else "trf")
        if best is None or r.cost < best.cost:
            best = r
    p = dict(p0); p.update(zip(names, best.x))
    res = resid(best.x)
    chi2 = float(np.sum(res ** 2))
    try:
        J = best.jac
        cov = np.linalg.inv(J.T @ J) * max(1.0, chi2 / max(1, len(t) - len(names)))
        err = dict(zip(names, np.sqrt(np.diag(cov))))
    except Exception:
        err = {}
    return p, err, chi2, res


rows = []
print("%-13s %4s %8s %8s %8s %8s %8s %6s %6s %6s %8s %7s" % ("label", "n", "K_dr3", "K_fixPew", "K_free", "P_free", "K_circ", "rmsA", "medErr", "maxRes", "chi2A/n", "const"))
for lab in labels:
    f = os.path.join(HERE, "rv", lab + ".csv")
    if not os.path.exists(f) or lab not in dr3:
        print(lab, "missing rv file or DR3 row"); continue
    d = list(csv.DictReader(open(f)))
    nall = len(d)
    d = [r for r in d if (ALL or r["rv_validity_flag"] in ("true", "True", "1")) and r["radial_velocity"] not in ("", None) and r["radial_velocity_error"] not in ("", None, "0", "0.0")]
    if len(d) < 6:
        print("%-13s %4d valid of %d epochs: too few to fit" % (lab, len(d), nall)); continue
    t = np.array([float(r["obs_time_rv"]) for r in d])
    v = np.array([float(r["radial_velocity"]) for r in d])
    s = np.array([float(r["radial_velocity_error"]) for r in d])
    o = dr3[lab]
    P, e, w = float(o["period"]), float(o["eccentricity"]), np.radians(float(o["arg_periastron"]))
    K, g = float(o["semi_amplitude_primary"]), float(o["center_of_mass_velocity"])
    T0 = float(o["t_periastron"]) + 2457389.0 - 2455197.5  # DR3 t_periastron is days from J2016.0; epoch RVs count from J2010.0 (JD 2455197.5)
    pA, eA, c2A, rA = fit(t, v, s, P, e, w, K, g, T0, free=("K", "g", "T0"))
    pB, eB, c2B, rB = fit(t, v, s, P, e, w, K, g, T0, free=("P", "e", "w", "K", "g", "T0"))
    pC, eC, c2C, rC = fit(t, v, s, P, 0.0, 0.0, K, g, T0, free=("P", "K", "g", "T0"))
    const = float(np.sum(((v - np.average(v, weights=1 / s ** 2)) / s) ** 2))
    rms = float(np.sqrt(np.mean((rA * s) ** 2)))
    print("%-13s %4d %8.2f %8.2f %8.2f %8.4f %8.2f %6.2f %6.2f %6.1f %8.1f %7.0f" % (lab, len(t), K, pA["K"], pB["K"], pB["P"], pC["K"], rms, float(np.median(s)), float(np.max(np.abs(rA))), c2A / len(t), const))
    rows.append(dict(label=lab, n=len(t), K_dr3=K, K_fixPew=pA["K"], K_fixPew_err=eA.get("K"), gamma_fixPew=pA["g"], K_free=pB["K"], K_free_err=eB.get("K"),
                     P_free=pB["P"], P_free_err=eB.get("P"), e_free=pB["e"], K_circ=pC["K"], P_circ=pC["P"], rmsA=rms, med_err=float(np.median(s)),
                     max_res_sigma=float(np.max(np.abs(rA))), chi2A=c2A, chi2B=c2B, chi2_const=const, P_dr3=P, e_dr3=e))
with open(os.path.join(HERE, "rvfit_all.csv" if ALL else "rvfit.csv"), "w", newline="") as fh:
    w_ = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w_.writeheader(); w_.writerows(rows)

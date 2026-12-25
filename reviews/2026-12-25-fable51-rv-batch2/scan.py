"""Blind outer-period scan of Gaia DR4 epoch radial velocities for eclipsing SB1s.

    python scan.py <label> <P_inner_d> <P_astro_d> [P_astro_err_d]

Reads <label>.csv (fetch_rv.py output), keeps epochs with rv_validity_flag true, and
fits, by linear least squares at each trial outer period, the model
    v = g + a1 cos(2 pi t/P_in) + b1 sin(2 pi t/P_in) + a2 cos(4 pi t/P_in) + b2 sin(4 pi t/P_in)
          + c cos(2 pi t/P_out) + d sin(2 pi t/P_out)
where the inner period is fixed at the eclipse period (its second harmonic absorbs an
eccentric inner orbit) and the outer term is a circular sinusoid. The periodogram is the
chi-squared drop against the same model without the outer term, over 30 d to twice the
baseline. The false-alarm level of the highest peak comes from 400 shuffles of the
inner-fit residuals across the observed times. The drop at the astrometric period, and
the outer semi-amplitude there, are reported separately. Writes <label>_scan.csv
(period, dchi2) and <label>_scan.png.
"""
import csv, sys
import numpy as np

lab = sys.argv[1]
P_in = float(sys.argv[2])
P_ast = float(sys.argv[3])
P_ast_err = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0

rows = list(csv.DictReader(open(f"{lab}.csv", newline="")))
ok = [r for r in rows if str(r["rv_validity_flag"]).strip().lower() in ("true", "1", "t")]
t = np.array([float(r["obs_time_rv"]) for r in ok])
v = np.array([float(r["radial_velocity"]) for r in ok])
e = np.array([float(r["radial_velocity_error"]) for r in ok])
w = 1.0 / e**2
n = len(t)
base = t.max() - t.min()


def design(P_out):
    cols = [np.ones(n)]
    ph = 2 * np.pi * t / P_in
    cols += [np.cos(ph), np.sin(ph), np.cos(2 * ph), np.sin(2 * ph)]
    if P_out:
        po = 2 * np.pi * t / P_out
        cols += [np.cos(po), np.sin(po)]
    return np.vstack(cols).T


def fit(A, y):
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(A * sw[:, None], y * sw, rcond=None)
    res = y - A @ beta
    return beta, res, float(np.sum(w * res**2))


# clip epochs more than five robust sigma from the inner-orbit fit, twice over
n_all = n
for _ in range(2):
    A0 = design(None)
    beta0, res0, chi0 = fit(A0, v)
    sig = 1.4826 * np.median(np.abs(res0 - np.median(res0)))
    keep = np.abs(res0) <= 5 * max(sig, np.median(e))
    if keep.all():
        break
    t, v, e, w = t[keep], v[keep], e[keep], w[keep]
    n = len(t)
n_clipped = n_all - n
A0 = design(None)
beta0, res0, chi0 = fit(A0, v)
K_in = float(np.hypot(beta0[1], beta0[2]))
rms0 = float(np.sqrt(np.mean(res0**2)))
dof0 = n - A0.shape[1]

periods = np.exp(np.linspace(np.log(30.0), np.log(2 * base), 4000))


def periodogram(y):
    out = np.empty(len(periods))
    for i, P in enumerate(periods):
        _, _, chi = fit(design(P), y)
        out[i] = chi
    return out


chis = periodogram(v)
dchi = chi0 - chis
ipk = int(np.argmax(dchi))
P_pk, d_pk = float(periods[ipk]), float(dchi[ipk])

# the drop at the astrometric period, and the amplitude there
A_ast = design(P_ast)
beta_a, res_a, chi_a = fit(A_ast, v)
d_ast = chi0 - chi_a
K_out_ast = float(np.hypot(beta_a[5], beta_a[6]))
# amplitude error from the covariance of the weighted fit
cov = np.linalg.inv((A_ast * w[:, None]).T @ A_ast)
K_out_err = float(np.sqrt(0.5 * (cov[5, 5] + cov[6, 6])))

# null: shuffle the inner-fit residuals across the times, keep the max drop
rng = np.random.default_rng(1)
model0 = A0 @ beta0
maxes = np.empty(400)
peakP = np.empty(400)
at_ast = np.empty(400)
for k in range(400):
    y = model0 + rng.permutation(res0)
    _, _, c0 = fit(A0, y)
    pg = c0 - periodogram(y)
    maxes[k] = float(np.max(pg))
    peakP[k] = periods[int(np.argmax(pg))]
    at_ast[k] = c0 - fit(A_ast, y)[2]
fap_pk = float(np.mean(maxes >= d_pk))
fap_ast = float(np.mean(at_ast >= d_ast))
# the three highest local maxima of the periodogram, for the record
loc = [i for i in range(1, len(dchi) - 1) if dchi[i] >= dchi[i - 1] and dchi[i] >= dchi[i + 1]]
top3 = sorted(loc, key=lambda i: -dchi[i])[:3]
# how often a shuffle puts a peak at least as deep as the observed one at the
# astrometric period, within one periodogram resolution element of it
res_P = P_ast**2 / base
coinc = float(np.mean((maxes >= d_ast) & (np.abs(peakP - P_ast) <= res_P)))
# chi2 per degree of freedom with the published errors, inner model only
chi_dof = chi0 / dof0

with open(f"{lab}_scan.csv", "w", newline="") as f:
    wtr = csv.writer(f, lineterminator="\n")
    wtr.writerow(["period_d", "dchi2"])
    for P, d in zip(periods, dchi):
        wtr.writerow([f"{P:.4f}", f"{d:.3f}"])

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(8, 7))
    ax[0].semilogx(periods, dchi, lw=0.8)
    ax[0].axvline(P_ast, color="r", ls="--", lw=0.8, label=f"astrometric {P_ast:.1f} d")
    ax[0].axhline(np.percentile(maxes, 99), color="gray", ls=":", lw=0.8, label="1% null (max over scan)")
    ax[0].set_xlabel("outer period (d)"); ax[0].set_ylabel("chi2 drop"); ax[0].legend()
    ax[0].set_title(f"{lab}: {n} valid epochs, inner P {P_in} d fixed")
    ph = ((t / P_ast) % 1.0)
    inner = A0[:, 1:5] @ beta0[1:5]
    ax[1].errorbar(ph, v - inner - beta0[0], e, fmt="o", ms=3)
    pp = np.linspace(0, 1, 200)
    ax[1].plot(pp, beta_a[5] * np.cos(2 * np.pi * pp) + beta_a[6] * np.sin(2 * np.pi * pp) + (beta_a[0] - beta0[0]), "r-", lw=1)
    ax[1].set_xlabel(f"phase on {P_ast:.2f} d"); ax[1].set_ylabel("v minus inner orbit (km/s)")
    fig.tight_layout(); fig.savefig(f"{lab}_scan.png", dpi=110)
except Exception as ex:  # plotting is a convenience, not the result
    print("plot skipped:", ex)

print(f"{lab}: n_valid {n_all} of {len(rows)}, {n_clipped} clipped, baseline {base:.0f} d, inner K {K_in:.2f} km/s, "
      f"inner-only rms {rms0:.2f} km/s, chi2/dof {chi_dof:.2f}")
print(f"  blind peak: P {P_pk:.1f} d, dchi2 {d_pk:.1f}, FAP {fap_pk:.3f} (400 shuffles; 1% level {np.percentile(maxes, 99):.1f})")
print(f"  at astrometric P {P_ast:.1f} +- {P_ast_err:.1f} d: dchi2 {d_ast:.1f}, K_out {K_out_ast:.2f} +- {K_out_err:.2f} km/s; "
      f"shuffles reaching that drop at that period: {fap_ast:.4f}")
print("  top local maxima: " + ", ".join(f"{periods[i]:.1f} d ({dchi[i]:.1f})" for i in top3))
print(f"  blind peak sits {(P_pk - P_ast) / res_P:+.2f} resolution elements ({res_P:.0f} d) from the astrometric period; "
      f"shuffles with a peak that deep within one element of it: {coinc:.4f}")

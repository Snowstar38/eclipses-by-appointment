"""Test Gaia epoch RVs for modulation at the TESS eclipse period."""

from pathlib import Path

import numpy as np
import pandas as pd
from astropy.constants import GM_sun
from astropy.time import Time
from scipy.stats import f, ncf, t


INPUT = Path(__file__).resolve().parents[1] / "r1842"
DAY = 86400.0
LIGHT_SPEED = 299792.458
SOURCE = 938413829775139968


def orbital_templates(row, epoch):
    anomaly = 2 * np.pi * (epoch - 1802.5 - 936.875 - row.t_periastron) / row.period
    eccentricity = row.eccentricity
    omega = np.deg2rad(row.arg_periastron)
    eccentric = anomaly.copy()
    for _ in range(6):
        eccentric -= (eccentric - eccentricity * np.sin(eccentric) - anomaly) / (
            1 - eccentricity * np.cos(eccentric)
        )
    true = np.arctan2(np.sqrt(1 - eccentricity**2) * np.sin(eccentric),
                      np.cos(eccentric) - eccentricity)
    velocity = np.cos(true + omega) + eccentricity * np.cos(omega)
    delay = row.A_s * ((np.cos(eccentric) - eccentricity) * np.sin(omega)
                       + np.sqrt(1 - eccentricity**2) * np.sin(eccentric) * np.cos(omega))
    return velocity, delay


def phase_difference(phase, center):
    return (phase - center + 0.5) % 1 - 0.5


def tess_phase(row, epoch, delay, *, add_holdout=False):
    eclipses = pd.read_csv(INPUT / "eclipses240.csv")
    if add_holdout:
        holdout = pd.read_csv(INPUT / "holdout240.csv").query("sector == 1751")
        eclipses = pd.concat([eclipses, holdout])
    design = np.column_stack([np.ones(len(eclipses)), eclipses.family,
                              (eclipses.time - 2500) / 1000, eclipses.orbit])
    offset, secondary, drift, amplitude = np.linalg.lstsq(design, eclipses.mid, rcond=None)[0]
    btjd = Time(epoch + 2455197.5, format="jd", scale="tcb").tdb.jd - 2457000
    zero = 2500 + row.Pin * 0.185
    phase = ((btjd - zero - (offset + drift * (btjd - 2500) / 1000 + amplitude * delay) / DAY)
             / row.Pin) % 1
    return phase, 0.5 + secondary / (DAY * row.Pin)


def epoch_design(orbit, phase, phase1, phase2, widths):
    d1 = phase_difference(phase, phase1)
    d2 = phase_difference(phase, phase2)
    eclipse = np.exp(-0.5 * (d1 / widths[0]) ** 2) + np.exp(-0.5 * (d2 / widths[1]) ** 2)
    angle = 2 * np.pi * (phase - phase1)
    base = np.column_stack([np.ones(len(phase)), orbit])
    terms = np.column_stack([np.sin(angle), np.cos(angle), eclipse, orbit * eclipse])
    return base, terms


def matched_red_loss(epochs, phot):
    colors = pd.read_csv(INPUT / "gaia_colours240.csv").dropna(subset=["rp_obs_time", "rp"])
    red_times = colors.rp_obs_time.to_numpy()
    distance = abs(epochs[:, None] - red_times)
    nearest = distance.argmin(axis=1)
    offsets = distance.min(axis=1) * DAY
    assert offsets.max() < 90 and len(np.unique(nearest)) == len(epochs)
    phase = (red_times - phot.reference_time) * phot.frequency % 1
    outside = (abs(phase_difference(phase, phot.geom_model_gaussian1_phase)) > 0.12) & (
        abs(phase_difference(phase, phot.geom_model_gaussian2_phase)) > 0.12
    )
    red_flux = colors.rp.to_numpy()
    loss = 1 - red_flux[nearest] / np.median(red_flux[outside])
    print(f"Matched Gaia RP observations {offsets.min():.1f}–{offsets.max():.1f} s from RVS")
    return loss


def fit(design, rv, error):
    weighted = design / error[:, None]
    coefficients = np.linalg.lstsq(weighted, rv / error, rcond=None)[0]
    chisq = np.sum(((rv - design @ coefficients) / error) ** 2)
    dof = len(rv) - design.shape[1]
    covariance = np.linalg.inv(weighted.T @ weighted) * chisq / dof
    return coefficients, covariance, chisq, dof


def interval(value, variance, dof):
    half_width = t.ppf(0.975, dof) * np.sqrt(variance)
    return value - half_width, value + half_width


def test_terms(label, base, terms, rv, error):
    coefficients, covariance, chisq, dof = fit(np.column_stack([base, terms]), rv, error)
    delta = fit(base, rv, error)[2] - chisq
    k = terms.shape[1]
    probability = f.sf((delta / k) / (chisq / dof), k, dof)
    lower, upper = interval(coefficients[-k:], np.diag(covariance)[-k:], dof)
    print(f"  {label}: Δχ²={delta:.3f}; p={probability:.3f}; K={coefficients[1]:.3f} km/s")
    print(f"    terms {coefficients[-k:].round(3)}, marginal 95% {np.c_[lower, upper].round(3)} km/s")
    if label == "sine and cosine":
        angle = np.linspace(0, 2 * np.pi, 8192, endpoint=False)
        directions = np.stack([np.cos(angle), np.sin(angle)])
        ellipse = np.linalg.cholesky(covariance[-k:, -k:]) * np.sqrt(k * f.ppf(0.95, k, dof))
        upper_amplitude = np.linalg.norm(coefficients[-k:, None] + ellipse @ directions, axis=0).max()
        print(f"    phase-free semi-amplitude {np.linalg.norm(coefficients[-k:]):.3f} km/s; "
              f"95% joint ellipse extends to {upper_amplitude:.3f} km/s")
        return upper_amplitude
    return None


def interaction_power(base, eclipse_velocity, error, amplitude):
    error_design = np.column_stack([base, eclipse_velocity]) / error[:, None]
    variance = np.linalg.inv(error_design.T @ error_design)[-1, -1]
    dof = len(error) - error_design.shape[1]
    return ncf.sf(f.ppf(0.95, 1, dof), 1, dof, amplitude**2 / variance)


def run(label, base, terms, rv, error):
    print(label, len(rv), "epochs")
    coeff, covariance, chisq, dof = fit(base, rv, error)
    print(f"  outer K={coeff[1]:.3f}, 95% CI {np.round(interval(coeff[1], covariance[1, 1], dof), 3)} km/s; "
          f"χ²={chisq:.3f}/{dof}")
    amplitude_limit = test_terms("sine and cosine", base, terms[:, :2], rv, error)
    test_terms("eclipse profile", base, terms[:, 2:3], rv, error)
    test_terms("outer velocity × eclipse profile", base, terms[:, 3:4], rv, error)
    test_terms("all four terms", base, terms, rv, error)
    return amplitude_limit


def main():
    row = pd.read_csv(INPUT / "pairs.csv").query('source_id == @SOURCE and solution_type == "AstroSpectroSB1"').iloc[0]
    phot = pd.read_csv(INPUT / "VariEclipsingBinary.csv").iloc[0]
    data = pd.read_csv(INPUT / "RvsEpochParametersSingle.csv").sort_values("obs_time_rv")
    good = data.rv_validity_flag & (data.outlier_status == 0)
    print("Excluded RV epochs:", data.loc[~good, ["obs_time_rv", "radial_velocity", "rv_invalid_reason"]].to_dict("records"))
    epochs = data.loc[good, "obs_time_rv"].to_numpy()
    rv = data.loc[good, "radial_velocity"].to_numpy()
    error = data.loc[good, "radial_velocity_error"].to_numpy()
    orbit, delay = orbital_templates(row, epochs)
    phase, phase2 = tess_phase(row, epochs, delay)
    widths = phot[["geom_model_gaussian1_sigma", "geom_model_gaussian2_sigma"]].to_numpy(float)
    base, terms = epoch_design(orbit, phase, 0.0, phase2, widths)
    print(f"TESS secondary phase {phase2:.6f}; {np.sum(terms[:, 2] > 0.5)} RV epochs at over half eclipse depth")
    limit = run("Earlier TESS ephemeris plus outer delay", base, terms, rv, error)

    gaia_phase = (epochs - phot.reference_time) * phot.frequency % 1
    gaia_center1, gaia_center2 = phot[["geom_model_gaussian1_phase", "geom_model_gaussian2_phase"]]
    gaia_base, gaia_terms = epoch_design(orbit, gaia_phase, gaia_center1, gaia_center2, widths)
    difference = phase_difference(gaia_phase - gaia_center2, phase)
    print(f"Gaia minus TESS phase after aligning the same minima spans {difference.min():.5f} "
          f"to {difference.max():.5f} cycles")
    run("Gaia-only eclipse fold", gaia_base, gaia_terms, rv, error)

    extended_phase, extended_phase2 = tess_phase(row, epochs, delay, add_holdout=True)
    extended_base, extended_terms = epoch_design(orbit, extended_phase, 0.0, extended_phase2, widths)
    print(f"Adding sector 1751 changes the RV phases by at most "
          f"{np.max(np.abs(phase_difference(extended_phase, phase))):.5f} cycles")
    run("TESS fit including sector 1751", extended_base, extended_terms, rv, error)

    red_loss = matched_red_loss(epochs, phot)
    red_terms = terms.copy()
    red_terms[:, 2] = red_loss / 0.05
    red_terms[:, 3] = orbit * red_terms[:, 2]
    run("Earlier TESS phase, using contemporaneous RP dimming as eclipse profile",
        base, red_terms, rv, error)

    # Allow local changes in outer shape without relying on the published covariance.
    shape_columns = []
    for name, step in {"period": 0.01, "t_periastron": 0.01, "arg_periastron": 0.01,
                       "eccentricity": 0.0001}.items():
        higher, lower = row.copy(), row.copy()
        higher[name] += step
        lower[name] -= step
        shape_columns.append((orbital_templates(higher, epochs)[0]
                              - orbital_templates(lower, epochs)[0]) / (2 * step))
    run("Earlier TESS ephemeris with local adjustments to the outer RV shape",
        np.column_stack([base, *shape_columns]), terms, rv, error)

    # Repeated scans can have correlated errors. Check the influence of each of the two scan groups.
    group = np.r_[0, (np.diff(epochs) > 1).cumsum()]
    for group_id in np.flatnonzero(np.bincount(group) > 1):
        keep = group != group_id
        run(f"Earlier TESS fit excluding scan group near TCB offset {epochs[~keep].mean():.1f}",
            base[keep], terms[keep], rv[keep], error[keep])

    # A constant line-weight mixture is exactly degenerate with the outer semi-amplitude.
    k_required = 23.82
    k_catalogue = row.semi_amplitude_primary
    k_pair = k_catalogue * 0.986054
    blend = (k_required - k_catalogue) / (k_required + k_pair)
    print(f"Line-weight mixture to shift K from {k_required:.2f} to {k_catalogue:.2f} km/s "
          f"with pair K={k_pair:.2f}: {blend:.2%}")
    inner_mass = 1.33
    inner_star_k = (2 * np.pi * GM_sun.value * inner_mass / (row.Pin * DAY)) ** (1 / 3) / 2000
    print(f"For an equal-mass, edge-on pair of {inner_mass:.2f} solar masses, "
          f"individual K≈{inner_star_k:.1f} km/s; line-weight imbalance limit≈{limit / inner_star_k:.2%}")
    power = interaction_power(base, terms[:, 3], error, k_required - k_catalogue)
    print(f"Eclipse interaction power for a +{k_required - k_catalogue:.2f} km/s term "
          f"at the quoted RV errors: {power:.1%}")
    fit_residuals = rv - base @ fit(base, rv, error)[0]
    print(pd.DataFrame({"epoch_tcb": epochs, "inner_phase": phase, "eclipse": terms[:, 2],
                        "rp_loss": red_loss, "outer_x": orbit, "resid_kms": fit_residuals}
                       ).round(5).to_string(index=False))


if __name__ == "__main__":
    main()

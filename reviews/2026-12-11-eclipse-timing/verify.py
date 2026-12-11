"""Recompute the timing comparisons and phase control from the accompanying CSVs."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent

def read(name):
    return pd.read_csv(ROOT / (name + ".csv"))

def matrix(v, mode):
    x = (v.time - 2500) / 1000
    columns = [np.ones(len(v)), v.family, x]
    if "quadratic" in mode:
        columns.append(x * x)
    if "gaia" in mode:
        columns.append(v.orbit)
    return np.column_stack(columns)

def rms(x):
    return np.sqrt(np.mean(x ** 2))

def validate():
    scores = read("validation")
    for tic, data in read("midpoints").groupby("tic"):
        a = data[data.role == "earlier"]
        h = data[data.role == "later"]
        for row in scores[scores.tic == tic].itertuples():
            def predict(v, w):
                b = np.linalg.lstsq(matrix(v, row.mode), v.mid, rcond=None)[0]
                return matrix(w, row.mode) @ b
            loo = np.concatenate([predict(a[a.sector != s], g) - g.mid for s, g in a.groupby("sector")])
            y = predict(a, h)
            err = h.mid - y
            if row.mode in ("linear", "gaia"):
                np.testing.assert_allclose(y, h[row.mode], atol=1e-6)
                print(tic, row.mode, "later RMS, s", round(rms(err), 2))
            np.testing.assert_allclose([rms(a.mid - predict(a, a)), rms(loo), rms(err), err.mean()],
                                       list(row)[3:], atol=1e-5)
        for label, g in [("joint", a), ("primary", a[a.family == 0]), ("secondary", a[a.family == 1])]:
            print(tic, label, "scale", round(np.linalg.lstsq(matrix(g, "gaia"), g.mid, rcond=None)[0][-1], 4))
        if tic == 240075581:
            # Transfer the sector fits to the reference clock used for the earlier R1842 sector table.
            p = 0.3658632883570115
            n = np.rint((h.time - 2500) / p - 0.185 - h.family / 2)
            t = 2500 + (n + 0.185 + h.family / 2) * p + h.mid / 86400
            u = (t - 0.1375863752658793) / 0.36586145760901495 - 0.4975 * h.family
            print("R1842 representative BTJD", t.round(7).tolist(), "old clock offsets, s",
                  ((u - np.rint(u)) * 0.36586145760901495 * 86400).round(1).tolist())

def delay(r, t):
    mean = 2 * np.pi * (t + (t + 12655) * 1.55052e-8 - 936.875 - r.t_periastron) / r.period
    e, w = r.eccentricity, np.deg2rad(r.arg_periastron)
    E = mean.copy()
    for _ in range(12):
        E -= (E - e*np.sin(E) - mean) / (1 - e*np.cos(E))
    return r.A_s * ((np.cos(E)-e)*np.sin(w) + np.sqrt(1-e*e)*np.sin(E)*np.cos(w))

def screen():
    rates, bins = read("rates"), read("bin-times")
    orbits = read("orbits").set_index("tic")
    controls = read("controls").set_index("tic")
    nphase = 1024
    curves = []
    for row in read("test_set").itertuples():
        v = rates[rates.tic == row.tic]
        x, y = v.Gaia.to_numpy(), v.dt4.to_numpy()
        assert len(v) == row.n
        r2, r4 = [np.corrcoef(x, z)[0, 1] for z in (v.dt2, y)]
        loo = max(np.polyfit(np.delete(x, j), np.delete(y, j), 1)[0] for j in range(row.n))
        np.testing.assert_allclose([r2, r4, loo], [row.r2, row.r4, row.max_loo_slope4])
        if len(v) < 6:
            assert row.result == "insufficient"
            continue
        assert (r2 < -.70 and r4 < -.70 and loo < 0) == (row.result == "hit")
        r = orbits.loc[row.tic]
        shifts = r.period * np.arange(nphase) / nphase
        slopes = []
        for sector in v.sector:
            z = bins.loc[(bins.tic == row.tic) & (bins.sector == sector), "btjd"].to_numpy()
            dz = z - z.mean()
            slopes.append(dz @ delay(r, z[:, None] + shifts) / (dz @ dz))
        X = np.array(slopes)
        X -= X.mean(axis=0)
        def corr(values):
            centered = values - values.mean()
            return centered @ X / (np.linalg.norm(centered) * np.linalg.norm(X, axis=0))
        c2, c4 = corr(v.dt2.to_numpy()), corr(y)
        np.testing.assert_allclose([c2[0], c4[0]], [r2, r4], atol=.005)
        cov = (y - y.mean())[:, None] * X
        valid = np.all(cov.sum(axis=0) - row.n / (row.n - 1) * cov < 0, axis=0)
        hit = (c2 < -.7) & (c4 < -.7) & valid
        np.testing.assert_allclose(hit.mean(), controls.loc[row.tic, "phase_pass_fraction"])
        curves.append(hit)
    idx = np.random.default_rng(24669726).integers(nphase, size=(len(curves), 100000))
    count = np.array(curves)[np.arange(len(curves))[:, None], idx].sum(axis=0)
    print("Mean passes", count.mean(), "draws with at least 6 passes", sum(count >= 6))

if __name__ == "__main__":
    validate()
    screen()

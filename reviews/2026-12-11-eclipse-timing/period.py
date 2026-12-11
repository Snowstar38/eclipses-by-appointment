"""Compare held-out ZTF errors at the trial period and half-period."""
import numpy as np
from scipy.optimize import minimize_scalar
from verify import read

def design(t, p, k):
    w = np.outer((t - 2459500)/p, np.arange(1, k+1))*2*np.pi
    return np.column_stack([np.ones(len(t)), np.cos(w), np.sin(w)])

def fit(df, start, k):
    y = df.m.to_numpy()
    def model(p):
        x = design(df.hjd.to_numpy(), p, k)
        c = np.linalg.lstsq(x, y, rcond=None)[0]
        for _ in range(3):
            w = np.sqrt(np.minimum(1, .04/(1e-9 + abs(y - x@c))))
            c = np.linalg.lstsq(x*w[:, None], y*w, rcond=None)[0]
        return np.mean(np.minimum(abs(y - x@c), .1)**2), c
    p = minimize_scalar(lambda p: model(p)[0], bounds=(start*.999, start*1.001), method="bounded").x
    return p, model(p)[1]

if __name__ == "__main__":
    data = read("ztf-relative")
    trial = 33.322867
    print("Joint period (d)", fit(data, trial, 8)[0])
    for band, b in data.groupby("filtercode"):
        for era, m in [("early", b.hjd < 2459500), ("late", b.hjd >= 2459500)]:
            errors = []
            for factor, k in [(1, 8), (.5, 4)]:
                p, c = fit(b[~m], trial*factor, k)
                y = design(b[m].hjd.to_numpy(), p, k) @ c
                errors.append(np.mean(abs(b[m].m - y)))
            print(band, era, "MAE (mag), full and half", np.round(errors, 5))

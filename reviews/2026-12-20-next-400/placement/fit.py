"""Gaia G-based light budgets and registered two-source difference-image tests."""
from shared import rows as read_rows,write,imgset
targets=read_rows('targets.csv')
imgs=imgset()
assert len(imgs)==len(targets) and set(imgs)=={x["tic"] for x in targets}
def diff(t):
    return imgs[t]["sectors"]

import json, csv
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from astropy.wcs import WCS
from astropy.io.fits import Header
from functools import lru_cache


def unit(ra, de):
    a, d = np.radians([ra, de])
    return np.column_stack((np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)))



def gather():
    rows=read_rows("gaia.csv")
    vec = unit(*np.array([[float(x["ra"]), float(x["dec"])] for x in rows]).T)
    k = cKDTree(vec)
    for x in targets:
        c = unit(float(x["ra_deg"]), float(x["dec_deg"]))[0]
        ix = k.query_ball_point(c, 2 * np.sin(np.radians(60 / 3600) / 2))
        if not ix:
            raise RuntimeError("Missing Gaia field " + x["tic"])
        near = sorted(
            [
                dict(z, dist_arcsec=round(np.linalg.norm(c - vec[i]) * 206264.806, 4))
                for i in ix
                for z in (rows[i],)
            ],
            key=lambda z: z["dist_arcsec"],
        )

        t=next(a for a in near if a["source_id"]==x["gaia_dr3"])
        assert t["phot_g_mean_mag"]
        near.remove(t)
        d = float(x["depth_ppt"] or x["trial_depth_ppt"]) / 1000
        ap = [
            s["ap_depth_ppt"]
            for s in diff(x["tic"])
            if s.get("ap_depth_ppt")
            and s.get("ap_edepth_ppt")
            and s["ap_depth_ppt"] >= 5 * s["ap_edepth_ppt"]
        ]
        d_test = min(d, np.median(ap) / 1000) if ap else d
        a = []
        for r in [t] + near:
            g = float(r["phot_g_mean_mag"] or 99.0)
            rel = 10 ** (-0.4 * (g - float(t["phot_g_mean_mag"])))
            need = d * (1 + 1 / rel)
            a.append(
                dict(
                    tic=x["tic"],
                    **r,
                    relative_g=rel,
                    required_fraction=need if g < 99 else "",
                    capable=(need <= 1),
                    test_depth_ppt=round(1000 * d_test, 3),
                    test=(d_test * (1 + 1 / rel) <= 2 or g >= 99),
                )
            )
        yield x, a


W = json.load(open("wcs.json"))


@lru_cache(maxsize=None)
def projection(key):
    w = W[key]
    h = Header(
        dict(
            {k: v for k, v in w.items() if np.isfinite(v)},
            CTYPE1="RA---TAN-SIP",
            CTYPE2="DEC--TAN-SIP",
            NAXIS=2,
            NAXIS1=2136,
            NAXIS2=2078,
        )
    )
    return WCS(h, relax=True)


def pos(s, a):
    key = f"{s['sector']}-{s['cam']}-{s['ccd']}"
    if key not in W or "CRVAL1" not in W[key]:
        return None
    dt = (W[key]["TSTART"] + 2457000 - 2457389.0) / 365.25
    ra, de, pr, pd = np.array(
        [[float(r[k] or 0) for k in ["ra", "dec", "pmra", "pmdec"]] for r in a]
    ).T
    xy = projection(key).all_world2pix(
        np.column_stack([ra + pr * dt / (3.6e6 * np.cos(np.radians(de))), de + pd * dt / 3.6e6]), 0
    )
    return xy - [s["col0"], s["row0"]]


def prf(q, xy, p):
    dx, dy = ((q[None, :, :] - xy[:, None, :]) / p[:2]).transpose(2, 0, 1)
    rho = p[2]
    return np.exp(-0.5 * (dx**2 + dy**2 - 2 * rho * dx * dy) / (1 - rho * rho))


def sector(s, a):
    xy = pos(s, a)
    if xy is None:
        return None
    tic = a[0]["tic"]
    yy, xx = np.mgrid[:11, :11]
    q = np.column_stack([xx.ravel(), yy.ravel()])
    m = np.linalg.norm(q - xy[0], axis=1) < 3.6
    direct = np.array(s["direct"], float).ravel()
    z = np.array(s["diff"], float).ravel()
    m &= np.isfinite(direct) & np.isfinite(z)
    if m.sum() < 18:
        return None
    q, direct, z = q[m], direct[m], z[m]
    rel = np.array([r["relative_g"] for r in a])
    # Use stars contributing >=1% of target flux at equal throughput.
    use = rel >= 0.01

    def residual(p):
        model = rel[use] @ prf(q, xy[use] + p[:2], p[2:5])
        return (p[5] * model + p[6]) - direct

    start = np.clip(np.array(s.get("direct_fit")[:2]) - xy[0], -0.65, 0.65)
    peak = np.max(direct)
    if peak <= 0:
        return None
    fit = least_squares(
        residual,
        [*start, 0.75, 0.75, 0, peak / max(rel), np.median(direct)],
        bounds=(
            [-1.5, -1.5, 0.35, 0.35, -0.7, 0, -np.inf],
            [1.5, 1.5, 1.5, 1.5, 0.7, np.inf, np.inf],
        ),
        max_nfev=100,
    )
    # Registration must be plausible. For confused fields, use the WCS
    # with the independently measured difference-spot width.
    quality = np.sqrt(np.mean(fit.fun**2)) / peak
    accept = (
        fit.success
        and quality < 0.12
        and all(0.4 < v < 1.3 for v in fit.x[2:4])
        and abs(fit.x[4]) < 0.65
        and (
            np.linalg.norm(fit.x[:2]) < 0.22
            or (quality < 0.04 and np.linalg.norm(fit.x[:2]) < 1.25 and max(rel) == 1)
        )
    )
    shape = fit.x[2:5] if accept else [np.clip(s["diff_fit"][3], 0.5, 1.0)] * 2 + [0]
    shifted = xy + fit.x[:2] if accept else xy
    f = np.array(s["diff_fit"][:2])
    offset = np.linalg.norm(f - shifted, axis=1) * 21
    raw = np.linalg.norm(f - xy, axis=1) * 21
    check = np.array([r["test"] for r in a])
    check[0] = True
    A = prf(q, shifted[check], shape)
    t = A[0] - A[0].mean()
    zz = z - z.mean()

    def coss(v):
        return float(v @ zz / max(1e-13, np.linalg.norm(v) * np.linalg.norm(zz)))

    cos_t = coss(t)
    test = []
    for i, b in zip(np.flatnonzero(check)[1:], A[1:]):
        b = b - b.mean()
        amp_t, amp_n = np.linalg.lstsq(np.stack((t, b), axis=1), zz, rcond=None)[0]
        frac = max(amp_t, 0) / max(1.0e-12, max(amp_t, 0) + max(amp_n, 0))
        test.append(
            dict(
                tic=tic,
                sector=s["sector"],
                source_id=a[i]["source_id"],
                sep_arcsec=round(float(np.linalg.norm(xy[i] - xy[0]) * 21), 2),
                reg_to_rival=round(offset[i], 2),
                reg_to_target=round(offset[0], 2),
                target_share=round(frac, 3),
                cosine_target=round(cos_t, 3),
                cosine_rival=round(coss(b), 3),
            )
        )
    d = dict(
        tic=tic,
        sector=s["sector"],
        reference="scene" if accept else "wcs",
        signal_noise=round(s["diff_peak_snr"], 2),
        target_wcs_offset=round(raw[0], 2),
        diff_x=round(f[0],5),diff_y=round(f[1],5),
        target_x=round(shifted[0,0],5),target_y=round(shifted[0,1],5),
        ap_depth_ppt=round(s["ap_depth_ppt"],4) if s.get("ap_depth_ppt") is not None else "",
        ap_error_ppt=round(s["ap_edepth_ppt"],4) if s.get("ap_edepth_ppt") is not None else "",
        n_events=s["n_events_imaged"],
        peak_global=s["diff_peak_xy"]==s["diff_peak_all_xy"],
        shift_arcsec=round(np.linalg.norm(fit.x[:2]) * 21, 2),
        target_reg_offset=round(offset[0], 2),
        formal_error=round(s.get("offset_err_arcsec") or 0, 2),
        reg_rms_peak=round(quality, 4),
        cosine_target=round(cos_t, 3),
        min_target_share=min((r["target_share"] for r in test), default=""),
        max_cosine_rival=max((r["cosine_rival"] for r in test), default=""),
    )
    return d, test


if __name__ == "__main__":
    scenes = list(gather())
    assert len(scenes) == len(targets)
    print("fields", len(scenes))
    write("field-members.csv", [z for x, a in scenes for z in a])
    sec = []
    pairs = []
    for x, a in scenes:
        for s in diff(x["tic"]):
            if (
                s.get("diff_fit")
                and s.get("direct_fit")
                and s.get("diff")
                and s.get("n_events_imaged")
                and s.get("diff_peak_snr", 0) >= 5
            ):
                res = sector(s, a)
                if res is None:print('No fit',x['tic'],s['sector'])
                if res:
                    d, tests = res
                    sec.append(d)
                    pairs += tests
    print("usable sectors", len(sec), "two-source fits", len(pairs))
    write("sectors.csv", sec)
    write("rivals.csv", pairs)

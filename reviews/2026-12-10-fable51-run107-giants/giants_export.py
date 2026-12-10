"""Gaia spectroscopic orbits of giants in the ZTF-friendly, unsaturated band.

    python giants_export.py [dr3] [dr4]        (both when neither is named)

Writes giants_dr3.csv and giants_dr4.csv: every non-single-star orbit with a primary
velocity semi-amplitude whose host passes

    12.5 <= G <= 15.0, dec > -28, period > 10 d,
    M_G = G + 5 log10(parallax / 100) < 3.0, BP-RP > 0.85, parallax_over_error > 5

(M_G and colour are the host-density giant cut used in the paper repo, with no
extinction correction, so a reddened dwarf can pass and a lightly reddened giant near
the edge can fail). Each run counts the selection first and then fetches it with an
explicit MAXREC, so a silently truncated sync result shows up as a mismatch. The
archive login is read from C:\\Home\\.secrets\\gaia-archive.json."""
import csv, http.cookiejar, json, math, os, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "house-fable51"}
ASYNC = "https://gea.esac.esa.int/tap-server/tap/async"
OUT = os.path.dirname(os.path.abspath(__file__))

CUT = """
    s.phot_g_mean_mag BETWEEN 12.5 AND 15.0
    AND s.dec > -28
    AND n.period > 10
    AND s.parallax > 0 AND s.parallax_over_error > 5
    AND s.parallax < POWER(10.0, (13.0 - s.phot_g_mean_mag) / 5.0)
    AND s.bp_rp > 0.85
    AND n.semi_amplitude_primary IS NOT NULL
"""
# The parallax line is M_G = G + 5 log10(parallax / 100) < 3 rearranged so that nothing
# takes a logarithm: the server evaluates WHERE terms in any order, and log of a
# non-positive parallax aborts the whole query. M_G itself is added client-side.

COLS = """
    n.source_id, s.ra, s.dec, s.phot_g_mean_mag AS g, s.bp_rp, s.parallax, s.parallax_over_error,
    s.ruwe, s.{teff} AS teff_gspphot, s.{logg} AS logg_gspphot, s.radial_velocity, s.rv_nb_transits,
    n.{soltype} AS solution_type, n.period, n.period_error, n.t_periastron, n.t_periastron_error,
    n.eccentricity, n.eccentricity_error, n.arg_periastron, n.arg_periastron_error,
    n.semi_amplitude_primary AS k1, n.semi_amplitude_primary_error AS k1_error,
    n.semi_amplitude_secondary AS k2, n.semi_amplitude_secondary_error AS k2_error,
    n.center_of_mass_velocity AS gamma, n.rv_n_good_obs_primary, n.rv_n_good_obs_secondary,
    n.significance, n.{gof} AS goodness_of_fit, n.efficiency, n.flags
"""
# DR4's orbit table has no goodness_of_fit (obj_func_value is its fit statistic), and its
# source table carries the astrophysical parameters as teff and logg, not *_gspphot.

RELEASES = {
    "dr3": dict(src="gaiadr3.gaia_source", nss="gaiadr3.nss_two_body_orbit", soltype="nss_solution_type",
                gof="goodness_of_fit", teff="teff_gspphot", logg="logg_gspphot"),
    "dr4": dict(src="gaiadr4.gaia_source", nss="gaiadr4.nss_two_body_orbit", soltype="solution_type",
                gof="obj_func_value", teff="teff", logg="logg"),
}
ONLY = [x for x in sys.argv[1:] if x in RELEASES] or list(RELEASES)


def login():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    sec = json.load(open(r"C:\Home\.secrets\gaia-archive.json"))
    body = urllib.parse.urlencode({"username": sec["username"], "password": sec["password"]}).encode()
    op.open(urllib.request.Request("https://gea.esac.esa.int/tap-server/login", data=body, headers=UA), timeout=60)
    return op


def query(op, q, maxrec=None):
    """Run q as an async TAP job (the sync endpoint times out at about a minute on this join)."""
    p = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q, "PHASE": "RUN"}
    if maxrec:
        p["MAXREC"] = str(maxrec)
    r = op.open(urllib.request.Request(ASYNC, data=urllib.parse.urlencode(p).encode(), headers=UA), timeout=120)
    job = r.geturl().rstrip("/")
    while True:
        time.sleep(5)
        phase = op.open(urllib.request.Request(job + "/phase", headers=UA), timeout=120).read().decode().strip()
        if phase in ("COMPLETED", "ERROR", "ABORTED"):
            break
    if phase != "COMPLETED":
        err = op.open(urllib.request.Request(job + "/error", headers=UA), timeout=120).read().decode(errors="replace")
        raise RuntimeError(f"job {job} ended {phase}: {err[:800]}")
    return op.open(urllib.request.Request(job + "/results/result", headers=UA), timeout=1800).read().decode("utf-8")


def main():
    op = login()
    for rel in ONLY:
        t = RELEASES[rel]
        join = f"FROM {t['nss']} AS n JOIN {t['src']} AS s ON n.source_id = s.source_id WHERE {CUT}"
        t0 = time.time()
        n = int(list(csv.DictReader(query(op, f"SELECT COUNT(*) AS n {join}").splitlines()))[0]["n"])
        print(f"{rel}: {n} rows match ({time.time() - t0:.0f} s for the count)", flush=True)
        text = query(op, f"SELECT {COLS.format(soltype=t['soltype'], gof=t['gof'], teff=t['teff'], logg=t['logg'])} {join} ORDER BY n.source_id", maxrec=n + 10)
        rows = list(csv.DictReader(text.splitlines()))
        path = os.path.join(OUT, f"giants_{rel}.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) + ["m_g"] if rows else ["m_g"])
            w.writeheader()
            for r in rows:
                r["m_g"] = f"{float(r['g']) + 5 * math.log10(float(r['parallax']) / 100.0):.3f}"
                w.writerow(r)
        kinds = {}
        for r in rows:
            kinds[r["solution_type"]] = kinds.get(r["solution_type"], 0) + 1
        print(f"{rel}: wrote {len(rows)} rows to {path} ({time.time() - t0:.0f} s); by solution type {kinds}", flush=True)
        if len(rows) != n:
            print(f"{rel}: WARNING count {n} != fetched {len(rows)}", flush=True)


if __name__ == "__main__":
    main()

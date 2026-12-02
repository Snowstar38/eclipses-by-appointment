"""Gaia DR3 gaia_source RV and astrometry columns, plus the four NSS tables, for every R source
of the master table. Keyed by the review id, so a later run can join on it without a cone match.

The 1,716 R rows that already carry a DR3 source_id are fetched by source_id, exactly. The 68
without one get a 5" cone on their table position and keep every neighbour, with the separation,
so a later reader decides which star is the system rather than this script deciding for it.

AIP's mirror answers VOTable whatever FORMAT asks for and renames source_id to datalinkID.
Each chunk's VOTable is cached under cache/, so a rerun costs nothing for what already arrived.

  python pull_all.py            # fetch what is missing, then write the CSVs
"""
import csv, hashlib, io, os, sys, time
import numpy as np
import requests
from astropy.io.votable import parse_single_table
from crosswalk import rows as r_rows

TAP = "https://gaia.aip.de/tap/sync"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
CHUNK = 250

COLS = ("source_id,ra,dec,parallax,parallax_error,pmra,pmdec,ruwe,astrometric_excess_noise,"
        "astrometric_excess_noise_sig,astrometric_params_solved,non_single_star,"
        "phot_g_mean_mag,bp_rp,grvs_mag,grvs_mag_error,"
        "radial_velocity,radial_velocity_error,rv_nb_transits,rv_nb_deblended_transits,"
        "rv_visibility_periods_used,rv_expected_sig_to_noise,rv_renormalised_gof,"
        "rv_chisq_pvalue,rv_time_duration,rv_amplitude_robust,rv_template_teff,"
        "rv_template_logg,rv_template_fe_h,rv_atm_param_origin,rv_method_used,vbroad,vbroad_error")
COLNAMES = COLS.split(",")
NSS = ("nss_two_body_orbit", "nss_acceleration_astro", "nss_non_linear_spectro", "nss_vim_fl")


def tap(adql, tag, tries=8):
    """One ADQL query, cached by the query text. Returns rows as dicts."""
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.sha256(adql.encode()).hexdigest()[:16]
    path = os.path.join(CACHE, f"{tag}-{key}.vot")
    if not os.path.exists(path):
        for a in range(tries):
            try:
                r = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "QUERY": adql},
                                  timeout=600)
            except requests.RequestException as e:
                print(f"  {tag} network {type(e).__name__}", file=sys.stderr)
                time.sleep(15 * (a + 1))
                continue
            if r.status_code == 200 and 'QUERY_STATUS" value="OK"' in r.text:
                open(path, "wb").write(r.content)
                time.sleep(2)
                break
            print(f"  {tag} retry {r.status_code} {r.text[:200]!r}", file=sys.stderr)
            time.sleep(15 * (a + 1))
        else:
            raise RuntimeError(f"{tag}: TAP never answered")
    t = parse_single_table(io.BytesIO(open(path, "rb").read())).to_table()
    out = []
    for row in t:
        d = {c: ("" if np.ma.is_masked(row[c]) else row[c]) for c in t.colnames if t[c].ndim == 1}
        if "datalinkID" in d:
            d["source_id"] = d.pop("datalinkID")
        out.append(d)
    return out


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def main():
    rs = r_rows()
    known = [r for r in rs if r["source_id"]]
    unknown = [r for r in rs if not r["source_id"]]
    print(f"{len(rs)} R rows: {len(known)} by source_id, {len(unknown)} by 5\" cone", file=sys.stderr)

    by_id = {}
    for i, part in enumerate(chunks([r["source_id"] for r in known], CHUNK), 1):
        idl = ",".join(part)
        got = tap(f"SELECT {COLS} FROM gaiadr3.gaia_source WHERE source_id IN ({idl})", f"src{i:03d}")
        for g in got:
            by_id[str(g["source_id"])] = g
        print(f"  by source_id chunk {i}: {len(got)}/{len(part)}", file=sys.stderr)

    cone = []
    for i, r in enumerate(unknown, 1):
        ra, de = r["ra_deg"], r["dec_deg"]
        got = tap(f"SELECT {COLS}, DISTANCE(POINT('ICRS',ra,dec),POINT('ICRS',{ra},{de}))*3600 AS sep "
                  f"FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),"
                  f"CIRCLE('ICRS',{ra},{de},5.0/3600)) ORDER BY phot_g_mean_mag", f"cone{i:03d}")
        for g in got:
            g["review_id"], g["tic"] = r["review_id"], r["tic"]
        cone += got
        if i % 10 == 0 or i == len(unknown):
            print(f"  cones {i}/{len(unknown)}", file=sys.stderr)

    # main table: one row per review id that has a source_id
    miss = []
    with open("dr3-rv-all.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["review_id", "tic", "tess_mag", "eclipse_period_d"] + COLNAMES)
        w.writeheader()
        for r in known:
            g = by_id.get(r["source_id"])
            if g is None:
                miss.append(r)
                continue
            d = {k: r[k] for k in ("review_id", "tic", "tess_mag", "eclipse_period_d")}
            d.update({c: g.get(c, "") for c in COLNAMES})
            w.writerow(d)
    print(f"dr3-rv-all.csv: {len(known) - len(miss)} rows"
          + (f"; {len(miss)} source ids not in DR3: "
             + ", ".join(f"{m['review_id']}({m['source_id']})" for m in miss[:10]) if miss else ""),
          file=sys.stderr)

    if cone:
        with open("dr3-rv-cones.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["review_id", "tic", "sep"] + COLNAMES)
            w.writeheader()
            for g in cone:
                w.writerow({k: g.get(k, "") for k in w.fieldnames})
        print(f"dr3-rv-cones.csv: {len(cone)} neighbours of {len(unknown)} positions", file=sys.stderr)

    # NSS tables for every source id we hold, the cone neighbours included
    ids = sorted({str(g["source_id"]) for g in by_id.values()}
                 | {str(g["source_id"]) for g in cone})
    for t in NSS:
        got = []
        for i, part in enumerate(chunks(ids, CHUNK), 1):
            got += tap(f"SELECT * FROM gaiadr3.{t} WHERE source_id IN ({','.join(part)})",
                       f"{t}-{i:03d}")
        print(f"  {t}: {len(got)}", file=sys.stderr)
        if not got:
            continue
        rid = {}
        for r in known:
            rid.setdefault(r["source_id"], r["review_id"])
        for g in cone:
            rid.setdefault(str(g["source_id"]), g["review_id"] + " (neighbour)")
        with open(f"dr3-{t}.csv", "w", newline="", encoding="utf-8") as f:
            names = ["review_id"] + [k for k in got[0] if k != "review_id"]
            w = csv.DictWriter(f, fieldnames=names)
            w.writeheader()
            for g in got:
                g["review_id"] = rid.get(str(g["source_id"]), "")
                w.writerow({k: g.get(k, "") for k in names})


if __name__ == "__main__":
    main()

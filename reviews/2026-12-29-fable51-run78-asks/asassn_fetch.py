"""Download ASAS-SN Sky Patrol V3 light curves for the run 78 stars into the house cache.
    python asassn_fetch.py [labels...]
Reads stars.csv; for each star a 30-arcsec cone (cached as cones/<tic>.json) and the light
curve of the nearest V3 source within 3 arcsec, else the one filed under the Gaia DR3 id.
Uses the cone/light-curve helpers of made/duet-dec8-asks/asassn_probables.py, so the files
land in sky/data/fable51-asassn-probables/ and later folds read them from there.
"""
import csv, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "duet-dec8-asks"))
import asassn_probables as ap
want = set(sys.argv[1:])
os.makedirs(os.path.join(ap.CACHE, "cones"), exist_ok=True)
for s in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stars.csv"))):
    if want and s["label"] not in want:
        continue
    ra, dec = float(s["ra"]), float(s["dec"])
    rows = ap.get_cone(s["tic"], ra, dec)
    near = []
    for r in rows:
        try:
            d = ((float(r["ra_deg"]) - ra) * 3600 * __import__("math").cos(dec * 3.14159 / 180)) ** 2 + ((float(r["dec_deg"]) - dec) * 3600) ** 2
            near.append((d ** 0.5, r))
        except (KeyError, ValueError):
            continue
    near.sort(key=lambda x: x[0])
    print(s["label"], "cone:", [(round(d, 1), r.get("asas_sn_id") or r.get("id"), r.get("gaia_id") or r.get("gaia_dr3_id")) for d, r in near[:4]], flush=True)
    if near and near[0][0] < 3:
        sid = near[0][1].get("asas_sn_id") or near[0][1].get("id")
        lc = ap.get_lc(star_id=sid)
    else:
        lc = ap.get_lc(gaia_dr3=int(s["gaia_dr3"]))
    print("  bands:", {b: len(v[0]) for b, v in lc.items()}, flush=True)

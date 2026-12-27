"""Gaia rows for the 401 (ids are DR4's): DR3 ids from dr3_neighbourhood, source rows, and both releases' variability tables, to raw_gaia.json."""
import json, os
from common import *
S = [t["source_id"] for t in targets()]; IN = ",".join(S)
fn = HERE + "raw_gaia.json"; raw = json.load(open(fn)) if os.path.exists(fn) else {}
def get(name, q):
    if name in raw and isinstance(raw[name], list): return raw[name]
    try: raw[name] = tap(ESA, q, tries=80, wait=12)
    except Exception as e: raw[name] = "ERROR " + str(e)[-700:]
    json.dump(raw, open(fn, "w")); print(name, len(raw[name]) if isinstance(raw[name], list) else raw[name], flush=True); return raw[name]
n = get("map", f"SELECT dr3_source_id, source_id, angular_distance, magnitude_difference, probable_match FROM gaiadr4.dr3_neighbourhood WHERE source_id IN ({IN})")
I3 = ",".join(sorted(set(S) | ({r["dr3_source_id"] for r in n} if isinstance(n, list) else set())))
get("src3", f"SELECT source_id, ra, dec, phot_g_mean_mag, bp_rp, phot_variable_flag FROM gaiadr3.gaia_source WHERE source_id IN ({I3})")
get("cl3", f"SELECT source_id, classifier_name, best_class_name, best_class_score FROM gaiadr3.vari_classifier_result WHERE source_id IN ({I3})")
get("eb3", f"SELECT source_id, frequency, model_type FROM gaiadr3.vari_eclipsing_binary WHERE source_id IN ({I3})")
get("cl4", f"SELECT source_id, classifier_name, classifier_best_class_name, classifier_best_class_prob FROM gaiadr4.vari_classifier_result WHERE source_id IN ({IN})")
get("eb4", f"SELECT source_id, frequency, model_type FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN ({IN})")
get("src4", f"SELECT source_id, ra, dec, phot_g_mean_mag, bp_rp FROM gaiadr4.gaia_source WHERE source_id IN ({IN})")
get("var4", f"SELECT source_id FROM gaiadr4.vari_summary WHERE source_id IN ({IN})")
get("nss4", f"SELECT source_id, solution_type, period FROM gaiadr4.nss_two_body_orbit WHERE source_id IN ({IN})")
get("nss3", f"SELECT source_id, nss_solution_type, period FROM gaiadr3.nss_two_body_orbit WHERE source_id IN ({I3})")

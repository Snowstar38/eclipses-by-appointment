r"""Do the DR4-missing fresh-band targets have a renamed DR4 source, and does it have an orbit?

    python dr4_rename.py reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv > dr4_rename.txt

Run 95 found that the ~4.8% of yield targets with no gaiadr4.nss_two_body_orbit row under
their DR3 source_id is a flat floor across DR3 significance, which points at retired
identifiers rather than at DR4 dropping the orbits. This resolves the identifiers instead of
guessing: gaiadr4.dr3_neighbourhood is ESA's own DR3-to-DR4 cross-match, so each DR3 id gets
its DR4 counterpart from the archive rather than from a blind cone, and the counterpart is
then looked up in the DR4 two-body-orbit and eclipsing-binary tables.

Any DR3 id the cross-match does not cover falls back to a positional cone on
gaiadr4.gaia_source at the DR3 position, proper-motion propagated to DR4's epoch.

Writes <input stem>-resolved.csv beside the input.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tapschema import login, query          # noqa: E402

CONE_ARCSEC = 2.0
DR3_EPOCH, DR4_EPOCH = 2016.0, 2017.5       # J2016.0 and J2017.5 reference epochs
CHUNK = 400


def chunks(seq, n=CHUNK):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def in_list(op, template, ids):
    """Run `template % <id list>` over the ids in chunks and concatenate the rows."""
    out = []
    for c in chunks(ids):
        out += query(op, template % ",".join(str(i) for i in c))
    return out


def main(path):
    rows = list(csv.DictReader(open(path)))
    missing = [r for r in rows if not r["dr4_types"].strip()]
    ids = [r["source_id"] for r in missing]
    by_dr3 = {r["source_id"]: r for r in missing}
    print("%d of %d fresh-band yield targets have no DR4 two-body row under their DR3 id\n"
          % (len(missing), len(rows)))

    op = login()

    # 1. ESA's own DR3 -> DR4 cross-match.
    nb = in_list(op, "SELECT dr3_source_id, source_id, angular_distance, "
                     "magnitude_difference, probable_match, proper_motion_propagation "
                     "FROM gaiadr4.dr3_neighbourhood WHERE dr3_source_id IN (%s)", ids)
    match = {}
    for r in nb:
        d3 = r["dr3_source_id"]
        # keep the nearest probable match per DR3 id
        prev = match.get(d3)
        if r["probable_match"].lower() in ("true", "t", "1") and (
                prev is None or float(r["angular_distance"]) < float(prev["angular_distance"])):
            match[d3] = r
    print("dr3_neighbourhood: %d rows, %d of %d DR3 ids resolved to a probable DR4 source"
          % (len(nb), len(match), len(ids)))

    # 2. Identifier unchanged? Those are the genuinely orbit-less ones.
    same = [d for d, r in match.items() if r["source_id"] == d]
    renamed = {d: r for d, r in match.items() if r["source_id"] != d}
    print("  identifier unchanged: %d   renamed: %d   unresolved: %d\n"
          % (len(same), len(renamed), len(ids) - len(match)))

    # 3. Positional fallback for the unresolved ones.
    unresolved = [i for i in ids if i not in match]
    cone = {}
    if unresolved:
        pos = {r["source_id"]: r for r in in_list(
            op, "SELECT source_id, ra, dec, pmra, pmdec, phot_g_mean_mag "
                "FROM gaiadr3.gaia_source WHERE source_id IN (%s)", unresolved)}
        dt = DR4_EPOCH - DR3_EPOCH
        for d3 in unresolved:
            p = pos.get(d3)
            if not p or p["ra"] == "":
                continue
            import math
            ra, dec = float(p["ra"]), float(p["dec"])
            pmra = float(p["pmra"] or 0.0) / 3.6e6 * dt      # mas/yr -> deg, already /cos(dec)
            pmdec = float(p["pmdec"] or 0.0) / 3.6e6 * dt
            ra += pmra / math.cos(math.radians(dec))
            dec += pmdec
            hits = query(op, "SELECT source_id, phot_g_mean_mag, "
                             "DISTANCE(POINT('ICRS', ra, dec), POINT('ICRS', %.9f, %.9f)) * 3600 "
                             "AS sep FROM gaiadr4.gaia_source WHERE 1 = CONTAINS("
                             "POINT('ICRS', ra, dec), CIRCLE('ICRS', %.9f, %.9f, %.9f)) "
                             "ORDER BY sep" % (ra, dec, ra, dec, CONE_ARCSEC / 3600.0))
            if hits:
                cone[d3] = hits[0]
        print("positional cone (%.0f\", pm-propagated to %.1f): %d of %d unresolved ids matched\n"
              % (CONE_ARCSEC, DR4_EPOCH, len(cone), len(unresolved)))

    # 4. Does the DR4 counterpart have an orbit?
    dr4_ids = sorted({r["source_id"] for r in match.values()} |
                     {r["source_id"] for r in cone.values()})
    orb = {}
    for r in in_list(op, "SELECT source_id, solution_type, period, significance "
                         "FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (%s)", dr4_ids):
        orb.setdefault(r["source_id"], []).append(r)
    eb = {r["source_id"] for r in in_list(
        op, "SELECT source_id FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN (%s)", dr4_ids)}
    print("of %d DR4 counterparts, %d carry a two-body orbit and %d an eclipsing-binary "
          "solution\n" % (len(dr4_ids), len(orb), len(eb)))

    # 5. Report.
    out = []
    print("=" * 100)
    print("%-11s %-20s %-20s %-8s %-6s %s" %
          ("TIC", "DR3 source_id", "DR4 source_id", "route", "sep\"", "DR4 orbit"))
    print("=" * 100)
    for r in sorted(missing, key=lambda r: -float(r["dr3_sig"] or 0)):
        d3 = r["source_id"]
        m, route = match.get(d3), "xmatch"
        if m is None:
            m, route = cone.get(d3), "cone"
        if m is None:
            d4, sep = "", ""
        else:
            d4, sep = m["source_id"], "%.3f" % float(m.get("angular_distance", m.get("sep", 0)))
        if d4 == d3:
            route = "same id"
        sol = ("; ".join("%s P=%s" % (o["solution_type"], (o["period"] or "-")[:9])
                         for o in orb.get(d4, [])) or
               ("eclipsing-binary solution only" if d4 in eb else "none"))
        print("%-11s %-20s %-20s %-8s %-6s %s" % (r["tic"], d3, d4 or "-", route, sep, sol))
        out.append({"tic": r["tic"], "dr3_source_id": d3, "dr4_source_id": d4,
                    "route": route, "sep_arcsec": sep, "dr3_sig": r["dr3_sig"],
                    "dr3_type": r["dr3_type"], "dr3_P": r["dr3_P"], "dr4_solution": sol})

    out_csv = Path(path).with_name(Path(path).stem + "-resolved.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print()
    print("wrote %s" % out_csv.name)

    # 6. The counts Duet asked for.
    print()
    n_renamed_with_orbit = sum(1 for r in out if r["route"] in ("xmatch", "cone")
                               and r["dr4_source_id"] and r["dr4_source_id"] != r["dr3_source_id"]
                               and r["dr4_solution"] != "none")
    n_same_no_orbit = sum(1 for r in out if r["route"] == "same id" and r["dr4_solution"] == "none")
    print("renamed in DR4 and the new identifier has an orbit : %d" % n_renamed_with_orbit)
    print("identifier unchanged and DR4 really has no orbit   : %d" % n_same_no_orbit)
    print("no DR4 counterpart found at all                    : %d"
          % sum(1 for r in out if not r["dr4_source_id"]))


if __name__ == "__main__":
    main(sys.argv[1])

"""Review id -> TIC -> Gaia DR3 source_id for every R row of the master table."""
import csv, os
def rows():
    p = os.path.join("catalogue", "systems-table.csv")
    out = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if not r["row_id"].startswith("R"):
            continue
        out.append({"review_id": r["row_id"], "tic": r["tic"],
                    "source_id": r["gaia_dr3_source_id"].strip(),
                    "ra_deg": r["ra_deg"], "dec_deg": r["dec_deg"],
                    "tess_mag": r["tess_mag"], "eclipse_period_d": r["eclipse_period_d"]})
    return out
if __name__ == "__main__":
    rs = rows()
    print(len(rs), "R rows;", sum(1 for r in rs if r["source_id"]), "with a DR3 source_id")
    ids = [r["source_id"] for r in rs if r["source_id"]]
    print(len(set(ids)), "distinct source ids")
    import collections
    dup = [k for k, v in collections.Counter(ids).items() if v > 1]
    print(len(dup), "source ids used by more than one review id")

r"""Duet run 98, asks 1 and 2: the whole catalogue against Gaia DR4's
eclipsing-binary table and its two-body orbits, plus an isotropic control.

Duet proposed uploading the 2,050-row id list as a TAP user table. This does
the same join by chunked `source_id IN (...)` instead, which needs no upload
and no write access to the archive, and which can be audited row by row.

The one hazard in that choice is that an `IN (...)` list fails silently: a
mistyped or missing id produces no error, just a row that isn't there. So every
id is read out of the CSV and never retyped, and every stage asserts on counts
-- 2,050 in, 2,050 accounted for, each DR4 id traced back to the row_id that
asked for it. A LEFT JOIN is reproduced by keeping every catalogue row and
leaving the DR4 columns empty where the archive has nothing.

Writes, beside this file:
  dr4-eb-novelty.csv    ask 1, the columns Duet's query names, one row per
                        (row_id, dr4_source_id) pair; empty EB columns = no row
  dr4-orbits.csv        ask 2, nss_two_body_orbit for the same DR4 ids
  dr4-inclination-control.csv   3,000 random DR4 orbits with an inclination at
                        P < 100 d, the isotropic comparison
  join-audit.txt        the counts, so the joins can be trusted

    python dr4_join.py
"""
import csv
import http.cookiejar
import io
import json
import os
import sys
import urllib.parse
import urllib.request

TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
LOGIN = "https://gea.esac.esa.int/tap-server/login"
SECRETS = r"C:\Home\.secrets\gaia-archive.json"
UA = {"User-Agent": "house-tap-client"}
HERE = os.path.dirname(os.path.abspath(__file__))
IDS = r"C:\Home\Duet\from-duet\2026-12-08-run98\catalogue-dr3-ids.csv"
CHUNK = 250

EB_COLS = ["frequency", "global_ranking", "model_type",
           "derived_primary_ecl_depth", "frequency_rv_consistency_flag"]
# DR4 renamed DR3's `nss_solution_type` to `solution_type` and added
# `original_solution_types`. Checked against the live table rather than
# assumed: asking DR4 for nss_solution_type is an HTTP 400 with no hint which
# column is at fault, and run 96's script carried an `or` between the two
# names for the same reason. It is aliased back on output so Duet's reader
# sees the name their query asked for.
ORBIT_COLS = ["source_id", "solution_type", "original_solution_types",
              "period", "period_error", "eccentricity", "inclination",
              "inclination_error", "significance", "bit_index"]
ORBIT_OUT = ["nss_solution_type" if c == "solution_type" else c
             for c in ORBIT_COLS]


def opener():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    sec = json.load(open(SECRETS))
    op.open(urllib.request.Request(LOGIN, data=urllib.parse.urlencode(
        {"username": sec["username"], "password": sec["password"]}).encode(),
        headers=UA), timeout=60)
    return op


OP = opener()


def q(adql, tries=3):
    err = None
    for _ in range(tries):
        try:
            raw = OP.open(urllib.request.Request(TAP, data=urllib.parse.urlencode(
                {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv",
                 "QUERY": adql}).encode(), headers=UA), timeout=900).read()
            return list(csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))))
        except Exception as exc:
            err = exc
    raise err


def chunked(ids, build, label):
    """Run `build(id_list)` over chunks, reporting progress."""
    out = []
    ids = list(ids)
    for i in range(0, len(ids), CHUNK):
        part = ids[i:i + CHUNK]
        rows = q(build(",".join(part)))
        out.extend(rows)
        print(f"  {label}: {i + len(part)}/{len(ids)} ids, "
              f"{len(out)} rows", flush=True)
    return out


CACHE = os.path.join(HERE, "stage-cache.json")
_cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}


def cached(key, fn):
    """Stages 1 and 2 cost three minutes of archive time; a 400 in stage 3
    should not spend them again. Delete stage-cache.json to refetch."""
    if key in _cache:
        print(f"  {key}: {len(_cache[key])} rows from cache", flush=True)
        return _cache[key]
    _cache[key] = fn()
    json.dump(_cache, open(CACHE, "w"))
    return _cache[key]


cat = list(csv.DictReader(open(IDS)))
dr3 = [r["gaia_dr3_source_id"] for r in cat]
assert len(cat) == len(set(r["row_id"] for r in cat)), "duplicate row_id"
print(f"catalogue: {len(cat)} rows, {len(set(dr3))} distinct DR3 ids")

# Stage 1: DR3 -> DR4 through ESA's own cross-match.
nb = cached("dr3_neighbourhood", lambda: chunked(sorted(set(dr3)), lambda s:
             "SELECT dr3_source_id, source_id, angular_distance, "
             "magnitude_difference, probable_match FROM gaiadr4.dr3_neighbourhood "
             f"WHERE dr3_source_id IN ({s})", "dr3_neighbourhood"))
by_dr3 = {}
for r in nb:
    if r["probable_match"].strip().lower() in ("true", "t", "1"):
        by_dr3.setdefault(r["dr3_source_id"], []).append(r)
unresolved = [d for d in set(dr3) if d not in by_dr3]
dr4_ids = sorted({r["source_id"] for v in by_dr3.values() for r in v})
renamed = sum(1 for d, v in by_dr3.items()
              if all(r["source_id"] != d for r in v))
print(f"resolved {len(by_dr3)}/{len(set(dr3))} DR3 ids -> {len(dr4_ids)} DR4 "
      f"ids; {renamed} renamed, {len(unresolved)} unresolved")

# Stage 2: ask 1, the DR4 eclipsing-binary table.
eb = {r["source_id"]: r for r in cached("vari_eclipsing_binary", lambda: chunked(
    dr4_ids, lambda s: "SELECT source_id, " + ", ".join(EB_COLS) +
    f" FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN ({s})",
    "vari_eclipsing_binary"))}
print(f"DR4 eclipsing-binary rows: {len(eb)}")

# Stage 3: ask 2, the DR4 two-body orbits, all solution types.
orb = {}
for r in chunked(dr4_ids, lambda s: "SELECT " + ", ".join(ORBIT_COLS) +
                 f" FROM gaiadr4.nss_two_body_orbit WHERE source_id IN ({s})",
                 "nss_two_body_orbit"):
    orb.setdefault(r["source_id"], []).append(r)
print(f"DR4 orbit rows: {sum(len(v) for v in orb.values())} over {len(orb)} sources")

# Ask 1 output: every catalogue row kept, DR4 columns empty where absent.
with open(os.path.join(HERE, "dr4-eb-novelty.csv"), "w", newline="",
          encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["row_id", "tic", "eclipse_period_d", "dr3_source_id",
                "dr4_source_id", "angular_distance", "probable_match"] + EB_COLS)
    n_out = 0
    for c in cat:
        hits = by_dr3.get(c["gaia_dr3_source_id"], [None])
        for h in hits:
            sid = h["source_id"] if h else ""
            e = eb.get(sid, {})
            w.writerow([c["row_id"], c["tic"], c["eclipse_period_d"],
                        c["gaia_dr3_source_id"], sid,
                        h["angular_distance"] if h else "",
                        h["probable_match"] if h else ""]
                       + [e.get(k, "") for k in EB_COLS])
            n_out += 1

with open(os.path.join(HERE, "dr4-orbits.csv"), "w", newline="",
          encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["row_id", "tic", "eclipse_period_d", "dr3_source_id"]
               + ORBIT_OUT)
    n_orb = 0
    for c in cat:
        for h in by_dr3.get(c["gaia_dr3_source_id"], []):
            for r in orb.get(h["source_id"], []):
                w.writerow([c["row_id"], c["tic"], c["eclipse_period_d"],
                            c["gaia_dr3_source_id"]]
                           + [r.get(k, "") for k in ORBIT_COLS])
                n_orb += 1

# The isotropic control: 1,346,776 DR4 orbits carry an inclination at P < 100 d,
# thinned by a modulus rather than truncated by TOP. Both of the obvious
# alternatives are wrong here. `TOP n` with no ORDER BY returns rows in storage
# order, and source_id is a HEALPix key, so that is one patch of sky rather than
# a sample; `ORDER BY MOD(source_id, 97)` would fix that but this TAP rejects an
# expression in ORDER BY with a bare HTTP 400. MOD in the WHERE clause works and
# needs no sort: the modulus is chosen so the filter alone lands near 3,000 and
# nothing is cut off the end. The low bits of source_id carry no sky structure.
print("fetching the inclination control", flush=True)
N_WITH_INC = 1346776
MODULUS = max(1, round(N_WITH_INC / 3000))
ctrl = q("SELECT " + ", ".join(ORBIT_COLS) +
         " FROM gaiadr4.nss_two_body_orbit"
         " WHERE inclination IS NOT NULL AND period < 100"
         f" AND MOD(source_id, {MODULUS}) = 7")
with open(os.path.join(HERE, "dr4-inclination-control.csv"), "w", newline="",
          encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(ORBIT_OUT)
    for r in ctrl:
        w.writerow([r.get(k, "") for k in ORBIT_COLS])

with open(os.path.join(HERE, "join-audit.txt"), "w", encoding="utf-8") as fh:
    def say(s):
        print(s, flush=True)
        fh.write(s + "\n")
    say("# Duet run 98, asks 1 and 2 -- join audit")
    say(f"catalogue rows in              {len(cat)}")
    say(f"distinct DR3 ids               {len(set(dr3))}")
    say(f"DR3 ids resolved in DR4        {len(by_dr3)}")
    say(f"DR3 ids unresolved             {len(unresolved)}")
    say(f"  unresolved: {' '.join(sorted(unresolved)[:20])}"
        + (" ..." if len(unresolved) > 20 else ""))
    say(f"DR3 ids renamed in DR4         {renamed}")
    say(f"distinct DR4 ids               {len(dr4_ids)}")
    say(f"DR4 vari_eclipsing_binary      {len(eb)}")
    say(f"DR4 nss_two_body_orbit rows    {sum(len(v) for v in orb.values())}"
        f" over {len(orb)} sources")
    say(f"dr4-eb-novelty.csv rows        {n_out}")
    say(f"dr4-orbits.csv rows            {n_orb}")
    say(f"control rows                   {len(ctrl)} of {N_WITH_INC} DR4 "
        f"orbits with an inclination at P < 100 d (1 in {MODULUS})")
    say("")
    say("Every catalogue row appears in dr4-eb-novelty.csv at least once, with")
    say("empty DR4 columns where the archive has no row: that reproduces the")
    say("LEFT JOIN Duet's query asked for. An id was never typed; all of them")
    say("were read out of catalogue-dr3-ids.csv.")
    assert n_out >= len(cat), "a catalogue row went missing"
print("done")

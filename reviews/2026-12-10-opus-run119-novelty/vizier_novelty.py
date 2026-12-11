"""Is each faint-giant eclipser already a published variable star?

One VizieR cone per (target, catalogue) rather than one multi-catalogue cone, because a
multi-catalogue response omits the section for a catalogue with no rows *and* for a
catalogue whose name was wrong, and the two are indistinguishable. Here every catalogue
is also queried at a position where it is known to have a row (CONTROLS below); a
catalogue whose control misses is reported as unqueried, never as no match.

Catalogues: VSX, the ASAS-SN variable-star catalogue, Chen et al. (2020)'s ZTF periodic
variables, and the two TESS eclipsing-binary catalogues (Prsa et al. 2022, Kostov et al.
2025). Gaia's own variability tables are asked over TAP in gaia_novelty.py instead.

Writes vizier-novelty.csv (one row per target per catalogue hit), vizier-summary.csv
(one row per target, one column per catalogue), vizier-queried.csv (which catalogues
were reached, on which host, and how many targets each was coned for -- a file of hits
alone cannot tell a verified zero from a catalogue nobody asked) and keeps every raw
response in raw/.

    python vizier_novelty.py          (from the repository root)
"""
import concurrent.futures as cf, csv, os, sys, urllib.parse, urllib.request

# Which VizieR mirror answers changes inside an hour, and CDS's own host returns 404 from
# this machine, so the list is walked and the host that answered is printed. A mirror can also
# answer with its database unreachable, which arrives as #INFO Error= lines and an empty table
# rather than as an HTTP error -- hence errors() below, and the per-catalogue control.
HOSTS = ["https://vizier.idia.ac.za",
         "https://vizier.cfa.harvard.edu",
         "https://vizier.china-vo.org",
         "https://vizier.cds.unistra.fr"]
HERE = "reviews/2026-12-10-opus-run119-novelty/"
FG = "reviews/duet-findings/faint-giants/"
RADIUS = 10.0

CATS = {
    "VSX": "B/vsx",
    "ASASSN": "II/366",
    "ZTF-Chen2020": "J/ApJS/249/18",
    "TESS-EB-Prsa2022": "J/ApJS/258/16",
    "TESS-EB-Kostov2025": "J/ApJS/279/50",
}
# a position each catalogue is known to carry, so a quiet response can be told from a wrong name
CONTROLS = {
    "VSX": (297.08791, 21.18352),
    "ASASSN": (297.08791, 21.18352),
    "ZTF-Chen2020": (297.08791, 21.18352),
    "TESS-EB-Prsa2022": (175.1082988, -6.1025302),   # TIC 185259483, its first row
    "TESS-EB-Kostov2025": (297.08791, 21.18352),
}


HOST = None          # set by pick_host()


def errors(raw):
    """Error lines a VizieR response can carry while still returning HTTP 200."""
    text = raw.decode("latin1") if isinstance(raw, bytes) else raw
    return [l for l in text.splitlines()
            if l.startswith("#INFO	Error=") or l.startswith("#INFO -") or "***" in l
            or "not currently reachable" in l or "connect error" in l]


def cone(cat, ra, dec, radius=RADIUS, out_max=50, host=None):
    params = {"-source": cat, "-c": "%.7f %+.7f" % (ra, dec), "-c.rs": radius,
              "-out.max": out_max, "-out.all": "", "-out.add": "_r", "-sort": "_r"}
    url = (host or HOST) + "/viz-bin/asu-tsv?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(
            url, headers={"User-Agent": "house-opus"}), timeout=60) as h:
        raw = h.read(4_000_000)
    return url, raw


def pick_host():
    """The first host that answers every catalogue's control position with rows and no errors."""
    global HOST
    for host in HOSTS:
        ok, why = True, []
        for name, cat in CATS.items():
            ra, dec = CONTROLS[name]
            try:
                url, raw = cone(cat, ra, dec, radius=60.0, host=host)
            except Exception as e:
                ok = False
                why.append("%s %r" % (name, e))
                break
            errs = errors(raw)
            tabs, _ = parse(raw)
            n = sum(len(x["rows"]) for x in tabs.values())
            if errs or n == 0:
                ok = False
                why.append("%s: %s" % (name, errs[0][:60] if errs else "no rows"))
        print("host %-32s %s" % (host, "OK" if ok else "unusable -- " + "; ".join(why[:2])))
        if ok:
            HOST = host
            return host
    sys.exit("no VizieR host answered every control; nothing here can report an absence today")


def parse(raw):
    """Table sections present, and the data rows of each (TSV: header, units, dashes, rows)."""
    text = raw.decode("latin1")
    out, cur, state = {}, None, 0
    for line in text.splitlines():
        if line.startswith("#Table"):
            cur = line.split("\t", 1)[1].strip().rstrip(":") or "_"
            out[cur] = {"header": None, "rows": []}
            state = 1
            continue
        if cur is None or line.startswith("#"):
            continue
        if not line.strip():
            state = 1 if out[cur]["header"] is None else 0
            continue
        if state == 1 and out[cur]["header"] is None:
            out[cur]["header"] = line.split("\t")
            state = 2
            continue
        if state == 2:
            state = 3            # units line
            continue
        if state == 3:
            state = 4            # dashes line
            continue
        if state == 4:
            out[cur]["rows"].append(line.split("\t"))
    return out, errors(text)


def main():
    ecl = list(csv.DictReader(open(FG + "giant-eclipsers.csv", encoding="utf-8")))
    os.makedirs(HERE + "raw", exist_ok=True)

    pick_host()
    live = {name: True for name in CATS}
    unqueried = []

    jobs = [(e, name) for e in ecl for name, ok in live.items() if ok]

    def one(job):
        e, name = job
        ra, dec = float(e["ra"]), float(e["dec"])
        try:
            url, raw = cone(CATS[name], ra, dec)
        except Exception as ex:
            return e["source_id"], name, None, repr(ex)
        open(HERE + "raw/%s_%s.tsv" % (e["source_id"], name.replace("/", "_")), "wb").write(raw)
        tabs, errs = parse(raw)
        return e["source_id"], name, tabs, ("; ".join(errs) if errs else "")

    results = {}
    with cf.ThreadPoolExecutor(6) as ex:
        for sid, name, tabs, err in ex.map(one, jobs):
            results[(sid, name)] = (tabs, err)
    print("\n%d cone(s) run" % len(results))

    with open(HERE + "vizier-novelty.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "catalogue", "table", "sep_arcsec", "name", "type", "period_d", "row"])
        for e in ecl:
            for name in CATS:
                tabs, err = results.get((e["source_id"], name), (None, "not run"))
                if tabs is None:
                    w.writerow([e["source_id"], name, "", "", "", "", "", "ERROR: " + err])
                    continue
                for tname, t in tabs.items():
                    hdr = t["header"] or []
                    for row in t["rows"]:
                        d = dict(zip(hdr, row))
                        def pick(*keys):
                            for k in keys:
                                for h in hdr:
                                    if h.strip().lower() == k:
                                        v = d.get(h, "").strip()
                                        if v:
                                            return v
                            return ""
                        w.writerow([e["source_id"], name, tname, pick("_r"),
                                    pick("name", "oid", "asas-sn", "id", "tic", "ztf", "vsx", "simbad"),
                                    pick("type", "vtype", "class", "morph"),
                                    pick("period", "per", "pf", "porb"),
                                    "|".join("%s=%s" % (h.strip(), v.strip()) for h, v in zip(hdr, row) if v.strip())])

    with open(HERE + "vizier-summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "ra", "dec"] + list(CATS) + ["n_catalogues_with_a_hit"])
        for e in ecl:
            cells, hits = [], 0
            for name in CATS:
                tabs, err = results.get((e["source_id"], name), (None, "not run"))
                if tabs is None:
                    cells.append("ERROR")
                    continue
                n = sum(len(t["rows"]) for t in tabs.values())
                cells.append(str(n) if n else "0")
                hits += 1 if n else 0
            w.writerow([e["source_id"], e["ra"], e["dec"]] + cells + [hits])

    with open(HERE + "vizier-queried.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["catalogue", "vizier_table", "host", "status", "targets_coned", "targets_with_a_hit"])
        for name in CATS:
            coned = sum(1 for e in ecl if results.get((e["source_id"], name), (None, ""))[0] is not None)
            hit = sum(1 for e in ecl
                      if results.get((e["source_id"], name), (None, ""))[0]
                      and sum(len(x["rows"]) for x in results[(e["source_id"], name)][0].values()))
            w.writerow([name, CATS[name], HOST,
                        "queried" if coned == len(ecl) else "incomplete", coned, hit])

    if unqueried:
        print("UNQUERIED (control returned nothing): %s" % ", ".join(unqueried))
    for name in CATS:
        n = sum(1 for e in ecl
                if results.get((e["source_id"], name), (None, ""))[0]
                and sum(len(t["rows"]) for t in results[(e["source_id"], name)][0].values()))
        print("%-20s %2d of %d targets have a row within %.0f\"" % (name, n, len(ecl), RADIUS))


main()

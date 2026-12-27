"""Shared pieces: the 35 rows, a retrying TAP call, a retrying VizieR cone and its parser."""
import csv, os, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)) + os.sep
FG = r"C:\Home\tmp\eba-clone\reviews\duet-findings\faint-giants" + os.sep
UA = {"User-Agent": "house-client"}
ESA = "https://gea.esac.esa.int/tap-server/tap/sync"
SIMBAD = "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"
MIRRORS = ["https://vizier.cfa.harvard.edu", "https://vizier.idia.ac.za"]


THREE_ECLIPSES = {"270441920", "119555300", "82567619"}


def targets():
    """Rows of close-giants-eclipsers.csv named in close35_ids.csv. The list has no grade column: its README calls all solid but three TICs, graded tentative here."""
    ids = [l.strip().split(",") for l in open(HERE + "close35_ids.csv")][1:]
    rows = {r["source_id"]: r for r in csv.DictReader(open(FG + "close-giants-eclipsers.csv", newline=""))}
    return [dict(rows[s], label=l, ra=float(rows[s]["ra"]), dec=float(rows[s]["dec"]), grade="tentative" if rows[s]["tic"] in THREE_ECLIPSES else "solid") for l, s in ids]


def tap(url, q, tries=60, wait=15, timeout=120):
    """CSV rows of an ADQL query; raises only after `tries` failures. A 400 is a bad query and raises at once."""
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}).encode()
    err = None
    for i in range(tries):
        try:
            t = urllib.request.urlopen(urllib.request.Request(url, data=body, headers=UA), timeout=timeout).read().decode("utf-8", "replace")
            if t.lstrip().startswith("<"):
                raise RuntimeError("markup answer: " + t[:300])
            return list(csv.DictReader(t.splitlines()))
        except urllib.error.HTTPError as e:
            err = RuntimeError("HTTP %d %s" % (e.code, e.read().decode("utf-8", "replace")[-700:]))
            if e.code == 400:
                raise err
        except Exception as e:
            err = e
        time.sleep(wait)
    raise err


def cone(src, ra, dec, rad, extra=(), tries=6):
    """All tables of a VizieR catalogue round a position: list of dicts with _table and _r (arcsec)."""
    q = [("-source", src), ("-c", "%.6f %+.6f" % (ra, dec)), ("-c.rs", rad), ("-out.max", 100), ("-out.all", ""), ("-out.add", "_r")] + list(extra)
    err = None
    for i in range(tries):
        try:
            t = urllib.request.urlopen(urllib.request.Request(MIRRORS[i % 2] + "/viz-bin/asu-tsv?" + urllib.parse.urlencode(q), headers=UA), timeout=60).read().decode("latin1")
            bad = [l for l in t.splitlines() if l.startswith("#INFO\tError=") or "***" in l or "not currently reachable" in l or "connect error" in l]
            if bad or not t.startswith("#"):
                raise RuntimeError((bad or [t[:200]])[0])
            return parse(t)
        except Exception as e:
            err = e
            time.sleep(2 * (i + 1))
    raise err


def parse(t):
    out, table, hdr, n = [], None, None, 0
    for l in t.splitlines():
        if l.startswith("#Table"):
            table, hdr = l.split("\t", 1)[-1].strip().rstrip(":"), None
        elif l.startswith("#"):
            continue
        elif not l.strip():
            continue
        elif hdr is None:
            hdr, n = [x.strip() for x in l.split("\t")], 0
        else:
            n += 1
            if n > 2:
                out.append(dict(zip(hdr, [x.strip() for x in l.split("\t")]), _table=table))
    return out

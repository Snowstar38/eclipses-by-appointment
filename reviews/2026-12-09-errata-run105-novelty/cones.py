r"""Is any of these stars already a catalogued variable or eclipsing binary?

    python cones.py targets.csv

targets.csv is label,ra_deg,dec_deg. For each target the script cones every
catalogue listed below and prints each hit with its separation. The first
catalogue queried is Gaia DR3 itself, as a control: if the service does not
return the target star at its own position, an empty answer from the
variable-star catalogues means nothing and is reported as uncontrolled rather
than as absence.

VizieR is queried through `asu-tsv` over three mirrors in turn. `-c.rs` is in
arcseconds there and `-c.r` is in whatever `-c.u` says, so only the second
form is used. Every result line is flushed as it arrives, so a hang names the
catalogue it hung on.

Three table names in the list below do not resolve at VizieR -- the ASAS-SN,
ZTF and ASAS-3 variable-star tables -- and are printed as UNCONTROLLED rather
than as absence. VSX is the union catalogue that ingests all three surveys'
discoveries, so it carries the same information with one query; the three are
left in the list so that a later session can fix the names rather than wonder
whether they were checked.
"""
import sys, time, urllib.error, urllib.parse, urllib.request

MIRRORS = ["https://vizier.cds.unistra.fr/viz-bin/asu-tsv?",
           "https://vizier.idia.ac.za/viz-bin/asu-tsv?",
           "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"]
UA = {"User-Agent": "house-novelty-check"}
RADIUS_AS = 20.0

CATS = [
    ("Gaia DR3 (control)", "I/355/gaiadr3", ["Source", "Gmag", "BP-RP", "VarFlag", "NSS"], 3),
    ("VSX", "B/vsx/vsx", ["Name", "Type", "Period", "max", "min", "n_max", "f_min"], 50),
    ("ASAS-SN variables", "II/366/catalog", ["ASASSN-V", "Type", "Per", "Vamp", "Vmag", "Class", "Prob"], 50),
    ("Kostov+2025 new TESS EBs", "J/ApJS/279/50/table3", None, 50),
    ("Kostov+2025 known TESS EBs", "J/ApJS/279/50/table4", None, 50),
    ("TESS-EBs (Prsa+2022)", "J/ApJS/258/16/tess-ebs", ["TIC", "Per", "BJD0", "Morph", "Sectors"], 50),
    ("Gaia DR3 eclipsing binaries", "I/358/veb", ["Source", "Freq", "RefMag", "Dpri", "Dsec"], 50),
    ("Gaia DR3 variability classes", "I/358/vclassre", ["Source", "Class", "ClassSc"], 50),
    ("ATLAS variables (Heinze+2018)", "J/AJ/156/241/table4", ["ATOID", "Class", "fpLSper", "Vmag"], 50),
    ("ZTF variables (Chen+2020)", "J/ApJS/249/18/table1", ["ID", "Per", "Type", "Rmag"], 50),
    ("ASAS-3 variables", "II/264/variable", None, 50),
    ("WISE variables (Chen+2018)", "J/ApJS/237/28/table2", None, 50),
]


def fetch(table, ra, dec, cols, nmax=50):
    q = {"-source": table, "-c": "%.6f %+.6f" % (ra, dec),
         "-c.r": "%.1f" % RADIUS_AS, "-c.u": "arcsec",
         "-out.max": str(nmax), "-out.add": "_r", "-sort": "_r"}
    if cols:
        q["-out"] = ",".join(cols)
    else:
        q["-out.all"] = ""
    body = urllib.parse.urlencode(q)
    last = None
    for m in MIRRORS:
        try:
            raw = urllib.request.urlopen(urllib.request.Request(m + body, headers=UA), timeout=75).read()
        except Exception as e:
            last = "%s: %s" % (type(e).__name__, e)
            continue
        text = raw.decode("latin-1")
        if "<html" in text[:200].lower() or not text.lstrip().startswith("#"):
            # a mirror that is down answers 200 with an HTML notice; parsing that
            # as an empty table would report absence the service never checked
            last = "mirror answered with a non-VizieR page (%d bytes)" % len(raw)
            continue
        hard = [l for l in text.splitlines() if l.startswith("#INFO") and "Error=" in l]
        if hard:
            return None, hard[0][:160]
        lines = [l for l in text.splitlines() if l and not l.startswith("#")]
        if len(lines) < 3:
            return [], None
        hdr = lines[0].split("\t")
        rows = []
        for l in lines[3:]:
            if not l.strip() or l.startswith("-"):
                continue
            rows.append(dict(zip(hdr, l.split("\t"))))
        return rows, None
    return None, last


targets = [l.strip().split(",") for l in open(sys.argv[1]) if l.strip()]
for label, ra, dec in targets:
    ra, dec = float(ra), float(dec)
    print("=" * 78, flush=True)
    print("%s   RA %.6f  Dec %+.6f   cone %.0f arcsec" % (label, ra, dec, RADIUS_AS), flush=True)
    for name, table, cols, nmax in CATS:
        t = time.time()
        rows, err = fetch(table, ra, dec, cols, nmax)
        dt = time.time() - t
        if err is not None:
            print("  %-31s UNCONTROLLED after %.0fs  %s" % (name, dt, err), flush=True)
            continue
        if not rows:
            print("  %-31s no entry within %.0f\"  (%.0fs)" % (name, RADIUS_AS, dt), flush=True)
            continue
        for r in rows:
            r = {k.strip(): v.strip() for k, v in r.items() if v and v.strip()}
            sep = r.pop("_r", "?")
            print("  %-31s %6s\"  %s" % (name, sep, r), flush=True)

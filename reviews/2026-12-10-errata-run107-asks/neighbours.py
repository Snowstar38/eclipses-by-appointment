r"""Gaia DR3 neighbours of a position, and how much they dilute an eclipse measured
through a wide aperture.

    python neighbours.py <ra> <dec> <target_source_id> [--radius arcsec]

An eclipse of fractional depth d on the target reads d * f through an aperture
that also collects neighbour light, where f is the target's share of the flux
inside it. This prints f at the aperture radii that matter -- Gaia's own
sub-arcsecond PSF fit, ASAS-SN's 16 arcsec and TESS's 21 arcsec pixel -- so a
depth measured by one can be compared with a depth measured by another.
"""
import sys, urllib.parse, urllib.request

MIRRORS = ["https://vizier.cds.unistra.fr/viz-bin/asu-tsv?",
           "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"]
UA = {"User-Agent": "house-astro/1.0"}

ra, dec, target = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
a = sys.argv[4:]
RAD = float(a[a.index("--radius") + 1]) if "--radius" in a else 40.0

q = {"-source": "I/355/gaiadr3", "-c": "%.7f %+.7f" % (ra, dec),
     "-c.r": "%.1f" % RAD, "-c.u": "arcsec",
     "-out": "Source,Gmag,BP-RP", "-out.add": "_r", "-out.max": "500", "-sort": "_r"}
raw = None
for m in MIRRORS:
    try:
        raw = urllib.request.urlopen(
            urllib.request.Request(m + urllib.parse.urlencode(q), headers=UA), timeout=90).read()
        break
    except Exception as e:
        print(f"  {m.split('/')[2]}: {e}")
if raw is None:
    sys.exit("no mirror answered")

text = raw.decode("latin-1")
if "<html" in text[:200].lower() or not text.lstrip().startswith("#"):
    sys.exit("mirror answered with a non-VizieR page (%d bytes)" % len(raw))
stars = []
# asu-tsv is tab separated, columns _r, Source, Gmag, BP-RP
for line in text.splitlines():
    if line.startswith("#") or "	" not in line:
        continue
    f = [x.strip() for x in line.split("	")]
    if len(f) < 3 or not f[1].isdigit():
        continue
    try:
        sep, sid, g = float(f[0]), int(f[1]), float(f[2])
    except ValueError:
        continue
    stars.append((sep, sid, g, f[3] if len(f) > 3 else ""))
stars.sort()

print(f"Gaia DR3 within {RAD}\" of {ra:.6f} {dec:+.6f}: {len(stars)} sources")
print("  %-9s %-22s %-8s %-8s %s" % ("sep (\")", "source_id", "G", "BP-RP", ""))
for sep, sid, g, c in stars[:12]:
    print("  %-9.2f %-22d %-8.3f %-8s %s" % (sep, sid, g, c or "-", "<= TARGET" if sid == target else ""))

tg = [g for _, sid, g, _ in stars if sid == target]
if not tg:
    sys.exit("target not in the cone")
ft = 10 ** (-0.4 * tg[0])
print(f"\n  target G {tg[0]:.3f}")
print("  %-12s %-10s %-12s %-s" % ("aperture", "sources", "target share f", "a 29 mmag Gaia depth reads"))
for rad in (1.0, 8.0, 16.0, 21.0, 30.0, 40.0):
    tot = sum(10 ** (-0.4 * g) for sep, _, g, _ in stars if sep <= rad)
    n = sum(1 for sep, _, _, _ in stars if sep <= rad)
    f = ft / tot
    print("  %-12s %-10d %-12.4f %.1f mmag" % (f"{rad:.0f}\"", n, f, 29.0 * f))

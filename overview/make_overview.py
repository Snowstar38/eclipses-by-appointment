"""Reproduce the overview: final paper first page, full included sky sample, TESS light curve of TIC 319477428."""
import csv, json, re, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "DejaVu Sans"
from PIL import Image
from astropy.coordinates import SkyCoord
import astropy.units as u

import argparse, hashlib, io
from pathlib import Path
import pymupdf

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--paper', type=Path, default=Path('paper.pdf'))
parser.add_argument('--data', type=Path, default=Path('overview/systems.csv'))
parser.add_argument('--inset', type=Path, default=Path('overview/r1961.csv.gz'))
parser.add_argument('--sky', type=Path, default=Path('overview/milkyway_2020_4k_print.jpg'))
parser.add_argument('--output', type=Path, default=Path('overview.png'))
args = parser.parse_args()
rows = list(csv.DictReader(args.data.open(encoding='utf-8')))
assert rows and len({r['review_id'] for r in rows}) == len(rows)
assert len({r['tic'] for r in rows if r['tic']}) == len(rows)
assert all(r['tier'] in ('confirmed', 'probable') for r in rows)
ra = np.array([float(r['ra_deg']) for r in rows])
dec = np.array([float(r['dec_deg']) for r in rows])
assert np.all(np.isfinite(ra)) and np.all((0 <= ra) & (ra < 360))
assert np.all(np.isfinite(dec)) and np.all(abs(dec) <= 90)
with pymupdf.open(args.paper) as pdf:
    page0 = pdf[0]
    headline = re.search(r"Eclipses by Appointment:\s*([\d,]+)\s+Eclipsing\s+Systems", page0.get_text())
    assert headline, "Paper first-page system-count headline not found"
    assert int(headline.group(1).replace(",", "")) == len(rows), "Paper headline and map sample count disagree"
    # Original image was rendered to a width of 1785 pixels before cropping.
    pix = page0.get_pixmap(matrix=pymupdf.Matrix(1785/page0.rect.width, 1785/page0.rect.width), alpha=False)
    paper_image = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')

BG, GOLD, INK, DIM = "#0b1020", "#ffcf5c", "#eef2ff", "#9aa6c8"
fig = plt.figure(figsize=(20, 10.5), dpi=120, facecolor=BG)

# left: top of page 1, including the opening of the abstract
page = paper_image.crop((0, 90, 1785, 1853))
axp = fig.add_axes([0.02, 0.04, 0.40, 0.92]); axp.imshow(page); axp.axis("off")

def x_of(r): return -np.radians(((r + 180) % 360) - 180)   # RA increasing to the left, 0h at centre

ax = fig.add_axes([0.45, 0.20, 0.53, 0.62], projection="mollweide", facecolor="#141b33")
ax.grid(True, color="#2a3560", lw=0.6); ax.set_xticklabels([]); ax.set_yticklabels([])
for s in ax.spines.values(): s.set_edgecolor("#3a4778")
assert hashlib.sha256(args.sky.read_bytes()).hexdigest() == "1ebe95804f5f0e6e23f77488aaa33fdb4aaef3fd336821fb41b261ddeaee2df0", "Sky asset hash mismatch"
# NASA SVS 4851: ICRF/J2000 plate carree, RA=0 at centre,
# RA increases leftward, north at top. Thus image x matches our -RA longitude.
# Project every image cell through the same Mollweide transform as the targets.
# Source RGB is blended into the original navy background for readable points.
sky = np.asarray(Image.open(args.sky).convert("RGB"), dtype=float) / 255.0
h, w = sky.shape[:2]
lon_edges = np.linspace(-np.pi, np.pi, w + 1)
lat_edges = np.linspace(-np.pi/2, np.pi/2, h + 1)
navy = np.array([20, 27, 51]) / 255.0
rgb = 0.57 * sky[::-1] + 0.43 * navy
ax.pcolormesh(lon_edges, lat_edges, rgb, shading="flat", antialiased=False,
              rasterized=True, zorder=0)
ax.set_axisbelow(False)
fig.text(0.98, 0.224, "Sky: NASA/Goddard SVS; Gaia DR2: ESA/Gaia/DPAC", color=DIM,
         fontsize=7.5, ha="right")
x, y = x_of(ra), np.radians(dec)
ax.scatter(x, y, s=170, color=GOLD, alpha=0.18, lw=0, clip_on=False)
ax.scatter(x, y, s=34, color=GOLD, edgecolor="white", lw=0.5, zorder=3, clip_on=False)

fig.text(0.715, 0.915, f"{len(rows):,} eclipsing systems across the sky", color=INK, fontsize=30, ha="center", weight="bold")
fig.text(0.715, 0.865, "confirmed and probable systems identified in public NASA TESS data", color=DIM, fontsize=17, ha="center")
fig.text(0.715, 0.835, "the whole sky, both hemispheres  \u00b7  each dot is one system", color=DIM, fontsize=13, ha="center")

# Fold the measured relative flux on the ephemeris from 14 primary eclipses.
star = Path("reviews/2026-12-18-eclipse-review/stars/319477428")
phot = json.loads((star / "phot.json").read_text(encoding="utf-8"))
host = json.loads((star / "row.json").read_text(encoding="utf-8"))
assert phot["tic"] == host["tic"] == "319477428"
assert any(r["review_id"] == "R1961" and r["tic"] == host["tic"] for r in rows)
t, flux, sector = np.loadtxt(args.inset, delimiter=",", skiprows=1, unpack=True)
assert len(t) == phot["npts"] and np.unique(sector).tolist() == phot["sectors"]
period = phot["ephem"]["P"]
phase = ((t - phot["ephem"]["T0"]) / period + .25) % 1 - .25
# Centre a bin on phase zero and wrap the last half-bin onto the first.
n = 1200
idx = np.floor((phase + .25) * n + .5).astype(int) % n
c = np.arange(n) / n - .25
f = np.array([np.median(flux[idx == i]) if np.any(idx == i) else np.nan for i in range(n)])
ai = fig.add_axes([0.49, 0.032, 0.483, 0.147], facecolor="#141b33")
ai.set_xlim(-.25, .75)
ai.set_ylim(.45, 1.055)
ai.set_xticks([])
ai.set_yticks([.5, .75, 1], ["50%", "75%", "100%"])
ai.tick_params(axis="y", colors=DIM, length=0, pad=6, labelsize=12)
ai.grid(axis="y", color="#344064", lw=.8, ls=":")
for spine in ai.spines.values():
    spine.set_edgecolor("#3a4778")
ai.plot(c, f, color=GOLD, lw=2.3)
for label, centre, depth, pos in (
    ("Primary", 0., host["depth_ppt"], (.065, .65)),
    ("Secondary", float(host["secondary_phase"]), host["secondary_depth_ppt"], (.415, .70)),
):
    window = np.abs(c - centre) < .01
    i = np.nanargmin(np.where(window, f, np.nan))
    assert abs(f[i] - (1 - float(depth) / 1000)) < .01
    ai.annotate(f"{label} eclipse\n{float(depth) / 10:.1f}% of light lost",
                (c[i], f[i]), pos, color=INK, fontsize=14, va="center",
                arrowprops=dict(arrowstyle="-", color=DIM, lw=1.25, shrinkB=5))
fig.text(.49, .196, f"TIC {host['tic']}   ·   TESS brightness folded over one {period:.2f}-day orbit",
         color=INK, fontsize=16, weight="bold")
fig.savefig(args.output, facecolor=BG, metadata={"Software": "Matplotlib"})
print(json.dumps({"systems": len(rows), "tiers": {t: sum(r["tier"] == t for r in rows) for t in ("confirmed", "probable")}, "sky_sha256": hashlib.sha256(args.sky.read_bytes()).hexdigest(), "paper_sha256": hashlib.sha256(args.paper.read_bytes()).hexdigest(), "data_sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(), "inset_sha256": hashlib.sha256(args.inset.read_bytes()).hexdigest(), "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest()}, indent=2))

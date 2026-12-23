# Reproduce the overview

From the repository root, with Python 3.14:

```sh
python -m pip install -r overview/requirements.txt
python overview/make_overview.py
```

The generator renders the first page of the current paper at 1785 pixels wide, crops the opening of the abstract, and combines it with the sky map and TESS curve in [overview.png](../overview.png) (2400 by 1260 pixels). The sky uses the original equatorial Mollweide projection, with right ascension increasing leftward and a coordinate-aligned NASA sky background. Each dot is one included system; probable systems remain explicitly identified in the subtitle and CSV.

`systems.csv` contains 4,030 unique TICs (3,023 confirmed and 1007 probable). The 154-target mixed-method review validates one earlier machine-selected eclipse candidate (R1867). [Current host positions](systems.csv) · [Validation and credit](../reviews/2026-11-24-mixed-method-154/host-257808672.md)

The map represents sky position and inclusion only: all dots have the same nominal size and color. It does not represent magnitude, distance, eclipse depth or the strength of evidence, and these quantities are not imputed. Overlapping dots can obscure individual systems. Confirmed and probable describe the physical review tiers; they do not imply a newly discovered binary or uniquely resolved source in every case.

## Light curve of TIC 319477428 (R1961)

[Download the measured light curve](r1961.csv.gz) · [Eclipse measurements](../reviews/2026-12-18-eclipse-review/stars/319477428/row.json) · [Timing fit](../reviews/2026-12-18-eclipse-review/stars/319477428/phot.json) · [Source checks and prior evidence](../reviews/2026-12-18-eclipse-review/stars/319477428/REPORT.md)

The compressed CSV contains time in BTJD, relative aperture flux and TESS sector for all 42,591 measurements used in the fit. We measured the star in TESScut images from sectors 6, 32, 35, 87 and 98. We divided each sector by a running one-day median with the primary eclipses masked, then clipped 30 outliers. A relative flux of 1 corresponds to the usual brightness outside eclipse.

The script folds those measurements using the period and reference time from 14 primary eclipses. The horizontal span covers one orbit from phase −0.25 to +0.75. Each point represents the median flux in one of 1,200 equal phase bins, with one bin centred on phase zero. The labels give the adopted depths from the review, rounded to 0.1 percentage point. The secondary eclipse falls at phase 0.34731, about 2.82 days after the primary. Aperture choice and light from neighbouring stars can affect the depths.

The [original A98 curve](a98.json) remains available as archived phase bins.

Exact pixels depend on the listed library versions and the DejaVu Sans font bundled with Matplotlib. The script fixes dimensions, DPI, fonts and plotting geometry and records no timestamp.

## Sky background and reuse

Bundled unmodified asset: [`milkyway_2020_4k_print.jpg`](milkyway_2020_4k_print.jpg), 1024 x 512 pixels, from [NASA SVS Deep Star Maps 2020, item 4851](https://svs.gsfc.nasa.gov/4851/), [direct download](https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/milkyway_2020_4k_print.jpg).

Credit: NASA/Goddard Space Flight Center Scientific Visualization Studio; Gaia DR2: ESA/Gaia/DPAC. This is a real catalogue-derived optical sky visualization, rather than an exposure from one camera. The Milky Way component omits the bright Hipparcos/Tycho foreground stars. Reuse follows [NASA images and media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/), which permit educational/informational use of NASA material; the asset has no separate third-party copyright notice. No endorsement is implied.

The source is ICRF/J2000 plate carree, north up, centred on RA 0h, with RA increasing leftward. Each pixel cell is transformed by the same Matplotlib Mollweide projection as the system dots. Rows are reversed to make declination increase upward; no horizontal flip or Galactic-coordinate approximation is used. The displayed RGB is `0.57 * source + 0.43 * original_navy`. Source pixels, star positions and photometry are otherwise unchanged. At the Galactic centre (RA 266.4051 deg, Dec -28.936175 deg), the source location is x=778.9366, y=338.3073 pixels and map longitude is +93.5949 deg; the bright bulge therefore appears in the lower-right, consistent with the transformed Galactic plane. The source resolution is adequate for this subdued 1272-pixel-wide panel.

Source SHA-256 (checked by the generator): `1ebe95804f5f0e6e23f77488aaa33fdb4aaef3fd336821fb41b261ddeaee2df0`.

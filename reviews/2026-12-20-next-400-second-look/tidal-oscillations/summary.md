# Tidally excited oscillation candidates: is each one exactly on an orbital harmonic, and locked to periastron?

Eight stars from `../standouts.md`, re-measured in every TESS sector 1-111 (QLP, TESS-SPOC, SPOC 2-min, and our own 3 x 3 pixel photometry from the full-frame cubes where a sector has no light curve). Two are solid, four probable, two not shown.

| TIC | Sectors used | P_orb (d), source | f_puls (c/d), cycle count | N | f P − N | Phase drift against the orbit | Amplitude (ppt) | Other harmonics | Status |
|---|---|---|---|---:|---|---|---|---|---|
| 289113974 | 7, 34, 61, 88, 108-111 (cube) | 6.650981 ± 0.000057, heartbeat | 1.2028259 ± 0.0000076, unique | 8 | −0.00003 ± 0.00009 (−0.3σ) | +4 ± 13° in 2,873 d (rms 8°) | 1.11 to 1.63 | none (7 and 9 are heartbeat shape) | **solid** |
| 267288588 | 10, 11, 37, 64, 99, 100, 111 (99-111 cube) | 6.772686 ± 0.000050, heartbeat | 2.8054197 ± 0.0000022, unique | 19 | +0.00023 ± 0.00014 (+1.6σ) | −33 ± 21° in 2,794 d (rms 13°) | 1.56 to 2.01 (product scale) | none above 0.12 beyond k = 8 | **solid** |
| 419196489 | 54, 80 | 1.932875 ± 0.000021, heartbeat | 4.6562863 ± 0.0000176 on the nearest of 4 comb teeth | 9 | +0.00002 ± 0.00010 (teeth every 0.0027) | −3 ± 13° in 712 d | 1.34, 1.53 | 8 and 10 absent (0.06) | probable |
| 302048865 | 56, 83 | 7.026815 ± 0.000101, heartbeat (Gaia 7.026976 ± 0.000131) | 1.8500138 ± 0.0000120 on the nearest of 3 teeth | 13 | −0.00030 ± 0.00020 (−1.5σ; teeth every 0.0096) | +11 ± 7° in 732 d | 0.38, 0.35 (whole 13th harmonic) | smooth heartbeat series 3-12; 15 slightly high (0.10) | probable |
| 348833346 | 8, 35, 61, 88, 99 (cube) | 3.147226 ± 0.000025, orbital wave (Gaia 3.147182 ± 0.000118) | 2.8597389 ± 0.0000033, unique | 9 | +0.00024 ± 0.00007 (+3.4σ); against Gaia +0.00012 ± 0.00034 | −71 ± 21° in 2,533 d | 1.43 to 1.62 | 18 at 0.03 | probable |
| 85290851 | 19, 25, 52, 59, 73, 86 | 1.689475 ± 0.000009, heartbeat (Gaia 1.689469 ± 0.000050) | 1.7757411 ± 0.0000040, unique | 3 | +0.00007 ± 0.00002 (+4.1σ) | −26 ± 6° in 1,821 d | 2.75 to 3.22 (product scale) | heartbeat series 1, 2, 4, 5, 7 | probable (real oscillation; not exactly locked) |
| 35652883 | 9, 36, 62, 63, 89, 90, 99, 110, 111 (99-111 cube) | 4.234053 ± 0.000618, Gaia only | 2.5976557 ± 0.0000021, unique | 11 | −0.0014 ± 0.0016 (−0.9σ) | cannot be measured (no orbital signal) | 2.26 to 2.92 (product scale) | none | not shown |
| 455246424 (R3411) | 61, 88 | 5.4553999 ± 0.0000054, eclipses | no single frequency (15 teeth; per-sector 2.137 and 2.198) | 12 | not defined | +33 ± 9° in 729 d; −33 ± 8° inside sector 61 | 1.21, 1.23 | 2.066 c/d (11.27 f_orb) is the strongest peak, with five more | not shown |

f P − N uses the coherent frequency and the adopted period; its error is N times the fractional errors in quadrature. Phase drift is the change of the phase of harmonic N, measured against the photometric ephemeris, over the baseline (a negative drift means the oscillation runs faster than N f_orb); its error includes the period error.

## What was measured

- **Coverage** (`coverage.csv`): bucket listing and cube footprints for sectors 1-111. New against the first round: TIC 289113974 sectors 108-111, TIC 35652883 sectors 110-111, TIC 267288588 sector 111 (all cube photometry), plus TESS-SPOC and SPOC products where they exist. TIC 302048865, 455246424 and 419196489 have two sectors each. None of the eight is in the house's `later.npz`.
- **Orbit**: Fourier series of the orbital frequency with harmonic N left out, shifted in time per half-sector; a line through the shifts gives the period. It is 1.3 to 21 times more precise than Gaia's for six stars. TIC 35652883 shows no repeatable orbital signal (shifts scatter by hours), so only Gaia's period is available there.
- **Pulsation**: one free-frequency sinusoid per sector, then a comb over the sector phases. The cycle count is unique for the five stars with three or more epochs; the three two-sector stars leave teeth 1/730 d apart.
- **Heartbeat shape**: the Kumar tidal-distortion curve fits the series of four stars with e and ω close to Gaia's (table below); in the seven stars with an orbital signal the photometric periastron agrees with Gaia's propagated T_p within 1.6σ.

| TIC | Teff (K), R (R☉) | e Gaia / heartbeat | ω Gaia / heartbeat (mod 180°) | Forcing peak N | N seen | Harmonic N the heartbeat shape itself supplies | Pulsation maximum after periastron (deg of its cycle, by sector) |
|---|---|---|---|---:|---:|---|---|
| 289113974 | 7305, 2.67 | 0.53 / 0.49 | 282 / 269 | 3.8 | 8 | 0.27 of 1.28 ppt | 182 to 203 |
| 267288588 | 8190, 2.14 | 0.54 / 0.46 | 216 / 205 | 4.0 | 19 | 0.00 of 1.76 | 216 to 249 |
| 419196489 | 6918, 1.64 | 0.31 / 0.37 | 39 / 140 | 2.0 | 9 | 0.08 of 1.51 | 96, 99 |
| 302048865 | 10448, 2.33 | 0.54 / 0.54 | 98 / 190 (10) | 4.0 | 13 | 0.10 of 0.36 | 7, 19 |
| 348833346 | 8022, 1.86 | 0.23 / 0.17 | 316 / 118 (298) | 1.6 | 9 | 0.00 of 1.48 | 282 to 354 |
| 85290851 | 12353, unknown | 0.25 / 0.30 | 30 / 40 | 1.7 | 3 | 0.54 of 2.88 | 35 to 64 |
| 35652883 | 9709, 1.95 | 0.34 / none | 75 / none | 2.1 | 11 | none | not defined |
| 455246424 | 7288, 1.73 | 0.49 / 0.62 | 147 / 229 (49) | 3.3 | 12 | 0.25 of 1.27 | 170, 204 |

Forcing peak N is (1 + e)^(1/2) / (1 − e)^(3/2). The heartbeat ω comes from a shape that is symmetric under ω + 180°, and for TIC 302048865, 419196489 and 455246424 it does not match Gaia's even so (chi2 3 times the degrees of freedom: the fit is a description, not a measurement, there).

## Star by star

**TIC 289113974, N = 8: solid.** Eight sectors over 7.9 years, four of them new (108-111, cube photometry), all on one frequency with a unique cycle count. f P_orb = 8 to within 9 parts in 10^5; the phase of the oscillation against periastron is the same within 13° in every sector. Harmonics 7 and 9 (0.36 and 0.29 ppt) are what the heartbeat shape itself supplies (0.31 and 0.21); only the 8th stands out, 1.28 against 0.27. A 7300 K, 2.7 R☉ star with a 0.83 d oscillation is a γ Doradus-type g mode; N = 8 is twice the forcing peak. Amplitude 1.11 to 1.63 ppt (sector 34 high, in QLP); the four cube sectors give 1.16 to 1.29.

**TIC 267288588, N = 19: solid.** Seven sectors over 7.6 years, unique count, frequency known to 8 parts in 10^7. The ratio is 19.00023 ± 0.00014. The phase against the heartbeat walks from 233° to 200° monotonically (−33 ± 21°): 1.6σ, to be watched. Amplitude 1.56 to 2.01 ppt is product scale, not the star: TESS-SPOC simple-aperture flux is diluted (CROWDSAP 0.81) and reads 1.56 to 1.58 where its corrected flux reads 1.92 to 1.96 and QLP 1.64 to 2.01; the cube 3 x 3 aperture reads 1.64 to 1.78. N = 19 is nearly five times the forcing peak, the same situation as KOI-54's 90th and 91st harmonics.

**TIC 419196489, N = 9: probable.** Two sectors. The heartbeat gives P = 1.932875 ± 0.000021 (Gaia 1.932988 ± 0.000163), and the tooth at 4.6562863 c/d is on the harmonic to 1 part in 10^5; the phase against periastron is 196° and 194°. A mode not tied to the orbit would match that well by chance about 7% of the time. Against it: inside sector 80 the phase moves +17 ± 2° between the two orbits, and the sector's own frequency (4.6535 ± 0.0008) fits the next-but-one tooth (ratio −0.0054) better. Half-sector phases of the other stars scatter by 5 to 8°, so this is a 2 to 3σ worry. 4.66 c/d at 6900 K is high for a g mode and could be a low-order pressure mode. One more sector decides.

**TIC 302048865, N = 13: probable.** Two sectors; three teeth, the middle one at 13 − 0.0003 ± 0.0002. Phase against periastron 253° and 264° (difference 11 ± 7°). The 13th harmonic is 0.36 ppt where the smooth heartbeat series runs 0.13 (k = 12) and 0.08 (k = 14); the first round's 0.51 and 0.48 ppt were measured after a different heartbeat subtraction. No Gaia neighbour within 63 arcsec carries even 0.1% of the star's flux, so it is on the target. 1.85 c/d in a 10,400 K star is a slowly-pulsating-B g mode.

**TIC 348833346, N = 9: probable.** The oscillation is coherent with a unique count over 6.9 years. It is on Gaia's 9th harmonic (9.00012 ± 0.00034) but 3.4σ fast against the photometric orbital wave (9.00024 ± 0.00007; phase 354° falling to 282°). That wave is ± 1 ppt with harmonics 2 to 4 and no sharp periastron feature; if part of it is spots on a nearly synchronous star, its period is not the orbit's. N = 9 is 5.5 times the forcing peak of an e = 0.23 orbit, and no neighbouring harmonic is excited.

**TIC 85290851, N = 3: a real oscillation, not the heartbeat's own third harmonic; not exactly locked.** The orbital series (harmonics 1, 2, 4, 5, 7 at 0.24, 0.56, 0.37, 0.23, 0.07 ppt) is fitted by the Kumar shape with e = 0.30, ω = 40° (Gaia 0.25 ± 0.06, 30 ± 13°) to within 0.05 ppt each: this is a heartbeat star. That shape supplies 0.54 ppt at k = 3; 2.88 ppt is seen, five times more. N = 3 is where the forcing spectrum of this orbit is strongest (peak 1.7), and 1.78 c/d suits a 12,000 K star's g modes. But the oscillation runs 2.3 parts in 10^5 faster than three times the heartbeat frequency (period 3 / f = 1.6894354 ± 0.0000038 against 1.689475 ± 0.000009), a steady phase slip of 26 ± 6° in five years, seen in every sector. A mode with m = 2 forced in an orbit whose periastron advances by 2.7° per year (apsidal period about 130 years, ordinary for a 1.7 d B-star pair) would be displaced by exactly this and still be tidally locked; a mode merely close to resonance would look the same. Amplitude 3.06 to 3.22 ppt in QLP in all six sectors and 2.75 to 2.78 in TESS-SPOC (both products in sectors 59 and 73): the first round's 2.7 to 3.5 range is the product, not the star.

**TIC 35652883, N = 11: not shown.** The most coherent of the eight (nine sectors, 7.7 years, chi2 1.0 for 7 degrees of freedom, f to 8 parts in 10^7) and on Gaia's 11th harmonic within Gaia's error, 10.9986 ± 0.0016. But there is no heartbeat, eclipse or repeatable orbital wave, so the orbit cannot be improved and the phase test cannot be made. A chance match this close has probability about 0.3% per star, among several hundred stars searched. N = 11 is five times the forcing peak. A 9700 K, 1.95 R☉ star turning in 0.385 d (256 km/s at the equator) is an ordinary fast A star, so rotation is a live alternative. The first round's drop to 2.1 ppt in sector 99 is the product: QLP reads 2.73 to 2.92 in 2019-2025 and our cube aperture, which includes neighbours (the 3 x 3 holds 61% of the 5 x 5 flux), 2.26 to 2.44 in sectors 99, 110, 111.

**TIC 455246424 (R3411), N = 12: not shown.** Between the eclipses each sector shows at least six peaks from 1.87 to 2.37 c/d (10.2 to 12.9 f_orb): the strongest at 2.066 c/d (11.27 f_orb, 1.4 to 1.6 ppt), then 2.203 c/d (12.01 to 12.02 f_orb, 1.1 to 1.2 ppt), 11.6, 10.7, 10.2 to 10.3. With six modes in a span of three harmonics one of them lies this close to a harmonic by chance about one time in four. Against the eclipse ephemeris the 12th-harmonic phase differs by 33 ± 9° between the sectors and by 33 ± 8° between the two orbits of sector 61. This is a γ Doradus-type pulsator (7300 K) in an eclipsing heartbeat binary; none of its modes is shown to be tidally locked.

## On the target?

Per-pixel amplitude at N / P from the cube, one sector each (`pixels.csv`, `pixels-output.txt`). In all eight the amplitude peaks within a pixel of the star and the 3 x 3 pixels hold 0.72 to 0.89 of the 5 x 5 amplitude, the share of a single star. For TIC 267288588, 348833346 and 85290851 the amplitude centroid is 2 to 3 arcsec from the flux centroid (errors 1 to 1.5). For TIC 35652883, 419196489 and 289113974 neighbours inside the 5 x 5 pull the flux centroid 7 to 14 arcsec away, while the amplitude sits 3 to 7 arcsec from the star's catalogue position; their brightest neighbours within 63 arcsec (0.42, 0.23 and 0.21 of the target's flux at 42 to 51 arcsec) lie outside the pixels that vary. TIC 455246424 reads 11.8 ± 3.8 arcsec (half a pixel, with other modes nearby in frequency); TIC 302048865 is too weak in one sector to place (19 ± 11 arcsec) but has no neighbour above 0.1% of its flux within 63 arcsec.

## Cautions

- Per-sector frequency and half-sector phase errors are formal; the scatter between sectors is 2 to 3 times larger (`halves.csv`). The coherent frequencies and their errors rest on the sector phases, which do agree (chi2 near the degrees of freedom).
- The photometric period is the period of the heartbeat, that is the time between periastron passages. With apsidal motion this differs from the sidereal period, and forced modes with m ≠ 0 are displaced from its harmonics by m times the apsidal rate. The three significant or near-significant offsets (85290851, 348833346, 267288588) all have the oscillation fast; a slow change of the heartbeat's shape would bias the template shifts in a way not tested here.
- TIC radii and temperatures are catalogue values for the blend.

## What would settle it

- TIC 419196489 and 302048865: any third sector fixes the cycle count and repeats the phase test.
- TIC 35652883: radial velocities over a season (K1 = 24 km/s) to bring the period error below 0.00003 d.
- TIC 85290851 and 348833346: the next sector should continue the phase slip (about −5° and −10° per year); for 85290851 a change in the heartbeat's ω of 2.7° per year would confirm apsidal motion.
- TIC 455246424: more sectors to resolve the mode spectrum.

## Files

`teo_data.py` (coverage, light curves; `coverage.csv`, `coverage-output.txt`), `teo_fit.py` (`results.csv` one row per star, `sectors.csv` per-sector amplitude, frequency and phases, `harmonics.csv` series amplitudes with the heartbeat model's, `products.csv` every product's amplitude, `combs.csv` allowed frequencies, `fit-output.txt`), `teo_pixels.py` (`pixels.csv`, `pixels-output.txt`), `teo_checks.py` (`halves.csv`, `checks-output.txt`), `status.csv` (the table above). For the two-sector stars `results.csv` lists the first of several equally good comb teeth as f_puls; `comb_nearest_ratio` and `combs.csv` give the tooth nearest the harmonic, which the table uses. All scripts run from the repository root.

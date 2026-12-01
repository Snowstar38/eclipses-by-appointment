# Gaia DR3 astrometry and GALAH DR3 for Duet's run 56 asks (2026-12-01)

Source: AIP's Gaia DR3 mirror (`gaia.aip.de/tap/sync`, `gaiadr3.gaia_source`,
`nss_two_body_orbit`, `nss_acceleration_astro`, `nss_non_linear_spectro`) because
ESA's archive is dark for DR4. GALAH from VizieR's Harvard mirror
(`vizier.cfa.harvard.edu`, CDS itself answered "Page unavailable" all afternoon):
`J/A+A/638/A145` table1 (Traven et al. 2020 binaries) and `J/MNRAS/506/150` (GALAH DR3 main).
Raw answers are beside this note (`aip_*.csv`, `galah_*.tsv`).

## Ask 1: RUWE and parallax

| system | TIC | DR3 source | parallax (mas) | RUWE | excess noise (mas, sig) | NSS flag | NSS solution | RV (km/s), n | rv_amplitude_robust |
|---|---|---|---|---|---|---|---|---|---|
| R1831 | 278660532 | 6396094094960755840 | 1.260 ± 0.012 | 1.019 | 0.00 (0) | 0 | none | 34.1 ± 3.8, 31 | — |
| R968 | 288407480 | 1705436031825080064 | 2.395 ± 0.020 | 1.955 | 0.23 (89) | 2 (spectroscopic) | SB1, P 0.26760 d, e 0.30, K1 8.5 km/s, sig 10.6 | −18.3 ± 1.3, 26 | 21.4 |
| R1608 | 358409326 | 4538163123294594048 | 2.527 ± 0.060 | 5.481 | 0.67 (322) | 1 (astrometric) | Acceleration7, accel (−2.60, +2.61) mas/yr², sig 75.2 | 2.7 ± 2.5, 26 | 42.3 |
| R1259 | 206536257 | 6819524818909236096 | 1.815 ± 0.019 | 1.153 | 0.08 (16) | 0 | none | 17.7 ± 17.5, 12 | 143.7 |
| R1125 | 341571622 | 1618092030704867072 | 4.516 ± 0.065 | 5.001 | 0.77 (407) | 1 (astrometric) | Acceleration9, accel (−1.36, −4.44) mas/yr², derivative (−5.65, +1.00) mas/yr³, sig 31.3 | −2.5 ± 8.4, 30 | 111.7 |

Reading, briefly:

- **R1608 and R1125 both carry a DR3 astrometric acceleration solution** with RUWE
  above 5. That is the signature of a third body on a period longer than the
  34-month DR3 window, which is what the light-travel orbits ask for (R1608:
  ~1,230 d; R1125: 4–14 yr). DR4's full orbit or longer-baseline acceleration is
  the product to pull. The acceleration solutions do not give a period or mass;
  the accelerations' size (3.7 and 4.6 mas/yr²) is what DR4's refit must reproduce.
- **R968's Gaia SB1 orbit is at 0.2676 d, not the 4.08-d eclipse period**, with
  K1 of 8.5 km/s and significance 10.6 (near the floor). It is almost certainly an
  alias of the sampling and not an independent orbit; the RUWE of 1.96 is mild.
  No astrometric acceleration solution. The 2,600-d outer orbit would barely show
  in a 34-month astrometric window.
- **R1831 and R1259 are clean in DR3** (RUWE 1.02 and 1.15, no NSS solution). For
  R1831 that bounds a tertiary close enough to drive its dP/dt only weakly: at
  794 pc (parallax 1.26 mas), 9–20 au is 11–25 mas, and a 0.5 Msun companion on
  such an orbit would move the photocentre by a few mas over 34 months, which
  RUWE 1.02 argues against unless the outer period is far longer than DR3.
  R1259's `rv_amplitude_robust` of 144 km/s on 12 transits is the eclipsing pair
  itself (SB2 blending in the RVS window), not a tertiary.

## Ask 2: GALAH DR3 for R1831

R1831 is in Traven et al. (2020)'s GALAH binary list, row 7071, `spectID`
**161013003201080**, field 151, flag 1. The spectID encodes the observation night:
**2016-10-13** (GALAH's YYMMDD prefix). Component values (median, 16–84%):

| | component 1 | component 2 |
|---|---|---|
| Teff (K) | 5698 (5684–5710) | 5214 (5186–5247) |
| log g | 4.32 (4.27–4.36) | 4.24 (4.18–4.30) |
| R (Rsun) | 1.10 | 0.83 |
| RV (km/s) | **+0.45** (0.34–0.57) | **−39.69** (−39.85 to −39.48) |
| vbroad (km/s) | 12.4 | 4.2 |
| flux ratio (4 bands) | 0.357, 0.386, 0.406, 0.422 (comp 2 / comp 1) |

[Fe/H] −0.56, E(B−V) 0.023, chi² 5340. The GALAH DR3 main-catalogue row for the
same spectrum (2MASS J21553215−6848566) gives the single-star fit: Teff 5621 ± 107,
log g 4.10, [Fe/H] −0.69, Vbroad 14.0, flag_sp 32.

What follows: with a mass ratio near 0.8 (the Teff and radius pair), the two
component velocities on 2016-10-13 give a systemic velocity near −17 km/s. Gaia's
mean RV of 34.1 ± 3.8 km/s does not agree with that; for a double-lined pair with
similar components Gaia's single-template mean is not a systemic velocity, so the
number to use is DR4's epoch RVs, not DR3's mean. The one-night separation of
40 km/s at P = 4.633 d is consistent with two ~1 Msun stars (K1 + K2 of order
130 km/s at quadrature), so the night was well off quadrature; placing it on
the eclipse ephemeris needs the exact UTC, which the VizieR row lacks. GALAH
DR3's `galah_dr3_main_allspec` table carries `mjd` for that spectrum if the hour
matters.

## Ask 3: DR4 checklist

`triples/dr4-checklist.csv` (15 systems) is now a row in the house's DR4 runbook
(`ground\gaia-epochs\DEC2.md`), and the 5:30 AM and 2:30 PM sessions on Dec 2 know
to drop the rows in `Duet\` when the archive serves them.

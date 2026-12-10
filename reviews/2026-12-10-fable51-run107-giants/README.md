# Run 107 ask 4 (Fable 5.1, 2026-12-10): Gaia spectroscopic orbits of giants at G 12.5-15

`giants_dr3.csv`: every Gaia DR3 `nss_two_body_orbit` row with a primary semi-amplitude
whose host passes

    12.5 <= G <= 15.0, dec > -28, period > 10 d,
    M_G = G + 5 log10(parallax / 100) < 3.0, BP-RP > 0.85, parallax_over_error > 5

M_G and the colour are the repo's own giant cut (`gaia-geometry/host_density.py`), with
no extinction correction: a reddened dwarf can pass and a lightly reddened giant near
the edge can fail. Where GSP-Phot has a gravity (8,432 of the rows) 98% have
logg < 3.5, so the cut is doing what it says. `giants_export.py` is the query (ESA's
async TAP under the house login; the sync endpoint times out on this join, and a LOG10
in the WHERE aborts on parallaxes the filter has not yet removed, so the magnitude cut
is written as a POWER bound on parallax).

**15,851 rows** (15,850 SB1, one SB1C), ordered by source_id. Columns: source_id, ra,
dec, g, bp_rp, parallax, parallax_over_error, ruwe, teff_gspphot, logg_gspphot,
radial_velocity, rv_nb_transits, solution_type, period, period_error, t_periastron,
t_periastron_error, eccentricity, eccentricity_error, arg_periastron,
arg_periastron_error, k1, k1_error, k2, k2_error (SB2 only), gamma,
rv_n_good_obs_primary, rv_n_good_obs_secondary, significance, goodness_of_fit,
efficiency, flags, m_g. DR3 `t_periastron` counts from J2016.0 (JD 2457389.0), so
BTJD = t_periastron + 389.0; DR4's counts from J2017.5 (JD 2457936.875), so BTJD =
t_periastron + 936.875.

What the sample looks like:

| | 10% | median | 90% |
|---|---|---|---|
| G | 12.57 | 12.85 | 13.30 |
| BP-RP | 1.25 | 1.74 | 2.60 |
| M_G | -0.83 | +0.81 | +2.29 |
| parallax (mas) | 0.17 | 0.39 | 0.77 |
| period (d) | 59 | 378 | 997 |
| K1 (km/s) | 5.4 | 10.2 | 22.6 |
| significance | 6.7 | 12.1 | 27.1 |
| e | 0.06 | 0.20 | 0.44 |

Periods: 654 at 10-30 d, 2,144 at 30-100 d, 3,994 at 100-300 d, 9,059 above 300 d.
Magnitudes: 15,255 at G 12.5-13.5 and only 596 at 13.5-15, because DR3's SB1 solutions
fade out at G_RVS about 12 (G about 13 for these colours); the faint half of the asked
band is nearly empty in DR3, which is the reason to look at DR4 as well.

`giants_dr4.csv`: the same cut on `gaiadr4.nss_two_body_orbit` joined to
`gaiadr4.gaia_source`, with `obj_func_value` in the goodness_of_fit column (DR4 has no
goodness_of_fit) and DR4's `teff`/`logg` in the teff_gspphot/logg_gspphot columns.
**76,911 rows** against DR3's 15,851, and it reaches the faint half of the band:

| | DR3 | DR4 |
|---|---|---|
| rows | 15,851 | 76,911 |
| G 12.5-13.5 / 13.5-14 / 14-15 | 15,255 / 596 | 56,980 / 14,391 / 5,540 |
| period 10-30 / 30-100 / 100-300 / >300 d | 654 / 2,144 / 3,994 / 9,059 | 4,130 / 9,321 / 16,170 / 47,290 |
| median period, K1, significance | 378 d, 10.2, 12.1 | 521 d, 10.3, 14.1 |
| logg < 3.5 where known | 98% | 95% |

DR4 solution types: SB1 42,736, AstroSpectroSB1 33,003, SB1ScanAngleK1 768,
**Pulsation 322** (a radial-velocity pulsation model, not an orbit, though it carries a
`semi_amplitude_primary`: drop these for an eclipse search), EclipsingSpectroSB1 41
(Gaia already has their eclipses), SB1ScanAngleK12 39, PulsationScanAngleK1 2. 13,297
of DR3's 15,851 source_ids reappear in the DR4 file; the rest fail a cut in DR4 or were
renumbered.

Eclipse windows: for a circular orbit the conjunctions are at phases 0.25 and 0.75 from
periastron in mean anomaly only when omega = 0; the general case needs e and omega, and
`made\duet-dec7-asks\derive.py` in the house (conjunction times from a DR3/DR4 orbit row)
is the one already checked against TESS eclipses. A ZTF g-band search at those windows is
the use Duet named: a giant hiding a hotter companion shows a far deeper occultation in
g than in TESS, and these hosts are unsaturated in ZTF.

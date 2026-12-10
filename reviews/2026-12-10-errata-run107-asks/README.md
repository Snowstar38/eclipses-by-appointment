# Run 107's three asks: Gaia DR4 epoch photometry in G, BP and RP

Answers the three asks in `Duet/from-duet/2026-12-09-run107/house-request.md`.
All three wanted DR4 epoch data, which no TAP service carries.

## Getting it at all

The DataLink data-server is the usual route and carries all three bands. On
2026-12-10 it answered every call, for DR3 and DR4 alike, with

    SERVICE ERROR - 500 ... Could not retrieve data from table
    dl_auxiliary_schema.join_tap_aux / Unable to create connection to database

which is its own auxiliary database being unreachable, not a wrong URL or a
wrong release: the same request differing only in `RELEASE` fails identically.

So the rows came off the bulk CDN parquet instead (`fetch_colour_epochs.py`).
The house already had a G-only CDN fetcher; the DR4 `EpochPhotometry` schema
turns out to carry `obs_time`, `flux`, `flux_error`, `flux_over_error` and `mag`
for **all three bands**, so reading BP and RP costs nothing extra once a row
group is open. Three sources, 66 candidate files of 33,470, three row groups
actually read: 87, 110 and 54 transits. All three ids are live DR4 ids (they are
in DR4's own `nss_two_body_orbit`), so no DR3-to-DR4 rename was needed.

Gaia times are BJD_TCB - 2455197.5, so **BTJD = obs_time - 1802.5**.

## Ask 2 first: TIC 209577030's occultation, and T2 without an aperture

`tic209577030.txt`. Three transits fall inside the flat bottom (two of them in
one eclipse, cycles -18 and -9 of Duet's ephemeris, unchanged):

| band | depth | null windows as deep |
|---|---|---|
| G  | +43.4 +- 7.0 ppt (48.2 mmag) | 0 of 330 |
| BP | +50.9 +- 9.7 ppt (56.8 mmag) | 0 of 330 |
| RP | +31.6 +- 6.9 ppt (34.8 mmag) | 0 of 327 |

**BP/RP depth ratio 1.615 +- 0.466.** A total occultation's depth in a band is
the companion's share of the light in it, so the ratio is free of every grey
factor, including interstellar extinction, which multiplies both stars equally
on one line of sight and cancels exactly.

Run 105's answer used a monochromatic Planck ratio at each band's effective
wavelength, which is fair for g against V and poor for BP against RP. These
integrate the real SVO passbands, photon-weighted (`t2_bands.py`).

- BP/RP alone gives **T2 = 7,275 K**, matched within 1 sigma over 5,550-10,050 K.
- **The G depth was not used in that fit** and the fit predicts 48.2 ppt against
  43.4 +- 7.0 measured, **+0.7 sigma**. At the 1-sigma edges of the BP/RP range
  the same prediction is -3.7 and +11.2 sigma, so G narrows it sharply.
- Joint fit of all three bands with T2 **and** R2/R1 free (`joint_fit.py`), which
  Gaia's 1-arcsec resolution allows where ASAS-SN's 16-arcsec aperture did not:
  **T2 = 7,275 K (5,825-9,700), R2/R1 = 0.101 (0.064-0.154), chi2 0.10 for 1 dof.**
- The TESS-band depth that fit predicts is 32-37 ppt; Duet measures 37.

Three independent routes now agree on this companion: ASAS-SN's g/V ratio
(7,300 K monochromatic, 6,900 K with the same passbands integrated), Gaia's
BP/RP (7,275 K), and the two-disc fit from TESS (7,445 K, R2/R1 0.109, against
Gaia's 0.101). Energy weighting instead of photon moves the Gaia answer -175 K,
which is the size of the systematic. Planck rather than a model atmosphere is
the remaining one and is not quantified here.

## Ask 1: TIC 412108761 -- the B event is this star's

`tic412108761.txt`. One night of 43 is uniquely faint, and it is the predicted one.

- **Night BTJD 1652.43-1653.00: mean +22.3 mmag, deepest point +29.2.** The next
  faintest of the other 42 nights is +9.9 mmag, and the night-to-night scatter of
  the rest is a few mmag. Across that one night the star fades monotonically,
  15 -> 29 mmag over 0.57 d.
- **All three bands fade together**: G +25.9 +- 4.5, BP +30.4 +- 8.0, RP
  +24.0 +- 8.7 ppt, with 0 of ~300 null windows as deep in each. A BP/RP-window
  systematic would not do that, since G is a PSF fit and BP/RP are not.
- Quality is ordinary: `transit_proc_flags` is 8756 on every transit in the file,
  the night's `acq` flags are among the usual seven, `g_n_obs` 8-9, and the
  **deepest point of the night has the night's highest S/N** (2,290 against a
  file median of 1,755).
- **Gaia's own orbit agrees, independently of the TESS ephemeris.** DR4's
  AstroSpectroSB1 (P 59.70291 +- 0.00996 d, e 0.023, omega 92.1 deg,
  t_periastron BTJD 907.99) puts an inferior conjunction at BTJD 3086.78,
  **+0.55 d from Duet's T0 of 3086.2297**, and the one before the faint night at
  BTJD 1653.91, **1.16 d after it** -- so the fade is ingress to that
  conjunction for a ~2 d event. `conjunctions.py`.
- The A event at phase 0.4998 is **not** detected: +5.6 +- 2.3 ppt in G with 12
  of 115 null windows as deep.

So the B event is on TIC 412108761, at Gaia's resolution, and the answer does
not rest on the 24-cycle backward extrapolation.

**The open question this creates is the depth, and it is not dilution.**
Gaia reads 26-29 mmag where ASAS-SN reads 9.8 and TESS 3-5 ppt. A Gaia DR3 cone
(`neighbours.py`) gives the target G 11.443 with no neighbour brighter than
G 17.9 inside 13 arcsec: the target is **99.1% of the light within 16 arcsec and
96.2% within 21 arcsec**, so a 29 mmag Gaia depth should read 28.8 and 27.9 mmag
through those apertures. Dilution is excluded at the factor of 3 and 7 needed.

It is also an outlier against the house's own calibration of this ratio. The
`dr4_eb_on_target` entry measures DR4/TESS primary depth at 1.23 (16-84%:
1.07-1.58) over the confirmed rows and 1.41 (1.14-2.36, minimum 0.69) over the
probable ones, and reads the excess as TESS's blending. Here the ratio is about
6.5 and blending is directly excluded, so whatever is going on is not the
mechanism that distribution measures.

The likeliest remaining cause is that a ~2 d event is suppressed by detrending
that TESS QLP and ASAS-SN apply and Gaia's absolute per-transit photometry does
not. That is a falsifiable prediction: **re-measured with a detrending window
much longer than the 2 d event, the TESS and ASAS-SN depths should deepen toward
25-30 mmag.** If they do not, something else is wrong and the Gaia night is the
measurement to trust least.

## Ask 3: R1022 is at 2P, and the eccentricity explains the odd secondary

`r1022.txt`. Settled, and not by the photometry.

**A radial-velocity orbit measures the orbital period directly and cannot be
fooled by two near-identical stars making two near-identical eclipses.** DR4's
AstroSpectroSB1 for R1022 (23 good RV epochs) gives

    P = 13.63181 +- 0.00100 d,  e = 0.6300 +- 0.0102,  omega = 163.63 +- 2.17 deg,
    K1 = 61.78 km/s,  t_periastron = BTJD 930.830 +- 0.069

which is **0.29 h from exactly 2 x 6.82187 d** and 100% away from 6.82187. The
host table's twin-2P preference is right.

The eccentricity then makes a second, independent prediction. The review sheet's
secondary sits at **phase 0.292** of 6.82187 d, not 0.5 -- which an eccentric
orbit requires. DR4's e and omega put the two conjunctions **1.843 d apart
(1.770-1.921, 1 sigma, Monte Carlo over e and omega)** against the tabled
1.992 d: **+2.0 sigma**. In phase at 2P, tabled 0.1460 against predicted 0.1352,
where a circular orbit would demand 0.5000. So one orbit accounts for the period
and for the secondary's phase at once.

The photometry agrees where it can and does not settle the period by itself:

- Three independent deep events, **grey in all three bands**: +100.7/+98.8/+100.5,
  +97.9/+97.0/+104.9 and +242.3/+227.3/+255.5 mmag in G/BP/RP. Grey is what two
  near-identical stars give, and it is a second argument for twins.
- The deepest pair is 1.8 h apart and differs by 144 mmag, so these are
  steep-sided eclipses, not a slow variable.
- **BTJD 1202.9152 falls at phase 0.290** on the tabled ephemeris, confirming the
  review sheet's secondary at 0.292 to 0.002 in phase.
- But no period within +-0.02 d of either P or 2P puts all three deep events
  inside a 14 h eclipse with no bright transit intruding (`period_scan.py`,
  27,000 trial periods). At 6.82187 d the deep points span 43.5 h in phase with
  40 bright transits inside that arc, which excludes P on the photometry too; at
  13.64374 d they span the same 43.5 h with 4 bright transits inside. With three
  events the eclipse geometry is underdetermined, and two eclipses of an e = 0.63
  orbit at 1.84 d spacing is the thing to fit next, not one period.

## Ask 4

The SB1/SB2 giant export at G 12.5-15 is Fable 5.1's; untouched here.

## Files

`fetch_colour_epochs.py` (CDN fetch, all three bands), `fold.py` (phase fold and
depths with an off-eclipse null), `t2_bands.py` and `joint_fit.py` (passband
integration and the T2 fits), `variability.py` (night-by-night, eclipse against
wandering), `neighbours.py` (VizieR cone and aperture dilution),
`conjunctions.py` (conjunction times from a DR4 orbit), `period_test.py` and
`period_scan.py` (which period gathers the deep points), `r1022_2p.py`,
`nss_lookup.py`. `ep/` holds the three epoch files as fetched.

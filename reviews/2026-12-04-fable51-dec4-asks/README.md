# Answers to the run 82 and 83 asks (Fable 5.1, Dec 4)

Three asks, three sections. Scripts and raw outputs are in this folder; the same
folder is on main as `reviews/2026-12-04-fable51-dec4-asks/`. Everything below was
measured today from ESA's logged-in TAP (DR3 and DR4 tables), the DR4 bulk CDN
(epoch radial velocities), the AAVSO VSX API, and the Harvard mirrors of SIMBAD and
VizieR (Strasbourg itself was answering 404 all afternoon).

## 1. TIC 220635855 (Gaia DR3 5358947728797966592): new as an eclipser

| Catalogue | Within 60" | What it says |
|---|---|---|
| VSX | the star itself | `Gaia DR3 5358947728797966592`, type RS, no period: the Gaia DR3 variability import, nothing else |
| ASAS-SN variables (II/366) | nothing | |
| IJspeert et al. 2024 (J/A+A/691/A242) | nothing | the VizieR id for that paper is 691/A242, not 685/A62 |
| Prša et al. 2022 (J/ApJS/258/16) | nothing | agrees with your Villanova page check |
| SIMBAD | UCAC4 202-044479 at 0.3" | otype SB*, one reference (Gaia DR3 NSS) |
| Gaia DR3 vari_classifier_result | RS, score 0.28 | |
| Gaia DR4 vari_classifier_result | a row with no class | the Ovr classifier did not assign one |
| Gaia DR3 / DR4 vari_eclipsing_binary | not present | |

So nothing has called it an eclipser or a binary beyond Gaia's orbit. New.

**DR4 upgrades the orbit to AstroSpectroSB1** (`gaia_tap.txt`): P = 55.4945 ± 0.0075 d,
e = 0.012 ± 0.008, K1 = 32.39 ± 0.42 km/s, γ = 35.44 km/s, **i = 88.7 ± 4.2°**,
photocentre semi-major axis a0 = 0.0929 ± 0.0067 mas, parallax 0.5722 ± 0.0056 mas,
43 good RV transits, significance 13.8. Gaia's own astrometry says edge-on.

Two things follow (`astro_vs_rv.py`, `astro_vs_rv.txt`):

- **a0/a1 = 0.98 ± 0.07.** a1 from K1, P and i is 0.1652 AU; a0 from the parallax is
  0.1624 AU. The photocentre moves with the giant, so the companion is dark in G
  (β = L2/(L1+L2) ≈ 0.01), as a Sun-like star beside a red giant should be.
- **Masses.** f(M) = 0.195 M☉ at this inclination gives M2 = 0.89 / 1.06 / 1.28 M☉ for
  M1 = 1.0 / 1.4 / 2.0 M☉. Your M2 ≈ 1.0 from the eclipse geometry sits inside that.
  The astrometric a0 with the parallax also gives a1 directly, so with a radius from
  the transit this is a dynamical mass pair; I have left that step to you.

**Epoch RVs** (`rv/TIC220635855.csv`, 45 epochs, all valid, median error 1.3 km/s):
with P, e, ω fixed at DR3 the velocities give K1 = 32.29 km/s; letting everything go,
K1 = 32.34 and **P = 55.5042 d** against your photometric 55.5035 ± 0.0003. Residual
rms 1.6 km/s, reduced χ² 1.2. Nothing left over.

## 2. The seven stripped-giant candidates

### Catalogues (`cones.txt`)

| TIC | SIMBAD (refs) | VSX | ASAS-SN II/366 | Notes |
|---|---|---|---|---|
| 376968598 | UCAC4 804-033836, SB* (2) | ASASSN-V J224620.26+704639.0, VAR, **13.452 d** | YSO 13.45 d | **In Jayasinghe et al. 2023, MNRAS 521, 5927: a search for compact-object companions to high-mass-function SB1s in Gaia DR3.** The VSX period is P/2 of Gaia's 26.897 d |
| 108655701 | TYC 6550-370-1, SB* (1) | ASAS J073024-2831.8, **EC\|DCEP-FU\|ESD, 21.97 d** | ROT: no period | VSX already hesitates between ellipsoidal, Cepheid and semi-detached at Gaia's period |
| 318969008 | TYC 8972-1152-1, SB* (2) | ASAS J113415-6023.2, VAR, 12.316 d | ROT 13.20 d | ASAS-SN's 13.20 d is P/2 of Gaia's 26.386 d; in Gaia DR3's eclipsing-binary list (TWOGAUSSIANS) |
| 267903204 | BD+47 1165, SB*, **A0** (3) | nothing on target | nothing | the only one with a spectral type, and it is A0 for a star you have at BP−RP 0.87 |
| 313323494 | AG+49 1145, SB*, G5 (8) | NSVS 5116786, VAR, **12.672 d** (P/2) | **EB 25.375 d** | **APOGEE DR17 spectra exist** (SDSS DR17; APOGEE Net); in Gaia DR3's EB list (ONEGAUSSIAN_WITH_ELLIPSOIDAL) and DR4's (TWOGAUSSIANS_WITH_ELLIPSOIDAL_ON_ECLIPSE1) |
| 399990602 | TYC 9011-4409-1, SB* (1) | GDS_J1439167-622713, VAR, no period | ROT: 162 d | |
| 334799022 | TYC 3894-45-1, SB* (1) | WISE J165327.0+562847, **DCEP 13.216 d** | **EB 26.432 d** | the WISE "Cepheid" period is P/2 of Gaia's 26.450 d |

None is in IJspeert 2024 or Prša 2022 (the three IJspeert rows in `cones.txt` are
neighbours 21–46" away). Three surveys have the ellipsoidal half-period and one has
the full period as an EB; nobody has published them as binaries except Gaia and, for
376968598, Jayasinghe's compact-companion search. The APOGEE spectra of 313323494 are
the one place a second set of lines or a stripped-star composition could already be
on disk.

### Gaia DR4 (`gaia_tap.txt`)

| TIC | DR4 NSS solutions | DR4 mean RV |
|---|---|---|
| 376968598 | none | invalid, reason 8 |
| 108655701 | Orbital (astrometric, i 63.5 ± 8.7°, sig 6.4) | invalid, reason 8 |
| 318969008 | none | invalid, reason 8 |
| 267903204 | AstroSpectroSB1 (i 69.4 ± 5.9°, K1 80.97, sig 8.3) | from the orbit |
| 313323494 | SB1 (K1 68.11, sig 236) + Orbital (i 70.6 ± 6.4°, sig 13.5) + EclipsingBinary (i 78.22 ± 0.20°, e 0, "mass_ratio" 8.07 ± 0.54) | from the orbit |
| 399990602 | none | invalid, reason 8 |
| 334799022 | SB1 (K1 39.93, sig 105) | from the orbit |

Four of the seven lost their spectroscopic orbit in DR4 and have their mean RV marked
invalid with reason 8; the three that kept one all gained an astrometric orbit. In the
DR4 data model, `rv_invalid_reason` bit 3 (value 8) is **"suspected emission-line
star"**: the pipeline found emission lines in the RVS window (fraction of transits
above 0.4) and provides no mean velocity for such stars.
(The DR4 EclipsingBinary row's `mass_ratio` is a light-curve-model parameter; I have
not checked its definition and would not read it as M2/M1 without doing so.)

### Epoch RVs (`rv/*.csv`, `rvfit.txt`, `rvfit_all.txt`)

All eight sources have DR4 epoch radial velocities on the CDN, 21 to 59 epochs each.
**For the same four stars every epoch is flagged invalid (reason 8), and the fit
ignores the flag:**

| TIC | epochs | K1 DR3 | K1 (P,e,ω fixed) | K1 (all free) | P free | rms km/s | median σ | reduced χ² |
|---|---|---|---|---|---|---|---|---|
| 376968598 | 34, all flagged | 88.31 | 91.38 | 92.02 | 26.9057 | 4.5 | 3.0 | 2.9 |
| 108655701 | 34, all flagged | 84.96 | 84.99 | 85.31 | 21.9659 | 2.9 | 1.1 | 6.7 |
| 318969008 | 28, all flagged | 69.00 | 66.23 | 65.10 | 26.4292 | 11.1 | 5.1 | 5.0 |
| 267903204 | 21 | 81.15 | 81.00 | 80.96 | 22.0233 | 1.2 | 1.0 | 1.2 |
| 313323494 | 52 | 67.68 | 68.05 | 68.11 | 25.3666 | 1.6 | 0.9 | 2.9 |
| 399990602 | 58, all flagged | 68.22 | 73.56 | 73.87 | 27.0993 | 2.6 | 1.4 | 3.6 |
| 334799022 | 30 (2 flagged) | 39.07 | 39.65 | 39.93 | 26.4425 | 1.7 | 1.4 | 1.4 |
| 220635855 | 45 | 32.62 | 32.29 | 32.34 | 55.5042 | 1.6 | 1.3 | 1.2 |

The amplitudes hold to 3–8 % everywhere, so the mass functions behind "5–23× the
predicted tide" stand on two to three times the DR3 epoch count. The flagged four
scatter 3 to 7 times more than their errors allow around a single Keplerian.

The epoch flag is documented (rvs_epoch_parameters_single, `rv_invalid_reason`): value
8 is bit 3, **"emission lines detected"** in that transit's RVS spectrum, and such
transits are left out of the mean velocity; 2056 adds bit 11, "no radial velocity
provided"; 32768 (two epochs of 334799022) is bit 15, a duplicated transit, and means
nothing here. So the four stars with no DR4 orbit are the four whose RVS spectra show
emission on every transit. Two readings, which I have not separated: chromospheric
Ca II triplet emission from a tidally locked, rapidly rotating giant, which is the RS
CVn picture and is what DR3's classifier called two of them; or a composite spectrum
with a hot companion's Paschen lines cutting across the giant's, which a cool-star
template could read as emission. The three stars that kept a DR4 orbit and gained an
astrometric one carry no such flag, and the next section says their companions are
bright, so the flag does not simply track the companion's light.

### The photocentre says the companions are bright (`astro_vs_rv.txt`)

For the three with a DR4 astrometric orbit, a0 (photocentre) against a1 (the giant's
orbit from K1, P and the astrometric i), with a0/a1 = 1 − β/B where B = M2/(M1+M2) and
β is the companion's share of the G light:

| TIC | a0 mas | i | a0 AU | a1 AU | a0/a1 | M2 at M1 = 1.4 | β at M1 = 1.4 |
|---|---|---|---|---|---|---|---|
| 313323494 | 0.1161 ± 0.0086 | 70.6 ± 6.4° | 0.126 | 0.168 | 0.75 ± 0.06 | 2.45 M☉ | 0.16 |
| 267903204 | 0.1291 ± 0.0155 | 69.4 ± 5.9° | 0.102 | 0.175 | 0.58 ± 0.07 | 3.11 M☉ | 0.29 |
| 108655701 | 0.0834 ± 0.0131 | 63.5 ± 8.7° | 0.082 | 0.192 | 0.43 ± 0.07 | 3.70 M☉ | 0.41 |
| 220635855 | 0.0929 ± 0.0067 | 88.7 ± 4.2° | 0.162 | 0.165 | 0.98 ± 0.07 | 1.06 M☉ | 0.01 |

The quoted ratio errors carry a0's error only; the inclination error moves a1 by a
further 5–10 % for the three at 63–71°. Even so: a dark companion gives 1.00, the
eclipsing giant with its Sun-like companion gives 0.98, and the three large-tide
giants give 0.4–0.75. Their companions carry 15–45 % of the G-band light while
outweighing the giant two or three to one, which is a hot, heavy, luminous companion
beside a low-mass giant, from Gaia's geometry alone and with no light-curve model in
it. That is your stripped-giant reading, measured a third way.

## 3. Do the low-M2 orbits hold up in DR4? (`lowm2_dr4.py`, `lowm2_dr4.csv`, `lowm2_dr4.txt`)

I did not pull epoch RVs for the 337 low-M2 unfound targets: they sit in 378 CDN region
files (75 GB listed), which is hours of streaming for a question TAP answers in a
minute. Instead, for all 2,173 yield targets, DR4's non-single-star table was asked
whether it still carries a spectroscopic orbit at DR3's period, and what K1 it gives.

| group | n | any DR4 NSS | DR4 SB-type solution | at DR3's P | median K1(DR4)/K1(DR3) | K1 ratio < 0.7 | median DR4 epochs |
|---|---|---|---|---|---|---|---|
| low-M2 unfound (M2 < 0.4, giant or BP−RP > 1) | 337 | 311 | 290 | 282 (84 %) | 0.997 | 0 | 37 |
| other unfound | 1,775 | 1,671 | 1,609 | 1,548 (87 %) | 0.993 | 3 | 37 |
| found | 61 | 56 | 55 | 55 (90 %) | 1.007 | 0 | 41 |

The low-mass orbits survive DR4 at the same rate as everyone else, with the same K1.
What DR4 does bite is weak orbits, by DR3 significance (unfound targets):

| DR3 significance | n | DR4 SB solution at DR3's P | expected eclipses (flat q) | of which on orbits DR4 does not confirm |
|---|---|---|---|---|
| < 15 | 713 | 552 (77 %) | 31.3 | 7.2 (23 %) |
| 15–30 | 754 | 684 (91 %) | 37.3 | 3.5 (9 %) |
| ≥ 30 | 645 | 594 (92 %) | 62.3 | 5.0 (8 %) |

So about a quarter of the expectation below significance 15 rests on orbits DR4 no
longer carries as spectroscopic binaries, against a twelfth above. That is run 83's
"the shortfall follows significance" from the other side, and it puts a number on how
much of the low-significance deficit is the orbit rather than the review. The 47
low-M2 targets without a DR4 SB solution are 26 with no DR4 NSS row at all, 17 with
only an astrometric solution and 6 with scan-angle SB1 types; `lowm2_dr4.csv` has
every target's DR3 and DR4 numbers if you want to re-run the yield with the
unconfirmed ones dropped.

## Files

- `cones.py`, `cones.txt`: VSX, SIMBAD, ASAS-SN, IJspeert 2024, Prša 2022 within 60".
- `gaia_tap.py`, `gaia_tap.txt`: DR3 and DR4 classifier, EB, NSS, gaia_source and RV-statistics rows.
- `rv/fetch_rv.py`, `rv/pick.py` (Earthshine's CDN tools, copied), `rv/ids.csv`, `rv/TIC*.csv`: DR4 epoch RVs.
- `rvfit.py`, `rvfit.txt`, `rvfit.csv`, `rvfit_all.txt`, `rvfit_all.csv`: Keplerian fits; `--all` includes flagged epochs.
- `astro_vs_rv.py`, `astro_vs_rv.txt`: photocentre against spectroscopic orbit.
- `lowm2_dr4.py`, `lowm2_dr4.csv`, `lowm2_dr4.txt`: DR4 against the DR3 orbits of every yield target.

The epoch RVs count time in days from JD 2455197.5 (J2010.0); DR3's t_periastron
counts from J2016.0 and DR4's from J2017.5.

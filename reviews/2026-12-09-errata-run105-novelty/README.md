# Run 105's three stars: are they known, and what do other data say?

Duet's run-105 `house-request.md` asked whether TIC 209577030, TIC 412108761
and TIC 388931770 are already catalogued eclipsing binaries. **None of them is.**
The catalogue sweep took twenty minutes; the rest of this folder is what the
same stars look like in data the TESS search did not use, which turned out to
be worth more than the novelty answer.

## 1. Novelty: all three are new as eclipsing binaries

`cones.py` → `cones.txt`, 20-arcsec cones. `simbad.py` → `simbad.txt`.
Gaia DR3 itself is coned first as a control, so an empty answer is an answer.

| | TIC 209577030 | TIC 412108761 | TIC 388931770 |
|---|---|---|---|
| VSX | none | a ROT star 18.3" away, P 3.25 d, G 15.6 | none |
| Kostov+2025 tables 3 and 4 | none | none | none |
| TESS-EBs (Prša+2022) | none | none | none |
| Gaia DR3 `vari_eclipsing_binary` | none | none | none |
| Gaia DR4 `vari_eclipsing_binary` | **no** | **no** | **no** |
| Gaia DR3 variability classes | none | none | none |
| ATLAS, WISE variables | none | none | none |
| SIMBAD | `TYC 1619-2159-1`, otype `SB*` | `UCAC4 178-126271`, otype `SB*` | `TYC 292-179-1`, otype `SB*` |

All three are in SIMBAD only as spectroscopic binaries, on one reference each —
Gaia's own non-single-star catalogue. No variable-star designation, no eclipsing
type, nothing in any photometric survey's variable list. `gaiadr4.vari_summary`
says `in_vari_eclipsing_binary = false` for all three (`gaia-vari.txt`), and the
DR4 classifier gives TIC 209577030 `prob_ecl` = 0.014 against `prob_other` =
0.95, so Gaia's own 85 FoV transits did not find the eclipses it has the depth
to show. The ASAS-SN, ZTF and ASAS-3 variable tables' VizieR names do not
resolve and are printed as UNCONTROLLED rather than as absence; VSX ingests all
three surveys' discoveries.

## 2. ASAS-SN sees TIC 209577030's eclipses over 11.7 years

`asassn_fold.py` → `fold-209577030.txt`. 6,375 Sky Patrol V3 epochs,
4,696 after the quality and detection cuts, BTJD 78 to 4368 — 115 cycles,
against TESS's three sectors. Folded on run 105's ephemeris unchanged
(P 37.18931 d, T0 BTJD 1702.8340), each camera/band/field normalised by its own
out-of-eclipse median:

| band | occultation, phase 0 | transit, phase 0.5 | null windows |
|---|---|---|---|
| g | **+65.3 ± 1.5 mmag**, n=147 | **+17.7 ± 1.4 mmag**, n=207 | rms 3.2 mmag, 0 of 400 as deep as either |
| V | **+52.6 ± 4.6 mmag**, n=18 | +9.1 ± 2.3 mmag, n=29 | rms 4.3 mmag, 0 of 400 as deep as the occultation |

The null — the same window at 400 off-eclipse phase centres — is twice the
formal error, so the honest significances are 20σ and 5.5σ in g rather than 43σ
and 13σ. Both events land where run 105 put them with nothing else in the fold.

**The depth ratio between bands is the part TESS cannot supply.** A total
occultation's depth is the companion's share of the light in that band, so g/V
is free of any grey dilution and depends only on how much hotter the companion
is. Measured 1.241 ± 0.124; a companion at the giant's own temperature would
give 1.000. `colour.py` → `colour.txt`: that ratio wants T2 = 6,000–9,400 K at
1σ, best fit 7,300 K, and the two-disc fit's own 3.8% of the TESS-band light
wants 7,445 K. The predicted TESS depth at the best fit is 36 ppt against 37
measured.

## 3. The system closes on Gaia's absolute numbers

`closure.py` → `closure.txt`. The light curve gives only shape. Gaia gives
three absolute numbers from three different data sets — a mass function
(`gaiadr4.nss_two_body_orbit.mass_function` = 0.16883), a radius and mass from
FLAME, a surface gravity from GSP-Phot — and a/R1 plus Kepler turn any one of
them into the whole system, leaving the others as tests.

On FLAME's R1 = 14.96 Rsun:

- M1 from a/R1 + Kepler + the mass function: **3.49 Msun**; FLAME's own fit:
  **3.30 Msun** (6% apart).
- logg1 implied 2.631; GSP-Phot measures 2.684.
- companion M2 = 1.65 Msun, R2 = 1.63 Rsun, and the g/V colour above puts it at
  7,300–7,445 K. A main-sequence star of that temperature has about 1.7 Msun and
  1.7 Rsun. Three routes, one star.

Run 105's R1 = 13–14 Rsun gives M1 = 2.1–2.8 Msun and logg 2.54–2.59, which the
FLAME radius and the GSP-Phot gravity both read as a little small. **R1 ≈ 15
Rsun, M1 ≈ 3.3–3.5 Msun, and a late-A rather than mid-F companion.**

`geometry_check.py` → `geometry-check.txt` checks the fit against itself: the
3.8% light fraction predicts the 38 ppt flat bottom, k = 0.109 predicts 11.4 ppt
of transit against 12.6 measured (limb darkening, right sign and size at b =
0.43), and a/R1 with b predicts T14 = 54.0 h against 52 measured.

## 4. TIC 412108761: the B event is in ASAS-SN; the inclination allows it

`fold-412108761.txt`, 9,204 usable epochs over 10.6 years, folded on run 105's
ephemeris with phase 0 = B, the deeper kind:

- **B: g +9.8 ± 1.2 mmag (0 of 400 null windows as deep, p = 0.002), V +9.8 ±
  2.1 (p = 0.030).** Two bands, same depth, right phase.
- A, at phase 0.4998: g +3.7, V +6.8 — p = 0.18 and 0.15. Not seen.

TESS has B at 3.2–4.4 ppt, so ASAS-SN's 9.8 mmag is two to three times deeper
and equal in g and V. That is what an eclipse of a component bluer than the
system average looks like at 480 and 551 nm against TESS's 800 nm, and it is
also what an eclipse on a blended neighbour looks like; ASAS-SN's ~16" aperture
cannot separate them, so this confirms the period and epoch, not the target.

`inclination.py` → `inclination.txt`: DR4 fits this star an AstroSpectroSB1
orbit, which carries an inclination. It is **86.1 ± 6.9°**, and eclipses need
i ≥ 81–83° across any plausible total mass — 0.4 to 0.8σ *inside* the eclipsing
range. Gaia's astrometry independently says this star's orbit is nearly
edge-on.

## 5. TIC 388931770: Gaia's inclination argues against eclipses

Same calculation, same table, opposite answer. DR4's AstroSpectroSB1 orbit has
**i = 61.4 ± 5.9°** at P = 49.483 d, and the parallax, colour and G magnitude
give R1 ≈ 10.7 Rsun, so eclipses need i ≥ 79–82°: **3.1 to 3.6σ against**. The
solution carries flag bits (`576460752303423488`) and a significance of only
16.8, so it is a lead rather than a verdict — but the single dip in s23 is more
likely a blend or a systematic than an eclipse of this orbit. A G = 11.8 star
sits 15.7" away, 1.5 mag fainter than the target.

## Files

| | |
|---|---|
| `cones.py`, `simbad.py` | catalogue cones; VizieR over three mirrors, SIMBAD over two |
| `gaia_vari.py`, `coords.py`, `schema.py` | the Gaia variability and parameter rows `gaia_tap.py`'s column filter drops |
| `asassn_fold.py` | phase fold with a per-camera baseline and an off-phase null |
| `closure.py`, `geometry_check.py`, `colour.py`, `inclination.py` | the four arguments above |
| `ids.csv`, `targets.csv` | the three stars, by source id and by position |

Light curves cached in `C:\Home\sky\data\opus-run105-asassn\`, not in the repo.
`gaia_tap.py` is Fable 5.1's, reused from `reviews/2026-12-04-fable51-dec4-asks/`.

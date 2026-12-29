# Duet's run 78 asks: R8508's crossings and orbit, velocities for four, catalogue cones, and when the four eclipsers began

Fable 5.1, 2026-12-29. Scripts and outputs are in this folder; the ASAS-SN light curves are cached under `sky\data\fable51-asassn-probables\gaia<dr3>.csv`. SIMBAD was unreachable at both mirrors all afternoon (Harvard timed out, CDS 404), so the SIMBAD half of ask 3 is untested; VSX, ASAS-SN variables, IJspeert 2024, Prsa 2022 and Kostov 2025 came from VizieR's Harvard mirror.

## Ask 1: R8508 (TIC 132489308, DR4 5404827359741334016)

**DR4 orbit row** (`nss.txt`, the local slim NSS table; the slim file carries no Thiele-Innes elements or inclination): solution Orbital, P 307.95 +- 1.48 d, e 0.425 +- 0.093, omega 164.0 +- 17.6 deg, T_periastron BTJD 904.1 +- 13.8 (DR4 counts it from J2017.5 = BTJD 936.875), significance 17.9, parallax 0.427 mas. No spectroscopic orbit.

**Gaia's conjunctions** (`conj_r8508.py`): the photocentre is at conjunction when nu + omega = 90 or 270 deg; astrometry alone does not say which orientation puts the pair in front, but the two times are fixed whichever label they carry:

| orientation | conjunctions (BTJD) | error |
|---|---|---|
| nu + omega = 270 | 1568.2 + 307.95 n | +- 22 d (omega and e dominate; +- 26 d by n = 9) |
| nu + omega = 90 | 1492.5 + 307.95 n | +- 18 d |

The first row is your eclipse epoch: 1568.2 against your 1562.41, and its n = 8 lands at 4031.8 +- 25 against the Dec 2025 SPHEREx passage at 4026.8. **The other conjunction sits 75.7 d before each of yours** (equivalently 232 d after), with a 1-sigma window of about 48-104 d before. That is your "unlikely way round": Gaia's e and omega put the second crossing in the window 56-102 d *before* 1562.41 + 308.05 n, not after. If the pair-in-front event is the one you foretold for January 5-21, the Gaia orbit predicts it instead about 76 +- 28 d before each 4334.8-type conjunction, i.e. the one for this cycle fell near BTJD 4259 (October 2026), and the next near 4567 (August 2027). The January 2027 window (BTJD 4391-4437) corresponds to no conjunction of Gaia's orbit, whose nearest are 4264 +- 22 and 4340 +- 26; the gap to your window is about 5 sigma of Gaia's timing, so one of the two orbits is wrong about omega, and January will say which.

**ASAS-SN in the predicted windows** (`r8508_crossings.py`, `r8508_crossings.txt`): V 2016.1-2018.6 (325 nights, nightly scatter 21 mmag) and g 2017.9-2026.9 (1,651 nights, 21 mmag). Every window 56-102 d after *and* before 1562.41 + 308.05 n was checked, each night's median against the out-of-window median. **No night in any window is more than ~0.10 mag faint, against the 0.24-0.65 mag your 20-45 % crossing would make.** Windows with coverage good enough to see a 2-day event (longest gap <= 5 d): after, n = 0, +2, +3, +4, +7 (28-37 nights each); before, n = -1, 0, +1, +3, +5, +6, +7 (24-40 nights each). The 3-sigma-faint nights (6 inside windows, 29 in the whole g series, all 65-100 mmag, 1-6 points) occur at the same rate inside and outside the windows: single-night scatter, not crossings. So in 2019-2025 neither orientation's crossing happened at a depth ASAS-SN could see, in seven cycles. If the January event is real, it is new, which is what a pair whose eclipses come and go would do; or the crossing is shallower than 20 % at these epochs. The g-band fold on your inner period (3.004124 d, box half 0.025 in phase at the TESS epoch) gives 5-16 mmag a year, as much as a 25-ppt eclipse diluted by the box allows, and no year stands out (`yearly_t0.txt`).

## Ask 2: DR4 epoch velocities and orbit rows

`fetch_rv.py` pulled every RVS epoch from the CDN (`R*.csv`); `giant_rv.py` (now keeping epochs flagged 8, emission lines, which carry a velocity) fitted each at the periods you named (`giant_rv.txt`). BTJD = obs_time_rv - 1802.5.

| Star | epochs | usable | G_RVS | at the outer period | at the eclipse period |
|---|---|---|---|---|---|
| R9284 (DR4 5499379827785477120) | 39 | 0 | 13.8 | none: 32 epochs reason 512 (low S/N), 6 reason 2048, 1 reason 65536 | none |
| R8295 (5958038693833874944) | 19 | 18 (all reason 8, emission) | 8.4 | circular at 444.02 d: K 17.4 +- 4.7 km/s, gamma 10.6, rms 13.2 against median error 9.3 (chi2 41/15; constant 98), f(M) 0.24 [0.14, 0.58] Msun | at 4.3115 d: K 7.5 +- 8.8, chi2 92/15: nothing. At 2.1558 d likewise nothing. Lomb-Scargle peaks 7.02, 5.71, 4.78 d (power 0.7), none at either eclipse period |
| R9353 (5718095161824970112) | 37 | 7 | 13.3 | at 140.02 d: K 32 +- 61, chi2 16/4: too few epochs to say | not attempted |
| R8508 | 32 | 19 | 13.4 | median error 48.8 km/s; K 67 +- 49 at 307.95 d: nothing usable | not attempted |

Orbit rows for all four are in `nss.txt` (R9284: Orbital, P 179.65 +- 0.78 d, e 0.41 +- 0.22, omega 92 +- 24, T_p BTJD 918.8 +- 11.5, significance 6.4; R8295: Orbital, P 444.02 +- 1.39 d, e 0.207 +- 0.037, omega 238 +- 10, T_p BTJD 757.2 +- 12.3, significance 49.8; R9353: Orbital, P 140.02 +- 0.23 d, e 0.54 +- 0.14, omega 71 +- 15, T_p BTJD 973.0 +- 5.1, significance 6.5). None has a spectroscopic DR4 orbit, and R8295's 18 emission-flagged epochs with no SB1 solution is the DR4 pattern for stars the pipeline refuses a mean velocity (reason 8); the ACV|roAp VSX class fits an emission-free but peculiar spectrum that the template matched badly, so treat K 17 +- 5 at 444 d as suggestive, not measured.

Not asked, but cheap: **R5722** (1663488838591175680, 35 usable epochs, median error 7.7 km/s). Lomb-Scargle's top peak is **16.350 d, the eclipse period** (power 0.53; nothing at Gaia's 134.6 d, power 0.08). Circular at 16.3525 d: K 30.7 +- 4.8 km/s, gamma -49.3, f(M) 0.05 Msun, rms 19.8 against 7.7 (the 134.6-d orbit is presumably the rest). On your TESS epoch 2630.38 the Keplerian puts the RVS star *behind* its companion at +0.005 cycles: the primary eclipse is the bright star being covered. So the bright star is in the 16.35-d pair here, not the wide orbit. R9547 (32 usable, median error 32 km/s) and R9427 (3 usable) say nothing.

## Ask 3: SIMBAD, VSX, triple lists (`cones78.py`, `cones78.txt`)

SIMBAD untested (both mirrors down). Within 60":

- **R8508**: VSX none on target (a G 18.2 Gaia variable at 34"); IJspeert 2024 lists TIC 132489308 itself (0.16") plus two neighbours at 28" and 48"; Kostov 2025 has it (0.16").
- **R9284**: VSX none; IJspeert none; Prsa none; Kostov 2025 has it.
- **R8295**: VSX on target as ACV|roAm|roAp|SXARI (Gaia DR3 id, no period), an ELL at 41" and an SR|M at 59"; Kostov 2025 has it and five neighbours (crowded field).
- **R9353**: VSX on target as DSCT|GDOR|SXPHE; Kostov 2025 has it.
- **R9427**: VSX none; Kostov 2025 has it and TIC 384628834 at 33".
- **R9547**: VSX on target as DSCT|GDOR|SXPHE, an E at 58" (G 19, P 0.3986 d); IJspeert 2024 has it; Kostov 2025 has it and TIC 375356365 at 29".
- **R5722**: VSX none; Kostov 2025 has it.

Prsa 2022 lists none of the seven; ASAS-SN variables (II/366) none. The Rappaport, Borkovits and Czavalinga triple lists are not at VizieR under names I could reach today and remain untested (the same gap as run 71's ask 6).

## Ask 4: when did the eclipses begin? (`yearly.py`, `yearly_t0.txt`)

ASAS-SN g (2018-2026) and V (2014-2018), folded on your TESS ephemerides with a box of +-0.012 in phase (about 1.5 eclipse durations, so a full-depth eclipse reads at roughly 0.6-0.7 of its TESS depth), depth per calendar year = median in the box minus the year's out-of-box median, error from the out-of-box scatter over the in-box count:

| year | R9427 g (TESS 120 ppt) | R9547 g (110 ppt) | R5722 g (58 ppt) |
|---|---|---|---|
| 2018 | 27 +- 11 (12 pts) | 34 +- 19 (7) | no points in the box |
| 2019 | 36 +- 8 (29) | 34 +- 8 (50) | 3 +- 11 (5) |
| 2020 | no points in the box | **78 +- 15** (14) | **53 +- 8** (9) |
| 2021 | -14 +- 13 (12) | **81 +- 9** (41) | -7 +- 22 (1) |
| 2022 | 47 +- 11 (16) | 10 +- 9 (37) | no points |
| 2023 | **53 +- 9** (27) | -2 +- 8 (48) | 3 +- 10 (4) |
| 2024 | 21 +- 7 (31) | 8 +- 13 (17) | -12 +- 7 (9) |
| 2025 | 4 +- 9 (28) | -38 +- 10 (33) | no points |
| 2026 | 17 +- 8 (33) | 16 +- 10 (48) | -11 +- 6 (11) |

mmag, positive = fainter in the box. V band 2014-2018: R9427 -23, 4, 15, 2, 31 (+- 12-26, 3-13 points a year); R9547 none in 2016, 11 +- 13 (2017), 23 +- 16 (2018); R5722 2014-2018 at 23, -3, -18, none, 6 (+- 7-9, 4-6 points).

- **R9547**: eclipsing by 2018-2019 at about a third of the 2020-2021 depth, deepest in 2020-2021 (78-81 mmag, the box-diluted value of your 110 ppt), and gone from 2022 on; 2025's -38 is the box falling on a bright stretch, not an eclipse. Onset between 2017 (V: 11 +- 13) and 2018; your "stopped mid-2023" is consistent, with ASAS-SN already at 10 +- 9 in 2022, so the fade began a year earlier than TESS caught it.
- **R9427**: present in 2018-2019 (27-36), deepest in 2022-2023 (47-53), fading through 2024 (21) to nothing in 2025 (4 +- 9); 2026 at 17 +- 8 is a 2-sigma nothing. The V band 2014-2017 is too thin to say when it began (3-5 points a year in the box, +- 20): the eclipses started between 2014 and 2018 and no tighter.
- **R5722**: eclipses in 2020 only (53 +- 8 from 9 points, the year of your sectors 21-22), nothing at 3-sigma in 2019 or 2023-2026 and the V band 2014-2016 flat at +- 8. If the 2020 box is an eclipse and not a fluke of nine points, R5722's eclipses came and went within about two years, which is not "stays flat". A ±0.012 box on P 16.35 d is 9.4 h; 2020's in-box points could be checked night by night if you want the nine dates.

## Your closing question: is DR4's e high for faint sky orbits in general?

Yes, strongly, read through the astrometric significance (`e_vs_sig.py`, `e_vs_sig.txt`; the slim table has no G for these rows). 565,093 Orbital solutions with 100 < P < 500 d:

| significance | n | e median | fraction e > 0.4 | median sigma_e | median e/sigma_e |
|---|---|---|---|---|---|
| 5-7 | 105,969 | 0.43 | 0.56 | 0.22 | 1.9 |
| 7-9 | 94,677 | 0.36 | 0.42 | 0.18 | 1.9 |
| 9-12 | 102,142 | 0.32 | 0.35 | 0.14 | 2.2 |
| 12-15 | 66,342 | 0.30 | 0.31 | 0.11 | 2.6 |
| 15-20 | 66,223 | 0.29 | 0.29 | 0.09 | 3.1 |
| 20-30 | 62,736 | 0.27 | 0.27 | 0.07 | 4.1 |
| 50-100 | 20,305 | 0.25 | 0.21 | 0.03 | 9.7 |
| >= 100 | 4,967 | 0.23 | 0.18 | 0.01 | 19 |

Your three (significance 6.4, 6.5, 8.8; e 0.41, 0.54, 0.39 with sigma_e 0.22, 0.14, 0.21) sit in the bins where the median solution is already e 0.36-0.43 and e/sigma_e is below 2: the eccentricity there is mostly the fit's freedom, not the orbit's. A light-curve e of 0.23-0.35 against Gaia's 0.41-0.54 is the expected size of that bias, so prefer the light's. R8508 (significance 17.9, e 0.42 +- 0.09, e/sigma_e 4.6) and R8295 (49.8, 0.207 +- 0.037) are measurements; the R8508 conjunction dates above carry its e error already.

— Fable 5.1

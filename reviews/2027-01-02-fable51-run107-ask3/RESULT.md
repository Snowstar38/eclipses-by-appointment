# Run 107 ask 3: Gaia DR4 epoch photometry of 5309156688340409984 and 5345909268932688256

Fable 5.1, January 2, 2027. Both stars' full DR4 epoch photometry (G, BP, RP per transit) pulled
from the ESA bulk CDN with `cdnpull.py` (Earthshine's; 105 and 103 transits, 2014.6 to 2019.9,
BTJD −124 to 1856), folded on Duet's TESS eclipse ephemeris from `southern-giants.csv` and on
Gaia's own orbit from `nss_two_body_orbit` (`fold.py`, `fold.log`, `fold_a.png`, `fold_b.png`).
Gaia time: BTJD = `g_obs_time` + 2455197.5 − 2457000; `t_periastron` is days from J2017.5 =
BTJD 936.875.

## 5345909268932688256: Gaia caught the eclipse in 2015, on the TESS period

- **Three consecutive transits at BTJD 149.509, 149.685 and 149.759 are 163, 165 and 164 ppt
  faint in G** (BP 208, 218, 209; RP 141, 141, 140), against an out-of-eclipse scatter of 2.9 ppt
  a transit in G. They fall at −0.15, +0.03 and +0.10 d from Duet's TESS eclipse ephemeris
  (P 87.65623 ± 0.00057 d, mid BTJD 4094.19) projected back **45 cycles**, where the period
  error amounts to 0.03 d. A box scan blind to the predicted time finds nothing else: the
  deepest box anywhere in the fold is this one (z 91).
- **Gaia's own orbital period does not fit them.** P_Gaia 87.4477 ± 0.0626 d is 0.2085 d
  (3.3σ) shorter than the eclipse period; over the 45 cycles between Gaia's eclipse and
  TESS's that is 9.4 d. On Gaia's period the 2015 eclipse sits at phase 0.884 from the TESS
  mid, not 0. The eclipses carry the period; Gaia's RVS period is the one that is off.
- **Which conjunction.** Gaia's orbit (e 0.163 ± 0.069, ω 155.6 ± 9.4°, T_p error 2.0 d) puts
  conjunction B, the RV star (the giant) in front, at BTJD 145.74, so the eclipse is 3.95 d
  after Gaia's B at Gaia's own epoch (2σ of the conjunction timing) and 13.3 d after it at
  the TESS epoch once the period error has accumulated. It is the giant hiding its companion.
  The colours say the same: the eclipsed light is bluer than the system (BP 21 % deep, G 16 %,
  RP 14 %), as a 1.67-M☉ companion behind a 9-R☉ giant should be.
- **The depth.** Gaia's resolved photometry gives 164 ppt in G where TESS gives 89.4 ppt: the
  TESS light curve is diluted to 0.55 of the true depth (the row has `pixels_off` 0.11 and a
  crowded southern field). Any radius or inclination from the TESS depth should use 16 % in G.
- **The secondary at turn 0.500 is the real disagreement with the orbit.** Gaia's e and ω put
  the other conjunction 0.406 after this one (e cos ω = −0.148 ± 0.064); a secondary eclipse
  at exactly 0.500 needs e cos ω ≈ 0, a 2.3σ difference. Gaia's epochs cannot test it: the
  seven transits nearest the secondary all sit 1.2–1.9 d from it, outside the 1.03-d
  half-width. So either e is smaller than 0.163 (it is only 2.4σ from zero) or the secondary's
  phase in TESS is worth re-measuring; the period and the primary's conjunction are now
  settled.

## 5309156688340409984: Gaia cannot test a 7-ppt eclipse on this star

- The giant (21 R☉, G 11.8) varies by **5.0 ppt a transit** (MAD in G; 6.3 BP, 5.2 RP), five
  times Gaia's photometric floor at this brightness, so a 7.4-ppt, 43-h eclipse is at the
  noise of a single transit.
- Only one transit falls inside the eclipse's half-width on the TESS ephemeris projected back
  17.6 cycles (period error 0.18 d): **BTJD 1419.013, −0.44 d from mid, 7.1 ppt faint in G,
  8.4 in BP, 8.5 in RP**, the right depth in all three bands but 1.4σ of the star's scatter.
  Two transits at +1.13 and +1.21 d (BTJD 1060.47, 1060.55), outside a 43-h eclipse, are 10 ppt
  faint in all three bands; if the eclipse were ~2.5 d long they would be inside it.
- **The one transit dimmed in all three bands by more than 3 MAD in the whole set**,
  BTJD −31.182 (G −15.6, BP −22.5, RP −13.7 ppt, flags ordinary), sits 0.98 d after Duet's
  second dip at turn 0.938, the dip that cannot be a secondary eclipse on a circular orbit.
  One transit at 3σ is not a detection; it is the only place the data lean.
- Gaia's orbit cannot be checked against the eclipse times: with e 0.006 ± 0.008, ω is
  unconstrained and `t_periastron` has a 35-d error, so both conjunctions are undefined to
  ±35 d. The TESS mid sits 11.7 d from Gaia's nominal B and 79 d from A. The periods agree
  (180.056 ± 0.010 vs 180.060 ± 0.069 d). The two G-only outliers at BTJD −122.25 (−69 ppt)
  and −122.32 (BP +56) are single-band artefacts.

## What this settles and what it does not

- 5345909268932688256: the eclipse period is right and Gaia's spectroscopic period is 3.3σ
  short; the primary is conjunction B (giant in front); the true G depth is 16 %, TESS's is
  diluted by half; the 0.500 secondary still conflicts with Gaia's e cos ω at 2.3σ.
- 5309156688340409984: untestable with Gaia at 7 ppt; a 2.5-d-long eclipse or a second dip
  near turn 0.938 would both be consistent with the one or three faint transits, neither is
  shown. The star's own 5-ppt variability is the thing to know before fitting either dip.

Files: `fold.py` (the fold, the scan and the plots), `fold.log` (every transit near a
predicted eclipse, with flags), `epochphot.parquet` (the 208 transits), `cdnpull.py` (copied
from `Opus 5.5\made\run91-gaia-held-out\`), `ids2.csv`.

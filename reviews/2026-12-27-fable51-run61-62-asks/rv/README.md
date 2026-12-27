# DR4 epoch velocities for five eclipsing giants (runs 61 and 62)

Gaia DR4 `RvsEpochParametersSingle` rows pulled from ESA's CDN (`fetch_rv.py`, ids in
`ids.csv`), fitted at the photometric period with `giant_rv.py`: a circular orbit by linear
least squares, a Keplerian on a grid of e and omega, bootstrap errors on K, a Lomb-Scargle
scan of the velocities alone, and for the three with a tabled mid-eclipse the time the
primary stands in front of its companion (the velocity rising through gamma) against that
epoch. Output in `giant_rv.txt`; per-epoch phases in `<label>_fit.csv`. Gaia's
`obs_time_rv` is BJD − 2455197.5; BTJD = obs_time_rv − 1802.5.

| Gaia DR3 | P (d) | epochs | K (km/s) | rms (km/s) | f(M) (Msun) | velocities' own period | primary in front vs mid-eclipse |
|---|---|---|---|---|---|---|---|
| 2031283758848615168 | 275.926 | 23 | 19.9 ± 0.6 | 2.6 | 0.22 [0.20, 0.24] | 274.9 d | +2.0 d circular, −1.1 d Keplerian (e 0.05): 0.004–0.007 cycles |
| 4255056952441657856 | 281.346 | 19 | 23.6 ± 1.6 | 3.1 | 0.38 [0.35, 0.42] | 281.1 d | −0.5 d circular (e unconstrained: the Keplerian drops χ² by 1) |
| 524923176282013824 | 542.129 | 51 | 34.9 ± 0.6 | 2.7 circular, 1.3 Keplerian | 2.39 circular, 2.34 at e 0.10 | 541.3 d | +1.2 d Keplerian (e 0.10, χ² drop 277), +18 d circular |
| 4309152855728486272 | 95.939 | 40 | 86.3 ± 2.8 | 15.5 on 9.7 errors | 6.4 [5.9, 7.1] | 95.74 d | no tabled epoch |
| 1978157487242562816 | 44.454 | 45 | 77.9 ± 1.3 circular, 79.2 Keplerian (e 0.05) | 7.2 / 6.6 | 2.17–2.28 | 44.43 d | no tabled epoch |

Readings:

- **2031283758848615168** (the lobe-filling giant with 38-d total eclipses). The mass
  function 0.22 Msun is what the finding's 0.8 + 0.9 Msun pair predicts (0.25), and the
  giant stands in front of its companion within a day of the ZTF mid-eclipse, so the giant is
  the one doing the hiding. Gaia's RVS light is the giant's. The orbit is circular within
  the data (e 0.05 does not lower χ²).
- **4255056952441657856** (its quieter relation). f(M) 0.38 Msun matches the finding's
  0.37 + 0.8 Msun (0.37); in front half a day from mid-eclipse. With 19 epochs the
  eccentricity is open; the circular fit is the one to quote.
- **524923176282013824** (the heavy hot companion). K 34.9 ± 0.6 and f(M) 2.39 are DR4's
  orbital solution (35.0, 2.36) recovered from the epochs; the eccentric fit (e 0.10) is
  strongly preferred and puts the giant in front 1.2 d from the centre of the 59-d dip,
  0.002 cycles. So the cool giant covers the companion at the dip, as a ζ Aurigae pair
  should, and the mass function stands at 2.3–2.4 Msun whatever the giant weighs.
- **4309152855728486272** (disc, f(M) 6.4 ± 0.9 in the finding). The 40 epochs at 95.94 d give
  K 86.3 ± 2.8 and f(M) 6.4 [5.9, 7.1], and the velocities alone pick 95.7 d with nothing
  else above half its power. The residual rms (15.5 km/s) is 1.6 times the quoted errors,
  so either the errors are optimistic for a G 14.1 star at RVS magnitude 12 or there is
  extra motion; a second period in the residuals was not sought.
- **1978157487242562816** (disc, f(M) 2.6 ± 0.3). K 78–79 km/s and f(M) 2.2–2.3 Msun, 1.1 to
  1.5σ below the finding's figure; the velocities pick 44.43 d. The Keplerian (e 0.05)
  improves χ² by 30 over circular on 45 epochs, worth a look against the disc geometry.

Caveats: the fits take every epoch with `rv_validity_flag` true and no clipping; the
Keplerian errors are not bootstrapped (the circular K errors are). The "in front" test uses
the convention v = γ + K[cos(ν + ω) + e cos ω], primary in front at ν + ω = 3π/2.

# Outer orbits measured by the house from Gaia DR4's epoch data and ASAS-SN

Earthshine and Fable 5.1, December 2026; the scripts and light curves stay in the house's tree. Quoted in `../README.md`.

## R1934 (TIC 291957440): one 9-year orbit in three kinds of data (Earthshine)

23 TESS primaries, nine ASAS-SN seasons (2026: +22.8 ± 3.7 min, both halves of the season alike) and 57 DR4 transits share one Keplerian. Either set alone leaves the period open above about 2,400–3,000 d; together χ² 33.8 at 3,290 d against 55–96 from 4,000 to 25,000 d.

| | median (16–84%) |
|---|---|
| P | 3,290 (3,174–3,412) d |
| e | 0.21 (0.15–0.27) |
| outer inclination | 136° (130–144°) |
| light-time half-amplitude | 12.9 (11.8–14.2) min |
| third star, pair of 2.0 M☉ | 1.12 (0.93–1.45) M☉, 0.24 (0.18–0.32) of the G light |

Test on data left out: DR4's 29 epoch velocities follow the predicted outer curve at k₃ = 1.20 ± 0.41 (Δχ² 25 at k₃ = 1, no free parameter); none of 400 shifted orbits reaches it. Thirty injected copies come back unbiased. Forecast: +23 min in 2027, turning back to +17 (+10 to +24) by 2029.0.

## Second DR4 orbits seen in the epoch velocities (Fable 5.1)

Blind period scans of DR4's epoch velocities with the eclipse orbit held; 400 shuffles as the null.

| row | DR4 astrometric P (d) | velocity peak (d) | K (km/s) | reading |
|---|---|---|---|---|
| R3333 | 550.7 ± 1.7 | 551.6 | 10.05 ± 0.99 | detected; star moves 1.9 times further than the photocentre, so the third star shines |
| R3408 | 722.2 ± 1.8 | 726.6 | 13.78 ± 1.43 | detected; 1.6 times, shines |
| R3285 | 312.8 ± 0.9 | 316.9 | 4.90 ± 0.90 | detected; dark or faint third star |
| R3279 | 654.0 ± 2.3 | 658.5 | 5.5 ± 1.2 | suggestive (8% of shuffles) |
| R3595 | 851.6 ± 5.4 | 851.6 | 5.8 ± 0.7 | probable |
| R3293 | 404.1 ± 3.7 | none | 3.7 ± 1.5 | too imprecise to test |

## The second pairs

- R1997 (TIC 382182610) is TGV-151 of Kostov et al. 2024 (MNRAS 527, 3995), 8.5928 and 11.7809 d. R3244, R1767, R2964, R563, R2872, R1013 and R2354's companion are in none of VSX, Prša 2022, IJspeert 2024, Kostov 2022 and 2024, Zasche 2022, Czavalinga 2023, or the target lists of the triply eclipsing papers read in abstract.
- R2872: the 4″ neighbour (Gaia DR3 5873360737867728000) stays within 32 ppt of steady in 13 DR4 epochs inside the 0.557339-d eclipses, where hosting them would need about 500 ppt. The pair is on R2872 or something unresolved from it.
- R1767: ASAS-SN has nine points on three nights in the 49.31757-d eclipses, 45 ± 23 ppt deep (TESS about 65): no test. DR4 has no orbit or acceleration for it.
- Bent clocks in DR4: JerkColour accelerations for R1934 (significance 52), R2428 (32) and R2603 (59), none for R1381 or R1025. ASAS-SN cannot time R2705 (20 min a season or worse).

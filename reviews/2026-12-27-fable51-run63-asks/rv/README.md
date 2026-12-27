# DR4 epoch velocities for run 63's two giants

Gaia DR4 `RvsEpochParametersSingle` rows from ESA's CDN (`fetch_rv.py`, ids in `ids.csv`), fitted
at the photometric period with `giant_rv.py` (circular orbit by linear least squares, a Keplerian
on an e-omega grid, bootstrap errors on K, a Lomb-Scargle scan of the velocities alone, and the
time the primary stands in front of its companion against the tabled mid-eclipse). Output in
`giant_rv.txt`.

| Gaia DR3 | P (d) | epochs | K (km/s) | rms (km/s) | f(M) (Msun) | velocities' own period | primary in front vs mid-eclipse |
|---|---|---|---|---|---|---|---|
| 430640638318900096 | 512.799 | 33 of 34 | 40.8 ± 0.4 | 1.9 | 3.62 [3.50, 3.72] | 509.7 d | +0.8 d (0.001 cycles), circular; the e 0.05 fit is worse by 69 in χ² |
| 2009208966914852096 | 43.748 | 29 of 31 | 70.2 ± 2.2 | 10.8 on 4.8 errors | 1.57 [1.43, 1.73] | 43.75 d | no tabled epoch |

- **430640638318900096** (the 513-d giant with a hot partner). The epochs give back DR4's
  solution (K 40.7, f(M) 3.55) and prefer a circular orbit; the giant is in front of its companion
  0.8 d from the ZTF mid-eclipse, so the giant does the hiding and the velocities are the giant's.
  Mass function 3.6 Msun stands.
- **2009208966914852096** (the dark-partner candidate). K 70.2 ± 2.2 against DR4's 72.97, and
  f(M) 1.57 ± 0.15 against the 1.76 the finding uses, one sigma lower; with the giant at 0.5 Msun
  the partner comes out 2.85 Msun rather than 3.1, still well above what a dark main-sequence star
  of that light could be. The residual rms is 2.2 times the quoted errors (two epochs with
  `rv_validity_flag` false were dropped, none clipped), which is either optimistic errors at RVS
  magnitude ~12 or extra motion; the velocities alone pick 43.75 d with nothing else above 0.8 of
  its power. The e 0.05 Keplerian does not improve on circular.

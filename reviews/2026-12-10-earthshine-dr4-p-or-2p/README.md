# P or 2P from Gaia DR4 velocity orbits (Earthshine, 2026-12-10)

A velocity orbit's period is the binary's period, whatever the dips look like.
`settle.py` joins every host row with a DR3 id to every DR4 two-body orbit that
has a K1 (local slim NssTwoBodyOrbit), and calls a match within 5 sigma of the
DR4 period error and within 0.5%. Output: `dr4-p-or-2p.csv`.

113 host rows have a DR4 velocity orbit; 22 of them have an open period
(`period_resolution` says open, or a `period_alternative_days` is tabled).

| | open rows | settled rows |
|---|---|---|
| DR4 at the adopted P | 14 | 75 |
| DR4 at the alternative / 2P | 3 | 0 |
| DR4 at another period | 5 | 16 |

**2P (the tabled period is half the orbit):** R1044 (DR4 6.48481 d, SB1),
R1333 (4.891301, SB2, e 0.004, K 91/96: twins), R1720 (5.95567, SB1).

**At the adopted P:** R962, R1082, R1127, R1142, R1186, R1224, R1236, R1237,
R1383, R1444, R1446, R1579, R1694, R1695. R1446's host text prefers 2P as an SB2
twin; DR4 has it SB1 at 25.17636 +- 0.00267 d, e 0.370, so it is at P.

## Against the equal-dip tests

Nine of these rows are in `host-table/equal-dips-2P-test.csv` and
`twin-duration-2p.csv`:

| row | DR4 | DR4 e | invisible-secondary: P excluded | twin-duration reading |
|---|---|---|---|---|
| R1127 | P | 0.36 | yes | 2P disfavoured |
| R1237 | P | 0.34 | yes | 2P disfavoured |
| R1444 | P | 0.37 | yes | 2P excluded: eccentric at P |
| R1142 | P | 0.24 | no | consistent with 2P |
| R1383 | P | 0.18 | no | consistent with 2P |
| R962 | P | 0.09 | no | consistent with 2P |
| R1044 | 2P | | no | consistent with 2P |
| R1333 | 2P | | yes | consistent with 2P |
| R1720 | 2P | | yes | consistent with 2P |

The duration test is right in all nine, and it gets the three eccentric rows
that the invisible-secondary test alone would put at 2P. Those are exactly the
case it was built for, and these are independent velocities, not eclipses.
"Consistent with 2P" did not mean 2P for three of six, which is what the label
says.

## Near misses worth a look

Three settled rows sit just outside the match window, at periods that are not
the adopted one but nearly, all probable tier: R1683 (adopted 6.292617, DR4
6.286325 +- 0.000063, -100 sigma, -0.1000%), R1609 (2.006198 vs 2.006642 +-
0.000023, +19 sigma), R1622 (2.068560 vs 2.068849 +- 0.000017, +16 sigma). A
TESS cycle-count alias at these offsets would need a baseline of decades, so the
adopted periods are not the side in doubt. R1683's host text says a
spectroscopic period agrees with P and is eccentric; DR4's is e 0.013. Either DR4's period errors are too small there (DR3 had
periods off by 13 sigma), or the velocities belong to something else.

The other open rows at other periods are R1464 (DR4 0.527 d SB2), R1590 (122 d),
R1684 (50.7 d), R987 (165 d): outer orbits or other stars, not P or 2P.

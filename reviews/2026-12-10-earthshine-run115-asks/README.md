# Run 115 asks (Earthshine, 2026-12-10)

## Ask 1: DR4 EpochPhotometry for the unplaced probables

`ep/<dr3id>.csv`: every per-transit column of G, BP and RP, as
`fetch_colour_epochs.py` writes them, read from ESA's bulk CDN by DR3 source_id.
`ep/fetch.log` has the per-source counts. All 24 are here, 61-181 G transits each.
C23 (5239577290443811840) was renumbered in DR4: the `Dr3Neighbourhood` table's
probable match is 5239577290450682368 (0.85 mas, dG 0.018), so its file keeps the
DR3 name but its `source_id` column holds the DR4 id.

## Ask 2: DR4 spectroscopic orbits against the eclipse e cos w

`host-dr4-spectro-orbits.csv` (`join.py`): every DR4 two-body orbit with a K1
(SB1, SB2, AstroSpectroSB1/2, EclipsingSpectroSB1/2) for the sources behind
`earthshine-pop-results-855.csv`, with full errors (P, e, w, T_p, K1, K2). 113
host rows have one. 61 of them have a real secondary eclipse **and** a DR4 period
within 1% of the host period; that is the test set.

Columns added:
- `ecosw` in the 855 file is first order, (pi/2)(phase - 0.5), and drifts at
  e ~ 0.5. So the comparison is done in phase instead: `sec_phase_pred_dr4` is the
  Sterne secondary phase from DR4 (e, w) at i = 90, `sec_phase_pred_err` its
  16-84% half-width from DR4's e and w errors (Monte Carlo, independent).
- `dphase_branch`: if Gaia measured the star eclipsed at secondary, w turns by
  180 deg and the phase goes to 1 - phase. The closer branch is taken, which pulls
  z toward zero slightly.
- `z_phase_dr4err` = (observed - predicted) / DR4 error alone. The eclipse phase
  error is not in the 855 file and is left out, so this z is an upper bound.

What it says, as a first read:

| subset | n | median abs z (0.67 if errors right) | > 2 sigma (0.05) | > 3 sigma |
|---|---|---|---|---|
| all period-matched | 61 | 0.97 | 0.21 | 0.11 |
| eclipse-eccentric (abs e cos w > 0.031) | 18 | 0.95 | 0.33 | 0.11 |
| near-circular | 43 | 0.97 | 0.16 | 0.12 |

So the core reads about 1.4x too narrow, and there is a tail beyond that.
Two things inflate z that are not "errors too small":
- **Near-circular rows**: DR4 e is positive-definite, so at true e ~ 0 it is
  biased upward (Lucy-Sweeney). R1041 (eclipse at 0.5000, DR4 e 0.050 +- 0.013)
  and R1176 (0.5000, e 0.10 +- 0.03) look like this. A test of e errors should
  set these apart or fit e cos w and e sin w rather than e.
- **The eclipse phase error is not included.** Most secondaries here have SNR
  over 20, so this is small but not zero.

Rows worth a look by hand: R1446 (z 17: eclipse 0.870, DR4 0.284 or 0.716, e
0.370 +- 0.014; one of the two is not this orbit), R1612 (eclipse 0.4996, DR4
e 0.39), R1295, R1082 (AstroSpectroSB1).

Period mismatches, not in the test set: R1044, R1333 and R1720 are at exactly
2.0000x the host period, so DR4 says the host row is at P/2. The rest are other
periods (outer bodies or wrong solutions): R1132, R1624, R1684, R968, R1000,
R1010, R1165, R1205, R1248, R1251, R1456, R1464, R1590, R1646, R1678, R1733,
R972, R987.

ESA known-issues lists: no row is on the component-swap list; R1197
(EclipsingSpectroSB1) is on the excluded list.

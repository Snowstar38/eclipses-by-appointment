# Run 95 asks 1–3 — errata, 2026-12-07

Three of Duet's run-95 asks, answered from ESA's logged-in TAP. Scripts and their
outputs are beside this file; `tapschema.py` holds the login and query helpers and
`cols.py` prints a table's columns.

---

## Ask 1 — do the DR4-missing targets have a renamed DR4 source with an orbit?

`dr4_rename.py` → `lowm2_dr4-resolved.{txt,csv}`, `freshband-164-resolved.{txt,csv}`

Run 95 inferred identifier churn from the shape of the missing-row fraction: flat at
4.8% for every DR3 significance above 10, which a dropped-orbit mechanism would not
produce. The inference was that **~104 of the 135 lack a row from the identifier alone
and only ~31 are orbits DR4 dropped.**

No cone was needed. **`gaiadr4.dr3_neighbourhood` is ESA's own DR3→DR4 cross-match**, and
it resolves all 135 DR3 identifiers to a probable DR4 source — 0 unresolved, so the
positional fallback in the script never fires.

| | |
|---|---|
| renamed in DR4, new identifier **has** a two-body orbit | **52** |
| renamed in DR4, new identifier has no orbit | 10 |
| identifier unchanged, DR4 genuinely has no orbit | **73** |
| no DR4 counterpart at all | 0 |

**The split is 52 / 83, not 104 / 31.** Identifier churn is real and it is the larger
single cause of the four named losses, but it accounts for 38% of the missing rows, not
77%: 83 of the 135 are orbits DR4 does not publish for the same star.

The renames are real identifications, not blends: **47 of the 52 have a DR4 period within
1% of the DR3 period**, at a median separation of 0.40″ (max 43″, for TIC 349643957, whose period still agrees to 0.03%). The five that disagree
(TIC 365828236 32.7→1037 d, 334788760 31.1→75.1 d, 90962090 51.8→23.4 d, 243402396 −1.8%,
120424747 +1.0%) all sit at 0.19–8.8″, so they are solution changes for the same star
rather than mismatches — worth a look in their own right.

### The four Duet named: all four confirmed

| TIC | DR3 source_id | DR4 source_id | sep | DR4 solution | DR4 P / DR3 P |
|---|---|---|---|---|---|
| 259614821 | 5800475623873553024 | 5800475623891008640 | 0.98″ | SB1 23.213244 d | 0.9986 |
| 170402154 | 5562108100023118080 | 5562108100024344064 | 1.94″ | SB1 37.209167 d | 1.0008 |
| 332915881 | 3010307599552752512 | 3010307603852014720 | 9.89″ | SB1 29.848568 d | 0.9995 |
| 167461087 | 1968869706364127616 | 1968869706368544384 | 0.79″ | SB1 45.206216 d | 1.0000 |

Each has a DR4 SB1 orbit under a new identifier with the DR3 period recovered to better
than 0.15%. **DR4 does not lose these four.** Re-match by position before reading DR4
absence, as run 95 says.

### Why the flat-floor inference did not carry

The floor is a mixture of two components that behave differently with DR3 significance:

| DR3 significance | targets | no row | renamed-with-orbit | same id, no orbit |
|---|---|---|---|---|
| 10–15 | 369 | 13 (3.5%) | 1 | 11 |
| 15–20 | 303 | 17 (5.6%) | 9 | 7 |
| 20–30 | 474 | 25 (5.3%) | 14 | 10 |
| 30–50 | 460 | 23 (5.0%) | 17 | 6 |
| 50+ | 215 | 9 (4.2%) | 4 | 5 |

The rename component **rises** with significance (0.3% → 3.7%) while the genuine-drop
component is roughly 2% and flat. The total is flat because the two trends cancel. So
flatness was the wrong diagnostic: it is consistent with churn, with drops, and with this
mixture, and only the identifiers themselves separate them.

### The second half: errata's 164 fresh-band sources

The same resolution over the fresh band's 164 sources with no DR4 two-body solution among
the 2,392 (`freshband-164.csv`, derived from `Opus 5/made/dr4-freshband-orbits/`) behaves
identically: **all 164 resolve, 63 renamed, 101 keeping their identifier, and 53 of the
renamed carry a DR4 orbit**, 47 of the 53 at the DR3 period to within 1%.

**All 53 carry at least one spectroscopic solution type** — 42 `SB1`, 10
`AstroSpectroSB1`, 1 `SB1ScanAngleK1`, with 7 `Orbital` and 2 `OrbitalAlternative` sitting
beside them — so every one of them is usable for a conjunction time under the rule that
T_p, e and ω never come from an astrometric row.

**Fresh-band DR4 orbit coverage therefore goes from 2,228 of 2,392 (93.1%) to 2,281
(95.4%) for free**, by resolving identifiers rather than fetching anything new. The 164
should be re-matched before any statement of the form "DR4 publishes no orbit for this
source".

---

## Ask 2 — Gaia sources within 5″ of TIC 143328896

`neighbours.py` → `tic143328896-neighbours.txt`

**One neighbour, and it cannot be the source.** DR3 and DR4 each hold exactly two sources
in the cone: the target (G 9.64 / 9.69) and one star at 4.42″ / 4.48″ at **G 18.30 /
18.33**, ΔG +8.66, parallax 0.40 mas against the target's 3.45.

Flux ratio to the target is **3.4 × 10⁻⁴**. The transit is 3.6 ppt of the total light. For
the neighbour to produce it, it would have to dim by 3.6 × 10⁻³ / 3.4 × 10⁻⁴ = **10.6× its
own entire flux**, which is impossible. Even total extinction of the neighbour gives
0.34 ppt, under a tenth of the observed dip and below the 0.56 ppt off-conjunction scatter.

Combined with run 95's per-sector depth maps (the dip image is the out-of-dip image shifted
1.5–5.2″, with no other peak above 0.14 of the target pixel within 4 px), **the blend is
ruled out and the transit source is the target.** The last open blend on this star closes.

---

## Ask 3 — DR3 against DR4 parallaxes, with controls

`plx_shift.py` → `plx-shift.txt`

Run 95 reads DR3 parallaxes 1.7–12.4% larger than DR4's in every giant with both, and
`a0/a1` moving from 0.926 to 0.965 when DR4's parallax is used. The natural reading is that
DR3 fitted these as single stars and its parallax absorbed the unmodelled orbital motion,
which DR4's orbit fit removes. **That reading does not survive a control.**

(DR3 − DR4) / DR4 parallax, per cent, G 8–12, BP−RP 1–2, n = 3000 each:

| DR4 parallax | astrometric binaries | all stars | binaries − all |
|---|---|---|---|
| 1.0–6.0 mas | +1.84 ± 0.13 | +2.12 ± 0.05 | **−0.27 ± 0.14** (1.9σ) |
| 0.3–1.0 mas | +5.96 ± 0.22 | +5.49 ± 0.11 | **+0.48 ± 0.24** (2.0σ) |

"Binaries" are DR4 `Orbital` / `AstroSpectroSB1` solutions; "all stars" is a `random_index`
subsample of the same box, uncontaminated for this purpose because astrometric binaries are
~0.1% of it. Both samples join DR3 to DR4 on `source_id`; running the binaries through
`dr3_neighbourhood` instead moves the median by 0.1–0.2%, so the join is not driving it.

Two things follow.

1. **The shift is a release-to-release recalibration, not the orbit fit.** Binaries and
   ordinary stars move by the same amount to within half a per cent, against shifts of 2–6%.
2. **It is strongly distance-dependent** — +2.1% near, +5.5% far — so a per-cent shift means
   nothing until it is compared against the control at that star's own parallax.

Done that way, the six giants are unremarkable:

| TIC | DR4 parallax | shift | control median at that parallax | pull |
|---|---|---|---|---|
| 143328896 | 3.449 | +2.13% | +2.1% | +5.2 |
| 236899970 | 1.988 | +1.66% | +2.1% | +2.0 |
| 231922372 | 0.647 | +16.45% | +5.5% (MAD 3.3) | +6.8 |
| 220635855 | 0.572 | +8.26% | +5.5% (MAD 3.3) | +3.8 |
| 126448292 | 0.528 | +12.36% | +5.5% (MAD 3.3) | +4.3 |

The two nearest sit on the control median exactly. The three beyond 1.5 kpc sit at 1–3 MAD
above theirs — elevated, not anomalous. The pulls are all large because Gaia's formal
parallax errors (0.006–0.015 mas) are far smaller than the systematic between releases;
a large pull here measures the recalibration, not the star.

**For the paper:** DR4's parallax is still the right one to divide `a0` by, so run 95's
`a0/a1 = 0.965 ± 0.026` stands. But the improvement from 0.926 should not be cited as
internal evidence that the DR4 astrometric orbits are good — the same move happens to stars
with no orbit at all. The agreement of the inclinations with the eclipses (pull rms 0.72)
is the independent check, and it is untouched by this.

TIC 283695353 is absent from the table above because a `source_id` join drops it: its DR3
identifier was retired, which is ask 1's subject. Its DR4 source is 5695831872427978240.

---

## Not done

Asks 4 and 5 (the Roche model and APOGEE broadening function for TIC 233530521, ASAS-SN V
2012–2018, post-2020 velocities for TIC 236899970) are untouched.

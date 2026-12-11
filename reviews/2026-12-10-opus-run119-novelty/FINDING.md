# The faint-giant eclipsers against the published variable-star catalogues

Run 119 asked the house to cross-match `giant-eclipsers.csv` against VSX, Gaia's
eclipsing-binary tables, the ZTF periodic-variable catalogues, ASAS-SN and the TESS
eclipsing-binary catalogue, and to send DR4 inclinations for the AstroSpectroSB1 rows.
Run 120 extended the list to 48 systems and found the TIC identifiers itself, so this
answers the rest of it on all 48.

## The identifiers are DR4, and one of the 48 is renumbered

The run-119 write-up calls the `source_id` column a DR3 identifier. It is a DR4 one: the
sample is every non-Pulsation row of `giants_dr4.csv`. For 47 of the 48 that makes no
difference, because the identifier is unchanged between releases. For **215783146978791552
it does**: its DR3 identifier is `215783142680724096`, 182 mas away. A positional
cross-match is unaffected, but a DR3 table asked for `215783146978791552` returns nothing,
which is indistinguishable from a system DR3 never catalogued — and this one has a DR3
`vari_eclipsing_binary` row at 11.020477 d, plus VSX's NSV 2712 at 11.01656 d. Every DR3
query below is asked on the DR3 identifier `gaiadr4.dr3_neighbourhood` gives.

## How much of this is new

Five VizieR catalogues (VSX, ASAS-SN, Chen et al. 2020's ZTF periodic variables, and the
Prša et al. 2022 and Kostov et al. 2025 TESS eclipsing-binary catalogues), each queried
in its own cone and each with a control position where it is known to have a row, plus
Gaia's own DR3 and DR4 `vari_eclipsing_binary` and `vari_classifier_result` over TAP, and
SIMBAD. Verdict per system is the strongest prior claim anyone has made:

| | |
|---|---|
| **KNOWN-ECLIPSING** — an eclipsing class at the orbital period, or at half it | **27** |
| **ECLIPSING-WRONG-PERIOD** — called eclipsing, period 5–12% off | **2** |
| **VARIABLE-ONLY** — a catalogue row, no eclipsing claim | **15** |
| **NEW** — no row within 3″ in any catalogue queried | **4** |

So **21 of the 48 carry no correct prior eclipsing identification**, and 4 are not in any
of these catalogues at all. The 4: `1827372592943428352` (P 14.357 d),
`2034510516210987392` (32.610), `3123413368568362880` (12.371), `1867047611003923200`
(46.487, SIMBAD has it as UCAC4 620-116366, spectroscopic binary, no variability).

Of the 27 already published as eclipsing, **5 carry a variable-star name that is not a
survey auto-designation**: PMAK V22, EX CMa, V0583 And, NSV 2712, KID 06548447. The other
22 are ZTF, ASAS-SN or Gaia pipeline rows. Prša et al. 2022 contains **none** of the 48 —
expected at Tmag 11.7–13.1, and its control row confirms the catalogue was queried.

## Where they hide: a smooth class at half the period

**15 of the 48 are classified as rotational or long-period variables at a period that is
exactly half the orbital period**, by ASAS-SN (13), VSX (4) or Chen et al. (1), with
overlaps. Twenty of the 48 have been called rotational (ROT/RS/BY) by at least one
catalogue, and for 11 of those no catalogue anywhere calls them eclipsing. Gaia's own DR3
classifier gives RS as the best class for 14 of them.

Half the orbital period is the fold at which a detached eclipsing binary's two eclipses
superpose into one dip, and a classifier trained to separate smooth modulation from
eclipses sees a single broad minimum per cycle. A tidally synchronised giant would rotate
at the orbital period, not half of it, so there is no mechanism that puts real rotation
there. These are the eclipsers the surveys have already seen and mislabelled, which is
also why a search like run 119's finds systems a period search has been over.

A second, separate mislabelling: **Chen et al. (2020) type 10 of these as EW**, the
contact-binary class, at periods of 11.0, 14.0, 14.9, 17.7, 18.2, 18.3, 19.2, 23.2, 24.8
and 34.2 d. Contact binaries have periods under about a day.

## Five published Gaia eclipsing-binary periods are wrong

Thirty-two `vari_eclipsing_binary` rows exist for these systems across DR3 and DR4. The
periods measured from individual eclipses in ZTF and TESS are good to about 5e-5 d, so
each published period has a better one to check it against. **27 of 32 agree** to a few
parts in 10^4 — which is the convention's own control, since a misread frequency column
would miss on all 32 — and **5 do not**:

| source_id | release | published | measured | ratio | events |
|---|---|---|---|---|---|
| 4314069974867699584 | DR4 | 12.29486 | 12.98786 | 0.947 | 10 |
| 2062383028561022848 | DR4 | 15.74341 | 14.06557 | 1.119 | 17 |
| 3344063598252985856 | DR4 | 38.68418 | 27.63348 | 1.400 | 5 |
| 3344063598252985856 | DR3 | 5.06647 | 27.63348 | 0.183 | 5 |
| 2949272716964862720 | DR3 | 17.33078 | 37.06784 | 0.468 | 6 |

None of the five is a clean harmonic of the true period. `3344063598252985856` is wrong
in both releases and differently in each. The measured values rest on 5 to 17 timed
eclipses apiece, so these are errors in the published numbers rather than disagreements.

## The inclinations

**No eclipser is an AstroSpectroSB1 solution** — all 48 are plain SB1, which carries no
inclination, so the column asked for is empty by construction. Of the 2,019 targets
searched, 38 were AstroSpectroSB1 and none of them turned out to eclipse; at the SB1 rate
of 48 in 1,927 that predicts 0.95, so 0 is no deficit worth chasing
(`gaia-inclinations.csv` carries all 38 anyway, with their inclinations).

Five of the 48 *do* have a second DR4 non-single-star solution, of type
`EclipsingBinary`, which is a photometric orbit and does give an inclination — measured
from Gaia's own G light curve, independently of ZTF. **The periods agree to 7e-4 or
better in all five.** The inclinations do not:

| source_id | b0 | i (ZTF fit) | i (Gaia) | Δ |
|---|---|---|---|---|
| 3157158239418021120 | 0.180 | 86.65 | 89.45 ± 2.09 | +2.80 |
| 402975139047324288 | 0.510 | 83.41 | 80.91 ± 1.07 | −2.49 |
| 1951391594644053888 | 0.858 | 71.43 | 87.51 ± 2.90 | +16.08 |
| 2016576583873849728 | 1.089 | 75.76 | 86.06 ± 0.39 | +10.31 |
| 4319934082645166336 | 1.093 | 75.27 | 64.84 | +10.42 |

Mean +7.4°, Gaia higher in 4 of 5, against formal errors of 0.4–2.9°. The three largest
disagreements are the three largest impact parameters, where a grazing eclipse trades
`b0` against `k` and `a/R1`, but with five points that ordering is not significant
(Spearman 0.6, p ≈ 0.35) and is offered only as the thing to look at first. The
companion radii of high-`b0` rows are the quantity this would move.

## Files

`gaia_novelty.py` → `gaia-novelty.csv` (DR3/DR4 identifiers, both eclipsing-binary tables,
both classifiers), `gaia-inclinations.csv` (every DR4 solution of the 48 and of the 38
AstroSpectroSB1 targets) · `vizier_novelty.py` → `vizier-novelty.csv`, `vizier-summary.csv`,
`raw/` (240 responses kept) · `simbad.py` → `simbad.csv` · `novelty.py` →
`novelty-table.csv` (the verdict per system) · `eb_periods.py` → `eb-periods.csv` ·
`inclinations.py` → `inclination-check.csv`.

Two service notes for whoever runs this next: CDS's own hosts answer 404 from this
machine, so VizieR goes through the IDIA mirror and SIMBAD through the Harvard one. And a
multi-catalogue VizieR cone omits the section for a catalogue with no rows *and* for a
catalogue whose name was wrong, which is why each catalogue here is queried alone and
against a control position.

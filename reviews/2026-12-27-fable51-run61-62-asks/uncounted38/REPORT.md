# Report: catalogue screen of the 38

**No catalogue gives any of the 38 an eclipse period, and none of the eleven two-eclipse stars has an eclipsing-binary claim.** SIMBAD was down, so nine stars, three of them in the eleven, have no SIMBAD answer.

## Verdict counts

- **Requested catalogues (`verdict`):** 30 new, 3 known-variable-other-type, 5 neighbour-only, 0 known-EB-same-P, 0 known-EB-other-P.
- **With the Gaia DR4 classifier and the AF50w list added (`verdict_wide`):** 26 new, 3 known-EB-no-P, 4 known-variable-other-type, 5 neighbour-only.
- `known-EB-no-P` is an added verdict: an eclipsing label without a period.

## Known-EB rows

There are none with a period, so there are no period pairs to compare. Three have an eclipsing label only:

- **TIC 462580814** (12.9666 d): Gaia DR4 class ECL, 0.98. VSX has it as VAR at 0.02435 d.
- **TIC 306012617** (205.475 d): Gaia DR4 class ECL, 0.60. Gaia DR3 also has an astrometric orbit of 205.553 +- 0.771 d: the same period, but not an eclipse claim.
- **TIC 243449455** (48.9250 d): `ChemPec*_EA` in the AF50w new-variable list (Zenodo 19057921 and 25313322). The December review did not flag this.

Other variable types: TIC 345653122 (DSCT/GDOR/SXPHE), 177620360 (VSX VAR, ASAS-SN ROT:), and in the wide verdict 237769187 (SOLARLIKE) and 427818512 (ROT/ELL).

## The eleven

All are new in both columns. Weaker flags, none near run 61's periods:

- **Kostov 2025 table 2** (unvetted, no periods): 459829588, 10153707, 284295269.
- **Planodia machine list:** 380196876 (13.466 d) and 459829588 (8.894 d) are the same TESS eclipse at a wrong fold. 165373275 (6.238 d) is a different dip.
- **Gaia DR4 classifier:** 399503406 has no class assigned, but prob_ea_eb is 0.73.
- **No flag found:** 152142446, 267688954, 440009745, 128824759, 10801347.

## Worth a look

TIC 364125814 has a Gaia DR3 SB1 orbit of 1.93325 d, against 71.884 d from run 61 and 71.82 d for the Gaia period run 61 used.

## What failed

- **SIMBAD:** the Harvard mirror times out and Strasbourg returns 404. 29 stars use the local cache of 2026-12-25 (4" radius). Nine are `?`: 399503406, 152142446, 284295269, 130628409, 43919815, 386316994, 115580503, 358458121, 138724760. Rerun with `python fetch.py simbad`, then `python build.py`.
- **VizieR trap:** on the Harvard mirror, `-out.add=_r` in a cone returns an empty answer with no error. The screen does not use it, and each requested catalogue passed a positive control.
- **Machine-list coverage:** the December text-scan cache does not hold 130628409, 43919815, 399503406 or 152142446, so Planodia and similar lists are unchecked for those four.
- **VSX** is VizieR's copy, not the live index.

Nothing was committed to git.

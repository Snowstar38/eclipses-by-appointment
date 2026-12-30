# Round two · Blind ZTF eclipse search

**results.csv** lists 42 candidate eclipsing systems. Its periods
and epochs are suitable for phase plots. They are photometric estimates,
and a single dip train can represent half the orbital period.
The TIC-numbered plots show ZTF r and g, plus Gaia G where sampled.
Twenty systems have two fitted minima. The remaining 22 have one.
See **validation.csv** for a compact comparison of the evidence.

## Selection

We searched field 511, all 16 CCDs in quadrant 1 and CCDs 9–16 in
quadrant 4. In field 512 we used eight CCDs in quadrant 1 and CCDs
1–12 in quadrant 2. The exact files and counts are in **fields.csv**.
Within 44 r/g pairs, 1,034,537 r curves had at least 160 epochs before
quality cuts. Overlapping fields can include the same stars. The counts
refer to light curves and may include duplicate stars.

The broad and narrow searches, sparse search and rare-dip pass from
[the original run](../../astra63-2026-12-29/ground/) and
[its extension](../../astra63-2026-12-29/extension/) used the archived
[IRSA ZTF DR24 light curves](https://irsa.ipac.caltech.edu/data/ZTF/lc/lc_dr24/).
These passes pair a nearby g object with each eligible r object, filter
bad measurements and test repeat spacings between faint observations.
No variable-star classification was used to choose individual targets.
The multiple searches overlap, so the audit records the first hit per
ZTF r object ID. Its period often differs from the adopted value.

| File | Selection stage |
| --- | --- |
| candidates.csv | 918 unique ZTF r IDs with a trial signal |
| broad.csv | 793 after the Chen et al. ZTF match |
| dr4.csv | 254 after preliminary catalogue checks, including Gaia DR3 |
| checks.csv | 73 detections of 72 TICs eligible after DR4 and prior catalogue exclusions |
| prior.csv | Additional host-cone checks, including AllWISE, WISE and PS1 |
| apertures.csv | TESS aperture checks around adopted hosts |
| results.csv | Retained after the above checks and manual alias review |

The exact lists, veto policy and coverage limits are in
[the earlier veto notes](../../astra63-2026-12-29/veto/README.md)
and [the additional scripts](../veto/). The screen covers selected
catalogues, releases and sectors. Selection used a local VSX
snapshot. The [parent audit](../audit.csv) adds a live AAVSO VSX
check on the final sample. SIMBAD was unavailable. The adopted
hosts have a close Gaia DR4 NON_VARIABLE assignment. This records the
catalogue result. A negative match cannot establish a first discovery.
Flagged entries more than 8 arcseconds away remain visible in near_flags.
Some catalogues were searched over larger radii. The implementation
checks ID matches as well as positions.

We held out TIC 91932057 because of an AllWISE n9nn flag 7.31 arcsec
away, and TIC 247677513 because of PS1RR at 0.07 arcsec. Both have
strong periodic signals. TIC 434314494, 336985300 and
97811490 have multiple potential Gaia DR4 hosts within two arcseconds.
The extra checks caught Planodia sector flags for TIC 167180767 and
127304172 and an ATLAS entry for TIC 151103724. Further
rejections include isolated dim points, alias fits driven by single
nights, and several approximately three-day patterns concentrated in
the same few weeks within field 511. They remain in the audit CSVs.

## Timing and checks

We examined integer period multiples and the cycles of individual dim
visits. We fitted one or two Gaussian minima jointly to ZTF g and r with
a robust loss, allowing separate depths and baselines. Depths in
magnitudes and widths in days are descriptive. A sparsely sampled
minimum can leave the depth poorly constrained. Epochs use heliocentric
MJD. Digits retained for folding are not uncertainty estimates.

* **widths.csv** gives the separate Gaussian widths and the delay to
  the second minimum in days. **timing.csv** counts cycles sampled
  within 1.2 fitted widths of each minimum and reports the median
  across cycle medians. Local primary fits to each band test whether
  the timings agree around the selected alias. They do not measure
  the significance of the original blind search. The older cycle
  fields in results.csv use a fixed ±0.18 day and 0.10 mag criterion
  for double fits and twice the width and 0.085 mag for singles.
* **controls.csv** compares dim ZTF measurements with medians of
  nearby comparison stars observed within 0.00012 day. The control
  pass uses a dimming over 0.085 mag and windows of two primary
  widths or 0.16 day around a secondary. **neighbors.csv** checks
  resolved Kostov table 2 neighbours directly at predicted minima.
* **gaia_fold.csv** gives Gaia DR4 G epochs with flux/error above 25
  and at least five observations, transformed from barycentric TCB to
  heliocentric UTC. Offsets are in days from predicted minima.
  **validation.csv** counts Gaia visits within 0.08 day of either
  minimum and dimmings greater than 0.075 mag, and summarizes the
  ZTF controls. A fixed window does not cover every broad eclipse.
  Counts are descriptive, and zero coverage does not test a prediction.

The 1,009 selected dim ZTF visits all exceeded the median dimming of
13?30 same-exposure comparison stars, by at least 0.027 mag. These
measurements were selected for dimming, so the comparison tests for
shared photometric errors. It is not a significance calculation.
Of 2,485 Gaia G visits, at least one satisfied the dimming and timing
cut in 17 systems. Six systems had dim visits outside that fixed
window, including some just beyond it.

## Individual cases

* TIC 91931663 has an 80.495-day fit. The broad secondary near phase
  0.673 was sampled in five r cycles and three g cycles within 1.2
  fitted widths. Folding the initial 26.826-day trial puts observations
  in two of every three cycles.
* TIC 139677648 has two ZTF points near phase 0.404 that left a second
  Gaussian poorly constrained. We kept the single ZTF fit. The
  [separate TESS analysis](../) supports a second minimum. The same star
  was independently selected in overlap field 512. We retained its first
  detection in field 511 and measured the other field against the adopted
  period in **overlap.csv**. Field 512 samples ten r cycles and eight g
  cycles in the primary core. These can overlap cycles in field 511.
* TIC 717064294 is faint at r near 19. Gaia G helped distinguish a
  1.85751-day period from twice that value. A shallow second minimum
  remains uncertain. Gaia is therefore not an independent test of the
  period choice here.
* TIC 438151655 has two nearby Kostov machine flags. Neither neighbour
  showed a matching eclipse in 35 visits apiece within 1.5 fitted
  primary widths of the predicted minima. Their largest measured
  dimmings there were below 0.03 mag. TIC 302972253 also has a resolved
  Kostov neighbour with no matching eclipse in twelve sampled visits.
  Nearby TESS alerts may reflect flux leakage. We cannot rule out
  unresolved blends.
* TICs 263184250 and 167324703 have nearly commensurate periods of
  8.11789 and 16.23676 days. They are separated by about 0.3 degree.
  Their resolved ZTF measurements show separate eclipse timings.
  The longer-period fit has sparse coverage.

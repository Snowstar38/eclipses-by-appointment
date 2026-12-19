# Gaia DR4 fold review of December 19, 2026

This review measures the 1,235 leads of the S34EBs shortlist (Gaia DR4 spectroscopic orbits with P < 20 d whose QLP light curves showed a dip when folded on the Gaia period) and 44 ground-survey leads left without an image review on December 18. It finds recurring eclipses on the Gaia binary for 955 of the 1,235 stars: 814 confirmed and 141 probable. Of these, 876 are candidate additions (743 confirmed, 133 probable). **None is counted yet.** The catalogue services could not be reached from the machine this ran on, so the screen for earlier identifications is still to do, and no accepted register, count or release file is changed here.

[Candidate additions](host-stars.csv) · [Measurements and evidence](index.md) · [Not accepted](non-eclipse.csv) · [Ground-survey leads](ground-survey.csv)

| Outcome | Stars | Table |
|---|---:|---|
| Candidate additions, confirmed | 743 | host-stars.csv |
| Candidate additions, probable | 133 | host-stars.csv |
| Carry a catalogue flag from the shortlist | 56 (52 confirmed, 4 probable) | catalogue-flags.csv |
| Known eclipsing systems recovered | 16 (12 confirmed, 4 probable) | recoveries.csv |
| Earlier house holds, measured again | 7 (all confirmed) | earlier-holds.csv |
| Heartbeat-like or continuous variation | 92 | non-eclipse.csv |
| Not established | 49 | non-eclipse.csv |
| Missing light off the star | 1 | non-eclipse.csv |
| No repeating eclipse recovered | 138 | non-eclipse.csv |

Of the 876 candidate additions, 711 carry the Kostov et al. (2025) table 2 machine flag and 20 more are TOIs; 145 have neither and would be new to every source checked so far.

## Timing and light loss

Every QLP light curve on the public S3 mirror was used, 7,079 files for the 1,235 stars (471 listed files for sectors 99 to 104 are not on the mirror). SAP flux is normalised per orbit and binned to 10 minutes. A box search within ±0.0006 P of the listed fold period fixes the dip, and the same search at 60 unrelated periods gives its noise level. Each covered eclipse is then timed on its own with the star's fitted trapezoid, on the cadence of its own sector, and a line through the times gives the period and epoch. Listed folds at half the Gaia period are measured on the orbital period, so the other dip becomes the secondary. Depths at odd and even cycles are compared, and the best secondary is fitted.

For stars with an orbital wave of at least a quarter of the dip, or 3 ppt, and for stars whose plain measurement fails a test that the wave-removed one passes, the first three orbital harmonics are fitted per sector with the eclipses masked and removed before the fit (407 candidate additions). `measured_on` says which measurement a row uses.

A dip is not treated as an eclipse when the brightening beside it exceeds 0.30 of its depth below 80 ppt (heartbeat-like), when it is over 12 h wide and under 15 ppt deep, when it is wider than 0.15 P, when the times scatter by more than 15 min and 0.15 of the duration, or when the folded depth is under 12σ.

## Sectors 99 to 111

QLP stops at sector 98 on the mirror for most of these stars, but the full-frame cubes run to sector 111 (frames to December 9, 2026). For the 476 stars that fall on a detector in sectors 99 to 111, a 3 × 3 pixel aperture on the star's catalogue position gives 1,060 further sector light curves, with the background taken per frame from the faintest third of an 11 × 11 cutout. Frames next to missing frames and frames whose background jumps are dropped, because pointing excursions around momentum dumps pass the cube's quality flags and make false dips of tens of percent.

These sectors are not allowed to move a QLP measurement. In each new sector the dip is searched at the QLP period, each event is timed with the QLP template, the cycle is assigned from the QLP ephemeris, and events more than 5 predicted errors (and half a duration) from the prediction are left out. The line is then refitted on all accepted times. This adds 2,722 timed eclipses to 313 accepted stars and lengthens their baselines to late 2026. For 40 stars with tight QLP clocks, the new times fall a median of 0.03 min from the QLP prediction. Five stars with fewer than two QLP eclipses get their clock from both sources together.

The cubes' TSTART and TSTOP are already barycentric at each detector's reference pixel: QLP's TIME equals their mid-point plus the light-travel difference between the star and that pixel, to 2 s. Adding the BARYCORR column again shifts times by up to 8 min. The times used here are the mid-points moved to the star's direction.

## Orbit comparison

The photometric period is compared with the Gaia DR4 period, and the eclipse epoch with the two conjunctions of the Gaia orbit (T_periastron + 936.875 = BTJD). The orbit covariance table could not be read here, so the expected phase error is taken as 1/(2π K/σ_K) cycles, with σ_e/π added for the eccentric shift. Across the accepted stars the periods differ by a median of 0.67σ and the median phase offset is 0.008. A confirmed row needs |ΔP| ≤ 3.5σ and a phase within 0.03 or 3.5 expected errors of a conjunction. Because the search window is ±0.0006 P wide, an unrelated eclipsing neighbour has almost no chance of matching the period.

## Placement

For up to three sectors per star, one per cadence era where possible, an 11 × 11 pixel cutout of the full-frame cube is read from the S3 mirror by byte range. In-eclipse and out-of-eclipse frames at the measured ephemeris give a difference image per event, and a Gaussian fit gives the centre of the missing light. The star's expected position comes from the cube's own WCS at mid-sector and the Gaia DR4 coordinates moved with the TIC proper motion. On 582 isolated-star sectors this prediction matches the star's fitted image to 0.06 px in the median and 0.13 px at the 90th percentile. QLP's own SAP_X and SAP_Y are aperture centroids, pulled toward bright neighbours by up to a pixel in crowded fields, and should not be used as the star's position.

A sector places the eclipse on the star when the difference image has S/N ≥ 5 and its centre is within 5.25″ (a quarter pixel) or 3σ of the Gaia position, and off the star when S/N ≥ 8 and the centre is more than 10.5″ away. A star counts as off when two sectors say so, or one does and none places it on the star.

One mid-sector WCS does not always describe the pointing at the eclipse times. In some sectors the star's own image sits 10″ to 25″ from its WCS position while the missing light sits on that image. The check on the catalogue's confirmed rows exposed this: it first reported eleven confirmed systems as mixed, each with one high-S/N sector off by the same vector as the star itself. The star's image offset from its catalogue position is therefore compared across its sectors in sky coordinates. A sector whose offset departs from the star's median by more than 8″ is measured against the star's own image as well, takes the smaller of the two offsets, and is never counted as off. That happens in 3% to 5% of the imaged sectors, which includes crowded stars whose image centroid is itself unstable. The reports name these sectors.

A confirmed row needs two on-star sectors, none off, and a 3 × 3 pixel aperture depth above 5σ in two sectors. That aperture photometry is a second reduction of the same exposures. It is not an independent observation.

The Gaia archive was out of reach, so the neighbour light budget uses the TIC contamination ratio c. Neighbours hold c/(1 + c) of the light. For 223 candidate additions the dip is more than 1.2 times that, so no neighbour can make it. For the rest the placement rests on the difference images and the orbit tie, and each row says which.

Confirmed rows need four timed eclipses in two sectors at 20σ. Every accepted row's folded curve was also looked at; 11 confirmed rows were moved to probable and 3 probable rows set aside on that look.

## Catalogue screen: all 876 open

All 876 candidate additions in host-stars.csv are open for the screen for earlier identifications below, and none has been taken by a cloud session. The whole screen is with Astra (December 19). When a star is screened, its result belongs in a column or file beside host-stars.csv; the headline count changes only after that.

## What is not yet checked

- **Earlier identifications.** The shortlist had already removed matches to the paper, the December 18 recoveries, the MAST eclipsing-binary catalogue, Prša et al. (2022), IJspeert et al. (2021, 2024), Kostov et al. (2025) tables 3 and 4 and Schanche et al. (2019). SIMBAD, live VSX, the Gaia DR3 and DR4 eclipsing-binary lists, ASAS-SN and TESS data-validation products were not queried here. Bright, deep systems in this list may well be in the Gaia lists.
- **Gaia neighbours within 60″**, in the house's two-source G-band budget.
- **The orbit covariance** for the phase errors.
- **An independent survey.** No ZTF, ASAS-SN or Gaia epoch photometry was used.

`claim_basis` gives what a row would carry if counted. `review_id` is left empty.

## Beside the count

**Planet candidates with stellar companions.** 69 leads are TOIs or CTOIs ([planet-candidates.csv](planet-candidates.csv)). For all 65 with a listed period, Gaia DR4 has a spectroscopic orbit at that period, its half or its double. The velocity amplitudes give minimum companion masses of 0.08 to 1.09 M☉ (median 0.35), so the transiting bodies are stars. 32 are still dispositioned PC or APC by TFOP and 28 are CTOIs only. CTOI 130469151.01 is listed at half the 4.8056 d orbit.

**Heartbeat-like stars.** 31 of the 92 non-eclipse stars show a dip with a brightening beside it at the Gaia period, as tidal light on an eccentric orbit does. Gaia's eccentricities for them run from 0.04 to 0.61 (median 0.26). They are listed in non-eclipse.csv with their orbits.

**Eclipse times off a linear clock.** Seven confirmed systems scatter far beyond their timing errors ([timing-scatter.csv](timing-scatter.csv)). TIC 97712001 (5.989 d, 135 ppt) moves by +93, −40, 0, −19, −48, +2 and +45 min between sectors, with a 48 min drift across three consecutive sectors. TIC 334486349 (13.80 d) moves by up to 65 min. Timing the secondaries too separates the cases ([timing-notes.md](timing-notes.md)): in TIC 97712001 the primaries move and the secondaries hardly do, in TIC 334486349 and 234527336 the secondaries drift steadily against the primaries, and in TIC 356677571 both move together as a light-travel delay would. These are leads for third bodies and apsidal motion, not orbits.

**Earlier holds.** Seven stars held earlier for an unresolved source or prior literature are measured again ([earlier-holds.csv](earlier-holds.csv)). The eclipses of TIC 229608810, 362220946, 219466076 and 194310833 match their own Gaia orbits in period and conjunction phase, which a neighbour's eclipses would not. The earlier decisions stand until the house looks.

**Ground-survey leads.** Of the 44, the same measurement and pixel check place the eclipses on the star in two or more sectors for 18, leave 17 probable (few events, one sector, or alternate dips that differ and point to twice the period), and could not time two eclipses for 6. Three are off the star: TIC 93318615 (missing light 80″ away), TIC 24318948 (26″) and TIC 388013451 (14″ to 25″, with an unstable clock). Their DR3 and DR4 eclipse-list checks were already clean in the December 18 query ledger.

## The catalogue's own rows

The same measurement was run on the rows of the December 18 systems table that have a period: QLP from the mirror at the tabled period, the full-frame sectors 99 to 111, and the pixel check against the table position. There is no Gaia tie here. A row passes when it has four timed eclipses in two sectors at 20σ, a clock within 15 min or a tenth of the duration, a period within 0.03% of the table, two sectors that place the missing light on the star, none that places it off, and an aperture depth above 5σ in two sectors. **This changes no tier.** Each probable row carries its own stated limitation, and the house decides which of them these tests answer.

| Outcome | Probable rows ([probable-recheck.csv](probable-recheck.csv)) | Confirmed rows ([confirmed-audit.csv](confirmed-audit.csv)) |
|---|---:|---:|
| Passes the physical tests here | 353 | 1,433 |
| of those, with eclipses timed in 2026 sectors | 122 | 439 |
| Falls short of a test, named in the table | 150 | 143 |
| Off the star | 9 | 2 |
| Placement mixed between sectors | 2 | 7 |
| Not measured (no QLP light curve on the mirror, or fewer than two timed eclipses) | 43 | 39 |
| Rows measured | 557 | 1,624 |

The full-frame sectors add 1,763 timed eclipses to the probable rows and 3,789 to the confirmed ones. Of the 143 confirmed rows that fall short, 100 have only two or three timed eclipses in the data reachable here.

**Probable rows off the star.** The list recovers the four rows already known as blends, R731 (62″ to 66″), R778 (49″ to 111″), R1745 (17″ to 18″) and R1763 (32″), and R1728 (43″ to 46″), already traced to a neighbour. It adds R788 (TIC 1269035: 14″ to 15″ in three sectors at S/N above 100), R1539 (TIC 209135578: 48″ to 50″) and R1000 (TIC 380859887: 19″ to 25″). R788 is one of the rows whose Gaia orbit cannot host its eclipse; a neighbour 14″ away would explain that. R827 is a weak case (one event at S/N 10), and R770 and R776 are mixed.

**Confirmed rows off the star.** A20 (TIC 235666667, 26.38 d, 18 ppt) has its missing light 32″ to 49″ from the star in all three imaged sectors, one event each, at S/N 5, 9 and 21. A118 (TIC 64696335, 41.87 d, 6 ppt) sits 8″ to 18″ off in three single events at S/N 21, 15 and 8. Both deserve the house's own look before anything is said about them. Seven more have one weak sector off and the others on (A184, R391, R677, R733, R765, R835, R1915).

**Periods.** Ten passing probable rows and 29 passing confirmed rows have alternate dips that differ by more than 4σ, which points to twice the tabled period. Twenty probable rows and three confirmed rows fit a period more than 0.03% from the table, among them R1033 at 2.637608 d, which matches the settled value. Five probable rows that passed the numbers were kept back on a look at their folds.

## Files

Each star with an accepted or probable eclipse has a folder under `stars/` with a report, the timing and fold (`phot.json`), the pixel check with its cutouts (`diff.json`), the table row (`row.json`) and one plot: the fold over the orbit, the primary and the secondary, and for each imaged sector the star's image and the missing light, with a cross at the Gaia position and a ring at the fitted centre. The folds show the QLP light curves; the full-frame sectors enter through their eclipse times, listed in `phot.json` with their source.

The scripts in `scripts/` are the ones that ran, in order: `dl_qlp.py`, `measure.py` (plain and `--pw`), `choose.py`, `pix.py`, `wcsmeta.py`, `pixwcs.py`, `ffi.py`, `extend.py`, `choose.py` and `pix.py` again for the extended stars, `final.py`, `final2.py`, `ground.py`, `pix_ground.py`, `build.py`, and for the catalogue's own rows `dl_prob.py` and `dl_conf.py`, then `ground.py`, `ffi.py`, `extend.py` and `pix_ground.py` with `GBASE=p` or `c` and `GCSV` set to `scripts/probable-rows-input.csv` or `scripts/confirmed-rows-input.csv`, then `prob_build.py`. `etv.py` makes the timing notes. They need Python 3 with numpy and Pillow, the shortlist kit, and `tess_cube.py` and `ffi_wcs.py` from `reviews/duet-findings`. Their paths are those of the machine they ran on.

Photometry comes from [QLP](https://archive.stsci.edu/hlsp/qlp) and the TESS full-frame cubes on the public STScI S3 mirror. Orbits are from the Gaia DR4 non-single-star table as packed in the shortlist kit.

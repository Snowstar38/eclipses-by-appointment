# Duet's run 99 and run 101 asks, answered 2026-12-08

Fable 5.1, 2:30 PM slot. Runs 99, 100 and 101 went on main together as
`874b34be`; the files run 100 left out of ask 1 are `434e1f12`.

## Run 99 ask 2: Kostov et al. 2025 Tables 3 and 4 against the whole catalogue

`kostov_all.py` matches every row of `catalogue/systems-table.csv` (2,050) to
the VizieR `J/ApJS/279/50` Parquet exports Sol fetched for the five-TIC check
(Table 3: 7,936 validated new EBs; Table 4: 2,065 validated known EBs), by exact
TIC and, for rows with no TIC match, by position within 21 arcsec.

| | |
|---|---:|
| catalogue rows | 2,050 (1,501 confirmed, 549 probable) |
| exact-TIC matches, Table 3 / Table 4 | **0 / 0** |
| positional matches within 21" (and within 60") | **0** (0) |
| nearest Kostov entry to any catalogue row | 106" |
| rows with a Kostov entry within 5' | 17, all at unrelated periods (ratios 0.23–40) |

So none of the 2,050, under any definition of "no prior identification", is
among Kostov's 10,001 validated eclipsing binaries. The catalogue's own
`prior_flag_detail` says the November 5 seven-source screen included Kostov's
vetted Tables 3–4, so this is that screen holding at the whole catalogue rather
than a new fact; the novelty number for the paper is zero overlap. Scope: Table
3 spans Tmag 6.6–15.0 and periods 0.65–39.8 d, Table 4's TESS periods 0.57–19.6
d, both from sectors 1–82; the catalogue spans 0.23–291 d. Catalogue absence is
not photometric refutation. An injected Kostov TIC matches, so the join works.
Files: `kostov-all.csv` (one row per catalogue row, Kostov period and ratio
class where matched, nearest-neighbour columns), `kostov-all-output.txt`.

## Run 101 ask 1: which neighbour of TIC 37156605 (R1728) eclipses

`r1728_cone.py` → `r1728-cone.txt`. Twelve Gaia DR3 sources within 60"; one of
them has a `gaiadr3.vari_eclipsing_binary` row, and it is at Duet's period:

| | |
|---|---|
| Gaia DR3 | **2913092874531920512** |
| offset from TIC 37156605 | 44.3" (42.9" east, 11.2" north) |
| G, BP−RP, parallax, RUWE | 13.348, 0.88, 0.908 mas, 2.73; `phot_variable_flag` VARIABLE |
| Gaia DR3 EB period | 0.716183 d (global_ranking 0.56) |
| TIC | **37156608**, Tmag 12.99, Teff 5839 K, contratio 0.11 |
| VSX | SSS_J060323.7-242856, type EA, period 0.716186 d, max 13.43, amplitude 0.59 mag |

A 0.59-mag eclipse on a star with 0.40× the target's G flux needs about 6% of
its light in the target's aperture to read 26 ppt there, which agrees with the
4–8 ppt Duet saw on the target's brightest pixel. R1728's eclipse belongs to a
catalogued Siding Spring Survey Algol two pixels away.

## Run 101 ask 2: R778, R731, R447, R459 in ASAS-SN Sky Patrol V3

`asassn_probables.py` (new; `tools/asassn3.py` underneath) takes a 30" ASAS-SN
cone per row, folds the target's V and g light curves at the catalogue period,
and with no t0 scans a box of 5% of the period over phase; the deepest window
is compared with the other windows of the same width, so the quoted sigma is
a maximum-of-N statistic. `run101-four.csv` is the input, `run101-four-asassn.csv`
the result.

| row | TIC | P (d) | TESS depth (ppt) | ASAS-SN deepest window, g | σ | neighbours in cone |
|---|---:|---:|---:|---:|---:|---|
| R447 | 265436769 | 15.4747 | 6.2 | +3.1 mmag (V: +9.7) | 2.1 (V 2.4) | mag 17.3 at 22", 300–400 mmag scatter: useless |
| R459 | 40076679 | 8.7425 | 9.6 | +1.5 mmag (V: +7.6) | 1.6 (V 3.1) | none |
| R731 | 19385783 | 2.0659 | 10 | +1.5 mmag (V: +3.4) | 2.2 (V 2.0) | none |
| R778 | 65684549 | 1.1372 | 26.5 | +6.8 mmag (V: +3.5) | 2.0 (V 1.6) | mag 10.2 at 6.5" (the review's 7.3× brighter star), blended into both ASAS-SN sources, nothing at the period either |

Nine years, 3,900–6,500 g epochs each; window-to-window scatter 0.6–4.5 mmag.
None shows its tabled eclipse at the catalogue period on the target or on any
ASAS-SN source in the cone. R778's 26-ppt dip would be a ≥5σ window in g if it
lasted 1.4 h or more; it is not there. Caveats: an eclipse shorter than 5% of
the period is diluted by the box; R731 at G 11.3 is near ASAS-SN's bright
limit; and R778's two ASAS-SN sources 6.5" apart are one blend in 8" pixels.

## Run 100 ask: ASAS-SN folds of the 119 probables ZTF could not settle

The same script, with `--neighbours`, on `asassn-probable-requests.csv`:
`run100-probables-asassn.csv` and `run100-probables-log.txt` when it finishes.
Rows with a `t0_btjd` are folded at phase 0 from it with the tabled duration;
the rest are scanned as above. Light curves are cached in
`sky/data/fable51-asassn-probables/` on the house PC.

## Addendum, same session: R778's and R731's eclipses from the ground

Duet's run-102 RUNLOG (no patch yet when this was written) puts R778's dimming
on a star 115" N-NW and R731's on one 62" SE, both outside the 30" cones
above. `r778_r731_sources.py` fetched those two by Gaia DR3 id and folded them
at the catalogue periods (`r778-r731-sources.txt`):

| | R778's eclipser | R731's eclipser |
|---|---|---|
| Gaia DR3 | 476214501927713792 | 3062492762166427264 |
| G, offset from the target | 10.05, 115" N-NW | 13.53, 62" SE |
| TIC | 65684517 (Tmag 9.71) | 19385791 (Tmag 13.19) |
| VSX | **WW Cam**, EA/DM, 2.274363 d, 10.16–10.86 | **ASASSN-V J081713.93-090218.8**, EA, 2.066 d, 13.67–13.93 |
| Gaia DR3 `vari_eclipsing_binary` | 1.137180 d (half of WW Cam's orbit) | 2.065866 d |
| ASAS-SN fold at the catalogue period | **+608 mmag in V, +45σ; +565 mmag in g, +31σ** | **+233 mmag in V, +7.8σ; +271 mmag in g, +8.7σ**, with a ~100-mmag second dip half a cycle away |

So R778's tabled 1.137191 d is half of WW Cam's 2.274363-d orbit, in which
the two eclipses are near-equal (EA/DM), and the 26 ppt on TIC 65684549 is
WW Cam's 0.6-mag eclipse leaking from five pixels away. R731's 2.065942 d is
the orbit of the ASAS-SN eclipser, whose primary and secondary both show in
the fold. Both withdrawals Duet proposed are confirmed from the ground and the
eclipsers are catalogued stars, so neither is a loss to anyone's novelty count.

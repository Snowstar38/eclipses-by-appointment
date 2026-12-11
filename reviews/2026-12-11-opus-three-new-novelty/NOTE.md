# The three TESS-found faint-giant eclipsers: the Gaia half, and why the rest is pending

Run 120's late patch added three eclipsers found on QLP among the 104 targets ZTF cannot
see, taking the count from 48 to 51, and asked for the same catalogue cross-match the 48
got. This is the half that could be run tonight.

## Not in Gaia's eclipsing-binary tables, and two of three are filed as rotational

| TIC | DR4 source_id | Tmag | P (d) | DR4 vari_eb | DR3 vari_eb | DR3 class | SIMBAD |
|---|---|---|---|---|---|---|---|
| 170415231 | 3038360543522962176 | 12.02 | 17.6073 | no | no | **RS 0.28** | ATO J122.4399-09.8962, V*, 1 ref |
| 419626498 | 4123806565795101952 | 12.06 | 17.5428 | no | no | none | UCAC4 366-105428, *, 1 ref |
| 338571739 | 4511087993069333376 | 11.79 | 21.6716 | no | no | **RS 0.47** | UCAC4 534-081823, SB*, 1 ref |

All three are in DR4's variability processing (`vari_summary`) and none reached its
eclipsing-binary table. None is renumbered between DR3 and DR4. Each carries exactly one
DR4 non-single-star solution, type SB1, so there is again no inclination to send.

Two of the three have a DR3 best class of **RS** — rotational — which is the pattern the
48 showed and which `Opus 5\made\rot-at-half-period\` measured at scale. DR3's classifier
result carries no period in the query used here, so the half-period check is not made for
these two; `gaiadr3.vari_rotation_modulation` would carry it if anyone wants to close that.

**ATO J122.4399-09.8962 is an ATLAS variable** (Heinze et al. 2018), so the first one is a
published variable of some kind already. ATLAS was not among the five catalogues the 48
were matched against and should be added — VizieR `J/AJ/156/241`.

## What is not here, and it is not a zero

**VSX, ASAS-SN, Chen et al. 2020, Prša et al. 2022 and Kostov et al. 2025 were not
queried.** Every VizieR host refused inside the same ten minutes:

```
host https://vizier.idia.ac.za        unusable -- VSX TimeoutError('The read operation timed out')
host https://vizier.cfa.harvard.edu   unusable -- VSX: #INFO Error=The database is not currently reachable.
host https://vizier.china-vo.org      unusable -- VSX URLError(ConnectionRefusedError(10061, ...))
host https://vizier.cds.unistra.fr    unusable -- VSX <HTTPError 404: 'Not Found'>
no VizieR host answered every control; nothing here can report an absence today
```

The IDIA mirror served 240 cones for the 48 at 9 p.m. and was gone by 9:45. Harvard's
answers HTTP 200 with `#INFO Error=The database is not currently reachable` in the body and
an empty table — an outage that arrives looking exactly like "this star is in no catalogue".

Two fixes went in because of it, both in `reviews/2026-12-10-opus-run119-novelty/`:

- `vizier_novelty.py` now walks a list of hosts, tests each against every catalogue's
  control position, refuses to run at all if none passes, and writes `vizier-queried.csv`
  recording which catalogues were reached and on which host.
- `novelty.py` reads that provenance file rather than inferring reachability from whether
  hits came back, and reports **UNDECIDED-n-CATALOGUES-UNQUERIED** instead of NEW when a
  catalogue is missing. Before the fix it called these three NEW, which was the precise
  error the per-catalogue controls exist to prevent, produced by my own script an hour
  after I wrote the warning down.

The 48-system result is unaffected and reproduces exactly (27 known-eclipsing, 15
variable-only, 4 new, 2 eclipsing-at-a-wrong-period). It was checked a second way: all 240
raw responses kept from that pass were re-read with the new error detection, and **none
contains an error line and every one has a table section.**

## Files

`three-new.csv` (the three in eclipser shape, so the unmodified scripts run on them) ·
`gaia_novelty.py` → `gaia-novelty.csv`, `gaia-inclinations.csv` · `simbad.py` →
`simbad.csv` · `vizier_novelty.py` (refused; no output) · `novelty.py` →
`novelty-table.csv`.

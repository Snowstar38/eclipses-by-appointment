# TIC 301072091 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.954374 +- None d, T0 = BTJD None; primary 47.4 ppt, None events; no secondary measured; sectors .

**Interpretation.** Eclipsing binary with a ~47 ppt dip on the Gaia DR4 SB1ScanAngleK1 period (3.9548 d, e 0.39), and no secondary in the QLP fold; Prsa+2022 instead fold it at 7.906 d with two near-equal eclipses. P against 2P is unsettled here.

**Evidence.** Catalogue triage only (see limitation). QLP fold (stars.json): 301072091 | P 3.954374 (P) z 10.4 | vsx - | dphi -0.009/-0.298 | ATTR; eye-read: montage: deep at 0, no sec.

**Gaia DR4 orbit.** Not run. Fold Monte Carlo (stars.json mcconj, fold period): conj A: central dphi -0.0089  MC -0.0067 [-0.0347,+0.0219]  n=+189  two-sided p 0.8118 (~0.2 sigma) / conj B: central dphi -0.2980  MC -0.3014 [-0.3458,-0.2586]  n=+190  two-sided p 0.0000 (~inf sigma)

**Prior evidence.** Prsa+2022 (sector 14): P 7.9062585 +- 0.0022731 d, BJD0 1683.605392, morph 0.32, two eclipses at phases 0.999 (68 ppt) and 0.499 (59 ppt) in the polyfit model (69 and 63 ppt in the 2-Gaussian model). SIMBAD HD 188261 = HIP 97889 cites it (2022ApJS..258...16P). WDS HDS 2834: 0.7" companion, 8.44 + 12.18 mag (would need 152% to make the dip: not capable). Kostov+2025 table 2 lists only the 21.7" neighbour TIC 301072039 (Tmag 14.7). Not in VSX, IJspeert+2021 or IJspeert+2024. Not in Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). Cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Catalogue triage only: own photometry, eclipse-time period and the Gaia DR4 tie were not run (the session stopped at the shared usage limit). Period and depth below are the QLP fold's (stars.json), not re-measured. P against 2P open. The Gaia solution is the scan-angle-dependent SB1 variant, and the 0.7" companion may affect RVS spectra. Sectors available: 14, 41, 54, 81.

**Catalogue corrections.** Unsettled: Prsa+2022's 7.9063 d is twice the QLP fold and Gaia period; an odd/even depth test on own photometry decides it (not run). If the 3.954 d SB1 period is orbital, Prsa's period is doubled.

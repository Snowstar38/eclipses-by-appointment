# TIC 255744818 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 3.047277 +- None d, T0 = BTJD None; primary 38.6 ppt, None events; no secondary measured; sectors .

**Interpretation.** Eclipsing binary on the Gaia DR4 SB1 orbit (P 3.04726 d): deep primary at conjunction A on an out-of-eclipse wave, secondary near phase 0.5 (QLP fold eye-read). Gaia DR4 also carries a 1695 d astrometric Orbital solution for the source, a possible outer companion (untested: eclipse timing over 17 sectors could show it).

**Evidence.** Catalogue triage only (see limitation). QLP fold (stars.json): 255744818 | P 3.047277 (P) z 47.2 | vsx WISE J063702.3-520058|ACEP|CEP|1.523631700000|0" | dphi -0.004/-0.477 | ATTR; eye-read: montage: deep at 0 on wave, sec at 0.5.

**Gaia DR4 orbit.** Not run. Fold Monte Carlo (stars.json mcconj, fold period): conj A: central dphi -0.0040  MC +0.0020 [-0.0170,+0.0420]  n=+164  two-sided p 0.9205 (~0.1 sigma) / conj B: central dphi -0.4765  MC -0.4822 [-0.5052,-0.4620]  n=+165  two-sided p 0.0004 (~3.5 sigma)

**Prior evidence.** Prsa+2022: P 3.0472948 +- 0.0000050 d, BJD0 1470.082201, morph 0.60. IJspeert+2024 obaf-eb1 (and tessobaf), score 4: P 3.047418 (SPOC y1), 3.047527 (SPOC y3), 3.047366 (QLP y1), 3.047707 d (QLP y3). VSX lists it as WISE J063702.3-520058, type ACEP|CEP, P 1.5236317 d (half the period). Not in IJspeert+2021 or Kostov+2025. SIMBAD HD 47698, type '*'. Not in Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). Cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Catalogue triage only: own photometry, eclipse-time period and the Gaia DR4 tie were not run (the session stopped at the shared usage limit). Period and depth below are the QLP fold's (stars.json), not re-measured. Sectors available: 2, 5-8, 32-35, 61, 62, 69, 87-89, 96, 98.

**Catalogue corrections.** VSX type ACEP|CEP at 1.5236317 d (WISE) is wrong: an eclipsing binary at 3.0473 d (Prsa+2022, Gaia DR4 SB1), the WISE period being P/2.

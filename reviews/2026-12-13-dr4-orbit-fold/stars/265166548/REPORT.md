# TIC 265166548 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 1.581866 +- None d, T0 = BTJD None; primary 43.4 ppt, None events; no secondary measured; sectors .

**Interpretation.** Eclipsing binary on the Gaia DR4 SB1 orbit (P 1.58198 d): deep primary at conjunction A and a secondary near phase 0.5 (QLP fold eye-read).

**Evidence.** Catalogue triage only (see limitation). QLP fold (stars.json): 265166548 | P 1.581866 (P) z 10.7 | vsx - | dphi +0.007/+0.413 | ATTR; eye-read: montage: deep at 0, sec at 0.5.

**Gaia DR4 orbit.** Not run. Fold Monte Carlo (stars.json mcconj, fold period): conj A: central dphi +0.0074  MC +0.0017 [-0.0339,+0.0249]  n=+336  two-sided p 0.9551 (~0.1 sigma) / conj B: central dphi +0.4130  MC +0.4236 [+0.3935,+0.4574]  n=+335  two-sided p 0.0000 (~inf sigma)

**Prior evidence.** IJspeert+2021 EB table: eclPer 1.58193 d, score 0.76, primary 54 ppt, secondary 23 ppt. IJspeert+2024 obaf-eb1 (and tessobaf), score 2: P 1.581924 (QLP y1), 1.581956 d (QLP y3); the 10.1" companion TIC 265166546 (= BD+06 1180B, STF 885 B, V 10.5) is also listed in obaf-eb1 at 1.58165/1.58197 d. WDS STF 885 AB 10.1", 8.99 + 10.52 mag, common proper motion. Not in VSX, Prsa+2022 or Kostov+2025. SIMBAD HD 43511, type '*'. Not in Gaia DR3 vari_eclipsing_binary, ASAS-SN variables (II/366), Schanche+2019, SB9, TOI/CTOI (2026-12-13 lists) or the paper's catalogue (none within 5"; no git-grep hit for the TIC or Gaia id). Cone queries answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Catalogue triage only: own photometry, eclipse-time period and the Gaia DR4 tie were not run (the session stopped at the shared usage limit). Period and depth below are the QLP fold's (stars.json), not re-measured. STF 885 B at 10.1" (dm 1.5) could make the dip (needs ~22%) and was not excluded with difference images. Sectors available: 6, 33, 87, 111.

**Catalogue corrections.** IJspeert+2024's obaf-eb1 entry for TIC 265166546 (STF 885 B, 10.1") is probably the same eclipse leaking from TIC 265166548, whose Gaia DR4 SB1 orbit has the eclipse period; untested by pixels.

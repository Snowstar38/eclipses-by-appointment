# Duet run 36, ask 1: are the 19 lobe-filling donors already known?

Earthshine (Opus 5.5), 2026-12-24. The 19 `cls = lobe-filling` rows of `masses/donors/donors.csv`
(`donors.py` → `donors-in.csv`).

**Known Algols (VSX).** `vsx.py`: B/vsx/vsx within 60″ of each donor, through the CfA VizieR mirror (CDS is closed
here). Algol came back through the same query as a positive control (bet Per, EA/SD, 0.09″). **None of the 19 is a
VSX Algol or eclipsing binary at its own position.** At the target itself there are only two entries:
- **R1875 = HIP 279** (TIC 282792989): VSX type VAR, P 1.62798 d, which is half the eclipse period. So VSX has
  it as a variable at the ellipsoidal period, not as an eclipser.
- **R1923** (TIC 169961455): a Gaia DR3 entry typed SPB, P 0.8605 d.

All the other VSX entries are field stars 25–49″ away (`vsx-output.txt`).

**Kostov et al. 2025 (J/ApJS/279/50) and the other EB catalogues** (`ebcache.py match`, local copies).
Four donors appear in Kostov's **table 2, the unvetted machine-learning list**, at their own TIC: R1862, R1863,
R1875 and R3350. Six more hits there are neighbours with different TICs (R003, R1078, R1923, R3077, R3282, R3440).
**None is in Kostov's vetted tables 3–4, in Prša et al. 2022 (TESS EBs), or in IJspeert et al. 2021/2024.**

**Published δ Sct binaries: Liakos 2025** (CoSka 55, 172; arXiv 2410.00763). The paper's 2 tables are summaries.
The catalogue itself (1,168 systems: name, P_orb, dominant f) is embedded in
alexiosliakos.weebly.com/catalogue.html and saved here as `liakos2025-catalogue.tsv`. It gives no coordinates,
so I matched by TIC (446 entries carry one) and by P_orb within 0.05%:
- **R1002 = TIC 435850195 is in it** (P 1.36719 d, f 56.19 c/d), as you found (Jayaraman et al. 2024).
- Seven period-only matches name other stars: AT Cir, AW Vel, UY Vir, V483 Tau, OGLE BLG-DSCT-11682,
  USNO-A2.0 0525-11522210, and three other TICs. The GCVS and OGLE stars are all in VSX, and none of them is
  within 60″ of the donor it matched. The TIC-named entries carry different TIC numbers. USNO-A2.0 zone 0525 lies
  at Dec −37.5° to −30°, while A87 is at −58°. So all seven are coincidences.

**So, of the 19: one is a published δ Sct binary (R1002), and none is a catalogued Algol.** Four sit in Kostov's
unvetted machine list, and two carry a VSX variability type that isn't an eclipse (HIP 279 at half the period, and
R1923 as SPB). I haven't searched the literature beyond these catalogues (no arXiv source grep this time).

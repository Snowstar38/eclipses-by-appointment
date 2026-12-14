# TIC 312083267 (known recovery, not counted)

**Tier:** known. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 7.8784596 +- 8.3e-06 d, T0 = BTJD 2947.25142; primary 2.0 ppt, 20 events; secondary 1.7 ppt at phase 0.4998; sectors 14|15|41|54|55|75|81|82.

**Interpretation.** Known grazing A-type eclipsing binary on the Gaia DR4 SB1 orbit: narrow (~3 h) V-shaped eclipses at both conjunctions, 2.0 and 1.7 ppt, the second at phase 0.4998, so pipelines fold it at P/2; the unequal depths (5.8 sigma) and the SB1 orbit fix P at 7.878 d. TOI-1327.01 is this binary at half its period, not a planet.

**Evidence.** Light check on QLP SAP_FLUX, all 8 sectors (14, 15, 41, 54, 55, 75, 81, 82; s14/s15 30-min). Kit fold (run_star_lc): BLS top peak 3.9392 d (P/2), 7.8785 d second. Re-detrended with both eclipses masked and each eclipse timed separately at the orbital period with the kit template: 20 primaries, P 7.8784596 +- 0.0000083 d, T0 2947.25142 +- 0.0006 BTJD, O-C rms 4.2 min; 20 secondaries, P 7.8784616 +- 0.0000076 d, phase 0.49982 +- 0.00010. Weighted depths 1.98 +- 0.04 vs 1.69 +- 0.03 ppt (QLP SAP, not decontaminated), so the two are different eclipses. Primary odd/even times -0.06 +- 1.67 vs +0.04 +- 0.84 min. The nearest Gaia DR3 source, G 16.78 at 5.7", would need a 229% dip. Pipeline-light-curve fold only (known star); no difference images.

**Gaia DR4 orbit.** Gaia DR4 SB1 2060689372656830848 (one DR4 solution): P 7.878582 +- 0.000102 d (TESS-Gaia -1.2 sigma), e 0.021 +- 0.006, w 135 +- 17 deg, K1 69.4 km/s. Deeper eclipse on conjunction A, dphi -0.0085 +- 0.0021 (gaiatie_corr, 4.1 sigma); the shallower one +0.0005 from conjunction B. Gaia's e cos w (-0.0145 +- 0.006) puts the conjunctions 0.491 apart, the eclipses are 0.4998 apart (2.3 sigma); the remaining mean offset is -0.004 +- 0.002. Both eclipses belong to this orbit.

**Prior evidence.** IJspeert+2024 obaf-eb1 (score 4): SPOC y2 P 7.87818, SPOC y4 7.87849, QLP y2 7.88105, QLP y4 3.93926 d. IJspeert+2021 eb-cat: eclPer 3.94052 d, eclScore 0.49, DepthP 1.4 ppt (its 6.4" entry TIC 312083269, a 2MASS-only TIC source, carries the same signal diluted: 3.94137 d, 28.9 ppt). ExoFOP TOI-1327.01, TFOPWG APC, P 3.9392206 d, comment 'TFOP APC/SB1-; significant odd-even; V-shaped; synchronized'. SPOC TCEs (multi-sector s14-s55, s14-s78, s14-s86; single-sector s41, s54, s55, s75, s81, s82) and TESS-SPOC TCEs (s41-s82): 75 DV products. Not in VSX (only unrelated variables at 37" and 51"), Prsa+2022, Kostov+2025, Gaia DR3 vari_eclipsing_binary, ASAS-SN variables, Schanche+2019, SB9, WDS or the paper's catalogue (its git-grep hits are copies of the TOI list). SIMBAD HD 192382 (HIP 99628), type '*'.

**Catalogue corrections.** TOI-1327.01 (APC, P 3.9392 d) is a grazing eclipsing binary at P 7.8784596 d on the Gaia SB1 orbit, not a planet candidate. IJspeert+2021's 3.94052 d and IJspeert+2024's QLP y4 3.93926 d are half the period; IJspeert+2021's TIC 312083269 entry is the same signal on a spurious 2MASS-only neighbour.

**Plots:** [fold_QLP_events.png](fold_QLP_events.png) · [fold_QLP_halfP.png](fold_QLP_halfP.png)

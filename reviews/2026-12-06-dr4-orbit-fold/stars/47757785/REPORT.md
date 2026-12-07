# TIC 47757785 (known recovery, not counted)

**Tier:** probable. **Claim basis:** known prior eclipsing-binary identification.

**Ephemeris:** P = 15.6800009 +- 4.48e-05 d, T0 = BTJD 3348.64373; primary 47.73 ppt, 14 events; secondary 16.4 ppt at phase 0.24575; sectors 14|25|41|53|59|75|81|86.

**Interpretation.** Detached eccentric G5 binary with a BY Dra (spotted) component: flat-bottomed 48 ppt primary at DR4 conjunction A and a 16 ppt secondary at conjunction B, phase 0.2458, on the Gaia AstroSpectroSB1 orbit (e 0.445). Wide bound companion HD 172884B at 7.3".

**Evidence.** Own aperture photometry from TESScut 15x15 cutouts (8 of 18 sectors: 14, 25, 41, 53, 59, 75, 81, 86) recovers the eclipse as the top blind BLS peak (0.5-30 d) at 15.6799 d; 14 events timed by trapezoid fits give P 15.680001 +- 0.000045 d (rms O-C 10.8 min, spot-distorted), depth 47.7 +- 0.1 ppt (flat-bottomed, T14 13.3 h), event depths 43-54 ppt varying with spots and sector dilution. Doubled period: within-sector odd-minus-even depth differences over 10 pairs (cutout and SPOC) are +0.4, +0.9, -4.2, +7.5, -1.9, -3.2, -0.6, +4.6, +0.7, +1.2 ppt (mean +0.6 +- 1.0), and the secondary at phase 0.24575 +- 0.00006 (free trapezoid, 16.4 +- 0.2 ppt, T14 9.3 h) sits on the predicted eccentric conjunction B (0.2456), so P is not doubled. Difference images (Gaussian fit to the deficit, offsets from the fitted direct image) in 5 sectors put the deficit 0.6" (0.4 sigma, s41), 1.3" (0.9 sigma, s53), 3.9" (2.2 sigma, s75), 4.3" (2.4 sigma, s86) and 2.4" (s59, 1 event, unconstrained) from the target, and 8.5" (4.9 sigma), 8.7" (6.0 sigma), 5.5" (3.6 sigma), 6.6" (3.8 sigma) from the only capable Gaia DR3 source within 60", G 11.50 at 7.3" (needs 66%), but injection tests at that 0.35 px separation recover the injected position with biases up to 0.6 px, so the pixels cannot separate the two. Second look: SPOC 2-min PDCSAP in four sectors not used above (15, 40, 55, 82) gives 50.1 +- 0.1 ppt, 8 events 47.9-54.3 ppt, and the secondary at phase 0.2457 (13.0 ppt with the primary's shape).

**Gaia DR4 orbit.** AstroSpectroSB1 P 15.680469 +- 0.000881 (TESS -0.5 sigma); primary at conjunction A, dphi -0.0045; secondary at conjunction B, observed separation 0.24575 vs predicted 0.2456

**Prior evidence.** Prsa+2022 TESS-EBs (P 15.6793194 +- 0.00028 d, BJD0 1686.5722, morph 0.335); ExoFOP CTOI 47757785.01 (2022-08-06, PC); ASAS-SN variables lists it as VAR with no period; VSX V0410 Dra type BY, P 6.8528 d (rotation). Not in Gaia DR3 VEB, IJspeert+2024, Kostov+2025 t3/t4 or Schanche+2019; SIMBAD HD 172884, BYDraV*, G5, double star with HD 172884B at 8". In the paper's repo only in reviews/2026-11-24-expanded-search/ffi/screened.csv; not in accepted-systems.csv.

**Limitation.** Host not separable in pixels: the only capable source is the bound companion HD 172884B (G 11.50, 7.3", same parallax 6.70 vs 6.80 mas and proper motion), which would need a 66% eclipse; difference images nominally favour the target by 3.6-6.0 sigma but injections show the method biased at that separation. The host attribution rests on the orbit tie (both eclipses at the target's DR4 eccentric conjunctions, separation 0.24575 vs 0.2456 predicted).

**Catalogue corrections.** VSX V0410 Dra type BY only (P 6.8528 d rotation): add EA, P 15.680001 d; Prsa+2022 P 15.6793194 short by 0.0007 d (2.4 sigma)

**Plots:** [diff_s41.png](diff_s41.png) · [diff_s53.png](diff_s53.png) · [diff_s59.png](diff_s59.png) · [diff_s75.png](diff_s75.png) · [diff_s86.png](diff_s86.png) · [fold.png](fold.png) · [second.png](second.png)

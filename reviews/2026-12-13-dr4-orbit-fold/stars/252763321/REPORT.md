# TIC 252763321 (not accepted)

**Tier:** not accepted. **Claim basis:** not applicable.

**Ephemeris:** P = 18.802023 +- 0.008729 d, T0 = BTJD 1757.37; primary 0.52 ppt, 1 events; no secondary measured; sectors 16|17|57|77|84.

**Interpretation.** A single ~0.5 ppt, ~6 h dip in sector 16 (BTJD 1757.37) on an A0 star with a Gaia DR4 SB1 orbit (P 18.80 d, e 0.27, K1 14.9 km/s), 0.41 d after the predicted conjunction A. It is not seen to repeat, so there is no repeating eclipse and no period from eclipses; it may be an eclipse whose other epochs fell in gaps, or a systematic.

**Evidence.** Own TESScut aperture photometry s16, s17 (30-min), s57, s77, s84 (200-s) plus QLP SAP/KSPSAP and TESS-SPOC PDCSAP (events_4reductions.png). The kit's blind BLS (0.7-30 d) finds nothing on TESScut, QLP or TESS-SPOC (top peaks 26-29 d at S/N ~0). The s16 event: box depth 0.52 +- 0.05 ppt in TESScut and 0.62 +- 0.06 in QLP SAP, but only 0.17-0.20 +- 0.05 ppt in QLP KSPSAP and TESS-SPOC PDCSAP; template times 1757.366 (QLP) and 1757.300 (TESS-SPOC). The s17, s57 and s77 epochs at the search period fall in orbit gaps. For trial periods through the s16 event across Gaia's +-5 sigma range (pscan.png), the s84 epoch is covered by TESScut from -2.6 to +5 sigma and is flat (-0.18 to +0.11 ppt, +-0.04) for trial periods from -1.2 to +3.6 sigma; the only 0.3-1.2 ppt values (s84 at -2.3 to -1.6 sigma, s57 at +0.5 to +0.8 and +2 to +3 sigma, s84 above +3.9 sigma) sit on post-gap ramps that the systematics-corrected reductions do not share. QLP's second 'event' at 3599.13 (0.56 ppt) is a 3 ppt scattered-light depression in SAP; TESS-SPOC has a gap there. No difference images (no repeating signal to locate).

**Gaia DR4 orbit.** Gaia DR4 SB1 1995319729867522048: P 18.80202 +- 0.00873 d, e 0.271 +- 0.056, w 82 +- 9 deg, K1 14.9 km/s. The single s16 event is 0.41 d after the predicted conjunction A (1756.96): dphi +0.022, full-covariance MC +0.023 [+0.012, +0.034], about 2 sigma off; conjunction B at phase 0.497. A weak tie, from one event.

**Prior evidence.** VSX NSV 26036 type 'VAR:' and ASAS-SN II/366 'ROT:' (prob 0.33) are machine/uncertain labels, not eclipse identifications. IJspeert+2024 lists it only in the tessobaf input table (score 0, not obaf-eb1/eb2). Not in IJspeert+2021 eb-cat (local copy grepped), Prsa+2022, Kostov+2025, Gaia DR3 vari_eclipsing_binary, Schanche+2019, SB9, WDS, TOI/CTOI, or the paper's catalogue (none within 5", no git-grep hit). No SPOC/TESS-SPOC TCE (dvcheck: no DV products). SIMBAD HD 219038, type *. All cones answered (vizier.idia.ac.za, simbad.cfa.harvard.edu).

**Limitation.** Not an established eclipse: one event in TESS (s16), not seen at any covered later epoch for Gaia's period, so no period from eclipses and no repeat.

**Plots:** [events_4reductions.png](events_4reductions.png) · [fold_QLP.png](fold_QLP.png) · [fold_TESS-SPOC.png](fold_TESS-SPOC.png) · [fold_search.png](fold_search.png) · [pscan.png](pscan.png) · [raw_sectors.png](raw_sectors.png) · [zoom_events.png](zoom_events.png)

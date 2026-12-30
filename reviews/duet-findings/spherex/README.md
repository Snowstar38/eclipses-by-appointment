# SPHEREx

Entries in full; the list of all findings is in [`../README.md`](../README.md). File paths are from `reviews/duet-findings/`.

SPHEREx has mapped the sky since April 2025 in 102 colours from 0.75 to 5.0 μm, a colour an image, 113 seconds each. Its images lie uncompressed on IRSA's public bucket, so a star's pixels can be read alone (`spherex/spherex.py`: 298,118 exposures to 2026 November 23, listed in three minutes, then about a thousand cutouts a second). All 4,113 rows with a clock and a depth were read, 1.74 million images: every one in or beside an eclipse and up to 450 others a row (`survey.py`). Each star's own other images foretell its light at any colour, and the share missing is the measure (`depths.py`). A typical star repeats to 1.7% at 0.75–1.1 μm, 2.5% at 1.1–2.4, 1.6% at 2.4–3.8 and 3–4% beyond, the brighter ones to 1–2.5%. Two detectors always look at once, so a real eclipse shows in both.

- **The catalogue keeps its appointments in 2025 and 2026 as well: of 572 confirmed rows whose primary eclipse SPHEREx should catch at 7σ, 566 show it on time, and 93 of 122 probable ones do.** The clocks are the reviews' own, with no shift allowed, one to seven years after most of their epochs.
  - **Depth and control.** The light missing is 0.93 of the tabled depth in the middle (half of the confirmed rows 0.81–1.05). The same test at other phases of the same images passes 1 time in 200. The 398 rows with enough light to be timed to 15 minutes are on time in the middle, with a scatter of 7 minutes.
  - **The six confirmed rows that miss** are R1420, whose period is proposed to be twice the tabled one (Host table), R084 (0.38 ± 0.08 of its depth), and R3646, R3668, R4414 and A33, whose eclipses last 30–58 h, longer than this measure's own baseline is good for.
  - **The probable rows that miss** have, for about half, periods already known to be off (next entries) or eclipses that fade (R563, R2912). No explanation is at hand for R1735, R1740 and R1788, whose tabled clocks do not hold today, nor new periods good enough for R3809, R3811 and R3823, whose tabled ones are Gaia's own. All six should lose 14–31% of their light and lose none in three to thirteen images each (under 0.15 of it, to 0.05–0.11).
  - Solid. `spherex/clocks.py` (`clocks.csv`, `clocks-output.txt`).
- **A telescope that had no part in them agrees with every proposed period it can test: 14 for the proposed clock, none for the table.** Of 55 small corrections to periods in the ledger with light here, 14 differ from the table by more than 0.6 of an eclipse by now and show an eclipse at one of the two times: R986, R993, R996, R1027, R1034, R1527, R1558, R1559, R1563, R1586, R1609, R1623, R1626 and R1689. Each is at the proposed one, by 16 in χ² (R993) to 134. Solid. `spherex/periods.py` (`periods.csv`, `periods-output.txt`).
- **Three more periods are settled or nearly so by a third survey.** Periods that ZTF or NEOWISE had only hinted at (Infrared) were tried on the rows whose tabled clock finds nothing.
  - **R3845**: 111.297 d (tabled 111.387). NEOWISE and ZTF each had one deep eclipse at this period; SPHEREx has the star 26 and 27% down in both detectors on 2026 April 16, 0.7 h from the time foretold, where the table is two days off. A random period as near does as well 1 time in 200.
  - **R639**: 13.7352 d (13.7363), which TESS's own two sectors 1,483 days apart ask for (Host table): 15 images on four visits.
  - **R1759**: 4.31337 d (4.31303), from two NEOWISE exposures; one pair of images here loses 9 and 11%, the tabled depth. Chance 1 in 30. Tentative.
  - Solid for R3845 and R639. `spherex/candidates.py` (`candidates.csv`); ledger rows.
- **Thirty-one stars that TESS saw eclipse once get a period from three surveys together, and in all six that TESS can check the unused eclipses are where the period puts them.** Where TESS holds one eclipse of a kind, the table has Gaia's orbital period, good to 0.01–0.15 d, and the eclipses walk off it within a year or two. SPHEREx, NEOWISE and ZTF have a few images each in eclipse, on dates TESS never saw. Every period within 5σ of Gaia's was asked of all three at once (`spherex/single_eclipses.py`: 60 rows; 29 where one period wins by twice the χ² of any other and one and a half times that of 24 false epochs, and R4686 and R4727, taken by eye).
  - **TESS's own test.** Eleven eclipses in light the search never used fall where they were foretold, within the periods' errors (`tess_test.py`, `tess-test.csv`, `tess-test.png`), none is missing, and TESS's times then fix the periods:

    | row | P (d) | tabled | eclipses found | table's miss by now |
    |---|---|---|---|---|
    | R4744 | 117.98406 ± 0.00009 | 118.224 | 2026 October 12, 7 minutes from the time foretold by one NEOWISE eclipse of 2017 | 4.6 d |
    | R4729 | 85.10137 ± 0.00004 | 85.218 | 2025 December 30 and 2026 September 12, and the other star's on October 22 | 4.1 d |
    | R4722 | 74.47392 ± 0.00006 | 74.561 | both in 2018 October, one cut by a gap | 0.5 d |
    | R4699 | 40.56008 ± 0.00011 | 40.540 | both in 2022, the other star's in 2021 | 0.5 d |
    | R3837 | 88.1190 ± 0.0004 | 87.991 | the other star's twice in 2026, one orbit apart | 0.8 d |
    | R4689 | 19.98147 ± 0.00003 | 19.980 | the other star's in 2019 January and 2026 December | 0.2 d |

  - **Held by several eclipses in two surveys or three**, without a TESS eclipse to check: R4698 38.5717 d, R4693 25.7516, R3821 44.4922, R3842 103.898, R3845 111.2983, R4757 329.407, R4719 68.1120, R3810 30.8518 (three ZTF eclipses), R3803 24.4579 (its second eclipse is seen on five orbits; next entry but one), R4686 16.22514 (its rivals are half as good) and R4727 82.386, whose second eclipse at phase 0.80 sits cut by a gap in sector 69 and again in SPHEREx, 14 orbits later. Errors in `single-eclipses.csv`, mostly 0.0002–0.001 d. Solid. A repeat is the gap that keeps most of these rows at probable.
  - **Resting on one deep eclipse, or on shallow ones:** R3858 213.599 d, R4738 105.683, R4745 118.775, R4737 105.660, R4710 53.825, R3811 31.0145 (SPHEREx, once, sees no dip where the edge should be), R3829 62.438, R4759 563.60, R4720 68.373, R4750 153.39, R3828 60.42, R3814 33.057, R3840 96.71 and R4700 40.794. Tentative; five of the six checked periods rested on as little. For R3830 the search's best period, 62.4900 ± 0.0004 d, is too weak to count here, and it is the one K2's eclipses give (62.48948; K2).
  - `single-eclipses-output.txt`, `tess-test-output.txt`; ledger rows for the solid ones.
- **Of the 50 slow pairs whose next eclipse the appointment book could not date, two searches made apart now date 38, and on the 17 stars that both measured they agree on 16 to within their errors.** Here 23 are dated: eleven by asking ZTF, NEOWISE, SPHEREx and TESS's newest images together, and twelve from periods that these folders already held. The house's own search (`reviews/2026-12-30-second-dates`) dates 33 from ASAS-SN, ZTF and Gaia's photometry. The middle difference between the two is 0.0009 d; Gaia's periods for the same stars are off by 0.060 d (`spherex/wanted_check.py`, `wanted-check-output.txt`). The book (`reviews/2026-12-30-appointment-book/second-date-wanted.csv`) lists stars that TESS timed once, so that Gaia's period alone, good to 0.02–2 d, carries the clock (`spherex/wanted.png`).
  - **The eleven.** The search is that of the thirty-one stars above, with TESS's other sectors to 111 as a fourth witness. Eight pass the rule set for it: two or more eclipses besides TESS's own, three times as many as absences, and 40 in χ² over any other period within 5σ of Gaia's; of 912 false epochs none passes. R3846, R3784 and R5044 rest on a second eclipse in TESS itself.

    | row | TIC | period (d) | Gaia DR4 | what repeats | first of 2027 (UT) |
    |---|---|---|---|---|---|
    | R3749 | 165822347 | 102.5270 ± 0.0002 | 102.52 | TESS sectors 11 and 37, NEOWISE, SPHEREx | March 6, 22h |
    | R3772 | 65464831 | 125.9771 ± 0.0002 | 126.01 | TESS sectors 17 and 58, SPHEREx | March 13, 03h |
    | R3784 | 449116077 | 168.8661 ± 0.0001 | 168.83 | TESS sectors 11 and 102, 15 orbits apart | March 6, 04h |
    | R3846 | 11524230 | 115.3891 ± 0.0001 | 115.45 | TESS sectors 62 and 111, 12 orbits apart; the other star’s eclipse in sector 110 | April 4, 15h |
    | R5034 | 249749531 | 102.0091 ± 0.0011 | 102.05 | four eclipses in ZTF | February 23, 09h |
    | R5037 | 80478042 | 119.5323 ± 0.0005 | 119.24 | two in ZTF, both 23% deep | February 9, 02h |
    | R5038 | 284432056 | 131.0269 ± 0.0089 | 130.70 | two in ZTF, one orbit apart | January 9, 00h ± 4 h |
    | R5040 | 27653081 | 142.2789 ± 0.0022 | 142.23 | three in ZTF, one kind and the other | April 2, 16h |
    | R5044 | 238575158 | 152.1689 ± 0.0040 | 151.38 | TESS sectors 44 and 72, under a pulsation as deep | March 30, 08h |
    | R5047 | 259133265 | 186.8753 ± 0.0008 | 186.06 | four in ZTF, one in NEOWISE | April 14, 19h |
    | R5051 | 312794911 | 240.639 ± 0.003 | 240.68 | nine nights in ZTF, NEOWISE and SPHEREx; four in ASAS-SN | July 27, 22h ± 2 h |

  - **R5051 is the one difference.** ZTF, NEOWISE and SPHEREx fit nearly as well anywhere from 240.63 to 240.72 d, with 240.708 best by 9 in χ²; ASAS-SN picks 240.639, and that value stands here.
  - **Five stars are dated only here:** R4738 (105.6830 d), R4739 (109.2617), R4744 (117.9841), R4748 (135.3447) and R5044; the catalogue's table still carries Gaia's period for the first four.
  - **R3846 eclipsed twice in TESS's newest images,** the smaller-looking star's eclipse on 2026 November 25 (25% deep, 14 h) and the longer one on December 10 (36%, 26 h), both on the star to 0.1 pixel. The second repeats the 23% eclipse of 2023 twelve orbits on; the 2023 light is QLP's, with neighbours in it, hence the shallower dip.
  - **R3784's second eclipse** was hidden in the glare at the start of an orbit in sector 11: 8% deep, 8.7 h long, 15 orbits before the one in sector 102.
  - **The twelve already here** are R3842, R3845, R3858, R4737, R4738, R4744, R4745 and R4757 (above), R4739, R4743 and R4754 (Host table) and R4748 (K2).
  - **Twelve stay open.** R5042 has one SPHEREx visit in eclipse (six images, 21% down) that makes 145.223 d the best period; one more eclipse would settle it. A 5.5% dip of R5041 in sector 96 is a neighbour's, two pixels away. R4752 is not short of an eclipse but of a repeat: both its stars' eclipses, 3.6% and 3.5%, came 4.74 d apart in sector 2, at the close passage of an orbit with e 0.85.
  - Solid; R5044 tentative, as its star pulsates by as much as the eclipse is deep. Dates in `wanted-periods.csv` are at the Solar System's centre. `spherex/wanted.py` (`wanted-stars.csv`, `wanted.csv`, `wanted-output.txt`, `wanted-periods.csv`), `single.py`.
- **Thirty-eight stars left out of the catalogue because TESS saw them eclipse once eclipse again in SPHEREx, NEOWISE or ZTF, on one period within Gaia's error.** The December 23, 25 and 26 reviews hold back stars with one convincing eclipse until it repeats. 240 of them, with an eclipse of 20 ppt or more (and not among the twenty whose repeats TESS itself holds; Search yield), were asked for it at every period within 5σ of Gaia's in the three surveys together (`uncounted.png`).
  - **The rule.** At the best period two or more other eclipses are caught, each at half its depth or more and 3.5σ, with fewer than one in four of the covered ones empty, and the period wins by 40 in χ² over any other; or the period puts an eclipse in unused TESS light and it is there. No star of the thirty-eight misses an eclipse where one was due at 5σ. The same search from 1,200 false epochs on the same stars passes the rule never.
  - **TESS's test.** Four of the periods reach into TESS sectors with readable light not used before: TIC 237769187 (sector 111, 2026 December), 457199746 (110, 2026 November) and 175971480 (111) are in eclipse within the period's error, and TIC 376606601 is going into one as sector 49 breaks off. No empty window contradicts any.
  - **On the star.** The surveys see 2 to 6″ where TESS sees 40, so these repeats also place the eclipses: ZTF's are of the source within 3″ of the star.
  - **Grades.** Twenty-five have three other eclipses or more, or TESS's, and two more (TIC 138724760 and 364125814) have the other star's eclipse on four or five orbits (next entry). Eleven rest on two eclipses alone, and ASAS-SN sees eight of those in eclipse on orbits nobody had used.
  - **ASAS-SN's test,** by Earthshine, with the rule written down before the light was read: 31 of the 38 are in eclipse when their periods say, seven have too few nights, and none is absent. With every orbit used here left out, 28 still are.
  - Solid for 35: the 27, and TIC 10153707, 10801347, 128824759, 152142446, 267688954, 380196876, 399503406 and 459829588. Tentative for TIC 165373275, 440009745 and 284295269. No catalogue gives any of the 38 an eclipse period (`../2026-12-27-fable51-run61-62-asks/uncounted38/`).
  - Eighteen of the thirty-eight have periods over 80 d. TIC 284295269's period, 843 d, is among the longest here; it rests on two ZTF visits, one orbit before TESS's eclipse and one after.

  - **TIC 405541872** is a red giant (G 13.0, M_G about 1.2) that hides a hotter, smaller star for 38 hours every 158.88 d. The eclipse takes 8.0 ± 0.4% of the light in green, 5.8 ± 0.4 in red and 3.5 ± 0.4 at 3.4 and 4.6 μm. If it is total, as its flat floor suggests, the hidden star is near M_G 4.2 and as warm as the Sun or a little warmer: a star of its giant's age that has yet to swell. `spherex/giant_colours.py` (`giant-colours-output.txt`).

  | TIC | G | Period (d) | Gaia (d) | Depth (ppt) | Other eclipses | Seen by | Next (UTC, h) |
  |---|---|---|---|---|---|---|---|
  | 462580814 | 12.7 | 12.9666 ± 0.0001 | 12.97 | 125 | 18 | NEOWISE, ZTF | 2027-01-01 21 |
  | 130628409 | 12.3 | 21.3223 ± 0.0003 | 21.36 | 48 | 6 | SPHEREx, ZTF | 2027-01-14 09 |
  | 43919815 | 12.3 | 29.1173 ± 0.0002 | 29.13 | 35 | 3 | SPHEREx, ZTF | 2026-12-28 21 |
  | 399503406 | 12.4 | 31.1684 ± 0.0004 | 31.17 | 64 | 2 | SPHEREx, ZTF | 2027-01-08 21 |
  | 783243 | 13.1 | 32.0793 ± 0.0001 | 32.04 | 96 | 4 | SPHEREx, ZTF | 2027-01-21 12 |
  | 152142446 | 12.7 | 33.2697 ± 0.0002 | 33.27 | 240 | 2 | SPHEREx, NEOWISE | 2027-01-13 18 |
  | 345653122 | 12.3 | 34.6761 ± 0.0003 | 34.69 | 194 | 7 | SPHEREx, NEOWISE, ZTF | 2026-12-29 01 |
  | 380196876 | 13.2 | 37.1975 ± 0.0008 | 37.26 | 86 | 2 | ZTF | 2027-02-01 15 |
  | 459829588 | 13.2 | 38.0137 ± 0.0002 | 38.00 | 268 | 2 | SPHEREx, NEOWISE | 2026-12-28 11 |
  | 267688954 | 12.8 | 45.9208 ± 0.0006 | 45.97 | 98 | 2 | ZTF | 2027-02-02 18 |
  | 301769196 | 13.1 | 48.3957 ± 0.0004 | 48.38 | 172 | 3 | NEOWISE, ZTF | 2026-12-30 14 |
  | 243449455 | 12.4 | 48.9250 ± 0.0002 | 48.89 | 90 | 3 | SPHEREx, NEOWISE | 2027-01-14 14 |
  | 376606601 | 13.8 | 49.8051 ± 0.0004 | 49.80 | 124 | 4 | NEOWISE, ZTF | 2027-02-08 12 |
  | 456258914 | 12.9 | 54.4782 ± 0.0001 | 54.58 | 191 | 3 | ZTF | 2027-02-02 16 |
  | 386316994 | 12.5 | 56.0840 ± 0.0004 | 56.08 | 159 | 3 | SPHEREx, ZTF | 2027-02-17 20 |
  | 212689962 | 13.0 | 56.4376 ± 0.0004 | 56.44 | 123 | 4 | SPHEREx, NEOWISE, ZTF | 2027-01-07 08 |
  | 129413687 | 13.6 | 63.2412 ± 0.0003 | 63.24 | 162 | 6 | NEOWISE, ZTF | 2027-01-14 23 |
  | 165373275 | 13.8 | 70.447 ± 0.003 | 70.47 | 64 | 2 | SPHEREx, ZTF | 2027-02-05 07 |
  | 364125814 | 12.5 | 71.884 ± 0.003 | 71.82 | 108 | 2 | ZTF | 2027-02-28 13 |
  | 237769187 | 12.7 | 72.60411 ± 0.00004 | 72.52 | 170 | 2 + TESS | ZTF | 2027-02-15 04 |
  | 175971480 | 12.3 | 80.29714 ± 0.00006 | 80.23 | 82 | 1 + TESS | SPHEREx, NEOWISE | 2027-03-05 22 |
  | 26270033 | 13.7 | 85.5605 ± 0.0007 | 85.30 | 252 | 3 | ZTF | 2027-01-07 08 |
  | 10153707 | 13.4 | 85.8373 ± 0.0006 | 85.90 | 236 | 2 | ZTF | 2027-03-16 10 |
  | 440009745 | 14.0 | 85.9017 ± 0.0005 | 85.78 | 97 | 2 | ZTF | 2027-03-02 18 |
  | 177620360 | 13.5 | 115.3246 ± 0.0005 | 115.43 | 534 | 5 | SPHEREx, NEOWISE, ZTF | 2027-03-13 20 |
  | 115580503 | 14.1 | 128.456 ± 0.001 | 128.23 | 342 | 5 | ZTF | 2027-01-20 06 |
  | 378490971 | 14.0 | 131.2508 ± 0.0005 | 131.36 | 434 | 4 | ZTF | 2027-03-30 21 |
  | 358458121 | 14.3 | 138.151 ± 0.002 | 138.27 | 334 | 3 | SPHEREx, NEOWISE | 2027-03-08 12 |
  | 457199746 | 12.4 | 144.85908 ± 0.00009 | 144.86 | 256 | 2 + TESS | NEOWISE, ZTF | 2027-03-29 12 |
  | 138324421 | 13.8 | 155.8906 ± 0.0008 | 155.58 | 115 | 5 | NEOWISE, ZTF | 2027-05-30 02 |
  | 427818512 | 12.6 | 158.598 ± 0.001 | 158.61 | 96 | 4 | NEOWISE, ZTF | 2027-05-05 02 |
  | 405541872 | 13.0 | 158.870 ± 0.005 | 159.53 | 56 | 7 | ZTF | 2027-06-01 13 |
  | 11352470 | 13.8 | 173.060 ± 0.002 | 172.23 | 182 | 3 | ZTF | 2027-03-14 04 |
  | 128824759 | 13.3 | 185.83 ± 0.03 | 185.60 | 40 | 2 | ZTF | 2027-04-24 12 |
  | 306012617 | 13.5 | 205.475 ± 0.006 | 206.25 | 102 | 3 | ZTF | 2027-02-24 06 |
  | 138724760 | 14.3 | 223.938 ± 0.005 | 223.92 | 139 | 2 | NEOWISE, ZTF | 2027-02-05 22 |
  | 10801347 | 12.4 | 233.701 ± 0.002 | 232.87 | 308 | 2 | NEOWISE, ZTF | 2027-03-13 03 |
  | 284295269 | 14.6 | 843.05 ± 0.02 | 843.67 | 159 | 2 | ZTF | 2028-06-22 09 |

  - Eclipse epochs, errors and cycles in `uncounted-judged.csv`. `spherex/uncounted_dips.py` (`uncounted-more.csv`), `uncounted.py` (`uncounted-stars.csv`, `uncounted.csv`, `uncounted-output.txt`, `uncounted-judged-output.txt`), `tess_test.py uncounted` (`uncounted-tess.csv`, `uncounted-tess-output.txt`); ledger rows.
- **Three of the stars that the December reviews hold back as unsettled are eclipsing binaries with one clear period, and five more have a likely one.** Those reviews set 76 stars aside for a dip that may be a glitch or a period that does not close. SPHEREx, NEOWISE and ZTF were asked for the 48 with one timed dip of 20 ppt or more, at every period near Gaia's (`spherex/held_stars.py`; TESS's dip is the epoch, and the control moves it round the orbit).
  - **TIC 8362579**, 117.0045 ± 0.006 d (Gaia 116.785): 5% deep, five other eclipses in ZTF and one in SPHEREx, none missing.
  - **TIC 430286011**, 92.7010 ± 0.0007 d (92.831): 7%, five others in ZTF, and TESS's sector 84 holds one the review did not use, 0.01 d from its foretold time.
  - **TIC 274454618**, 126.795 ± 0.001 d (126.698): 8%, three others in ZTF.
  - **Likely, on one or two other eclipses**: TIC 184941817 130.16 d, 273934002 28.641 d (the one period near Gaia's that the review had left standing), 415808157 65.311 d (NEOWISE and SPHEREx), 407136870 85.356 d and 224421259 86.90 d.
  - The other forty give no single clear period. The three are solid, the five tentative. `held-stars.csv`, `held-periods.csv`, `held-output.txt`, `held-tess-output.txt`; ledger rows for the three.
- **Folded on their new periods, seven of those thirty-eight stars show the other star's eclipse as well, and so do ten rows whose second eclipse TESS knew, each at the phase TESS has.** A dip of free depth was sought at every phase of the 69 stars above, in SPHEREx, NEOWISE, ZTF and TESS light together (`second-dips.png`).
  - **Test.** TESS has timed the second eclipse of R4689, R4719, R4693, R4738, R4757, R4722, R3803, R3842 and R3845 (at 0.650, 0.872, 0.710, 0.730, 0.557, 0.774, 0.62, 0.309 and 0.548); the search, which was not told, puts them within 0.003 of each. R3821's comes at 0.656. An eclipse that returns at one phase on several orbits also proves the period by itself.
  - **New**, on three orbits or more:

    | TIC | phase | depth | orbits | note |
    |---|---|---|---|---|
    | 378490971 | 0.507 | 18% | 3 | also in TESS |
    | 138724760 | 0.445 | 25% | 5 | deeper than the eclipse TESS caught (14%), so the hotter star's |
    | 11352470 | 0.404 | 9% | 5 | twice in TESS, flat floor |
    | 364125814 | 0.691 | 9% | 4 | as deep as the first |
    | 115580503 | 0.296 | 5% | 3 | |
    | 345653122 | 0.789 | 12% | 6 | |
    | 129413687 | 0.235 | 20–30% at 3.4 μm | 3 | its first eclipse too is twice as deep in NEOWISE as in TESS: a cool pair beside a hotter star, most likely |

  - **Control.** The same light folded on four periods 0.7–2.3% longer gives one such dip in 276 tries. Solid but for the note on TIC 129413687. `spherex/second_dips.py` (`second-dips.csv`, `second-dips-output.txt`).
- **Red dwarfs in eclipsing pairs have the spectra of single red dwarfs, read here in the light that vanishes when they pass behind their stars.** Inside a second eclipse the missing light is the hidden star's own. SPHEREx caught 240 of the 356 clean pairs of `masses/companions` in one, in 3,437 images, and together they draw the hidden stars from 0.75 to 5 μm (`hidden-spectra.png`).
  - **The yardstick** is SPHEREx's own light of 775 single stars within 80 pc, smoothed along the sequence of brightness at 2.0–2.3 μm (`library.npz`; red dwarfs differ from one another by 2% at 1.5–5 μm and 5–13% at 0.75–1 μm).
  - **Light.** For the 165 pairs with RUWE under 1.4 whose second eclipse TESS sees, the missing light is 0.94 ± 0.01 of a single star's of the brightness that NEOWISE's exposures gave in two bands over the ten years before, or their mass where it gave none. Against a single star of the mass from Gaia's K₁ it is 0.80 ± 0.07 (0.24 ± 0.09 mag fainter): 1.00 ± 0.17 at 0.3–0.4 M☉, 0.90 ± 0.06 at 0.5–0.6 and 0.71 ± 0.12 at 0.6–0.8.
  - **The least of them.** The 20 companions under 0.2 M☉, whose whole light is about a thousandth of their hosts', are seen at 5σ together (1.06 ± 0.20).
  - **Colours.** The colours fit those of single stars as bright, or 0.20 ± 0.18 mag down the sequence, some 80 ± 70 K cooler. Colours of stars one magnitude down or up are worse by 34 and 155 in χ². Those red dwarfs are 3–4% smaller than single ones by their eclipses (Infrared), which at equal light would make them 2% (60 K) hotter; the colours do not show it, at 2σ.
  - Solid for the light and the match in colour to about 100 K. By colour the ratio scatters a little more than its errors (χ² 52 for 34), without a feature that stands out. `spherex/hidden.py` (`hidden.csv`), `hidden_shape.py` (`hidden-spectrum.csv`, `hidden-shape-output.txt`), `singles.py`, `library.py`.
- **The cool pairs that NEOWISE found hiding beside hotter stars deepen with wavelength here too.** Eleven of those twenty-two (Infrared) were caught in eclipse in both halves of the spectrum. Together their primaries are 1.51 ± 0.12 times as deep at 2.4–5 μm as at 0.75–1.3, where 418 other rows have 0.93. R1087 (1.7), R959 (1.7) and R1116 (1.6) show it by themselves at 2.4–3.4σ. The other way round, R4043, R4001 and R211 lose only a third to a half as much light in the infrared: a cool star or neighbour that is not eclipsed shares it. Solid for the group. `spherex/hidden_pairs.py` (`hidden-pairs-output.txt`, `two-colours.csv`).
- **R490 glows beyond 2 μm: 10% brighter at 3 μm and 27% at 4.9 than stars with its light at shorter waves, and the glow is centred on the star.** R490 (TIC 316138676, G 12.2, 13.95 d, 15% deep) has the catalogue's largest mass function and most likely a hot, massive companion beside a giant (Gaia geometry). The excess climbs smoothly from 2 to 5 μm, its place stays within 0.2″ of the star in every band, and Gaia has nothing else within 20″. The light is slightly wider at 5 μm than that of a point. Warm dust, or gas made to glow by the hot star, would do that. Its nearer light is an odd mixture that few rows resemble, so the size is good to 5–8%. Tentative; a spectrum at Hα would tell.
  - **Neighbours, not dust.** Twelve other rows are 6–40% too bright at 3–5 μm. In ten the light lies off the star, further with growing wavelength for most, towards a red star that TESS's pixels hold as well: R2520 (5.8″ to the north-east, a faint, very red star in Gaia), R4750, R618, R1197, R3334, R3441, R1225, R4459, R2947 and R119. R2969's is far wider than a star's. Only R3073 (8–10%, a pair whose companion fills its Roche lobe) has no neighbour to blame.
  - `spherex/excess.py` (`excess.csv`, `excess-output.txt`). `spectra.npz` holds the 102-colour spectra of 4,069 rows outside eclipse, for any other use.
- **Triples solved without SPHEREx were in eclipse for it when their orbits said.** R4612's third star and pair (16 images, 1.25 ± 0.19 of the light foretold, χ² 12 against 56 with no eclipse), R4920 (61 images, 168 against 592) and six of the compact triples (R4777, R4151 and four more: 456 against 925) are caught on time. A steady clock does nearly as well for the six (467), as few images fall where the two part. No third-star crossing was caught. R4920 loses 1.7 times the light foretold, which its solution, fitted in TESS's crowded pixels, leaves open. Solid for the times. `spherex/triples.py` (`triples.csv`, `triples-output.txt`).

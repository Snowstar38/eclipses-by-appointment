import csv, os, re
OUT = '/home/user/work/verdicts'
os.makedirs(OUT, exist_ok=True)
ALLOWED = {'confirmed', 'probable', 'wrong star or blend', 'alias or wrong period', 'not an eclipse', 'no eclipse recovered', 'hold'}

# tic, verdict, reason, standout, prior, auto
B19 = [
('444131502', 'hold',
 'Real eclipse: P=16.68766 d, 18 ppt, T14 4.0 h, 6 timed in 4 sectors (s27, s67, s92, s94), fold S/N 67, odd/even equal. Fails the period tie: photometric P is 4.4 sigma (0.014 d) above Gaia 16.6737+-0.0032; epoch is +0.065 cycles (2.1 sigma) from conjunction A, which passes. Images put it on the pixel in 3 sectors (offsets 0.5-0.8 arcsec) but a G=15.2 neighbour 2.1 arcsec away fits equally (rival cosine within 0.01, needs a 20 percent eclipse). Agree with the automatic hold; most likely the Gaia period error is underestimated (e=0.44, poor phase coverage).',
 'Depth falls from 19.0-19.5 ppt (s27, s67) to 16.1 ppt (s94), 15 percent, probably crowding in s94.',
 '', 'hold'),
('2052092058', 'not an eclipse',
 'P=1.5526 d: a 15-40 ppt wave 0.4 P wide whose shape and depth change between s29, s69 and s96 (minimum -19, -15, -39 ppt); no narrow dip with flat shoulders. Spot or ellipsoidal wave of a blended pair (a G=8.2 star 4.2 arcsec away is 6.4 times brighter). No images.',
 '', '', 'not an eclipse'),
('257800191', 'confirmed',
 'P=9.36965 d, 54 ppt, T14 4.0 h, 5 timed in 2 sectors (rms 0.14 min), fold S/N 333, secondary 3.7 ppt at phase 0.5015 (Gaia predicts 0.507+-0.011). dP +1.8 sigma, epoch +0.004 cycles from conjunction A. On the star in both imaged sectors (0.45-0.48 arcsec, S/N 32 and 73), no capable neighbour. The odd/even difference of -2.9 sigma is the s42/s43 depth difference (53.6 vs 55.5 ppt).',
 '', 'house register R043; Tarrants & Mendes 2023 (EB); TESS TCE at this period', 'confirmed'),
('113543347', 'probable',
 'Overturned: the automatic check failed only because a 278 ppt eclipse also dominates the unrelated-period controls. Real deep EB: P=13.54523 d, primary 278 ppt (T14 6.4 h) timed twice (s56, s83, 54 cycles apart) and secondary 83 ppt at phase 0.5963 timed 3 times, exactly where Gaia e and omega predict (0.597+-0.054). dP +1.1 sigma, epoch -0.002 cycles from conjunction A. On the star in both imaged sectors (0.25 and 0.37 arcsec, S/N about 300), no capable neighbour. Probable only because 2 primaries are timed; counting the 3 secondaries it has 5 timed eclipses in 2 sectors and would be confirmed.',
 'Automatic check missed a 278 ppt eclipse (control S/N contaminated by the eclipse itself).',
 'Kostov25-T2', 'no eclipse recovered'),
('302048865', 'not an eclipse',
 'Heartbeat star, not an eclipse: P=7.0271 d, a 3.3 ppt dip at conjunction A (epoch -0.0001 cycles; conjunction A is 8 deg of true anomaly before periastron for e=0.541, omega=98 deg) followed by a +2.1 ppt hump at phase 0.075; feature about 14 h wide, identical in s56 and s83. On the star in s56 (1.5 arcsec); s83 7.0+-1.0 arcsec. Agree with the automatic check.',
 'Heartbeat star with tidally excited oscillations: peak at 1.8511 c/d = 13.008 x orbital frequency in both sectors, amplitude 0.507+-0.020 ppt (s56) and 0.478+-0.016 ppt (s83), phase of maximum 0.083 and 0.068 (the same, 104 orbits apart); a weaker 12th harmonic 0.17 ppt, also phase-stable. Tmag 7.5, Gaia e=0.541+-0.009.',
 '', 'not an eclipse'),
('261235023', 'not an eclipse',
 'P=1.48172 d, 32 sectors: double wave with unequal minima (-20 to -38 ppt at phase 0, about -5 ppt at phase 0.5) whose depth and shape change from 2018 (s1, s8: -37 ppt) to later years (-17 to -24 ppt); wave-removed residual drifts by hundreds of minutes. Ellipsoidal plus migrating spots on a synchronised star, no eclipse. No images.',
 '', '', 'not an eclipse'),
('49705089', 'probable',
 'P=9.65787 d, 3.4 ppt flat-bottomed dip, T14 6.9 h, 7 timed in 3 sectors, fold S/N 16 (below 20). dP -0.2 sigma, epoch -0.12 cycles (3.0 sigma) from conjunction A (Gaia e and omega poorly known). Images: s33 on the star (2.3+-2.9 arcsec, S/N 6), s87 10.1+-1.6 arcsec at S/N 6 (neither on nor off); a G=13.0 star 13.8 arcsec away could make it with a 1 percent eclipse but matches the pattern worse (0.76 and 0.44 against 0.93 and 0.75). K1=8.5 km/s: transit of a companion near 0.1 solar masses. Agree with the automatic check.',
 '', 'ExoFOP TOI 4759.01 FP 9.6578504 d', 'probable'),
('259151170', 'probable',
 'Overturned: the automatic check failed only because the 278 ppt eclipse dominates the unrelated-period controls. Real deep eccentric EB: primary 278 ppt (T14 4.0 h) seen fully once (s58) and partly once (s86, starts mid-eclipse at a segment edge), secondary 47.3 ppt timed 5 times in s18, s58, s86 at phase 0.298, exactly where Gaia e=0.328 and omega=187 deg predict (0.297+-0.003). Refined P=17.32294 d (-0.2 sigma), epoch -0.002 cycles (-0.9 sigma) from conjunction A. No difference images, so probable at best; no Gaia neighbour can make the dip.',
 'The secondary-phase drift in the dossier (0.29811, 0.29791, 0.29775) is not real: the two-point primary line uses the partial s86 event, whose egress is 5 min early; with P=17.32294 d all 5 secondaries fit a line to about 1.5 min. The two residual dips at BTJD 2896.56-2896.70 are the ramp after the mid-sector gap.',
 'Tarrants & Mendes 2023 (EB, TOI-1567); ExoFOP TOI 1567.01 FP; TESS TCE at this period', 'no eclipse recovered'),
('33105156', 'no eclipse recovered',
 'Box S/N 7.5 against 5.8 at unrelated periods, no good timed event among 3 covered, fold shows no dip with shoulders. No images.',
 '', '', 'no eclipse recovered'),
('207145399', 'not an eclipse',
 'P=1.8508 d: one dip 0.45 P wide whose depth changes -21 ppt (s2, s3), -34 ppt (s29, s30), -21 ppt (s69), -24 ppt (s96, s97) and whose shoulders change shape: spot wave of a synchronised star. Contamination 0.76. No images.',
 '', '', 'not an eclipse'),
('138497670', 'wrong star or blend',
 'Overturned from no eclipse recovered: the 12 ppt, 4.3 h sinusoid in the fold is the W UMa star ASASSN-V J062507.57+325625.5 (also a Gaia DR4 eclipsing source, G=14.4) 53.6 arcsec away. Its period 0.36033 d times 23.5 is 8.46776 d, exactly the fold period 8.46777 d, so its 47 half-cycles line up. All 3 difference images put the missing light 54-59 arcsec from the target (S/N 7-14) with pattern match 0.98 to the rival and about -0.1 to the target.',
 'Alias of a neighbour: fold period = 23.5 x 0.36033 d.',
 '', 'no eclipse recovered'),
('251083502', 'probable',
 'P=12.31038 d, 37 ppt, T14 2.9 h, 3 timed primaries in 2 sectors (rms 0.4 min), fold S/N 133, secondary 2.4 ppt at phase 0.4895 timed once in each sector (Gaia predicts 0.440+-0.031, 1.6 sigma). dP +0.35 sigma, epoch -0.042 cycles (-2.4 sigma) from conjunction A. On the star in both imaged sectors (0.3 and 0.6 arcsec, S/N 58 and 12; rivals match 0.4). Probable only for the 3 timed primaries; with the 2 secondaries it has 5 timed eclipses. K1=11 km/s: low-mass companion.',
 '', 'ExoFOP CTOI 251083502.01', 'probable'),
('452710022', 'no eclipse recovered',
 'Box S/N 10.5 against 9.7 at unrelated periods. The 11 ppt features in s10 (cycle -110 and the residual dip at BTJD 1585.16) are a level step at the end of orbit 1 and the +200 ppt spike at the start of orbit 2, not eclipses. No images.',
 '', '', 'no eclipse recovered'),
('387373706', 'confirmed',
 'P=3.842168 d, 156 ppt (fold bottom 165 ppt), T14 3.3 h, 9 timed in 2 sectors (rms 0.7 min), fold S/N 429, secondary 20 ppt at phase 0.501 (Gaia 0.506+-0.025). dP -2.7 sigma, epoch +0.0001 cycles from conjunction A. On the star in both imaged sectors (0.8 and 1.5 arcsec, S/N 185 and 293), no capable neighbour.',
 '', 'Kostov25-T2; TESS TCE at this period', 'confirmed'),
('285396965', 'hold',
 'Real eclipse on this star: P=18.20823 d, 80 ppt (fold bottom 87 ppt), T14 4.0 h, 3 timed in 2 sectors (s26, s40), fold S/N 411, on the star in both imaged sectors (0.06 and 0.47 arcsec, S/N 163 and 98), Gaia G shows the same deficit (72 ppt in 3 core visits). dP +0.1 sigma, but the epoch is 0.045 cycles (0.82 d) before Gaia conjunction B at -7.5 sigma, and 0.19 cycles from conjunction A. Agree with the automatic hold.',
 'Eclipse 0.82 d (0.045 cycles, 7.5 sigma) before conjunction B of the Gaia SB2 orbit (e=0.623+-0.034, omega=342+-6 deg); no second eclipse seen (Gaia predicts the other conjunction 0.14 cycles later). Either the SB2 elements are off by more than their errors or omega has moved.',
 'Kostov25-T2; TESS TCE at this period', 'hold'),
('436953003', 'confirmed',
 'P=3.37422 d, flat-bottomed 19.5 ppt eclipse, T14 6.4 h (0.079 P), 12 timed in 2 sectors, fold S/N 221, 1.9 ppt ellipsoidal wave with a shallow 1.5 ppt secondary at phase 0.50. dP +1.6 sigma, epoch +0.027 cycles (1.5 sigma) from conjunction A. On the star in both imaged sectors (0.5 and 3.7 arcsec, S/N 47 and 51; rivals do not match). Gaia G repeats the deficit (16 ppt, 4 core visits).',
 'Timing chi2 68/10 comes from one event cut by a gap (cycle 5) and noisy flat-bottom fits; my bisector times scatter 1-7 min with no trend. The residual dip at BTJD 3252.90 is not real (ramp after a gap).',
 'Kostov25-T2; TESS TCE at this period', 'confirmed'),
('164026093', 'not an eclipse',
 'Heartbeat-like, not an eclipse: P=5.5580 d, a +6 ppt hump at phase -0.11 then a sharp 11 ppt dip at conjunction B (epoch +0.016 cycles), slow recovery; total width about 0.3 P; the shape is the same in s12, s39, s65 and s103 (6 years). For Gaia e=0.349, omega=242 deg, conjunction B is 28 deg of true anomaly after periastron and the hump is predicted 0.12 P before the dip, as seen. On the star in the 3 imaged sectors (1.0-4.3 arcsec). Agree with the automatic check.',
 'Heartbeat star: 17 ppt peak to peak, stable over 6 years, hump and dip placed as Gaia e=0.35 and omega=242 deg predict.',
 '', 'not an eclipse'),
('98791104', 'confirmed',
 'Overturned: my wave removal lost the eclipses. With a local baseline per event there are 12 primaries (6 in s54, 6 in s80) of 8.0+-0.2 ppt, T14 3.1 h, and 9 secondaries of 6.0+-0.2 ppt at phase 0.50, both sitting on the minima of a 22 ppt ellipsoidal wave; odd/even equal (8.4 and 7.7 ppt). Astra P=2.793729 d, timing rms 3.9 min; dP -1.7 sigma, epoch -0.008 cycles (-1.0 sigma) from conjunction A. On the star in both imaged sectors (2.3 and 1.4 arcsec, S/N 24 and 12), pattern match 0.98-0.99 against 0.75-0.76 for the best rival. Shortlist tag P2: on the orbit the two dips are seen as expected.',
 'Automatic check lost a real 8 ppt eclipse under a 22 ppt wave.',
 '', 'not an eclipse'),
('66666684', 'probable',
 'P=12.59853 d, 19 ppt, T14 only 1.5 h, 3 timed primaries in 2 sectors (rms 0.4 min), fold S/N 50. dP -3.0 sigma, epoch -0.004 cycles (-1.2 sigma) from conjunction A. On the star in both imaged sectors (0.4-0.5 arcsec, S/N 16 and 18), no capable neighbour. Probable only because 3 eclipses are timed. No secondary: nothing above 0.6 ppt at the Gaia-predicted phase 0.537, and the dip at phase 0.875 is noise (1.4+-0.6 ppt).',
 'Periastron-only eclipse: e=0.557, omega=85 deg puts conjunction A 5 deg from periastron, which explains the 1.5 h duration at a 12.6 d period and the missing secondary (near apastron).',
 'Schanche19 (SWASP J121850.69-000923.3, flagged EB, 0.1 arcsec)', 'probable'),
('279528230', 'probable',
 'P=6.68019 d, 6.0 ppt flat-bottomed dip, T14 5.2 h, 6 timed in 2 sectors, fold S/N 22. dP -0.4 sigma, epoch +0.084 cycles (2.3 sigma) from conjunction A. Images: s82 on the star (2.2+-0.9 arcsec, S/N 14), s55 8.0+-2.0 arcsec at S/N 8 (neither on nor off), so only 1 sector places it. K1=10.8 km/s: transit of a companion near 0.1 solar masses. Agree with the automatic check.',
 '', 'ExoFOP TOI 7320.01 PC 6.6802019 d', 'probable'),
]

B20 = [
('262817215', 'no eclipse recovered',
 'Box S/N 17 against 16 at unrelated periods; the scan period is 7.2 sigma from Gaia. The 30 ppt events and the two 11-12 ppt residual dips in s28 sit on the +60 ppt ramps at the end of each orbit (13.4 d apart, which mimics the 13.48 d orbit); other sectors show nothing. No images.',
 '', '', 'no eclipse recovered'),
('279283978', 'probable',
 'P=3.066432 d, 6.5 ppt primary (T14 3.3 h) timed 33 times in 8 sectors, secondary 3.1 ppt at phase 0.50, 3.3 ppt ellipsoidal wave, odd/even equal; fold S/N 45. dP +0.1 sigma, epoch -0.045 cycles (-1.1 sigma) from conjunction A. On the pixel in 3 imaged sectors, but a G=12.7 star 5.3 arcsec away (1.12 times the target flux) fits equally (rival cosine 0.95-0.96 against 0.96-0.98, target share down to 0.48): cannot tell which of the pair is eclipsing. Shortlist tag P2: two dips seen on the orbit. Agree with the automatic check.',
 '', '', 'probable'),
('423903685', 'probable',
 'P=4.093948 d, 17 ppt flat-bottomed eclipse, T14 4.6 h, 17 timed in 3 sectors, fold S/N 68. dP +3.46 sigma (just inside), epoch -0.052 cycles (-1.7 sigma) from conjunction A. Images: s56 and s82 on the star (2.0 and 1.1 arcsec, S/N 33 and 28) but the best rival matches as well (0.965 and 0.986 against 0.974 and 0.989); s83 is 15.3+-1.4 arcsec off at S/N 28 with a poor pattern match (0.73), which counts as off. K1=20 km/s: low-mass companion. Agree with the automatic check. The residual dip at BTJD 3545.99 is start-of-segment noise.',
 '', 'ExoFOP TOI 6143.01 FP 4.0938735 d; TESS TCE at this period', 'probable'),
('249765926', 'probable',
 'Overturned: my wave removal lost the eclipses. With a local baseline per event there are 11 primaries (1 in s54, 10 in s81) of 15-17 ppt, V-shaped, T14 1.5 h, and 14 secondaries (5 in s54, 9 in s81) of 11 ppt at phase 0.500, on a spot wave of 20-36 ppt; odd/even equal. Astra P=2.097252 d, rms 2.2 min; dP +0.6 sigma, epoch -0.076 cycles from conjunction A at -3.5 sigma (marginal). Only one imaged sector (s81, 1.9+-0.7 arcsec, S/N 16, rival 0.70 against 0.985), so probable at best. Shortlist tag P2: two dips on the orbit as expected.',
 'Gaia e=0.213+-0.077 predicts the secondary at phase 0.366+-0.048, but it is at 0.500: the orbit is circular and the Gaia eccentricity is spurious, which also explains the 3.5 sigma conjunction offset. Both eclipses are 1.46 times deeper in s54 than in s81 (22 vs 15 ppt, 14 vs 9.7 ppt): a dilution difference, not physics.',
 '', 'not an eclipse'),
('428067995', 'hold',
 'Certainly eclipsing on this star: P=5.40613 d, primary 112-114 ppt (T14 9.6 h), secondary 35-40 ppt at phase 0.498, 11 primaries and 11 secondaries in 3 sectors, on the star in all 3 imaged sectors (0.05-0.2 arcsec, S/N 140-600), no capable neighbour. Held only because the times are unstable: the mean period is 4.9 sigma below Gaia (5.40716+-0.00021) and the eclipses do not follow a line (see standout); epoch -0.017 cycles (-2.4 sigma) from conjunction A. Agree with the automatic hold; physically this is a confirmed eclipser with timing variations.',
 'Large eclipse timing variations, checked with my own bisector times: primary O-C +26.7+-0.3 min (s18), -18.4+-0.1 (s58), +12.5+-0.6 (s85) against the best line; secondaries move with them (+36.0, -13.6, +14.1 min). Mean period 5.40597 d between s18 and s58 and 5.40629 d between s58 and s85, local periods 5.40624, 5.40614, 5.40647 d: not a parabola, more like a cycle of several years with half-amplitude above 20 min (third body). The secondary also drifts against the primary by -7.7+-1.3 min over 5 years (apsidal motion), the primary lasts 7.05 h at half depth against 9.03 h for the secondary (eccentric, eclipses near the apsides), and the secondary is 11 percent shallower in s85 (35.5 vs 39.4-40.0 ppt) while the primary drops 3 percent. The 14 residual dips at phases 0.92 and 0.08 are the eclipse wings left by the shifting times, not extra events.',
 'Kostov25-T2; TESS TCE at this period', 'hold'),
('16422993', 'not an eclipse',
 'Heartbeat-like, not an eclipse: P=2.69995 d, a +6.3 ppt hump at phase -0.13, a sharp drop to -5.1 ppt at phase 0 and a +2.1 ppt hump at +0.15, flat for the other half of the orbit; 11.4 ppt peak to peak and identical to 0.3 ppt in s20, s60 and s73 (4 years), so not spots. dP +1.4 sigma. On the star in s20 and s73 (3.8 and 2.7 arcsec), 8.8+-1.1 arcsec in s60; a G=11.6 star 6.6 arcsec away could carry it. Agree with the automatic check.',
 'Heartbeat shape at odds with the Gaia orbit: the dip is at conjunction A (-0.013+-0.046 cycles), which for Gaia e=0.238+-0.109, omega=299+-25 deg lies at true anomaly 151 deg, near apastron, while a heartbeat dip belongs near periastron. The shape (large hump before, small hump after) is what omega near 240 deg at conjunction B would give. Gaia omega or the conjunction labelling looks wrong for this star.',
 'TESS TCE at this period; IJspeert24 lists the same period (2.69765 d) under the neighbour TIC 16422992 at 6.6 arcsec', 'not an eclipse'),
('327606752', 'not an eclipse',
 'No eclipse at the 17.68 d orbit. The light curve is a spot wave of +-10 to +-25 ppt with a period near 7.7 d (minima at BTJD 1797.9, 1805.2, 1813.2; 2885.9, 2893.6, 2901.5, 2909.5); the wide dips and the three residual dips in s18 are that wave. Epoch 0.19 cycles from conjunction A. No images.',
 'Rotation period about 7.7 d on a 17.68 d, e=0.50 orbit (pseudo-synchronous rotation would be 6.2 d).',
 '', 'not an eclipse'),
('170263283', 'not an eclipse',
 'P=1.39955 d: smooth double wave, maxima +3.6 and +4.6 ppt, minima -6.7 and -2.1 ppt, the same in s7, s34, s61, s88 and s99 (6 years); nothing narrow left after removing it. Ellipsoidal variable (K1=68 km/s), no eclipse. No images.',
 '', '', 'not an eclipse'),
('258976854', 'probable',
 'Overturned from no eclipse recovered: a real EB with few primaries. A clean V-shaped 37 ppt, 4 h eclipse in s57 (BTJD 2867.702) and a second of the same depth cut by the end of the first s17 orbit (minimum near BTJD 1774.13, recovers before the gap), 66 cycles apart: P=16.56927 d, -0.4 sigma from Gaia; epoch -0.025 cycles (-2.3 sigma) from conjunction A. On that period a 1.28+-0.17 ppt secondary at phase 0.603 appears in all 6 covered cycles in s17, s57 and s84 (0.8-2.0 ppt each), near the Gaia prediction 0.560+-0.023. s84 misses both primaries (before the sector and in the gap). No difference images, so probable at best; no Gaia neighbour within 40 arcsec can make it.',
 'Eclipsing binary recovered where the screen had no ephemeris: 2 primaries of 37 ppt plus 6 secondaries of 1.3 ppt at phase 0.603; K1=18.8 km/s, so a small cool companion.',
 '', 'no eclipse recovered'),
('334597048', 'not an eclipse',
 'P=6.1518 d: an orbit-locked wave (hump +6 to +10 ppt at phase -0.13, minimum -6 to -7 ppt at phase +0.03, second hump +4 to +8 ppt) with the same phases in s11, s38 and s99-s102 (7 years) but changing amplitude; dip about 0.1 P wide with no flat shoulders. Eccentric ellipsoidal (heartbeat-like, e=0.11) wave, not an eclipse. On the star in 3 imaged sectors (1.5-2.8 arcsec). The step features in s100 and s102 are instrumental.',
 '', '', 'not an eclipse'),
('92452368', 'no eclipse recovered',
 'Nothing repeats at the orbit. The deep points are one cluster in s1 (BTJD 1342.5-1344.5) where 2-hour means jump between +12 and -112 ppt: erratic, instrumental, not an eclipse profile; no dip at the predicted time in s28, s68 or s95. No images. The earlier register entry C54 (plausible) rests on the same s1 cluster.',
 '', 'house register C54 (plausible signal)', 'no eclipse recovered'),
('283879982', 'no eclipse recovered',
 'The 224 and 108 ppt dips are multi-day ramps at the start and end of segments (s8, s34, s35, s61; down to -950 ppt at the s61 segment ends), sawtooth in the fold; no event repeats (0 good of 3). Contamination 0.90 from a G=10.1 semiregular variable 57 arcsec away. Scan period is 90 sigma from Gaia. No images.',
 '', '', 'no eclipse recovered'),
('116916731', 'not an eclipse',
 'P=4.586 d: a +7 to +10 ppt hump at phase -0.12 followed by a -5 to -11 ppt dip at phase +0.04, repeated in s80, s91 and s92; wide and continuous. Heartbeat-like: for Gaia e=0.200, omega=179 deg the hump falls at periastron and the dip at conjunction B 0.19 P later, close to what is seen (0.16 P). Images disagree (4.5, 9.8 and 64 arcsec). Agree with the automatic check.',
 'Heartbeat-like wave whose hump-to-dip spacing matches Gaia e=0.20 and omega=179 deg.',
 '', 'not an eclipse'),
('229676015', 'not an eclipse',
 'P=1.22940 d, 42 sectors: a smooth, nearly pure double sine of +-12.5 ppt (maxima +13.1 and +13.5, minima -11.6 and -12.0 ppt), unchanged from s14 to s86 (7 years); no narrow dip. Ellipsoidal variable. The negative trapezoid depth in the dossier is the 3-harmonic wave model overshooting. No images. Shortlist tag P2.',
 'The two TCEs at 0.2925 d are a pulsation: the residuals fold to 4 sine cycles per 0.29249 d, so the period is 0.0731 d (13.68 cycles per day), amplitude 0.27 ppt: a delta Scuti pulsator in an ellipsoidal binary.',
 '', 'not an eclipse'),
('419419173', 'no eclipse recovered',
 'Box S/N 7.6 against 6.9 at unrelated periods, one marginal event of 2 ppt, no dip with shoulders. No images.',
 '', '', 'no eclipse recovered'),
('395270100', 'not an eclipse',
 'P=7.5608 d: a smooth double wave of +-20 ppt (maxima +19, minima -22.7 at phase 0 and -14 at phase 0.5), the same in all 7 sectors from s16 to s84 (5 years); no narrow eclipse on it. Ellipsoidal variable with a large primary (K1=81 km/s). My detrended fold shrank the wave to +-7 to 11 ppt. On the star in 3 imaged sectors (1.3-3.7 arcsec). Shortlist tag P2. Agree with the automatic check.',
 '', '', 'not an eclipse'),
('359321688', 'probable',
 'Overturned: under the 11.7 h wide, +-2 ppt double wave there is a narrow dip of 2.5-3.3 ppt lasting about 1.8 h at the same phase in s40, s41, s54 and s81 (and weakly in s14): 31 events, box depth 1.7+-0.2 ppt with a local baseline. This is TOI 5269.01 (3 ppt, about 2 h). P=2.73407 d is 3.5 sigma below Gaia (borderline), epoch +0.02 cycles (0.7 sigma) from conjunction B. On the star in the 3 imaged sectors (3.0-5.0 arcsec, S/N 6-21), though the images were made for the wide dip. Shallow and under 20 sigma, so probable.',
 'The dip is at conjunction B, when the star Gaia measures is in front, and there is nothing at the other conjunction (0.08+-0.21 ppt), 14 sigma away in phase. For an SB1 with a faint companion (K1=29.7 km/s, about 0.2 solar masses) that is the occultation of the companion without a visible transit: the pattern of a hot compact companion (EL CVn or KOI-74 type), with an ellipsoidal wave of +-2 ppt. Worth a closer look.',
 'ExoFOP TOI 5269.01 PC 2.7340756 d; TESS TCE at this period', 'not an eclipse'),
('25119968', 'no eclipse recovered',
 'Box S/N 11.7 against 11.3 at unrelated periods. The 13-18 ppt dips are troughs of a +-8 ppt wave with a period near 1.5 d (maxima 36 h apart around each event); one of the two covered cycles is absent in both s6 and s33, timing scatter 77 min, epoch 0.19 cycles from conjunction A. One imaged sector on the star.',
 '', '', 'no eclipse recovered'),
('268374531', 'probable',
 'P=17.08381 d, 122 ppt (fold bottom 124 ppt), T14 5.2 h, 3 timed primaries in 2 sectors (rms 2.6 min), fold S/N 184. dP -1.1 sigma, epoch -0.003 cycles from conjunction A. On the star in both imaged sectors (0.9 and 0.7 arcsec, S/N 158 and 113; rivals 0.44-0.51). Probable only because 3 eclipses are timed. The secondary in the dossier and in Astra fit is wrong (see standout).',
 'The 40 ppt secondary at phase 0.4627 belongs to a neighbour: the 17 residual dips are one train of 40 ppt, 3.7 h eclipses every 2.32 d (BTJD 3666.50, 3668.82, 3671.15, 3673.47, 3675.79, 3680.42, 3682.74, 3685.07, 3687.39; also in s33), matching IJspeert24 TIC 268374499 (P=2.319 d, 51 arcsec, G=12.0), and the event at 3682.74 is the one taken as the secondary. A better candidate for the true secondary is a single flat-bottomed 14 ppt dip lasting about 7 h centred at BTJD 3683.97, phase 0.534, where Gaia e=0.331, omega=83 deg predicts 0.528+-0.018; s33 could not see it (gap and sector end).',
 '', 'probable'),
('73270032', 'no eclipse recovered',
 'Nothing repeats: no dip at the predicted time in s26 or s53 (amplitudes 0.11 and 0.06). The single 15 ppt event in s80 and the two 6 ppt residual dips sit on +30 to +40 ppt scattered-light bumps at BTJD 3489-3491 and 3503-3505. Epoch 0.11 cycles from conjunction A. No images.',
 '', '', 'no eclipse recovered'),
]

for name, rows, n in (('batch19.csv', B19, 20), ('batch20.csv', B20, 20)):
    assert len(rows) == n and len({r[0] for r in rows}) == n
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['tic', 'verdict', 'reason', 'standout', 'prior', 'auto_verdict'])
        for r in rows:
            assert r[1] in ALLOWED and r[5] in ALLOWED, r[0]
            assert all('\n' not in x for x in r)
            w.writerow(r)

# verify against the dossiers
for b, name in ((19, 'batch19.csv'), (20, 'batch20.csv')):
    txt = open('/home/user/work/out/dossiers/batch%d.txt' % b).read()
    blocks = re.split(r'(?m)^=== TIC ', txt)[1:]
    auto = {}
    for blk in blocks:
        tic = blk.split()[0]
        m = re.search(r'AUTOMATIC CHECK \(my rules, for you to confirm or overturn\): ([^|]+)\|', blk)
        auto[tic] = m.group(1).strip()
    rows = list(csv.DictReader(open(os.path.join(OUT, name), encoding='utf-8')))
    assert [r['tic'] for r in rows] == list(auto), (name, 'order or membership differs')
    bad = [(r['tic'], r['auto_verdict'], auto[r['tic']]) for r in rows if r['auto_verdict'] != auto[r['tic']]]
    print(name, 'rows', len(rows), 'auto mismatches', bad)
    from collections import Counter
    print('  verdicts', dict(Counter(r['verdict'] for r in rows)))
    print('  overturned', [(r['tic'], r['auto_verdict'], '->', r['verdict']) for r in rows if r['verdict'] != r['auto_verdict']])

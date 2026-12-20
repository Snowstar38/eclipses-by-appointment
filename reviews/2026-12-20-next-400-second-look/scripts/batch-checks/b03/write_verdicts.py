import csv, re
ALLOWED={'confirmed','probable','wrong star or blend','alias or wrong period','not an eclipse','no eclipse recovered','hold'}
V={
# ---------------- batch 03
'410382058':('probable',"P=13.98893 d, 3.8 ppt, T14 2.0 h; 6 timed eclipses (each 4.6-6.5 sigma) in s19/s59/s86 plus two weaker in s73; box S/N 12 (controls max 8), fold S/N 14 so short of 20; on star in s59 (S/N 8.2) and s86 (5.3); dP +0.46 sigma, epoch +0.0024 cycles from Gaia conjunction B (z 0.4). Overturned 'no eclipse recovered': the events repeat at the predicted conjunction with constant depth 4.4-5.0 ppt in three sectors.",
  "Eclipse falls at conjunction B (Gaia primary in front), the periastron-side conjunction of an e=0.25 orbit. A 1.4 ppt dip at phase 0.352, where Gaia predicts the other conjunction (0.347+-0.015), is S/N 3.6 only and rests on one s73 event beside a gap: not established.",
  ''),
'82586655':('not an eclipse',"P=5.0931 d: a 2.5-3.4 ppt dip about 10 h wide (0.08 P) followed at once by a +1.2 to +2.7 ppt hump, the same in all five sectors (s37,63,64,90,100); a tidal heartbeat model with Gaia e=0.29, omega=129 deg gives this dip-then-hump at the observed phases. Timing wanders +-40 min (broad dip), images disagree (on star s37, 15 arcsec off s90, 29 arcsec off s64, all S/N 7-9, aperture depth only 1.4-2.1 ppt). Overturned 'probable': heartbeat-like, no eclipse ingress/egress.",
  "Heartbeat-like: dip 3 ppt then hump 2 ppt, hump/dip about 0.6, dip +0.02 to +0.05 cycles from conjunction A just before periastron as the Gaia e and omega predict.",
  ''),
'61284561':('probable',"P=11.75080 d, 23.3 ppt, 5 primaries in 3 sectors, fold S/N 88; secondary 13.5 ppt at phase 0.6432 (Gaia predicts 0.657+-0.036); dP -0.92 sigma, epoch +0.0019 cycles from conjunction A; on star in 3 sectors (0.1-0.9 arcsec) but a G=13.7 neighbour 3.5 arcsec away (flux 0.25, needs 12% deep) fits the missing light as well (cosine 0.966-0.980 vs 0.990-0.993), so capped at probable. The period, epoch and eccentric secondary phase all match the target's own SB1 orbit, which favours the target.",
  "Eccentric: secondary at 0.6432, stable to 0.0004 over s45/46/72 (e cos omega = +0.225, Gaia +0.25).",
  'Kostov25-T2 (also lists TIC 842413751 at 3.5 arcsec)'),
'6551377':('confirmed',"P=19.64617 d, 43-46 ppt, 5 primaries in 4 sectors, fold S/N 87; secondary 27-32 ppt at phase 0.4731 (Gaia 0.453+-0.029); dP -0.35 sigma, epoch -0.022 cycles from conjunction A (z -1.3); on star in 3 sectors (0.5-0.7 arcsec, S/N 28-57), no capable neighbour.",
  "Odd/even 6 sigma is one event: the first s43 primary is 51 ppt against 40-43 for the rest, and the s43 secondary is deeper too (32 vs 27-30): a flux-scale change of that orbit segment, not physics. The two extra TCEs (10.35 and 9.29 d) are the primary-secondary gaps (0.527 P and 0.473 P).",
  'Kostov25-T2; TESS TCE at this period'),
'23003802':('confirmed',"P=14.60542 d, 116 ppt, 9-10 primaries in 5 sectors, fold S/N 144; secondary 12-14 ppt at phase 0.450 (Gaia 0.445+-0.019); dP +1.07 sigma, epoch -0.0036 cycles from conjunction A; on star in 3 sectors (0.7-2.0 arcsec, S/N 80-175), no capable neighbour fits.",
  "The two listed extra dips in s80 (BTJD 3493.63 and 3486.41) are a flux step and a spike beside a gap, not eclipses.",
  'Kostov25-T2'),
'366755319':('probable',"P=14.74062 d, 7.9 ppt, T14 3.3 h; 4 timed eclipses in 2 sectors (s23, s91), fold S/N 20; dP +0.69 sigma, epoch +0.046 cycles from conjunction A (error 0.043, z 1.1); only one registered image (s91, 0.2 arcsec, S/N 6.0) so short of two imaged sectors; field empty (1 Gaia source within 60 arcsec).",
  "TOI-3900.01 (planet candidate) is on a star with a Gaia SB1 orbit of K1=22.8 km/s at the transit period: the companion is stellar (about 0.25-0.3 Msun for a solar-mass primary). ExoFOP period 14.78027 d is 0.04 d off the 125-cycle TESS period 14.74062 d.",
  'ExoFOP TOI 3900.01 PC (14.7803 d); TESS TCE at this period'),
'48477974':('confirmed',"P=11.57175 d, 3.5 ppt flat-bottomed, half-depth width 9.25 h; 7 timed eclipses in 5 sectors, fold S/N 60-72; dP -0.65 sigma, epoch -0.007 cycles from conjunction A (z -1.0); on star in s62 (0.4 arcsec, S/N 21.5) and s35 (7.0+-3.4 arcsec, S/N 9.5). Overturned 'probable': the s99 image that reads 14.6 arcsec off is corrupted (21 pixels beyond 5 sigma away from the star, large negative regions, a much brighter star at the stamp edge, pattern match only 0.30) and no capable star lies within 35 arcsec.",
  "K1=9.3 km/s with a 10 h flat transit: a low-mass companion (about 0.1 Msun) crossing an evolved star (R about 2.6 Rsun). Timing chi2 120/5 in the dossier is not real: bisector timing gives rms 4.1 min.",
  'ExoFOP CTOI 48477974.01; TESS TCE at this period'),
'272893982':('not an eclipse',"P=1.8912 d: smooth wave, minimum -5 to -6 ppt about 0.3 P wide, maxima +2 to +3 ppt, identical in all 8 sectors; no narrow feature at any phase after removing the wave; no difference images. Continuous orbital modulation (spots or reflection/ellipsoidal).",
  "The 12.7 ppt 'extra dip' at BTJD 3360.43 (s75) is an instrumental flux step, not a dip.",
  ''),
'83286677':('confirmed',"P=18.16350 d, 15.1 ppt, T14 2.4 h; 5 timed eclipses in 4 sectors, fold S/N 41; dP +1.19 sigma, epoch +0.013 cycles from conjunction A (z 1.6); on star in 3 sectors (0.6-1.9 arcsec, S/N 9-15), rivals do not fit (cosine < 0.3). No secondary at the Gaia-predicted 0.437.",
  '',
  ''),
'64577077':('no eclipse recovered',"Box S/N 11 equals the unrelated-period controls (11); the single 'event' (s87) sits on a scattered-light ramp reaching +17%; nothing repeats in s7/s34/s87 at either Gaia conjunction (6 covered cycles each); no images.",
  '',
  ''),
'1989681813':('confirmed',"P=9.084804+-0.000046 d from 4 primaries in s94 and s104 (rms 0.1 min); primary 66-68 ppt, secondary 30 ppt flat-bottomed at phase 0.5185 (Gaia 0.515+-0.006); dP +1.1 sigma, epoch -0.0017 cycles from conjunction A (z -0.65); on star in both imaged sectors (2.7 and 2.2 arcsec, S/N 193-270), no capable neighbour. Overturned 'hold': the 29-sigma period mismatch came from s27 and s67, which are unusable (point-to-point scatter 40-55 ppt, flux range 0.1-2.1); restricted to the two clean sectors everything agrees.",
  "Total (flat-bottomed) secondary 30 ppt lasting 8.6 h: the companion gives 3% of the light. The two TCEs (13.45, 13.76 d) are primary-to-next-secondary spacings (1.48 P, 1.51 P). Second orbit of s94 has both eclipses 27% shallower (49.6 and 21.4 ppt): flux-scale change of that segment.",
  'house register R064 (Plausible); Kostov25-T2; TESS TCEs at 1.5 P'),
'437740083':('confirmed',"P=5.602033 d, 6.2 ppt, T14 2.4 h; 11 timed eclipses in 3 sectors, fold S/N 44, timing rms 2.1 min; dP -0.15 sigma, epoch +0.022 cycles from conjunction A (z 1.4); on star in s57 and s84 (0.6-0.8 arcsec, S/N 18-20), rivals do not fit.",
  "K1=8.9 km/s: companion of about 0.08 Msun (hydrogen-burning limit) for a solar-mass primary, radius ratio 0.08. No secondary above 0.5 ppt (the fold hint at 0.549 is not seen event by event).",
  'TOI-6242.01 (ExoFOP FP, 5.60203 d); Tarrants & Mendes 2023 (EN); TESS TCE at this period'),
'346262433':('probable',"Own refit after a short high-pass: P=7.848801+-0.000023 d, 12-14 ppt, T14 3.3 h; 6 timed primaries in 4 sectors (s40, s53, s54, s80), fold S/N 26; secondary 7-9 ppt at phase 0.50; dP -0.45 sigma, epoch -0.028 cycles from conjunction A (z -0.95); on star in 3 sectors (1.5-3.1 arcsec) but a G=16.9 neighbour only 1.4 arcsec away (needs 79% deep) fits as well (cosine 0.985 vs 0.988), so capped at probable. Overturned 'no eclipse recovered': s53/s54 carry 30-80 ppt systematics that defeated the box search; the eclipses are plain in s80.",
  '',
  'Kostov25-T2'),
'270515566':('confirmed',"P=10.050957 d, 9.2 ppt flat-bottomed, 19 timed eclipses in 9 sectors, fold S/N 195; dP +0.05 sigma, epoch -0.016 cycles from conjunction A (z -0.9); on star in s40 (0.3 arcsec, S/N 26) and s26 (0.6 arcsec, S/N 13). Overturned 'probable': the s79 image that reads 10.75 arcsec off is a pointing dipole (+25 beside -12 sigma at the star, +-10 to 17 sigma residuals elsewhere), and the nearest capable star is 55 arcsec away.",
  "K1=10.3 km/s EBLM (WASP flagged it EBLM). Bisector timing rms 2.3 min: the dossier's timing chi2 68/17 is not a real variation.",
  'TOI-2159.01 (ExoFOP APC, 10.05096 d); Tarrants & Mendes 2023 (EB); Schanche19 WASP EBLM (1SWASP J173748.98+471348.7); TESS TCE at this period'),
'238737351':('confirmed',"P=9.904245 d, 33.8 ppt, 6 timed eclipses in 3 sectors, fold S/N 186, timing rms 1.5 min; secondary 1.8-2.0 ppt at phase 0.5025 (Gaia 0.480+-0.032); dP -1.52 sigma, epoch -0.007 cycles from conjunction A; on star in 3 sectors (1.5-1.8 arcsec, S/N 31-72), rival cosine <= 0.55.",
  '',
  'none on the star; IJspeert24 lists P=9.896 d on TIC 238737362, 63.7 arcsec away (most likely this eclipse in the neighbour aperture)'),
'187270044':('confirmed',"P=1.3247733 d, 190-209 ppt V-shaped, 49 timed eclipses in 3 sectors, fold S/N 157 (Astra 651); secondary 45-49 ppt at phase 0.500; dP +0.47 sigma, epoch -0.006 cycles from conjunction A; on star in 3 sectors (0.1-0.3 arcsec, S/N 136-474), no capable neighbour.",
  "Out-of-eclipse wave of 15 ppt half range (ellipsoidal cos2 -8 ppt plus an asymmetry sin1 +10 ppt) that changes between sectors; the ten 'extra dips' at phase 0.07/0.93 in s92 are the wave differing from the all-sector model, not dips.",
  'Kostov25-T2; TESS TCE at this period (and at P/2 for the secondary)'),
'67300566':('probable',"Own refit after a 0.5-d high-pass: P=4.4234447+-0.0000047 d, 10 ppt, about 1.3 h; 15 timed eclipses in 4 sectors, box S/N 46 against 8 for unrelated periods, timing rms 3.7 min; dP -1.4 sigma, epoch +0.017 cycles from conjunction A (z 2.1); no secondary (< 1 ppt). No difference images and a G=12.8 neighbour 18.4 arcsec away (flux 0.47, needs 3% deep), so probable at best. Overturned 'no eclipse recovered': the dossier search locked on P=4.4293 d (spikes in s19/s73); its 'other dip at 0.53' was this eclipse.",
  '',
  'house register R274 (Probable, known prior system); TOI-3756.01 (ExoFOP APC, 4.42367 d); Tarrants & Mendes 2023 (EB); TESS TCE at this period and at 3P; IJspeert24 lists 3P=13.2657 d on TIC 67300564 18.4 arcsec away'),
'428598158':('confirmed',"P=3.630275 d, 22 ppt, 13 timed eclipses in 3 sectors, fold S/N 110, timing rms 2.1 min; dP +0.88 sigma, epoch -0.0007 cycles from conjunction A; on star in 3 sectors (0.7-1.2 arcsec, S/N 23-51), no capable neighbour.",
  '',
  ''),
'72556406':('confirmed',"P=5.563067 d, 3.3 ppt flat-bottomed, T14 5.2 h; 12 timed eclipses in 3 sectors, fold S/N 42-53; dP -0.63 sigma, epoch -0.010 cycles from conjunction A; on star in 3 sectors (0.7-1.6 arcsec, S/N 8-11), rival cosine <= 0.65.",
  "K1=8.5 km/s: companion of about 0.08 Msun (TOI-2521, SIMBAD lists a low-mass companion).",
  'TOI-2521.01 (ExoFOP APC, 5.56309 d); Tarrants & Mendes 2023; SIMBAD TOI-2521 SB* with low-mass companion B; TESS TCE at this period'),
'304162972':('confirmed',"P=14.54516 d, 9-10 ppt V-shaped, T14 9.6 h; 9 timed eclipses in 6 sectors, fold S/N 35-42; dP -0.82 sigma, epoch -0.025 cycles from conjunction B (z -1.9); on star in 3 sectors (1.4-3.7 arcsec, S/N 6-20). Crowded (339 Gaia sources in 60 arcsec): the rivals that match as well (cosine within 0.02) are stars 5-6 arcsec away too faint to make the dip; the nearest capable star (7.7 arcsec, needs 60% deep) matches worse than 0.89. Gaia G photometry of the resolved star shows the dip (3 in-eclipse visits, median 8.5 ppt).",
  "Eclipse at conjunction B, the periastron side of an e=0.25 orbit (separation 0.75 a against 1.24 a at the other conjunction): the companion is what is hidden. Timing rms 20-33 min is noise on a shallow 10 h V.",
  'Chopard-unconfirmed (best single event)'),
# ---------------- batch 04
'71213745':('confirmed',"P=13.484843 d, 13.8 ppt, 13 timed eclipses in 8 sectors, fold S/N 75, timing rms 3.0 min; secondary 2.4 ppt at phase 0.4762 (Gaia 0.476+-0.014); dP +0.26 sigma, epoch -0.010 cycles from conjunction A; on star in 3 sectors (0.5-1.3 arcsec, S/N 10-19), no capable neighbour.",
  "Secondary phase 0.4762 gives e cos omega = -0.037, exactly Gaia's (e=0.040, omega=160 deg: -0.038).",
  'TESS TCE at this period'),
'416107403':('confirmed',"P=14.300583 d, 32 ppt, 4 timed eclipses in 3 sectors, fold S/N 143, timing rms 1.1 min; dP +0.05 sigma, epoch +0.005 cycles from conjunction A; on star in 3 sectors (0.1-0.6 arcsec, S/N 38-60), rival cosine <= 0.26. No secondary at the Gaia-predicted 0.589 (e=0.275: that conjunction is 1.6 times farther apart).",
  '',
  ''),
'348804216':('confirmed',"P=7.17673 d, 16-19 ppt, 7-8 timed eclipses in 3 sectors, fold S/N 126-172; secondary 4.9 ppt at phase 0.500; dP +0.73 sigma, epoch +0.029 cycles from conjunction A (z 0.6); on star in s61 (2.5 arcsec, S/N 47) and s34 (2.1 arcsec, S/N 26), rival cosine <= 0.49. Overturned 'probable': the s88 image that reads 16 arcsec off has +-8 to 13 sigma structure across the whole stamp and its peak is not the global maximum; Gaia G photometry of the resolved star shows the eclipse on the target (6 in-eclipse visits, median deficit 25 ppt).",
  "Dossier values of timing chi2 280/5 and the 27% shallower s88 event are measurement artefacts: with a local baseline s88 is 15.7-16.5 ppt against 16.3-19.8 elsewhere.",
  'Kostov25-T2 (also lists TIC 348804203 and 348804235 at 19 and 29 arcsec); TESS TCE at this period'),
'22685537':('confirmed',"P=4.0502108 d, 103 ppt, 14 timed eclipses in 3 sectors, fold S/N 940, timing rms 0.4 min; secondary 22 ppt at phase 0.5001 (Gaia 0.505+-0.007); dP -1.66 sigma, epoch -0.003 cycles from conjunction A; on star in 3 sectors (0.1 arcsec, S/N 280-330); the 3.4-arcsec rival is too faint to make the dip.",
  '',
  'Schanche19 WASP EB, SB1 (1SWASP J081742.71+464817.6); TESS TCE at this period'),
'156678143':('confirmed',"P=7.258553 d, 3.3-4.5 ppt, T14 4.0 h; 5 timed eclipses in 3 sectors, fold S/N 23, timing rms 2.0 min; dP +1.17 sigma, epoch +0.006 cycles from conjunction B (z 1.1); on star in s59 and s86 (1.6-2.2 arcsec, S/N 6.4 and 14.1), rival cosine <= 0.73. Both parities observed (cycle -152 is even), so the 2P TCEs are a sampling effect.",
  "Eclipse only at conjunction B (Gaia primary in front): the companion is hidden near periastron (separation 0.79 a); at conjunction A (1.11 a, predicted phase 0.36) nothing above 0.5 ppt. TOI-7519.01 is this occultation.",
  'TOI-7519.01 (ExoFOP FP, 7.25858 d); TESS TCE at 2P'),
'350341103':('confirmed',"P=11.482565 d, 42.5 ppt flat-bottomed, 6 timed eclipses in 3 sectors, fold S/N 193, timing rms 0.8 min; secondary 2.4-2.8 ppt at phase 0.500; dP -1.98 sigma, epoch +0.014 cycles from conjunction A; on star in 3 sectors (0.3-0.5 arcsec, S/N 31-85), no capable neighbour.",
  '',
  'Kostov25-T2; TESS TCE at this period'),
'221780148':('confirmed',"P=7.636235 d, 131-142 ppt, 14 timed eclipses in 6 sectors, fold S/N 720, timing rms 1.2 min; secondary 13-15 ppt at phase 0.500; dP -0.07 sigma, epoch +0.005 cycles from conjunction A; on star in 3 sectors (1.0-4.3 arcsec, S/N 226-356), rival cosine <= 0.42.",
  "The 19-sigma odd/even difference (alternating 153/127/152 ppt in s93, 141/120/150/125 in s103) is not physical: the QLP flux carries additive ramps of +-15% and the fractional depth follows the local level (depth times local level is constant at 144-145 in s93, 147 in s66). Listed extra dips near the eclipses are those ramps.",
  'Kostov25-T2 (also lists TIC 221808038 at 25 arcsec); ASAS-SN variable (3.1 arcsec, type VAR)'),
'254290737':('confirmed',"P=10.521499 d, 71 ppt, 6 timed eclipses in 3 sectors, fold S/N 640, timing rms 0.8 min; secondary 46-50 ppt at phase 0.4802 (Gaia 0.453+-0.018, 1.5 sigma); dP -1.04 sigma, epoch -0.024 cycles from conjunction A (z -1.8); on star in 3 sectors (0.2-0.5 arcsec), no capable neighbour.",
  "s96 depths are 15% lower for both primary (61 vs 71-74 ppt) and secondary (41.5 vs 49.5) while the pixel-aperture depth is unchanged (71.3 ppt): a QLP flux-scale difference in s96, not physics. TCEs at 15.99 and 5.09 d are eclipse spacings (1.52 P, 0.484 P).",
  'Kostov25-T2; IJspeert24 lists P=10.557 d on TIC 254290742 84.9 arcsec away; TESS TCEs at 1.52 P and 0.48 P'),
'2211590':('probable',"P=3.092313 d: after removing the orbital wave sector by sector a narrow dip of 8.5 ppt, about 3 h wide, sits at phase 0 in all three sectors (s13, s27, s92), S/N 13-16 against <= 1 ppt at control phases; epoch -0.004 cycles from conjunction A (z -0.1), dP -1.1 sigma (Astra); on star in s27 and s92 (0.3-0.7 arcsec, S/N 12). Fold S/N below 20 and single events only 2-5 sigma, so probable. Overturned 'not an eclipse': the wave-removed measurement in the dossier lost the dip (its trapezoid ran to the 0.25 P cap).",
  "Stable double wave 2019-2025 (cos2 -15 to -19 ppt, cos1 -10 to -14 ppt; minima -35 to -40 ppt at phase 0 and -7 at 0.5): a strongly distorted star with a grazing eclipse at the deeper minimum.",
  ''),
'313129919':('confirmed',"P=13.959076 d, 10.3 ppt flat-bottomed, half-depth width 6.3 h; 5 timed eclipses in 3 sectors, fold S/N 157, bisector timing rms 0.5 min; dP -1.60 sigma, epoch -0.004 cycles from conjunction A; on star in 3 sectors (0.5-1.4 arcsec, S/N 26-39), rival cosine <= 0.44.",
  "K1=14.5 km/s: M-dwarf companion (about 0.18 Msun, 0.2 Rsun) of a 2-Rsun star. Possible 0.9+-0.13 ppt secondary at phase 0.541 where Gaia predicts 0.543+-0.018, but only two events, both in s19 (1.24+-0.23 and 0.66+-0.16 ppt).",
  'TESS TCE at this period'),
'330799746':('confirmed',"P=5.511492 d, 3.2 ppt flat-bottomed, T14 4.6 h; 10 timed eclipses in 3 sectors, fold S/N 43, timing rms 3.1 min; dP +1.16 sigma, epoch -0.076 cycles from conjunction A (error 0.044, z -1.7); on star in s49 and s76 (1.5-2.0 arcsec, S/N 5.1 and 8.4), no capable neighbour.",
  "K1=5.2 km/s (Gaia e=0.20+-0.13): the transiting companion is about 0.045-0.05 Msun for a solar-mass primary, a brown-dwarf candidate (TOI-1818.01).",
  'TOI-1818.01 (ExoFOP PC, 5.51151 d); Kostov25-T2; TESS TCE at this period'),
'93954467':('not an eclipse',"P=4.55996 d: dip of 9-11 ppt, 12-15 h wide (0.11-0.13 P), followed directly by a +6 to +8.5 ppt hump, in all four sectors, plus a 1.4 ppt dip at phase 0.20; this is the tidal heartbeat shape expected from the Gaia orbit (e=0.60, omega=328 deg): minimum at conjunction B just before periastron (observed -0.018 cycles, z -1.7), maximum just after, weak second minimum at conjunction A (Gaia 0.177+-0.027). On star in 3 sectors. Overturned 'confirmed': brightening/dip is 0.6-0.9 and there is no flat shoulder.",
  "Heartbeat star, 14 ppt peak to peak. A pure tidal model with Gaia's e=0.60 gives too shallow a dip (-2.4 ppt against -5.6 in the fold); e near 0.40 fits far better (chi2 452 against 1867), so either Gaia's e is high or a grazing eclipse adds to the dip.",
  ''),
'371106409':('confirmed',"P=8.160135 d, 24 ppt V-shaped, T14 2.4 h; 8 timed eclipses in 3 sectors, fold S/N 23-30, timing rms 4.1 min; dP -0.32 sigma, epoch -0.012 cycles from conjunction A (z -0.9); on star in 3 sectors by Astra's scene fits (1.1-2.1 arcsec, S/N 22-32, rival cosine <= 0.11). The images show two stars 2 pixels apart (flux ratio 5.5): the missing light is on the fainter one, which is the target; the bright one is the G=10.5 star 44.5 arcsec away.",
  "The dossier pixel check (22-28 arcsec from catalogue position, aperture depth 4 ppt) is measured from a stamp centre that falls between the two stars; it does not indicate a blend.",
  ''),
'165666711':('confirmed',"P=6.682064 d, 142-163 ppt, 16 timed eclipses in 5 sectors, fold S/N 2450, bisector timing rms 0.4 min; secondary 28-36 ppt at phase 0.500; dP +0.36 sigma, epoch +0.013 cycles from conjunction A (z 1.1); on star in 3 sectors (0.2-0.6 arcsec, S/N 470-680), no capable neighbour.",
  "Depths in s101 (117 ppt) and s102 (130) against 142-155 earlier are a QLP flux-scale difference (the 27-sigma odd/even follows the sectors). Secondary centroid drifts from -4.0 min (s37) to +1.4 min (s102) relative to the primaries, about 5 min in 5 yr: marginal, at the level of the timing systematics. The 9 ppt 'extra dip' at BTJD 4107.34 is a flux glitch.",
  'ASAS-SN EA (P=6.6819 d); TESS TCE at this period'),
'417644279':('probable',"P=10.883881 d, 5.0 ppt V-shaped, T14 4.0 h; 35 timed eclipses in 18 sectors, fold S/N 55-63; dP +1.21 sigma, epoch +0.025 cycles from conjunction A (z 1.9). Overturned 'wrong star or blend': the single registered image (s58, 11.5 arcsec, S/N 19) is a pointing dipole (missing light only in the left two of the star's four pixels, negative on the right) and there is no star at that offset (nearest capable source 58.8 arcsec, rival cosine -0.004, target share 0.95); the s18 and s40 stamps peak on the star but at S/N 4-5. No clean imaged sector, so probable.",
  "Depth falls steadily: 5.46+-0.10 ppt (2019-20, 10 events), 4.63+-0.23 (2021-23), 4.52+-0.17 (2023-24), 3.70+-0.29 (2024, s85-86), 32% in 5 yr; pixel-aperture depths agree for the first step (5.9+-0.4 in s18, 4.8+-0.3 in s40 and s58). A grazing eclipse in an e=0.29 orbit: candidate for a changing impact parameter (precession, third body); the last step rests on QLP alone and late-sector QLP depths are low in other stars.",
  'Kostov25-T2; ExoFOP CTOI 417644279.01 (10.884 d); TESS TCE at this period'),
'372987793':('confirmed',"P=12.47117 d, 6.6 ppt flat-bottomed, half-depth width 10.2 h; 11 timed eclipses in 6 sectors, fold S/N 57-80; dP -0.68 sigma, epoch -0.026 cycles from conjunction A (z -1.3); on star in s39 and s66 (0.7-0.8 arcsec, S/N 14-15); best rivals (6.7 arcsec, cosine 0.917-0.942 against 0.958-0.977) fit worse by 0.035-0.041 and the centroid is 6 arcsec from them.",
  "Event-to-event depth and timing scatter in the dossier (amplitudes 0.95 and 1.50 in s93, timing chi2 74/9) comes from baseline ramps and a step; every event is a clean 6-7 ppt flat-bottomed eclipse and bisector timing rms is 8 min.",
  ''),
'187970316':('probable',"P=19.469658 d, 17.7 ppt, T14 4.0 h; only 3 timed eclipses (one each in s36, s89, s100, all even cycles), fold S/N 77, timing rms 0.9 min; dP +0.96 sigma, epoch -0.002 cycles from conjunction A (z -0.2); on star in 3 sectors (0.5-1.1 arcsec, S/N 18-23), rival cosine <= 0.03. Short of four timed eclipses.",
  "The 'secondary' at phase 0.400 is one broad (14 h) 3 ppt depression in s89 only, absent in s36 and s100: not a secondary. Nothing at the Gaia-predicted 0.647.",
  ''),
'207737770':('confirmed',"P=3.025606 d, 8.3-8.8 ppt flat-bottomed, T14 7.8 h (0.107 P); 21 timed eclipses in 3 sectors, fold S/N 48-65; dP -1.39 sigma, epoch +0.022 cycles from conjunction A (z 0.7); on star in 3 sectors (1.1-2.2 arcsec, S/N 27-35), rival cosine <= 0.81. A second eclipse of 6.2 ppt sits at phase 0.41 in every sector (Gaia predicts 0.419+-0.051).",
  "Eccentric at P=3.03 d: secondary 6.2 ppt (5.2-5.7 h) at phase 0.41 in s54, s80 and s81 (21 events), e cos omega = -0.14 (Gaia e=0.14, omega=201 deg: -0.13), with a +3 ppt brightening around periastron (phase 0.2-0.35). Long eclipses mean (R1+R2)/a about 0.33; secondary/primary depth 0.72 with radius ratio about 0.09 means the small companion has nearly the primary's surface brightness, yet K1 is only 16.5 km/s (companion about 0.15-0.2 Msun): not a main-sequence M dwarf. The dossier's wave removal cut the secondary to 2.25 ppt.",
  ''),
'408387878':('probable',"P=13.80126 d, 3.2 ppt, T14 9.6-13.8 h; 10 timed eclipses in 5 sectors, fold S/N 15 (Astra 21); dP -1.34 sigma, epoch -0.013 cycles from conjunction B (z -0.5); on star in s43 (0.8 arcsec, S/N 8.4), s70 weak (11.1+-4.5 arcsec, S/N 6.0). Shallow and below fold S/N 20.",
  "Eclipse at conjunction B, near periastron of an e=0.39 orbit (separation 0.63 a against 1.33 a at conjunction A).",
  'TESS TCE at this period'),
'145276049':('probable',"P=18.16807 d, 5.5 ppt flat-bottomed, half-depth width 10.7 h; 5 timed eclipses in 4 sectors, fold S/N 32-48; dP -1.76 sigma, epoch -0.007 cycles from conjunction A (z -0.6); on star in s7 only (0.3 arcsec, S/N 10); s88 is 6.9+-1.4 arcsec off with a rival matching as well (cosine 0.877 vs 0.867, target share 0.45) and faint capable stars sit at 4.7 and 9.8 arcsec. Gaia G shows 2 in-eclipse visits at 6.2 ppt.",
  '',
  ''),
}
AUTO={}; ORDER={'03':[], '04':[]}
for b in ('03','04'):
    txt=open(f'/home/user/work/out/dossiers/batch{b}.txt').read()
    for blk in txt.split('=== TIC ')[1:]:
        tic=blk.split(' ')[0]
        AUTO[tic]=re.search(r'AUTOMATIC CHECK \(my rules, for you to confirm or overturn\): ([^|]+) \|',blk).group(1).strip()
        ORDER[b].append(tic)
for b in ('03','04'):
    with open(f'/home/user/work/verdicts/batch{b}.csv','w',newline='',encoding='utf-8') as fh:
        w=csv.writer(fh); w.writerow(['tic','verdict','reason','standout','prior','auto_verdict'])
        for tic in ORDER[b]:
            v,r,s,p=V[tic]
            assert v in ALLOWED, (tic,v)
            for x in (r,s,p): assert '\n' not in x
            w.writerow([tic,v,r,s,p,AUTO[tic]])
# verify
from collections import Counter
tot=Counter(); over=[]
for b in ('03','04'):
    rows=list(csv.DictReader(open(f'/home/user/work/verdicts/batch{b}.csv',encoding='utf-8')))
    assert [r['tic'] for r in rows]==ORDER[b] and len(rows)==20, len(rows)
    assert all(r['verdict'] in ALLOWED for r in rows)
    assert list(rows[0].keys())==['tic','verdict','reason','standout','prior','auto_verdict']
    c=Counter(r['verdict'] for r in rows); tot.update(c)
    print('batch',b,len(rows),'rows',dict(c))
    over+= [(b,r['tic'],r['auto_verdict'],r['verdict']) for r in rows if r['verdict']!=r['auto_verdict']]
print('total',dict(tot)); print('overturned',len(over))
for o in over: print('  ',o)

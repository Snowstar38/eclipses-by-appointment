import csv, os, re
OUT = '/home/user/work/verdicts'
os.makedirs(OUT, exist_ok=True)
ALLOWED = {'confirmed', 'probable', 'wrong star or blend', 'alias or wrong period', 'not an eclipse', 'no eclipse recovered', 'hold'}

# tic: (verdict, reason, standout, prior, auto_verdict)
B09 = {
 '113842246': ('probable',
  'P=1.460802 d, 26 ppt V-shaped primary (T14 2.6 h) on an 18 ppt ellipsoidal wave, 37 timed primaries in 3 sectors, timing rms 1.3 min, secondary 5.4 ppt at phase 0.499; period -2.0 sigma and epoch +0.034 cycles (2.2 sigma) from Gaia conjunction A; missing light on the star in all 3 imaged sectors (0.8-3.6 arcsec) but a G=13.7 neighbour 2.1 arcsec away (needs a 17 percent eclipse) matches the pattern equally (0.990 vs 0.986), so capped at probable; agree with automatic check',
  'secondary sits at phase 0.499 while Gaia e=0.11, omega=334 predicts 0.563+-0.023 (2.8 sigma): the Gaia eccentricity is probably spurious for this 1.46 d ellipsoidal binary',
  'Kostov25-T2; Kostov25 table 2 flag', 'probable'),
 '37773503': ('confirmed',
  'P=12.84944 d, 28 ppt V-shaped eclipse (T14 3.3 h), 5 timed primaries in 3 sectors (S6, S33, S87), timing rms 1.1 min, fold S/N 85-93; period -1.8 sigma and epoch -0.004 cycles from Gaia conjunction B; on the star in 3 of 3 imaged sectors (1.2-2.5 arcsec); the G=13.0 neighbour at 4.8 arcsec is 4.2-6.2 arcsec from the missing light in every sector (6-8 formal sigma) against 1.2-2.5 arcsec for the target, so I keep the automatic confirmed',
  'no secondary seen (Gaia predicts phase 0.481); QLP depth 24.9 ppt in S6 against 29.2 and 28.4 ppt in S33 and S87 (crowding by the 4.8 arcsec neighbour, 3x3 pixel depth is a steady 17.3-17.8 ppt)',
  '', 'confirmed'),
 '121560868': ('probable',
  'P=7.58181 d, 3.1-3.5 ppt dip of 2.4-3.1 h, present in all 5 sectors at 6-10 sigma each (my matched depth 3.2 ppt, 10.6 sigma against other phases), box S/N 16 against 5.5 controls, 9 well-timed events in 4 sectors, timing rms 11 min; period +1.3 sigma and epoch -0.004 cycles from Gaia conjunction B; on the star in the 2 usable images (2.0 and 6.7 arcsec, S/N 5 and 8); shallow and fold below 20, so probable as the automatic check says',
  'TOI-6566.01 planet candidate is a grazing stellar eclipse: Gaia K1 = 46.6 km/s at the same period and conjunction',
  'Tarrants & Mendes 2023 (?); ExoFOP TOI 6566.01 PC 7.58378458165841 d; TESS TCE at this period', 'probable'),
 '783534152': ('probable',
  'P=9.31874 d, 9.7 ppt V-shaped eclipse (T14 6.4 h), 8 timed primaries in 3 sectors, fold S/N 87; period -2.8 sigma and epoch -0.004 cycles from Gaia conjunction A; missing light within 2-4 arcsec of the star in 3 sectors, but a G=11.0 neighbour 1.9 arcsec away (0.53 of the target flux, needs only a 3 percent eclipse) fits as well (0.95 vs 0.97) and cannot be separated at TESS resolution, so probable as the automatic check says; Gaia G shows a repeat deficit of 10.2 ppt in 4 in-eclipse visits',
  'two of eight events arrive 9-12 min early (4 sigma each) and timing chi2 is 25 for 6 dof, but not coherent by sector; the one listed extra dip (BTJD 2981.95) is a baseline step, not a dip',
  'IJspeert24 (listed as TIC 140267334, 0.6 arcsec away, P=9.32 d: the same star under its older TIC number)', 'probable'),
 '167671562': ('not an eclipse',
  'P=3.4430 d: a 100 ppt peak-to-peak wave at the orbit whose shape changes from sector to sector (S5-6, S32, S98) with a minimum about 0.3 P wide that stays near phase 0.05; rotational spot modulation of a synchronised star, no eclipse-shaped dip, event amplitudes of both signs; no images; agree with automatic check',
  'the flux minimum has stayed at the same orbital phase (0.04-0.09, close to Gaia conjunction A) from 2018 to 2025 while the rest of the curve changed: a long-lived active longitude facing the companion',
  '', 'not an eclipse'),
 '163752749': ('not an eclipse',
  'P=2.2398 d: one broad minimum per orbit (11-17 ppt, half the period wide) with a flat maximum and a 1 ppt dip at phase 0.52, amplitude changing between sectors (17 ppt in S15, 11-13 ppt later); spot wave on a synchronised star, nothing left after removing 4 harmonics (0.3 ppt rms); no images; agree with automatic check',
  '', '', 'not an eclipse'),
 '24856056': ('probable',
  'P=5.03819 d, 3.4 ppt V-shaped dip lasting 1.5 h; overturned from no eclipse recovered because the dip is present in every one of the 5 sectors (3.1, 4.2, 7.2, 3.7 and 6.2 sigma), its matched depth is 9.8 sigma above the scatter of 235 other phases (largest elsewhere 1.0 ppt), both parities show it, and it falls -0.0015 cycles (0.1 sigma) from Gaia conjunction A with period -0.2 sigma; single events are only 2-6 sigma (2 timed by my code, 10 by Astra) and no difference image reaches S/N 5, so probable at best',
  'a grazing eclipse that the unrelated-period control test missed: box S/N 10.4 against 5.4, but exactly on the Gaia conjunction',
  '', 'no eclipse recovered'),
 '250744689': ('confirmed',
  'P=10.30527 d, two nearly equal eclipses per orbit (21.8 and 21.3 ppt, T14 4.0 h) with the second at phase 0.380; 4 timed primaries and 2 secondaries in 2 sectors, timing rms 0.8 min, fold S/N 66-74; period -0.7 sigma, epoch -0.004 cycles from Gaia conjunction B; on the star in both imaged sectors (0.9 and 1.6 arcsec), no rival pattern, nearest capable neighbour 45 arcsec; agree with automatic check',
  'eccentric: secondary at phase 0.3800 against Gaia prediction 0.353+-0.013 (2 sigma, same side); equal depths mean two stars of equal surface brightness although Gaia lists an SB1',
  '', 'confirmed'),
 '289113974': ('not an eclipse',
  'P=6.65105 d: overturned from probable; the 4-5 ppt dip at phase 0 (9.6 h, 0.06 P) is flanked on both sides by 3-4 ppt brightening humps in all 4 sectors, the shape of a heartbeat star with omega near 270 deg (Gaia e=0.53, omega=282 deg, epoch -0.005 cycles from conjunction B, i.e. at periastron), not an eclipse; timing rms 29 min; images are weak (S/N 5.6-5.7, one on the star, one 11.5 arcsec off with equal rival)',
  'heartbeat star with a tidally excited oscillation at exactly 8 times the orbital frequency (1.2028 c/d, period 0.8314 d): amplitude 0.72, 1.32, 0.94, 0.95 ppt in S7, S34, S61, S88 with phases -154, 179, -157, -179 deg referred to the orbit, coherent over 6 years (all-sector amplitude 1.01 ppt, 10 times the noise)',
  '', 'probable'),
 '363366022': ('confirmed',
  'P=6.72940 d, 40-45 ppt V-shaped eclipse (T14 6.4 h) in a noisy QLP curve (12.9 ppt per point), 17 timed primaries in 6 sectors, timing rms 13 min, fold S/N 42-45; period -1.6 sigma, epoch -0.016 cycles from Gaia conjunction A; on the star in both registered images (2.4 and 2.6 arcsec), the rivals that match the pattern are faint stars 4-12 arcsec away that cannot make the dip, the bright G=10.3 star at 31.6 arcsec is excluded by the offset; Gaia G saw a 35 ppt deficit in its one in-eclipse visit; agree with automatic check',
  'depth by sector 40-58 ppt (one S37 event twice as deep) follows the dilution by the 6-times-brighter star 31.6 arcsec away, not physics; the 90 ppt extra dip at BTJD 2323.04 is noise',
  '', 'confirmed'),
 '465476312': ('not an eclipse',
  'P=1.42373 d: 9 ppt ellipsoidal double wave; the two minima were equal in S10-11 (-5.5 and -5.3 ppt) and unequal from S37 on (-10 against -2.5 ppt), so the deeper minimum at phase 0 is a spot, not a grazing eclipse; what is left after the wave is a 3 ppt feature 0.25 P wide whose time jumps by +-50 min between sectors; no images; agree with automatic check',
  'the 5 extra dips (12-17 ppt, 5-7 h, BTJD 1593.84, 2331.67, 3022.14, 3045.87, 3053.19) are the eclipses of the Gaia DR4 eclipsing neighbour 34.7 arcsec away (source 5241317679924125312, G=15.1, P=6.21041 d): they fall at two fixed phases of that period (0.446 twice, exactly 115 cycles apart, and 0.624-0.640 three times), i.e. its primary and secondary 0.18 of a cycle apart, an eccentric binary; VSX gives 11.83 d for the same star',
  '', 'not an eclipse'),
 '314764968': ('not an eclipse',
  'P=1.2984 d: a single smooth wave per orbit, 15-27 ppt deep and more than half the period wide, with amplitude changing between sectors (17 ppt in S11, 27 ppt in S64-65, 14 ppt in S99-100) and a time that wanders by +-25 min; spot modulation on a synchronised star; no images; agree with automatic check',
  '', '', 'not an eclipse'),
 '431448523': ('not an eclipse',
  'P=2.80397 d: the dip (11 ppt after my wave removal, 14 h = 0.21 P) follows a brightening hump; with only a gentle detrend every sector shows the same profile, +6.5 ppt at phase 0.89 then -3.4 ppt at phase 0.04, a heartbeat signal at periastron of an e=0.48 orbit (epoch +0.012 cycles from Gaia conjunction B); on the star in 3 images; agree with automatic check',
  'heartbeat star with an unusually short period for its eccentricity (P=2.80 d, Gaia e=0.48+-0.07), 10 ppt peak to peak and identical in S17, S24, S57, S77, S84 (2019-2024); the 8 to 12 ppt depth change in the dossier is a detrending artefact; the two long dips in S24 (39 and 31 ppt, BTJD 1956.84 and 1970.64) each come 1.0-1.3 d after an orbit start, 13.8 d apart, and are scattered light',
  '', 'not an eclipse'),
 '333886281': ('not an eclipse',
  'P=14.9385 d: overturned from probable; every one of the 11 events has the same asymmetric profile, a hump of +12 to +15 ppt peaking 14 h before the minimum, a fall of 30 ppt in 12 h to -17 to -21 ppt, then a slow recovery over 24 h, with no eclipse edges: a heartbeat at periastron of the e=0.63 Gaia orbit (epoch +0.0004 cycles from conjunction A), which my running median had flattened into an eclipse-like dip; timing chi2 1222 for 9 dof comes from fitting a trapezoid to this shape; the missing light sits 6-10 arcsec off in a field with 452 Gaia sources inside 60 arcsec, with an 8.4 arcsec neighbour matching better, but a 35 ppt heartbeat cannot come from a star with 4 percent of the flux',
  'large-amplitude heartbeat star: about 35 ppt peak to peak, P=14.9385 d, Gaia e=0.633, omega=53 deg, K1=55.6 km/s; stable from S38 to S101',
  '', 'probable'),
 '426956680': ('confirmed',
  'P=6.555689 d, 67 ppt primary (T14 3.3 h) and 24 ppt secondary at phase 0.5000, 6 timed primaries and 8 secondaries in 2 sectors, timing rms 0.4 min, fold S/N 273; period -0.4 sigma, epoch +0.003 cycles from Gaia conjunction A; on the star in both imaged sectors (1.1 and 1.8 arcsec), no neighbour able to make the dip; Gaia G deficit 67 ppt in its one in-eclipse visit; agree with automatic check',
  '', 'Kostov25-T2; TESS TCE at this period; Kostov25 table 2 flag', 'confirmed'),
 '371334465': ('confirmed',
  'P=8.429974 d, 62 ppt flat-bottomed eclipse (T14 5.2 h), 6 timed primaries in 3 sectors, timing rms 4 min, fold S/N 125-178, shallow secondary 3.4-4.7 ppt at phase 0.56; period +1.7 sigma and epoch +0.039 cycles (1.3 sigma) from Gaia conjunction A; on the star in 3 of 3 imaged sectors (0.9-2.0 arcsec), rival patterns below 0.2; agree with automatic check',
  'secondary at phase 0.56 (Gaia predicts 0.537+-0.037), so e cos omega is about +0.1; the +8 min O-C of the single S86 event comes from a one-day data segment with a 40 ppt ramp and is not an ETV',
  'Kostov25-T2; Kostov25 table 2 flag', 'confirmed'),
 '156878282': ('probable',
  'overturned from no eclipse recovered: one 63 ppt flat-bottomed eclipse (T14 4.8 h, BTJD 3522.0934) and two shallow flat dips of 6.5 and 3.9 ppt (4-5 h, BTJD 3509.692 and 3526.973), all in S81; the two shallow dips are 17.2804+-0.0054 d apart, equal to the Gaia period 17.2815+-0.0039 d; on the Gaia period the deep eclipse is +0.027 cycles (0.46 d, period-error allowance 0.58 d) from conjunction A and both shallow dips are +0.007 cycles from conjunction B, and the shallow dip follows the deep one by 0.282 of a cycle against 0.302+-0.028 predicted; the dossier orbit tie was computed on the box-search period 17.2457 d, which is meaningless with one primary; one primary, one sector and no difference images, so probable; caveat: the shallow dip is missing at BTJD 3820.76 in S92, where the same period predicts it',
  'eclipsing low-mass companion with both eclipses seen: a 6.3 percent flat-bottomed transit (radius ratio about 0.25) and a 0.4-0.65 percent occultation 0.282 of a cycle later, K1=14.8 km/s, e=0.32; no other primary is covered (they fall in gaps or just past the end of S54 and S92); of the other occultation epochs, BTJD 3803.48 and 2783.9 each show a 4-5 ppt dip but sit in the first hours of a data segment, and BTJD 3820.76 (S92, well covered) shows no dip at all (flux +0.4 ppt, a 4 ppt dip excluded at 10 sigma), which is not understood; a +36 ppt flat-topped brightening lasting 4.5 h at BTJD 3509.88-3510.04, 2.5 h after the first occultation, is also unexplained (probably instrumental)',
  '', 'no eclipse recovered'),
 '29117085': ('confirmed',
  'P=13.23532 d, 119-127 ppt primary (T14 4.0-4.5 h) and 12.9 ppt secondary at phase 0.3757; overturned from probable because the 2 timed primaries (S47, S60) are joined by 5 timed secondaries in S20, S47 and S60, giving 7 timed eclipses in 3 sectors on one ephemeris, fold S/N 420-600; period +0.1 sigma, epoch -0.014 cycles (1.5 sigma) from Gaia conjunction A, secondary at 0.376 against 0.361+-0.017 predicted; on the star in both imaged sectors (0.3 arcsec), no neighbour able to make the dip; if only primaries may count, this stays probable',
  'eccentric (secondary at phase 0.3757); secondary phase 0.37588, 0.37568, 0.37562 (+-0.00005 to 0.00007) in S20, S47, S60, a drift of 5 min in 3 years at 3 sigma that needs more primaries to separate from a period error; the +80 ppt bump beside the secondary in the fold is one brightening of +346 ppt lasting 4.7 h at BTJD 2945.75-2945.95 (a moving object), not the star; SPOC TCE periods (18.21 d) are wrong, ExoFOP has 13.2478 d',
  'Kostov25-T2; ExoFOP TOI 3790.01 FP 13.247777 d; Kostov25 table 2 flag', 'probable'),
 '210688087': ('probable',
  'P=7.20863 d, 7.9 ppt V-shaped eclipse (T14 3.3 h), present in all 6 sectors (5.7 to 19 sigma each), 14 timed primaries, timing rms 4.8 min, fold S/N 34; period -0.7 sigma, epoch -0.011 cycles from Gaia conjunction A; one image puts it on the star (S100, 2.4 arcsec) but in S38 the missing light is 6.8+-1.8 arcsec away and a G=14.6 neighbour at 8.0 arcsec (needs a 6 percent eclipse) matches better (0.911 vs 0.870), so probable as the automatic check says; the Gaia G in-eclipse visit of the target itself shows an 8.7 ppt deficit, which favours the target',
  'the two extra dips in S38 are noise',
  '', 'probable'),
 '22613545': ('not an eclipse',
  'P=1.5331 d: a 20 ppt double wave with unequal minima (-24 and -9.5 ppt) and unequal maxima whose shape changes between sectors (the second maximum ranges from +7 to +15 ppt); ellipsoidal variation plus spots, nothing left after the wave is removed (-1.6 ppt); no images, and the light is shared with a 2.8-times-brighter star 12.7 arcsec away; agree with automatic check',
  '', '', 'not an eclipse'),
}

B10 = {
 '305837928': ('not an eclipse',
  'P=1.7824 d: 11 ppt spot wave whose maximum moved from phase 0.3 in S39 to phase 0.7 in S100-103; nothing eclipse-like after 4 harmonics are removed (0.2 ppt rms), only 2 of 57 events timed; no images; agree with automatic check',
  '', '', 'not an eclipse'),
 '300905964': ('confirmed',
  'P=6.731920 d, 166-173 ppt flat-bottomed primary (T14 6.4 h) and 28 ppt secondary at phase 0.4994, 5 timed primaries and 7 secondaries in 2 sectors, timing rms 0.2 min, fold S/N 630-1000; period -0.2 sigma, epoch -0.006 cycles from Gaia conjunction A; on the star in both imaged sectors (0.25 arcsec), only one other Gaia source within 60 arcsec; agree with automatic check',
  '', 'ASAS-SN (EA, P=6.7315 d); TESS TCE at this period', 'confirmed'),
 '67928452': ('not an eclipse',
  'P=3.5147 d: one broad flat-bottomed minimum per orbit (8-15 ppt, about half the period wide) with a flat maximum, depth and shape changing between sectors (8.5 ppt in S11, 12-15 ppt from S37 on); a spot on a synchronised star, no eclipse left after the wave is removed; no images; agree with automatic check',
  'two of the three extra dips (BTJD 2323.410 and 2354.379, about 9 and 5 ppt, 7 h) are 30.969 d = 2 x 15.484 d apart and belong to EQ Cru (EA, P=15.49 d) 129 arcsec away; the third (BTJD 3043.18) is a baseline step',
  '', 'not an eclipse'),
 '215257994': ('not an eclipse',
  'P=1.5808 d: one broad minimum per orbit, 19-21 ppt deep in S3, S4, S30 and only 4-9 ppt in S97 and S104, with the maximum moving from phase 0.7 to phase 0.35; spot wave, nothing eclipse-like after 4 harmonics (0.3 ppt rms); no images; agree with automatic check',
  '', '', 'not an eclipse'),
 '422066788': ('not an eclipse',
  'P=2.6535 d: 5-11 ppt wave with one main minimum per orbit and a shape that changes between the 4 sectors; nothing left once it is removed (-0.7 ppt); no images, and a brighter star (G=12.2) lies 40 arcsec away; agree with automatic check',
  '', '', 'not an eclipse'),
 '259747670': ('confirmed',
  'P=9.30434 d, 9.0 ppt V-shaped eclipse (T14 2.4-2.8 h); overturned from no eclipse recovered: all 8 covered events are detected one by one (6-12 sigma each) with the same depth in 4 sectors (8.7, 9.5, 8.4, 9.6 ppt at 9, 13, 11 and 8 sigma), matched depth 14 sigma above the scatter of 235 other phases, timing rms 5.7 min; the unrelated-period control (14) is high only because the few events of a 9.3 d period make any box search noisy; period +2.2 sigma, epoch +0.016 cycles (0.9 sigma) from Gaia conjunction A; on the star in 2 of 3 images (3.8 and 3.4 arcsec; the third 6.3+-1.7 arcsec), none off, rival patterns below 0.6; Gaia G in-eclipse visit deficit 8.1 ppt; borderline on fold S/N (my box 19.8, Astra 23, per-sector matched total 21)',
  '', '', 'no eclipse recovered'),
 '156109439': ('probable',
  'P=16.4859 d, 14.5 ppt eclipse (T14 6.4 h); overturned from no eclipse recovered: the 3 covered events (2 in S7, 1 in S34) are each clear (the S34 event alone is 22 sigma, per-sector depths 13.3 and 14.8 ppt), timing rms 3.9 min; period +1.2 sigma, epoch +0.010 cycles (0.6 sigma) from Gaia conjunction A; on the star in both images (4.7 and 1.9 arcsec, rivals 0.69-0.79); Gaia G in-eclipse visit deficit 13.0 ppt; only 3 timed eclipses, so probable',
  'no secondary seen (Gaia predicts phase 0.62); the listed other dip at phase 0.19 is one noisy stretch',
  '', 'no eclipse recovered'),
 '342260706': ('confirmed',
  'P=4.77392 d, flat-bottomed eclipse lasting 8-9.6 h (0.08 P), 12 timed primaries in 3 sectors, fold S/N 61-74; period -2.5 sigma, epoch -0.010 cycles from Gaia conjunction A; on the star in 3 of 3 imaged sectors (0.8-4.0 arcsec, rivals 0.68-0.82); Gaia G repeat deficit 15.2 ppt in 2 in-eclipse visits; agree with automatic check',
  'QLP depth 4.4, 4.4 and 10.9 ppt in S66, S93, S103 is dilution, not physics: the 3x3 pixel depth is 10.1, 10.6 and 7.6 ppt in the same sectors and the out-of-eclipse wave is amplified by the same factor in S103; the true depth is at least the 15 ppt Gaia sees; the long duration points to an evolved primary',
  '', 'confirmed'),
 '152086766': ('confirmed',
  'P=2.5138702 d, 37.5 ppt V-shaped eclipse (T14 2.2 h), 33 covered primaries in 4 sectors; timed on the 27 not overlapped by the neighbour dips the rms is 0.8 min (chi2 18 for 25 dof), secondary 2.6 ppt at phase 0.50; period +0.8 sigma, epoch +0.013 cycles (1.0 sigma) from Gaia conjunction A; on the star in 3 of 3 imaged sectors (0.3-1.3 arcsec), no neighbour able to make the dip; agree with automatic check; the 5.5 min timing rms, the secondary at phase 0.17 and the +48 ppt bump in the dossier are all contamination (see standout)',
  'the 38 extra dips are the house system R191 (TIC 152086769, 72.4 arcsec away, Tmag 11.15, 280 ppt eclipses): I measure P=6.3322008+-0.0000024 d, T0=BTJD 3193.14769, 46-57 ppt in this aperture in S2, S29, S69 and 11-14 ppt in S96 with the same 3.05 h half-width, secondary 7-9 ppt at phase 0.508, O-C within 1.5 min from 2018 to 2023; the SPOC TCE at 11.50 d is the same signal; QLP S96 is diluted (this star 29.9 ppt against 37.5 ppt, while the 3x3 pixel depth is unchanged at 32-34 ppt); a +135 percent brightening lasting 4.2 h at BTJD 3931.56-3931.73 is a moving object',
  'TESS TCE at this period', 'confirmed'),
 '467441933': ('not an eclipse',
  'P=3.49838 d: a stable 4 ppt double wave with minima of -4.6 and -3.8 ppt, identical in all 8 sectors (2019-2024), i.e. ellipsoidal variation of the K1=73.5 km/s binary; box S/N is higher at half the orbit (58 against 40) as expected for a double wave; no eclipse left after the wave is removed; no images; agree with automatic check',
  '', '', 'not an eclipse'),
 '258340407': ('confirmed',
  'overturned from no eclipse recovered: on Astra\'s ephemeris P=11.739869+-0.000059 d there are 8 clean flat-bottomed box eclipses of 13.3-16.4 ppt lasting 5.9 h in S40, S52, S79, S80 (two each, 13-22 sigma each), fold S/N 41, timing rms 10 min; my search locked onto 11.7599 d because S26 and S53 hold instrumental excursions of 50-300 ppt; period +3.3 sigma (Gaia 11.7288+-0.0034 d, inside the 3.5 sigma limit) and epoch -0.028 cycles (1.1 sigma) from Gaia conjunction A; on the star in 3 of 3 imaged sectors (0.4-0.8 arcsec, rivals 0.43-0.44), nearest capable neighbour 47 arcsec',
  'transit-shaped 1.4 percent eclipse of a K1=14.2 km/s orbit: a low-mass companion with radius ratio about 0.12; photometric period 11.73987 d is 0.011 d (3.3 sigma) longer than the Gaia period; event times scatter by +-15 min (2-3 sigma)',
  'Kostov25-T2; TESS TCE at this period; Kostov25 table 2 flag', 'no eclipse recovered'),
 '2048928860': ('probable',
  'P=6.09325 d, 5.3 ppt V-shaped dip (T14 2.4 h), present in all 9 sectors (3-9 sigma each, matched depth 5.1 ppt, 11.7 sigma against other phases), box S/N 17 against 8 controls, 9 well-timed events in 6 sectors, timing rms 14 min; period +0.6 sigma, epoch -0.016 cycles from Gaia conjunction A; both images are weak (S/N 5.9 and 7.4) and a G=14.1 neighbour 2.7 arcsec away (0.29 of the flux, needs a 2 percent eclipse) matches the pattern exactly as well (0.917 vs 0.916); agree with automatic check',
  '', '', 'probable'),
 '289125016': ('confirmed',
  'P=6.20666 d, 4.0 ppt flat-bottomed eclipse (T14 6.9 h), 8 timed primaries in 2 sectors (21 and 24 sigma per sector), fold S/N 31-36, timing rms 8 min; period +0.9 sigma, epoch -0.009 cycles from Gaia conjunction A; on the star in both imaged sectors (0.6 and 1.6 arcsec, rivals 0.47-0.52), nearest capable neighbour 22 arcsec; agree with automatic check',
  'transit-shaped 0.4 percent eclipse with K1=11.6 km/s: a very-low-mass stellar companion (radius ratio about 0.064 across a star large enough for a 6.9 h crossing); ExoFOP already calls TOI 5924.01 a false positive',
  'ExoFOP TOI 5924.01 FP 6.2043746 d; TESS TCE at this period', 'confirmed'),
 '95912767': ('not an eclipse',
  'P=2.1957 d: 13 ppt double wave with very unequal minima (-18 and -3 ppt) and a shape that changes in every sector, times off by up to 240 min; spots plus ellipsoidal variation, nothing left after the wave is removed (-1.3 ppt); no images; agree with automatic check',
  '', '', 'not an eclipse'),
 '238406817': ('confirmed',
  'P=4.775223 d, 265-275 ppt primary (T14 4.0-4.9 h) and 113 ppt secondary at phase 0.5000 (the shortlist had folded on half the orbit; on the orbit both dips are there), 9 timed primaries and 9 secondaries in 2 sectors, timing rms 0.6 min, fold S/N above 1200; period +1.4 sigma, epoch +0.0006 cycles from Gaia conjunction A; on the star in both imaged sectors (0.15 and 0.36 arcsec), no neighbour able to make the dip; agree with automatic check',
  '', 'house register R448; Earlier register (Known recoveries and controls); ASAS-SN (EA, P=4.7754 d); TESS TCE at this period', 'confirmed'),
 '91050853': ('confirmed',
  'P=11.426888 d, 76-84 ppt V-shaped primary (T14 3.3 h) and 8.9 ppt secondary at phase 0.5002; overturned from probable because the 3 timed primaries are joined by 3 timed secondaries, giving 6 timed eclipses in 2 sectors on one ephemeris (primary rms 0.4 min), fold S/N 290-345; period +0.8 sigma, epoch -0.002 cycles from Gaia conjunction A, secondary at 0.500 against 0.494+-0.008 predicted; on the star in both imaged sectors (0.1 and 0.2 arcsec), no neighbour able to make the dip; Gaia G in-eclipse visit deficit 76 ppt; if only primaries may count, this stays probable',
  '', 'TESS TCE at this period', 'probable'),
 '394789681': ('no eclipse recovered',
  'P(Gaia)=15.5348 d: box S/N 10.3 against 9.1 at unrelated periods, no event timed (0 of 6), and the best box sits 0.13 cycles from either conjunction; I also scanned the 19 Gaia conjunction windows that have data (10 fully covered, 8 of them at conjunction B) and found no 3 h box deeper than 2.6 ppt and nothing that repeats; no images; agree with automatic check',
  '', '', 'no eclipse recovered'),
 '68156849': ('confirmed',
  'P=5.053736 d, 101 ppt primary (T14 5.2 h) and 50-58 ppt secondary at phase 0.5000 (the shortlist had folded on half the orbit; on the orbit both dips are there), 13 timed primaries and 12 secondaries in 3 sectors, fold S/N 740-1200; period +0.6 sigma, epoch -0.015 cycles (1.1 sigma) from Gaia conjunction B; on the star in 3 of 3 imaged sectors (0.24-0.59 arcsec), no neighbour able to make the dip; agree with automatic check',
  'spotted SB2: out-of-eclipse wave at the orbital period of +-15 to 20 ppt in S18 and S58 and +-8 ppt in S85, hidden in the dossier by the running median; eclipse times scatter by 1-3 min within a sector (primary -2.8 to +0.3 min in S58, secondary +1.7 to +5.3 min in S85) and my template timing gives the opposite sign to the dossier for the S58-S85 secondary shift, so the timing chi2 of 49 for 11 dof is spot noise, not an ETV; the 11 extra dips are the same wave',
  'TESS TCE at this period', 'confirmed'),
 '312084988': ('no eclipse recovered',
  'P(Gaia)=14.5013 d: box S/N 11 against 9 controls in a very noisy QLP curve (13 ppt per point, 56 ppt in S81); the one deep event (87 ppt, cycle 49) is the -250 ppt ramp at the start of a data segment at BTJD 3519.91, and it lies 0.16-0.35 cycles from the Gaia conjunctions; nothing repeats; no images; agree with automatic check (an eclipse shallower than about 10 ppt could hide in this noise)',
  '', '', 'no eclipse recovered'),
 '411368210': ('confirmed',
  'P=4.328588 d, 23.2 ppt V-shaped primary (T14 3.3 h) and 1.9 ppt secondary at phase 0.501, 12 timed primaries in 2 sectors, timing rms 1.8 min, fold S/N 143-152; period -0.4 sigma, epoch -0.009 cycles from Gaia conjunction A; on the star in both imaged sectors (0.3 and 0.4 arcsec), no neighbour able to make the dip; agree with automatic check',
  'the one extra dip (BTJD 2838.38, 11 ppt) is a flux offset before a data gap, not a dip',
  'TESS TCE at this period', 'confirmed'),
}


def order(batch):
    txt = open(f'/home/user/work/out/dossiers/batch{batch}.txt').read()
    tics = re.findall(r'^=== TIC (\d+) ', txt, flags=re.M)
    autos = dict(zip(tics, re.findall(r'^AUTOMATIC CHECK \(my rules, for you to confirm or overturn\): ([^|]+?) \|', txt, flags=re.M)))
    return tics, autos


for batch, D in (('09', B09), ('10', B10)):
    tics, autos = order(batch)
    assert set(tics) == set(D), (set(tics) ^ set(D))
    with open(f'{OUT}/batch{batch}.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['tic', 'verdict', 'reason', 'standout', 'prior', 'auto_verdict'])
        for tic in tics:
            v, reason, standout, prior, auto = D[tic]
            assert v in ALLOWED, v
            assert auto == autos[tic].strip(), (tic, auto, autos[tic])
            assert '\n' not in reason and '\n' not in standout
            w.writerow([tic, v, reason, standout, prior, auto])
    rows = list(csv.DictReader(open(f'{OUT}/batch{batch}.csv')))
    print(batch, len(rows), 'rows;', {v: sum(r['verdict'] == v for r in rows) for v in sorted({r['verdict'] for r in rows})})
    print('  overturned:', [(r['tic'], r['auto_verdict'], '->', r['verdict']) for r in rows if r['verdict'] != r['auto_verdict']])
    assert all(r['verdict'] in ALLOWED for r in rows) and len(rows) == 20 and len({r['tic'] for r in rows}) == 20

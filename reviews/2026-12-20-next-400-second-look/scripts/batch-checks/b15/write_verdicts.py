import csv, re
from pathlib import Path
D = Path('/home/user/work/out/dossiers'); OUT = Path('/home/user/work/verdicts')
ALLOWED = {'confirmed', 'probable', 'wrong star or blend', 'alias or wrong period', 'not an eclipse', 'no eclipse recovered', 'hold'}
KT = 'Kostov25-T2; Kostov25 table 2 flag'
V = {}
def add(tic, verdict, reason, standout='', prior=''):
    V[tic] = (verdict, ' '.join(reason.split()), ' '.join(standout.split()), prior)

# ---------------- batch 15 ----------------
add('196556831', 'probable',
    'P=4.69816 d, 2.1-2.5 ppt dip about 1.6-2.4 h wide; only 7 of 31 covered events timed singly but the dip is there in the fold of every one of the 7 sectors (1.5-2.4 ppt each, 3-6 sigma); box S/N 14 against 4 at unrelated periods; period +0.8 sigma and epoch +0.055 cycles (1.7 sigma) from Gaia conjunction A; difference images too weak (S/N<=6, 0 registered fits) so the star is not placed; fold S/N<20: agree with automatic check')
add('209388831', 'probable',
    'P=5.40015 d, V-shaped 4.2-5.8 ppt dip about 1.3-1.9 h wide; 14 timed eclipses in s99-s102 (O-C by sector within 1.5 min) and the same dip in the s38 fold (5.4 ppt, 0.5 h late for the s99-102 line, so P nearer 5.40014); period +1.6 sigma, epoch -0.016 cycles (-1.1 sigma) from Gaia conjunction A; overturned the automatic no-eclipse verdict because its control maximum (15.9) is inflated by three unrelated 10-20 ppt wiggles in the noisy 30-min s11/s38 data, median control is 6.4; capped at probable: fold S/N 18, very crowded field (contamination 0.92), on-star fits in s99/s102 (3.5 and 4.1 arcsec, S/N 11 and 8) but rivals match the pattern almost as well (0.47 vs 0.46; 0.87 vs 0.81; target share 0.58-0.70), s38 single-event image 56 arcsec off at S/N 6',
    'Grazing eclipse missed by the automatic check: real and repeating in 5 sectors (s38, s99-102).',
    'ASAS-SN (classified ROT, not as eclipsing)')
add('435857824', 'confirmed',
    'P=8.06589 d, 65-72 ppt eclipse 4.0 h wide, 8 timed eclipses in 3 sectors (s17,57,84), timing rms 3.6 min; on the star in 3 imaged sectors (0.5-2.4 arcsec, S/N 45-107, no capable neighbour); period -1.2 sigma, epoch -0.026 cycles (-1.8 sigma) from conjunction A; the 5-sigma odd/even and sector depth differences (59-78 ppt per event) come from 50-100 ppt baseline systematics in a 13-15 ppt/point curve, not from a doubled period (the orbit is spectroscopic)',
    '', KT)
add('236769827', 'no eclipse recovered',
    'Nothing at the 10.15 d orbit: box S/N 4.6; the fold is a delta Scuti pulsation (16.565 and 15.102 c/d, 2.7 and 2.0 ppt, steady in 37 sectors) that Astra\'s 3.3-ppt 0.8-h "eclipse" is made of; after prewhitening 8 frequencies per sector the best box near the orbit is 0.26 ppt at z=5.1 against 5-7 at unrelated periods; K1 only 4.3 km/s',
    'Delta Scuti pulsator: f=16.565 and 15.102 c/d (87 and 95 min), 2.7 and 2.0 ppt.',
    'TESS TCEs at 0.2219, 0.4438, 0.2105 d (the pulsation) and 63.9 d; none at the orbit')
add('143759897', 'not an eclipse',
    'P=1.5037 d continuous double wave, half range 19 ppt, minima -21 to -28 and -4 to -10 ppt; no ingress/egress anywhere in 4 sectors; second harmonic steady (11-12 ppt, phase 162-178 deg over 2019-2026, ellipsoidal-like), first harmonic changes (6.6-11.2 ppt, phase wanders 35 deg) so the "eclipse" times jump +-40-80 min between sectors (spots); minimum 0.17 cycles (3.4 sigma) from Gaia conjunction A; no images: agree with automatic check')
add('250954450', 'confirmed',
    'P=3.167184 d, 44 ppt primary 3.2 h wide and 15-17 ppt secondary at phase 0.5004-0.5007; 11 timed primaries in 2 sectors (s42, s92), rms 1.3 min; on the star in both imaged sectors (0.4-0.5 arcsec, S/N 17 and 115, no capable neighbour); period +1.8 sigma, epoch -0.004 cycles from conjunction A; Gaia predicts secondary at 0.501',
    '', 'Kostov25-T2; TESS TCE at this period; Kostov25 table 2 flag')
add('432668472', 'confirmed',
    'P=9.00862 d, 59-61 ppt flat-bottomed primary 11.7-12.7 h wide, 21-23 ppt secondary at phase 0.499; 5 timed primaries in 2 sectors (s80, s92), rms 1.6 min; on the star in both imaged sectors (0.4 and 2.7 arcsec, S/N 110-191, rival cosine <=0.11); period +0.8 sigma, epoch -0.017 cycles (-0.9 sigma) from conjunction A',
    '', KT)
add('318957182', 'confirmed',
    'P=12.45206 d, 61-64 ppt primary 13.5-14.4 h wide, 27-35 ppt secondary at phase 0.4294 (Gaia e, omega predict 0.435+-0.019); 10 timed primaries in 5 sectors, rms 4.3 min; on the star in 3 imaged sectors (0.4-2.3 arcsec, S/N 23-77, rival cosine <=0.68); period -0.2 sigma, epoch +0.008 cycles from conjunction A',
    'Eccentric eclipsing binary (e cos omega = -0.111 from the secondary at 0.4294, no drift over 4.6 yr: 0.42959, 0.42949, 0.42929, 0.42938 +-0.0005) whose star pulsates: f=5.952 c/d (P=0.1680 d = 4.03 h), amplitude 16-18 ppt in all 5 sectors, with weaker neighbours at 5.892 and 6.014 c/d. That is the ASAS-SN/ZTF 0.168-d "DSCT" period. A high-amplitude delta Scuti star in a 12.45-d eccentric EB.',
    'Kostov25-T2; Kostov25 table 2 flag; ASAS-SN DSCT P=0.168 d and ZTF P=0.168 d (the pulsation, not the eclipse); ATLAS MSINE P=0.84 d')
add('365909410', 'confirmed',
    'P=8.51781 d, 38 ppt eclipse 4.0-4.3 h wide, 11 timed eclipses in 4 sectors, rms 5.5 min; on the star in 3 imaged sectors (0.4-3.8 arcsec, S/N 18-55, rival cosine 0.57-0.68 vs 0.96-0.99); period -0.8 sigma, epoch -0.027 cycles (-1.7 sigma) from conjunction A; no secondary above 3.5 ppt; s102 depth 31 vs 37-38 ppt earlier is the late-sector flux-scale effect seen in other stars, not physics',
    '', KT)
add('203099252', 'confirmed',
    'P=3.85906 d, 21-23 ppt flat-bottomed primary 5.7-6.4 h wide, 10 timed eclipses in 2 sectors (s58, s85), rms 2.9 min, depths 21.0 and 21.3 ppt; shallow secondary about 3 ppt at phase 0.4975 (real in the fold, not counted by the automatic check) on a 2.3-ppt ellipsoidal wave; on the star in both imaged sectors (0.6-0.7 arcsec, S/N 50-61); period +1.0 sigma, epoch +0.066 cycles (1.5 sigma) from conjunction A',
    'Secondary at 0.4975 says the orbit is near circular; Gaia e=0.19+-0.13 (predicted secondary 0.62+-0.08) is too large.',
    KT)
add('89427424', 'no eclipse recovered',
    'No repeating dip at the 16.32 d orbit: the single "event" (BTJD 1342.45, s1) is part of a day of erratic +-20-40 ppt excursions with data gaps in the 30-min sector 1 curve (up/down pattern, not an eclipse shape); s28 and s68 each span a full orbit and stay within 6 ppt; K1 7.5 km/s; no images')
add('268184025', 'not an eclipse',
    'Heartbeat star: at the Gaia period (12.2694 d, +0.3 sigma) a smooth 3.9 ppt dip 20-30 h wide is followed at once by a 3.9 ppt brightening hump (dip at phase 0.99, hump at 0.055, then damped ripples), in all 9 sectors; e=0.49, omega=336 deg predicts exactly this dip-then-hump order around periastron and puts the dip at the conjunction (+0.014 cycles from conjunction B); no flat shoulders, width 0.07 P; images on the star (2.6 and 5.7 arcsec, S/N 17 and 7): agree with automatic check',
    'Heartbeat star with a well-determined orbit (e=0.491+-0.014, K1=60 km/s): 7.8 ppt peak to peak, same amplitude 2019-2025 (the lower s88/89 depths in the automatic table are a detrending effect; raw folds agree). Only orbital harmonics N=4-11 present, no separate tidally excited mode.')
add('355742246', 'no eclipse recovered',
    'Sector 24 curve is unusable (excursions to -370 and -440 ppt just after both orbit starts, 80-100 ppt steps); s51 and s78 show nothing above 9 ppt and the one covered epoch in s51 is flat; box S/N below the unrelated-period controls (248 vs 330); K1 6.9 km/s; no images')
add('302199443', 'no eclipse recovered',
    'The single 17-19 ppt "ingress" at BTJD 2047.82 is the last 4 h of the first s27 orbit (segment ends 2047.996, flux ramps down to -23 ppt at the edge): an end-of-orbit ramp, no egress and no second event; s67 and s92 show nothing; no images')
add('435872414', 'confirmed',
    'P=6.019216 d, 82-88 ppt primary 4.0-4.3 h wide and 8 ppt secondary at phase 0.503; 5 timed primaries in 2 sectors (s17, s57), rms 0.5 min; on the star in both imaged sectors (0.5 and 1.7 arcsec, S/N 54-267); period +1.0 sigma, epoch +0.011 cycles (0.9 sigma) from conjunction A',
    '', KT)
add('387732536', 'confirmed',
    'P=5.045586 d, 139-155 ppt primary 2.4-2.9 h wide, 18-20 ppt secondary at phase 0.497 (2.5 h, seen singly at BTJD 2795.309, 3511.782, 3526.914); 7 timed primaries in 2 sectors (s54, s81), rms 1.3 min; on the star in both imaged sectors (2.0-2.2 arcsec, S/N 124-186); best rival cosine 0.92-0.96 belongs to a 5.8 arcsec star too faint to make the dip; period -0.2 sigma, epoch -0.051 cycles (-1.3 sigma) from conjunction A',
    'The 7 "extra dips" are not a second system: three are the secondary eclipse (their listed phases 0.35/0.25 are wrong, true phase 0.497) and four broad ones in s54 are a 1.00-day scattered-light ripple (f=1.002 c/d, 6.6 ppt, present only in s54).',
    KT + '; ZTF P=0.839 d (0.6 arcsec, not the eclipse period)')
add('138639116', 'wrong star or blend',
    'The 4-ppt, 1.5-h dip found at 14.1477 d (3.2 sigma from the Gaia period, 4 of 20 events) is the contact binary ZTF J193651.92+413012.8, 48.5 arcsec away (VSX EW, Gaia DR4 eclipsing, P=0.264441 d, G=17.1): 14.1477 = 53.500 x 0.264443, and the target curve folded at 0.264443 d shows the EW wave (minima -3.2 and -2.6 ppt) in all 10 sectors; Astra\'s only registered image puts the missing light 52 arcsec off (S/N 5.9, rival cosine 0.84 vs -0.06 for the target); with the EW removed nothing is left at the orbit (best box 0.8 ppt, z=5.2 vs 5-6 at unrelated periods); overturned from no-eclipse because the signal is real and identified',
    'Box search locked on to the 107th multiple of a neighbour\'s half period.')
add('61981423', 'no eclipse recovered',
    'Box S/N 9.8 against 8.7 at unrelated periods; the 21-h wide 5-7 ppt depression is slow baseline wander (events 4.7 and 3.3 ppt in s1/s28, a brightening and nothing in s68/s95), 0.16 cycles (4.9 sigma) from the conjunction; the 27-ppt "dip" at 2084.70 is the run-up to a +60 ppt ramp at the end of the s28 orbit; no images')
add('346347643', 'confirmed',
    'P=4.26220 d, 17-20 ppt eclipse 2.4-2.6 h wide, 8 timed eclipses in 2 sectors (s66, s93), rms 3.8 min; registered images on the star in both (2.1+-3.1 and 0.7+-3.3 arcsec, S/N 5.3 and 6.7) and they prefer the target (cosine 0.95-0.96) over the G=9.6 star 14.5 arcsec away that holds 11x the light (cosine 0.71); period +1.3 sigma, epoch +0.020 cycles (0.9 sigma) from conjunction A; depth is on a curve corrected for contamination ratio 9.9 (raw 3x3 depth 1.5 ppt); the "secondary" at phase 0.66 is one noisy stretch in s93 (2-3 ppt in two bins), not accepted',
    'Weakest placement among the confirmed: image S/N only 5-7 beside a star 11 times brighter at 14.5 arcsec; the orbit tie (period and conjunction) is what makes it safe.',
    'TESS TCE at this period')
add('387704387', 'confirmed',
    'P=1.667821 d, 12-13 ppt eclipse 1.5-1.65 h wide on a 3.5-ppt ellipsoidal wave; 18 timed eclipses in 2 sectors (s54, s81), rms 4.3 min; on the star in both imaged sectors (0.9 and 3.0 arcsec, S/N 16-25, rival cosine 0.72-0.78 vs 0.96-0.98); period -0.1 sigma, epoch +0.031 cycles (1.8 sigma) from conjunction A; no secondary above 1 ppt')

# ---------------- batch 16 ----------------
add('267288588', 'not an eclipse',
    'Heartbeat star with a tidally excited oscillation, not an eclipse: the 3.5-ppt "primary" and the 2.9-ppt "other dip" at phase 0.843 are both troughs of an oscillation at exactly 19.00 times the orbital frequency (2.8055 c/d, 8.56 h, 1.6-2.1 ppt, same phase in all 6 sectors 2019-2026; 19 x 0.843 = 16.0); with it removed the fold is a +3.3 ppt hump at phase 0.92 followed by a smooth -2.0 ppt dip at phase 0.00 with slow recovery to 0.04 (12 h, no flat shoulders), the hump-then-dip that e=0.54, omega=216 deg predicts with the dip at the conjunction (+0.016 cycles from B), and the hump-to-dip ratio fits a non-eclipsing tilt near 50 deg in the standard tidal-distortion formula; period +0.4 sigma; overturned the automatic confirmed, whose brightening window (within 2 T14 of the dip) stops just short of the hump 13 h before it',
    'Heartbeat star with a tidally excited mode at the 19th orbital harmonic: f=2.8055 c/d (N=19.001), amplitude 1.6-2.1 ppt, phase locked to within 6 deg over 6.7 years; heartbeat hump +3.3 ppt at phase 0.92, dip -2.0 ppt at phase 0.00; Gaia e=0.541+-0.035, P=6.7726 d, K1=60 km/s. Weaker power at N=4-7.')
add('81623224', 'not an eclipse',
    'Single spot wave of 5-11 ppt near the orbit period: per-sector periods 2.64-2.67 d against the orbit 2.6556 d, phase wanders by more than 180 deg between sectors (no stable epoch: fitted period 12.6 sigma off, epoch 0.2 cycles from conjunction); small steady second harmonic 2.2 ppt (ellipsoidal-like); no dip with ingress/egress; a G=13.2 star 6.7 arcsec away shares the aperture; no images: agree with automatic check')
add('141110149', 'probable',
    'P=12.84983 d, V-shaped 2.7-3.7 ppt primary about 6 h wide in both sectors (s61, s88; 2.70+-0.21 and 2.64+-0.21 ppt), 4 timed eclipses, rms 8.7 min; secondary 1.2-1.7 ppt at phase 0.561 in both sectors (Gaia predicts 0.541+-0.029); registered images on the star in both (0.6 and 3.1 arcsec, S/N 7-9, rival cosine 0.89-0.93 vs 0.97); period -1.3 sigma, epoch -0.006 cycles from conjunction B; fold S/N 18 (Astra 19) is under 20: agree with automatic check',
    'Shallow secondary at phase 0.561 (about 1.5 ppt, 4 and 6 sigma in the two sectors): e cos omega = +0.096, in line with Gaia e=0.079.',
    'TESS TCE at this period')
add('389253488', 'not an eclipse',
    'P=1.5090 d continuous double wave, half range 14 ppt (minima -10 to -22 and -1 to -5 ppt); first harmonic changes between sectors (4-11 ppt, minimum drifts, deepest minimum at phase 0.07), second harmonic steady (6-8 ppt, phase -115 to -135 deg in 7 sectors, ellipsoidal-like but 0.12 cycles from the Gaia conjunction); nothing sharp left after the wave; no images: agree with automatic check')
add('91775881', 'confirmed',
    'Real total eclipse on a strong ellipsoidal wave: P=2.525395 d, flat-bottomed primary 14.7 ppt below the wave fitted outside eclipse (Astra 11.0 ppt with her wave model), 8.5-8.8 h long with 1.2-h ingress/egress steps, and a flat 4.3 ppt secondary of the same length at phase 0.4998; identical in all 5 sectors (39 timed primaries in Astra\'s fit, rms 1.4 min; ellipsoidal cos2 term 14.8-15.4 ppt); on the star in 3 imaged sectors (0.1-0.2 arcsec, S/N 56-69, no rival); Gaia G repeat deficit 37 ppt; period -1.1 sigma, epoch -0.05 cycles (-1.4 to -1.9 sigma) from conjunction A; overturned the automatic heartbeat verdict: its 3-harmonic wave removal swallowed the long flat eclipse and left only the ingress/egress as "brightenings"',
    'Totally eclipsing pair with a small faint companion: transit 14.7 ppt (radius ratio about 0.12), flat occultation 4.3 ppt (companion gives 0.4% of the TESS light), eclipse lasts 0.145 of the orbit so (R1+R2)/a is about 0.44, ellipsoidal semi-amplitude 15 ppt; K1=42 km/s. A swollen primary with a low-mass companion; radius ratio and companion light can be read straight off the flat bottoms. Orbit is circular (secondary at 0.4998) although Gaia gives e=0.15+-0.14.',
    KT)
add('187194080', 'not an eclipse',
    'Spot wave of 3.6-6.2 ppt at about the orbit period (per-sector periods 2.37-2.54 d vs 2.3893 d), phase different in every sector, plus a small steady second harmonic (1.7-3.7 ppt, ellipsoidal-like); box S/N is higher at half the orbit (54 vs 39); only 1 of 36 covered epochs gives a dip; no ingress/egress; no images: agree with automatic check')
add('429061827', 'confirmed',
    'P=5.524500 d, 10.4-10.7 ppt eclipse 3.3 h wide, 8 timed eclipses in 2 sectors (s59, s86), rms 0.7 min, depths 10.4 and 10.1 ppt; on the star in both imaged sectors (0.2 and 0.9 arcsec, S/N 31-42); the only close rival (4.8 arcsec, cosine 0.97 vs 0.99) is too faint to make the dip; period +1.6 sigma, epoch +0.026 cycles (1.9 sigma) from conjunction A; secondary 0.8 ppt at phase 0.4996 (Astra, and a second TCE); the automatic "other dip" at 0.047 is the primary\'s shoulder',
    '', 'Kostov25-T2; TESS TCE at this period; Kostov25 table 2 flag')
add('248093572', 'probable',
    'P=15.16125 d, 23-29 ppt eclipse 7.8-8.1 h wide; only 3 timed eclipses in 2 sectors (BTJD 2311.475 and 2326.647 in s37, 4115.674 in s101), the first one inside a stretch of 20-80 ppt single-point spikes; on the star in both imaged sectors (1.4 and 2.1 arcsec, S/N 23-42); period +2.5 sigma, epoch +0.021 cycles (0.7 sigma) from conjunction A; s10 has no covered epoch; fewer than 4 timed eclipses: agree with automatic check',
    'The 10 "extra dips" in s37 are noise (BTJD 2309.4-2316.6 is full of one-point 20-80 ppt drops). No secondary: the 4-ppt "other dip" at 0.874 is one bin; Gaia e=0.45 predicts 0.75+-0.04.',
    KT)
add('387120104', 'confirmed',
    'P=17.134733 d, 324-337 ppt primary 5.9-6.4 h wide and 130-138 ppt secondary at phase 0.7065-0.7078 (Gaia e=0.40, omega=33 deg predict 0.713+-0.035); 4 timed primaries in 2 sectors (s54, s81), rms 0.1 min; on the star in both imaged sectors (1.9 and 2.4 arcsec, S/N 163-537, no capable neighbour); period -1.3 sigma, epoch +0.0001 cycles from conjunction A',
    'Deep eccentric eclipsing binary: secondary at phase 0.707 gives e cos omega = +0.326, matching the Gaia orbit (0.332).',
    KT)
add('144873362', 'confirmed',
    'P=7.975994 d, 18-22 ppt flat-bottomed eclipse 4.8-5.2 h wide, 15 timed eclipses in 5 sectors, rms 4.0 min; registered images on the star in 3 sectors (1.8-4.4 arcsec, S/N 30-35); the rival that matches the pattern as well (cosine 0.96-0.97, share 0.37-0.76) is a G=16.6 star 7 arcsec away that is too faint to make the dip, the capable 8.7 arcsec G=15.7 star fits worse (0.85-0.92 vs 0.95-0.98); period -0.4 sigma, epoch +0.060 cycles (1.5 sigma) from conjunction A; the 26 extra dips are the known neighbour binary, see standout',
    'A second, deeper eclipse series in the same curve: 50-75 ppt, 4.2-4.7 h, at BTJD 1630.787, 1644.891, 1651.932, 2335.481, 2342.540, 2349.585, 2356.634, 3075.428, 3089.519, 4132.480, 4167.712, 4174.761, i.e. P=7.04702 d, with a 10-20 ppt secondary at phase 0.49-0.50. It is TIC 144882339, 30.3 arcsec away (G=12.2; Gaia DR4 eclipsing P=7.04717, IJspeert24 P=7.0478; VSX gives 5.2854 d, which is wrong). Unrelated to the 7.976-d orbit of the target.',
    KT + '; (IJspeert24 and VSX/Gaia eclipsing entries at 30.3 arcsec are the neighbour TIC 144882339, P=7.047 d, not this star)')
add('328040799', 'wrong star or blend',
    'The 5-ppt dips are the eclipsing binary ZTF J220542.23+542107.3, 40.6 arcsec away (VSX EA, Gaia DR4 eclipsing P=3.49532 d, G=16.6): fitted period 13.98132 d = 4 x 3.49533 d, 19 sigma from the Gaia orbit (14.0203 d), epoch 0.16 cycles (16 sigma) from the conjunction, and the fold shows 8 equal dips per 13.98 d (primary and secondary of the neighbour, 4-5 ppt each); two registered images put the missing light 41-42 arcsec off at S/N 25-33 (rival cosine 0.94-0.97, target share 0); with the neighbour\'s eclipses masked nothing is left at the target\'s orbit (0.97 ppt, z=7.0 vs 6.3-8.1 at unrelated periods): agree with automatic check')
add('430856704', 'no eclipse recovered',
    'Box S/N 6.8 against 5.4 at unrelated periods; the fold is a delta Scuti pulsation (9.80 c/d = 2.45 h, 3.1-3.6 ppt, steady in 4 sectors) from which the 4-ppt 1.2-1.7 h "dips" are cut; after prewhitening the best box near the 9.378 d orbit is 0.97 ppt at z=9.4 against 7.4-8.8 at unrelated periods; epoch 0.29 cycles from the conjunction; K1 4.2 km/s, Tmag 8.4: agree with automatic check',
    'Delta Scuti pulsator: f=9.80 c/d (2.45 h), about 3.5 ppt.')
add('242681986', 'confirmed',
    'P=8.328876 d, 15-16 ppt eclipse 2.4 h wide, 4 timed eclipses in 2 sectors (1 in s54, 3 in s81), rms 0.6 min; secondary 4-5 ppt at phase 0.509 (Gaia predicts 0.544+-0.052); on the star in both imaged sectors (1.3 and 3.1 arcsec, S/N 17 and 9, rival cosine 0.70-0.85 vs 0.94-0.98); Gaia G repeat deficit 13 ppt; period +0.4 sigma, epoch +0.022 cycles (0.9 sigma) from conjunction A; just meets the 4-eclipse minimum',
    '', 'TESS TCE with a wrong period (12.422 d = 1.49 x ours, 12 ppt, 2.2 h: the same dip, mislinked)')
add('98289508', 'not an eclipse',
    'P=1.3929 d continuous wave, half range 14 ppt, one deep minimum (-13 to -21 ppt) and a shallow one; first harmonic changes between sectors (5.5-11.5 ppt, phase 84-158 deg), second harmonic steady (7-10 ppt, phase 74-82 deg in 6 sectors, ellipsoidal-like); events timed only in s7; minimum 0.18 cycles (5 sigma) from the Gaia conjunction; no ingress/egress; no images: agree with automatic check')
add('178296734', 'confirmed',
    'P=8.812047 d, 105-110 ppt primary 3.9-4.0 h wide and 9.1-9.3 ppt secondary at phase 0.2976-0.2977 (Gaia e=0.333, omega=170 deg predict 0.295+-0.007); 4 timed primaries in 2 sectors (1 in s54, 3 in s81), rms 0.2 min; on the star in both imaged sectors (0.5 and 0.9 arcsec, S/N 112-135); period -0.7 sigma, epoch -0.002 cycles from conjunction A',
    'Eccentric eclipsing binary with the secondary at phase 0.2976 (e cos omega = -0.318), agreeing with Gaia to 0.003 in phase; secondary phase identical in s54 and s81 (0.29771+-0.00024, 0.29764+-0.00014). Separately, one brightening of +17.6 ppt lasting 5 h at BTJD 3524.78 (s81; 1.5-h rise, 3-h decline, phase 0.67, near apastron): single event, a slow flare or an asteroid crossing the aperture, not a heartbeat.',
    KT + '; TESS TCE with a wrong period (15.01 d = secondary to next-but-one primary, same eclipse)')
add('254300468', 'confirmed',
    'P=2.737263 d, 39 ppt eclipse (wave removed; 47-48 ppt below the local shoulders) 4.5-4.6 h wide on a 16-22 ppt ellipsoidal wave, secondary about 5 ppt at phase 0.500; 22 timed eclipses in 3 sectors (s29, s69, s96), rms 2.1 min; on the star in 3 imaged sectors (0.1-0.2 arcsec, S/N 62-103, no neighbours); period -0.9 sigma, epoch -0.052 cycles (-1.7 sigma) from conjunction A',
    'The 27% depth drop to s96 (48.4, 44.8, 35.6 ppt) is not physical: in s96 the primary (38.4 vs 47-49 ppt local), the secondary (11.1 vs 12.6-13.9) and the ellipsoidal amplitude (19.7 vs 24.6-27.6) are all scaled by the same 0.80, on an isolated star (contamination 0.0008). Same 0.8 factor in s103 of TIC 48712838 and about 0.83-0.85 in s101-s103 of three more stars: a flux-scale problem in the newest sectors.',
    'Kostov25-T2; TESS TCE at this period; Kostov25 table 2 flag')
add('48712838', 'confirmed',
    'P=2.180820 d with two near-equal eclipses per orbit (shortlist had folded on half): 30 ppt below the local shoulders at phase 0 and 31 ppt at phase 0.5000 (18-21 ppt each after wave removal), 4.1-4.5 h wide, on a 20-24 ppt ellipsoidal wave; 48 timed primaries in 5 sectors, rms 3.5 min; on the star in 3 imaged sectors (0.5 arcsec, S/N 26-90, rival cosine <=0.47); period +2.0 sigma, epoch 0.003 cycles from a conjunction (the second-look fit put its phase 0 on conjunction A, Astra on B; the eclipse on B is the deeper one by 0.6-1.2 ppt in 4 of 5 sectors and equal in s12, so B is the primary); TCE is at half the orbit',
    'Eclipses of almost equal depth (ratio 0.97-0.98) in an SB1. The s103 depth drop (15.4 vs 21-23 ppt) is the same 0.81 scaling of everything (both eclipses and the ellipsoidal wave) seen in s96 of TIC 254300468: instrumental.',
    'Kostov25-T2; TESS TCE at half this period (1.0904 d); Kostov25 table 2 flag')
add('210412498', 'confirmed',
    'P=17.36979 d, 195 ppt primary 6.4-6.8 h wide and 35.5 ppt secondary at phase 0.6481 (Gaia e=0.21, omega=10 deg predict 0.632+-0.013); 4 timed primaries in 2 sectors (s55, s82), rms 0.6 min; on the star in both imaged sectors (0.9 arcsec, S/N 258-416); period -1.8 sigma, epoch -0.012 cycles (-1.8 sigma) from conjunction A',
    'Eccentric: secondary at 0.6481 (e cos omega = +0.233; Gaia gives 0.208), stable between s55 and s82 (0.64816+-0.00004, 0.64809+-0.00007). The published IJspeert24 entry for this 17.37-d signal sits on TIC 210412469, 75 arcsec away; the difference images put it on this star (0.9 arcsec at S/N 416), so the catalogue has the wrong host.',
    'IJspeert24 lists the same eclipse (P=17.366 d) under the neighbour TIC 210412469, 75 arcsec away; this star is the host')
add('467005980', 'confirmed',
    'P=7.620554 d (SB2), 141 ppt primary and 75-79 ppt secondary at phase 0.4999, each 7.8-8.5 h wide; 5 timed primaries in 2 sectors (s55, s81), rms 0.6 min; on the star in both imaged sectors (0.2 arcsec, S/N 220-332, no neighbours); period -0.4 sigma, epoch -0.0001 cycles from conjunction B; the 5-sigma odd/even difference is the 2% s55/s81 depth difference (137.2 vs 140.4 ppt), not a doubled period; the two 3.4-ppt "extra dips" are baseline ramps at a segment start (2797.2) and end (3531.5) right beside a primary eclipse, not real',
    '', 'TESS TCE at half this period (3.8100 d)')
add('330394821', 'no eclipse recovered',
    'No repeating dip at the 13.59 d orbit (box S/N 51 vs 50 at unrelated periods; of 3 covered epochs one is a 32-ppt dip and two are flat); the 17 dips of 10-40 ppt are confined to s55 (box-like dips repeating daily, e.g. BTJD 2816-2818) and to the first and last day of the second s56 orbit (double dips at 2837.3/2837.7 and 2851.9/2852.2); the rest of s56 and all of s82 are flat to 1 ppt: scattered-light systematics, not eclipses; K1 5.1 km/s; no images: agree with automatic check',
    'Sectors 55-56 of this star carry strong background systematics (daily box-shaped dips up to 18 ppt in s55; paired 25-40 ppt dips one day after orbit start and one day before orbit end in s56).')

# ---------------- write ----------------
for b in (15, 16):
    txt = (D / f'batch{b}.txt').read_text()
    blocks = re.split(r'(?m)^(?==== TIC )', txt)
    rows = []
    for blk in blocks:
        m = re.match(r'=== TIC (\d+)', blk)
        if not m:
            continue
        tic = m.group(1)
        a = re.search(r'(?m)^AUTOMATIC CHECK[^:]*: ([^|]+?) \|', blk)
        auto = a.group(1).strip()
        assert auto in ALLOWED, (tic, auto)
        v, reason, standout, prior = V[tic]
        assert v in ALLOWED, (tic, v)
        assert '\n' not in reason
        rows.append([tic, v, reason, standout, prior, auto])
    with open(OUT / f'batch{b}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['tic', 'verdict', 'reason', 'standout', 'prior', 'auto_verdict'])
        w.writerows(rows)
    print(b, len(rows))
used = set()
for b in (15, 16):
    with open(OUT / f'batch{b}.csv', encoding='utf-8') as f:
        r = list(csv.DictReader(f))
    assert list(r[0].keys()) == ['tic', 'verdict', 'reason', 'standout', 'prior', 'auto_verdict']
    assert len(r) == 20 and all(x['verdict'] in ALLOWED and x['auto_verdict'] in ALLOWED for x in r)
    used |= {x['tic'] for x in r}
    from collections import Counter
    print(b, Counter(x['verdict'] for x in r))
    for x in r:
        if x['verdict'] != x['auto_verdict']:
            print('  overturned', x['tic'], x['auto_verdict'], '->', x['verdict'])
assert used == set(V), set(V) ^ used

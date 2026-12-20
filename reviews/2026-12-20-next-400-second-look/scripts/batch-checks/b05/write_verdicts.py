import csv, re, os

ALLOWED = {'confirmed', 'probable', 'wrong star or blend', 'alias or wrong period', 'not an eclipse', 'no eclipse recovered', 'hold'}
R = {}


def add(batch, tic, verdict, reason, standout='', prior=''):
    R.setdefault(batch, []).append([tic, verdict, reason, standout, prior])


# ------------------------------------------------------------------ batch 05
add('05', '459276823', 'confirmed',
    'P=5.08774 d, 21 ppt flat-bottomed, T14 5.2 h; 8 timed eclipses in 3 sectors (fold S/N 105), timing rms 3.2 min; on the star in both imaged sectors (1.4 and 2.8 arcsec; rival pattern 0.73 vs 0.98); period +1.15 sigma, epoch -0.015 cycles from Gaia conjunction A (z -0.9). Agree with the automatic check.',
    'Possible shallow secondary, 1.1 ppt near phase 0.44 (S/N 6), where Gaia e and omega predict 0.423+-0.024; not secure.',
    'Kostov25-T2')
add('05', '114445011', 'confirmed',
    'P=6.73599 d, 20-24 ppt V-shaped, T14 6.4 h; 5 timed eclipses in 2 sectors (s80, s92; a partial one in s54), fold S/N 76; secondary ~8 ppt at phase 0.504 (Gaia predicts 0.495+-0.020); on the star in 2 sectors (0.8, 2.6 arcsec); period -0.5 sigma, epoch -0.009 cycles from conjunction A (z -0.8). My template timing gives rms 2.8 min; the automatic 10.9 min rms and 5.9-sigma odd/even came from one distorted event and the sector depth difference.',
    'Primary 24 ppt in s80 vs 20 ppt in s92 (crowded field, 98 Gaia sources in 60 arcsec; probably aperture). Secondary shape and time jitter by 0.5-1 h between events on a baseline with correlated noise, so the reported secondary phase drift 0.5074 -> 0.5030 (s54 -> s92) is not secure.',
    '')
add('05', '440436006', 'confirmed',
    'P=18.56771 d, 72 ppt, T14 6.4 h; 4 timed eclipses in 2 sectors (S/N 228), rms 1.8 min; secondary 6.7 ppt at phase 0.474 (one event, s73; Gaia predicts 0.439+-0.070); on the star in 2 sectors (1.0 and 0.9 arcsec, S/N >100; rival 0.91 vs 0.99); period -0.1 sigma, epoch -0.038 cycles from conjunction A (z -0.8).',
    '',
    'Kostov25-T2 (the table also lists the neighbours TIC 440439807 at 11.3 arcsec and TIC 440436027 at 29.6 arcsec)')
add('05', '378050841', 'not an eclipse',
    'Smooth wave: the dip is 14 h wide (0.24 of the period), 4.6 ppt, 2.5-7.5 ppt from sector to sector; the photometric period 2.5331 d is 24 sigma from the Gaia orbit (2.53121 d) and the minima wander by +-160 min: rotational modulation near, not at, the orbit. No difference images.',
    'The two listed extra dips (BTJD 1775.22 and 1813.25) are end-of-orbit ramps.',
    '')
add('05', '214710788', 'no eclipse recovered',
    'Box S/N 8 against 6 at unrelated periods; the two "timed" events are a 0.8 ppt wiggle (s28) and a start-of-orbit ramp (s96, BTJD 3925.8); nothing repeats at 16.15 d in 5 sectors (scatter 1.1 ppt per point). No difference images.',
    '', '')
add('05', '312983434', 'confirmed',
    'P=12.68465 d, 31.6 ppt, T14 6.4 h; 7 timed eclipses in 3 sectors (S/N 212), rms 2.8 min; on the star in 3 sectors (0.1-0.6 arcsec, S/N 71+; rival 0.91 vs 0.99); period -2.1 sigma, epoch +0.006 cycles from conjunction A (z 0.5).',
    'Shallow secondary 1.5-1.8 ppt at phase 0.441, where Gaia (e=0.13, omega=154) predicts 0.428+-0.020. Event 28 (amplitude 2.05) and the dips at BTJD 3288.0-3288.1 are segment-start ramps in s73, not real.',
    '')
add('05', '250297978', 'confirmed',
    'P=10.24555 d, 251 ppt, T14 4.0 h; 6 timed eclipses in 3 sectors (S/N 800), template timing rms 0.2 min (no timing variation); secondary 37 ppt at phase 0.5171; on the star in 2 sectors (0.5 and 0.2 arcsec, S/N 370+), no Gaia source in 60 arcsec able to make the dip; period +1.0 sigma, epoch +0.025 cycles from conjunction A (z 2.5).',
    'Secondary at phase 0.5171, stable to 0.0001 over s42-s92, against the Gaia prediction 0.564+-0.017 (2.8 sigma): e cos(omega) = +0.027 observed vs +0.10 from Gaia (e=0.10, omega=359), so the Gaia eccentricity looks too high.',
    'Kostov25-T2; TESS TCEs (5.303 and 15.54 d, which mix primary and secondary)')
add('05', '304754471', 'not an eclipse',
    'Dip 21 h wide (0.12 of the period), 6 ppt, with a 1.7 ppt hump before it and a slow recovery (heartbeat-like shape, Gaia e=0.44), but the minima scatter by 100 min rms and the depth by 5-9 ppt between sectors; the missing light sits 6.9+-0.6 arcsec (s56) and 15.4 arcsec (s55, S/N 13) from the star.',
    '', '')
add('05', '1340608', 'probable',
    'Real eclipses at the Gaia orbit: P=7.83019 d (-0.9 sigma), epoch +0.009 cycles from conjunction A (z 0.5); four eclipses of 15-18 ppt, T14 2.4 h in s89 (rms 1 min) and four weak ones (~1.5 ppt) in s62; on the star in s89 (0.6 arcsec, S/N 22) but a 2.0 arcsec G=17.5 neighbour fits as well (0.983 vs 0.992) and only one sector is imaged, so probable. The automatic "no eclipse recovered" was caused by the unusable s99 curve (scatter 343 ppt), which I dropped.',
    'Eclipses switching on: depth 0.0+-0.8 and 0.5+-0.6 ppt at the two covered epochs in s35 (2021), 0.96, 1.73, 1.14, 2.11 (+-0.5) ppt in s62 (2023), then 15.2, 15.9, 16.6, 17.8 (+-0.5) ppt at four consecutive eclipses in s89 (2025; +0.9 ppt per cycle). Independent 3x3 pixel depth 1.3 ppt (s62) vs 14.6 ppt (s89). The orbit plane is turning: third-body candidate.',
    '')
add('05', '171163433', 'not an eclipse',
    'Continuous double wave at the orbit (P=1.48445 d, half range 3.6 ppt, minima -5.7 and -1.4 ppt at phases 0 and 0.5); the "dip" is 0.25 of the period wide and its time wanders by +-20 min between sectors: ellipsoidal or spot variation with no eclipse edges. No difference images.',
    '', '')
add('05', '68468595', 'probable',
    'Shallow eclipse on the Gaia orbit: P=3.68764 d (-0.5 sigma), epoch +0.030 cycles from conjunction A (z 1.5); 3.1+-0.2 ppt, 1.6-2 h wide, present in each of 4 sectors (5.7, 3.1, 3.1, 2.6 ppt) and absent at control phases. Single events are only ~3 sigma each and cannot be timed, so the 25 min "timing scatter" behind the automatic hold is noise, not instability. Fold S/N 14.5 (<20) and one weak image sector (6.1+-4.5 arcsec, S/N 5.9): probable.',
    'Odd and even cycles 3.7+-0.3 vs 2.5+-0.3 ppt (3.2 sigma); worth a recheck with more data.',
    'TESS TCE at this period (3.68827 d, 2.9 ppt)')
add('05', '468389396', 'not an eclipse',
    'Orbital wave only: P=1.71092 d, half range 4.8 ppt, one broad minimum of -7.5 ppt at phase 0 and a shallow one at 0.5; nothing is left once the wave is removed (0 of 53 covered events). No difference images.',
    '', '')
add('05', '286175283', 'confirmed',
    'P=4.58968 d, 57 ppt, T14 2.4 h; 11 timed eclipses in 3 sectors (S/N 44), rms 5 min at 9.7 ppt scatter; secondary 16 ppt at phase 0.499; on the star in 3 sectors (0.1-0.7 arcsec, S/N 37-89, rival <0.2); period +1.6 sigma, epoch +0.026 cycles from conjunction A (z 1.6).',
    'Secondary at 0.499 against the Gaia prediction 0.542+-0.023 (1.9 sigma).',
    'Kostov25-T2; TESS TCE at this period')
add('05', '290361184', 'confirmed',
    'Narrow eclipse on a 20 ppt orbital wave: with the wave removed sector by sector, a 10 ppt V-shaped dip 4 h wide sits at phase 0 in all three sectors (9.7, 10.1, 10.4 ppt); Astra timed 25 eclipses in 3 sectors (rms 7 min, S/N 50); on the star in 3 sectors (0.5-2.0 arcsec, rival <0.53); P=2.48696 d is +2.3 sigma from Gaia, epoch +0.025 cycles from conjunction A (z 0.9). The automatic "not an eclipse" came from my wave fit absorbing the eclipse.',
    'Unequal wave minima outside eclipse (-25 ppt at phase 0, -4 ppt at 0.5; cos1 -13.5, cos2 -12.3 ppt): ellipsoidal plus a reflection or spot term; a ~1 ppt dip at phase 0.5 may be the secondary.',
    '')
add('05', '117804123', 'confirmed',
    'P=8.14585 d, 17.5 ppt V-shaped, T14 6.4 h; 7 timed eclipses in 2 sectors (S/N 93), rms 0.9 min; on the star in 2 sectors (0.0 and 1.4 arcsec; rival 0.82 vs 0.99); period -0.15 sigma, epoch -0.034 cycles from Gaia conjunction B (z -2.5).',
    'Eccentric single-eclipse system (e=0.45, omega=321): the eclipse is at conjunction B, where the stars are 1.8 times closer than at A; nothing above ~1.5 ppt at the other conjunction (phase 0.274+-0.048, covered). Depth 18.0 ppt in s18 vs 15.3 ppt in s58.',
    'none on the star itself; Kostov25-T2 lists the neighbour TIC 117804128 at 23.9 arcsec, possibly this signal')
add('05', '348278927', 'confirmed',
    'P=10.10486 d, 60 ppt, T14 6.4 h; 7 timed eclipses in 3 sectors (S/N 282), rms 3 min; secondary 24 ppt at phase 0.5003 (Gaia predicts 0.465+-0.054); on the star in s59 and s73 (1.3 and 0.5 arcsec, S/N 120+, rival <0.17), s86 at 5.9 arcsec (neither on nor off); period +0.95 sigma, epoch -0.014 cycles from conjunction A (z -0.6).',
    '',
    'Kostov25-T2; ATLAS variable (class "dubious") at 0.1 arcsec')
add('05', '138711330', 'confirmed',
    'P=4.57115 d, 9.3 ppt, T14 2.4 h; 9 timed eclipses in 2 sectors (S/N 34), rms 3 min; on the star in 2 sectors (2.5 and 1.5 arcsec, S/N 16), no other Gaia source able to make the dip within 60 arcsec; period +0.7 sigma, epoch +0.013 cycles from conjunction A (z 0.4).',
    'The two listed extra dips (BTJD 2609.97, 1921.83) are a segment-start ramp and a slow baseline drift, not eclipses.',
    'Kostov25-T2; TESS TCE at this period')
add('05', '70663347', 'probable',
    'P=8.73466 d, 14.5 ppt flat-bottomed, T14 6.9 h; 6 timed eclipses in 3 sectors (S/N 107), rms 2.4 min; period -2.1 sigma, epoch +0.001 cycles from conjunction A (z 0.04). On the star in s59 (0.2 arcsec, S/N 42) and s19 (1.7 arcsec), but the s73 fit puts the missing light 10.7+-1.7 arcsec away, 4.8 arcsec from the 8.3 arcsec G=16.6 neighbour (which would need a 71 percent eclipse): one sector off caps this at probable. The depth is the same in all sectors (15.6, 14.3, 15.0 ppt), so s73 looks like a registration outlier.',
    'Flat-bottomed 1.45 percent dip with K1=15.6 km/s: a small M-dwarf companion (roughly 0.15-0.2 Msun) crossing the star.',
    'ExoFOP CTOI 70663347.01 (8.73364 d)')
add('05', '123482865', 'confirmed',
    'P=6.55622 d, 2.9 ppt flat-bottomed, T14 2.9 h; 14 timed events in 5 sectors (S/N 42); on the star in 2 imaged sectors (1.3 and 1.2 arcsec, S/N 8-10; rival <0.64); period -0.8 sigma, epoch -0.016 cycles from conjunction A (z -1.2). The timing chi2 of 168/12 reflects underestimated errors on 3 ppt events (rms 9 min in my fit, 5.7 min in Astra\'s), not a trend.',
    'This is TOI-569 b, the known transiting brown dwarf (K1=5.6 km/s): the Gaia orbit and the transit agree in period and phase.',
    'ExoFOP TOI 569.01 CP 6.5562078 d (TOI-569 b, known transiting brown dwarf; SIMBAD CD-41 3255B); TESS TCE at this period')
add('05', '456771841', 'confirmed',
    'P=6.01378 d, 50 ppt, T14 6.4 h; 11 timed eclipses in 3 sectors (S/N 317); period +1.6 sigma, epoch -0.009 cycles from conjunction A (z -1.0); no Gaia source within 60 arcsec can make the dip. On the star in s82 (0.13 arcsec, S/N 137) and close in s56 (5.3 arcsec); the s55 "off" fit (34.9 arcsec with pattern match 0.16) is a failed WCS registration, since my pixel fit puts the missing light 0.1 arcsec from the star\'s own image in s55, so I do not count it as off and overturn the automatic "probable".',
    'The real secondary is 4 ppt at phase 0.501 (Astra; TCE at twice the period); the 10.6 ppt "secondary" at phase 0.679 and the 113 ppt dip at BTJD 2852.23 in my record are start- and end-of-orbit ramps in s56, which also lower the s56 depth (44 vs 52-54 ppt).',
    'Schanche19 SuperWASP candidate flagged EB (1SWASP J220021.08+173413.1, 0.3 arcsec); TESS TCE at this period')

# ------------------------------------------------------------------ batch 06
add('06', '60676064', 'confirmed',
    'P=1.109509 d, 40 ppt flat-bottomed, T14 2.5 h; 56 timed eclipses in 3 sectors (S/N 104), rms 0.8 min; on the star in 3 sectors (0.1-0.6 arcsec, S/N 44-172), no Gaia source able to make the dip within 60 arcsec; period -1.0 sigma, epoch -0.019 cycles from conjunction A (z -0.8).',
    'Out-of-eclipse wave of +-20 to 28 ppt inside single sectors (6.5 ppt in the mean fold) with unequal maxima and drifting phase: spots. Secondary of 3-4 ppt at phase 0.49 on top of the wave (TCE at half the period, 2.9 ppt). Depth 39.8, 43.4, 36.3 ppt by sector. The listed extra dips are wave troughs.',
    'Kostov25-T2; TESS TCE at this period; ATLAS variable (class "dubious") at 0.1 arcsec')
add('06', '26173467', 'probable',
    'Narrow grazing eclipse that my box search (shortest box 1.5 h) missed: with the 0.8 ppt orbital wave removed, a 2.6 ppt dip 1.3 h wide sits at phase 0 in all three sectors (2.7, 2.9, 2.4 ppt); Astra timed 8 eclipses in 2 sectors (rms 1.1 min, fold S/N 21) at P=3.647159 d (-1.0 sigma), epoch -0.004 cycles from conjunction A (z -1.1). Isolated star, but there is no registered difference image (my single pixel fit has S/N 4), so probable. Overturns the automatic "not an eclipse", which measured the wave.',
    '', '')
add('06', '190223929', 'probable',
    'P=8.52178 d, 4.5 ppt, T14 2.4 h; 6 timed eclipses in 3 sectors (S/N 20), rms 7 min; period +0.8 sigma and epoch +0.0002 cycles from conjunction A (error 0.0045), an excellent tie to the Gaia SB1. But only one imaged sector (5.1+-3.6 arcsec, S/N 5), and the 2.8 arcsec companion TOI-1698 B (G=12.5) fits the missing light as well (0.971 vs 0.947): probable.',
    'ExoFOP gives TOI-1698.01 a period of 17.04198 d, twice the Gaia orbit; eclipses are seen at both parities (cycles -130, -128, 0, 40 and -1, 39), so the period is 8.5218 d. Depth 3.3 (s20), 4.3 (s60), 5.1 (s73) ppt, probably changing dilution by the 2.8 arcsec companion.',
    'Tarrants & Mendes 2023 (EB); Kostov25-T2; ExoFOP TOI 1698.01 PC 17.04198 d (twice our period)')
add('06', '192454090', 'confirmed',
    'P=3.71198 d, 12 ppt V-shaped, T14 3.3 h; 17 timed eclipses in 3 sectors (S/N 43), rms 7 min; on the star in 3 sectors by Astra\'s registered fits (5.2, 1.3, 3.2 arcsec, S/N 18-32); the rivals that come close (0.90-0.93) are sources too faint to make the dip; period +0.8 sigma, epoch +0.05 cycles from conjunction A (z 1.2; Gaia phase error 0.043). Crowded bulge field (contamination 1.45): my unregistered pixel centroids (20 arcsec off) are unreliable here because the WCS is 6-8 arcsec off.',
    '', '')
add('06', '305540712', 'confirmed',
    'P=15.09652 d, 63 ppt, T14 4.0 h; 6 timed eclipses in 3 sectors (S/N 238), rms 0.7 min; secondary 7 ppt at phase 0.5002 in 3 sectors; on the star in 3 sectors (0.1-0.4 arcsec, S/N 94+, rival negative); period +2.1 sigma, epoch +0.033 cycles from conjunction A (z 1.6).',
    'Depth 66.0, 63.8, 59.8 ppt in s62, s89, s99 (a 10 percent monotonic decline, probably aperture). Secondary at 0.5002 against Gaia 0.546+-0.034 (1.4 sigma).',
    'Kostov25-T2; ExoFOP CTOI 305540712.01 (15.082 d); TESS TCE at this period')
add('06', '127799366', 'probable',
    'Shallow transit-like dip on the Gaia orbit: P=5.49371 d (-0.6 sigma), epoch +0.018 cycles from conjunction A (z 0.9); 3.1+-0.2 ppt, flat-bottomed, 2.6 h, present in all 4 sectors (3.3, 1.7, 4.6, 3.4 ppt) once the eclipses of a neighbouring 1.646-d binary that leak into the s88 aperture are cut out. That leak inflated the automatic S/N of 22 (about 14 after the cut, below 20) and the event-to-event depth scatter; the image fits on the star are weak (S/N 6-7, 1.4-2.7 arcsec): probable rather than confirmed.',
    'Brown-dwarf-mass companion candidate: K1=6.3 km/s at 5.494 d gives m sin i of about 0.055 Msun (58 Mjup) for a solar-mass host, with a 3.1 ppt flat-bottomed transit (4.4 ppt after the TIC contamination of 0.42); compare TOI-569 b in batch 05. No earlier report in the staged tables. The contaminating binary in s88 has P=1.6462 d and 6 ppt in this aperture (VSX Gaia DR3 5614466946828599424 at 82 arcsec, P=1.6458 d; IJspeert24 TIC 127574175).',
    '')
add('06', '239208882', 'confirmed',
    'P=17.0936 d (mean), 75 ppt, T14 4.0 h; 4 eclipses in 2 sectors (S/N 217), each timed to under 1 min; on the star in 2 sectors (0.15 and 0.13 arcsec, S/N 93-138), no other source able to make the dip; mean period -2.3 sigma from Gaia, epoch +0.024 cycles from conjunction A (z 1.3). The times do not follow a single period (see standout), but the eclipses are this star\'s.',
    'Large timing variations and a moving secondary. Primaries at BTJD 2555.7952 and 2572.9054 (s46, 17.1101 d apart) and 2641.2713 and 2658.3646 (s49, 17.0933 d apart): the cycle length changes by 24 min, each time good to 0.7 min; the s46 clock agrees between orbits to 2 min on 5 other stars. A 6-7 ppt, 3.8 h secondary is seen at BTJD 2561.669 (s46), 2647.249 (s49), 3262.987 and 3280.09 (s72): 5.874 d after the primary in s46 and 5.978 d in s49 (phase 0.3436 -> 0.3497, +2.5 h in 85 d); the secondary period is 17.116 d (s46-s49) and 17.104 d (s49-s72) against 17.095 d for the primaries. Gaia predicts the secondary at 0.233+-0.036. Fast apsidal motion plus timing variations in an e=0.44 binary: compact triple candidate. No primary is covered in s72 (it falls in the gap near 3273.7).',
    'Kostov25-T2; TESS TCE at 17.11064 d (the s46 spacing)')
add('06', '417032396', 'not an eclipse',
    'Continuous double wave at P=1.5920 d (half range 20 ppt; minima -35 and -11 ppt, 0.25 of the period wide); the minimum wanders by +-55 min from sector to sector and the residual depth is 4-8 ppt: spotted or ellipsoidal close binary without eclipse edges. A 4.9 arcsec neighbour fits the missing light nearly as well in the 3 imaged sectors.',
    '',
    'ATLAS J359.7247+58.5947 variable (class IRR), P=1.592167 d, the same period')
add('06', '440502295', 'confirmed',
    'P=9.43302 d, 60.5 ppt, T14 7.8 h; 17 timed eclipses in 7 sectors (S/N 256); secondary 6 ppt at phase 0.500; period +1.4 sigma, epoch -0.008 cycles from conjunction A (z -1.0). Astra\'s registered fits are on the star in 3 sectors (2.1, 4.4, 2.1 arcsec, S/N 83-133); the rivals that fit as well are unresolved sources 1.3-7.7 arcsec away that are too faint to make the dip, and the neighbours able to make it (15.2 and 24.8 arcsec) match poorly (<0.68). Very crowded field (620 Gaia sources in 60 arcsec, contamination 2.3), so my unregistered pixel centroids mean nothing here.',
    'The timing outliers (+5 and -10 min in s100) and depth jumps (amplitude 0.94 vs 1.18 in s99) coincide with +-50 ppt sloping baselines and a partial event at a segment start; no real timing variation.',
    'none on the star itself; Kostov25-T2 lists TIC 440502294 (26.5 arcsec) and TIC 440502297 (24.8 arcsec), probably this signal')
add('06', '97987137', 'probable',
    'Real flat-bottomed eclipses: P=15.96876 d (-1.6 sigma from Gaia), 15-20 ppt, about 5.5 h; four full primaries in 3 sectors (BTJD 1664.06 and 1680.03 in s13 at 30-min cadence, 2047.31 in s27, 3149.16 in s67) plus an ingress at 3133.19; epoch -0.058 cycles from conjunction A (Gaia phase error 0.061, z -1.0). The automatic "no eclipse recovered" compared a box S/N of 58 with controls of 55 that are inflated by the same few deep events. No difference images, so probable.',
    'The 12 ppt "secondary" at phase 0.30 in my record is the start-of-sector ramp of s94 (BTJD 3856.6); no secondary is detected (nothing at that phase in s27). The s94 primary falls in the mid-sector gap.',
    'Kostov25-T2')
add('06', '455683979', 'not an eclipse',
    'Dip 14 h wide (0.15 of the period), 3.3 ppt, with brightenings on both sides; the minima wander by +-150 min and the depth runs 2.8-5.4 ppt between sectors, decaying within sector pairs: spot or rotational variation near the orbit period. The missing light is 8-10 arcsec from the star and a neighbour fits as well.',
    '', '')
add('06', '252419878', 'not an eclipse',
    'Heartbeat-like, not an eclipse: at P=3.62502 d a +4.9 ppt hump peaks 7.4 h before a smooth -4.5 ppt minimum, followed by a 9 h recovery, the same in all 4 sectors (2019-2024), with no ingress or egress edges; Gaia e=0.25, omega=11 puts periastron about 0.14 cycles before conjunction A, where the hump is. The signal is on the star (3 sectors, 0.5-1.9 arcsec) and strictly periodic (20 timed minima, rms 10 min), which is why the automatic check called it confirmed.',
    'Clean heartbeat star: 9.4 ppt peak to peak at P=3.625 d, e about 0.25, unchanged over 5 years.',
    'Callahan et al. 2025 (spectroscopic binary, Eclipses=False, P=3.630)')
add('06', '133106561', 'confirmed',
    'Narrow eclipse on an 11 ppt orbital wave: with the wave removed sector by sector, a 4.0 ppt V-shaped dip 3.3 h wide sits at phase 0 in all 8 sectors (2.9-5.1 ppt); Astra timed 42 eclipses in 8 sectors (rms 7 min, S/N 58); on the star in 3 sectors (0.4-1.2 arcsec, S/N 10-22; rival 0.94 vs 0.98-0.99); P=3.76988 d is -1.0 sigma from Gaia, epoch -0.06 cycles from conjunction A (z -2.2). The automatic "not an eclipse" came from my wave fit swallowing and inverting the dip.',
    'The wave has one deep minimum at the eclipse (-18 ppt outside eclipse) and unequal maxima (+10.4 ppt at phase -0.23, +3.5 ppt at +0.30): spots or reflection on top of ellipsoidal light.',
    '')
add('06', '377008333', 'probable',
    'P=9.34723 d, 5-7 ppt V-shaped, T14 about 9.6 h (0.043 of the period) on a 1.3 ppt wave; 13 timed in 6 sectors (S/N 37), most within 6 min with two outliers (+64, +11 min); period -1.6 sigma, epoch +0.026 cycles from conjunction A (z 2.6). On the star in s9 and s36 (2.1 and 1.5 arcsec), but a 4.7 arcsec G=17.5 neighbour fits as well (0.958 vs 0.975) and the s64 image is 13.5 arcsec off with a poor pattern (0.40). Agree with the automatic "probable".',
    'Possible secondary, 1.6 ppt at phase 0.504, against the Gaia prediction 0.551+-0.019 (2.5 sigma).',
    '')
add('06', '247230614', 'confirmed',
    'P=4.47599 d, 28 ppt flat-bottomed, T14 4.6 h; 22 timed eclipses in 5 sectors (S/N 111), rms 2.7 min; on the star in 3 sectors (1.2-1.9 arcsec, S/N 24-51); the rival that fits as well is an unresolved source 3.5 arcsec away that is too faint to make the dip; period +0.45 sigma, epoch +0.053 cycles from conjunction A (z 1.05; Gaia phase error 0.051).',
    '',
    'Kostov25-T2')
add('06', '373461784', 'not an eclipse',
    'Continuous wave at P=1.36585 d (half range 18 ppt, unequal minima -29 and -9 ppt, unequal maxima); the "dip" is 0.25 of the period wide, its depth runs 5-21 ppt and its time +-30 min between sectors: spotted ellipsoidal or near-contact variation without eclipse edges. No difference images.',
    '', '')
add('06', '11551679', 'probable',
    'Real: P=16.95041 d, 73 ppt V-shaped, T14 7.8 h; three eclipses in 2 sectors (S/N 431), rms 2 min; on the star in 2 sectors (1.6 and 1.1 arcsec, S/N 100+, rival negative); period -2.2 sigma, epoch +0.0013 cycles from Gaia conjunction B (error 0.0029). Only 3 timed eclipses (4 needed), so probable. The automatic "no eclipse recovered" came from control S/N of 309 inflated by the same three deep events.',
    'Eccentric single-eclipse system (e=0.17, omega=308): the eclipse is at conjunction B, where the stars are 1.3 times closer; the other conjunction (phase 0.433+-0.006 after the eclipse) is covered in 3 sectors with no dip above 0.3 ppt.',
    'Kostov25-T2; ATLAS variable (class "dubious") at 0.1 arcsec')
add('06', '140679584', 'confirmed',
    'P=16.40251 d, 42 ppt flat-bottomed, T14 6.4 h; 5 timed eclipses in 4 sectors (S/N 76), rms 1.7 min; on the star in 3 sectors (0.7-1.5 arcsec, S/N 20-60, rival <0.84); period -1.1 sigma, epoch -0.032 cycles from conjunction A (z -1.2).',
    'Secondary candidate of 3-5 ppt near phase 0.53-0.60 (Astra 0.597, S/N 10; Gaia predicts 0.601+-0.065) on a noisy baseline. The 34 ppt dip at BTJD 3697.52 is s88 baseline noise.',
    'Kostov25-T2 (the table also lists the neighbour TIC 140679575 at 10.5 arcsec)')
add('06', '43112423', 'probable',
    'A dip of about 18 ppt lasting 9 h repeats at P=6.1840 d in all 5 sectors (17-25 ppt, at the same phase to about 1 h); period -0.8 sigma, epoch -0.001 cycles from conjunction A (error 0.036), and Gaia G shows 18.6 ppt deficits at 4 in-eclipse visits. But single-event times scatter by 74-100 min and depths by 15-32 ppt because of +-50 ppt baseline systematics from a G=10.5 star 20 arcsec away (9 times the target flux), and the 5.8 arcsec G=15.5 neighbour, which could make the dip, fits the missing light as well in one of the two imaged sectors (0.889 vs 0.896): probable, not confirmed.',
    '', '')
add('06', '453043633', 'confirmed',
    'P=3.30991 d, 22-26 ppt V-shaped on a 4 ppt ellipsoidal wave, T14 5.2 h; 20 timed eclipses in 4 sectors (S/N 145), rms 1.9 min; on the star in 3 sectors (0.2-0.5 arcsec, S/N 41-71, rival 0.90-0.91 vs 0.99); period -0.8 sigma, epoch -0.051 cycles from conjunction A (z -2.0).',
    'Shallow secondary (1.5-2 ppt) near phase 0.42 on the wave, against the Gaia prediction 0.289+-0.059 for e=0.38: e cos(omega) is about -0.13, so the Gaia eccentricity looks too high for this 3.3-d tidally distorted pair.',
    'Kostov25-T2 (the table also lists the neighbour TIC 453043630 at 8.6 arcsec)')

os.makedirs('/home/user/work/verdicts', exist_ok=True)
for b, rows in R.items():
    txt = open(f'/home/user/work/out/dossiers/batch{b}.txt').read()
    blocks = re.split(r'(?m)^=== TIC ', txt)[1:]
    auto = {}
    order = []
    for bl in blocks:
        tic = bl.split()[0]
        m = re.search(r'AUTOMATIC CHECK \(my rules, for you to confirm or overturn\): ([^|\n]+)', bl)
        auto[tic] = m.group(1).strip(); order.append(tic)
    got = {r[0]: r for r in rows}
    assert set(got) == set(order), (set(order) - set(got), set(got) - set(order))
    with open(f'/home/user/work/verdicts/batch{b}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['tic', 'verdict', 'reason', 'standout', 'prior', 'auto_verdict'])
        for tic in order:
            r = got[tic]
            assert r[1] in ALLOWED, r[1]
            assert auto[tic] in ALLOWED, auto[tic]
            assert all('\n' not in x for x in r)
            w.writerow(r + [auto[tic]])
    print('batch', b, len(order), 'rows written')

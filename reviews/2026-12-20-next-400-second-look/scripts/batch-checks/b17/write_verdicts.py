import csv, re, os

DOS = '/home/user/work/out/dossiers/batch%d.txt'
OUT = '/home/user/work/verdicts/batch%d.csv'
ALLOWED = {'confirmed', 'probable', 'wrong star or blend', 'alias or wrong period', 'not an eclipse', 'no eclipse recovered', 'hold'}

V = {}


def add(tic, verdict, reason, standout='', prior=''):
    assert verdict in ALLOWED, verdict
    assert '\n' not in reason and '\n' not in standout and '\n' not in prior
    V[tic] = (verdict, reason, standout, prior)


# ---------------- batch 17 ----------------
add('104028872', 'not an eclipse',
    'P=3.336 d orbital wave (two harmonics only, half range 3 ppt; the "dip" is 20 h = 0.25 P wide) whose depth changes by sector (8.7 ppt in s18, 3.4-3.7 in s58/s85; s18 also carries a +19 ppt hump): rotation/spot wave, no eclipse-shaped residual after 4 harmonics; K1=7.9 km/s; no images. Agree with the automatic check.',
    '', 'ZTF J025334.32+510954.6 periodic variable, P=92.68 d, 0.2 arcsec (not an eclipse period)')
add('128063701', 'probable',
    'V-shaped eclipse 50 ppt, T14 3.2 h, P=2.750846 d; 12 timed in 2 sectors (rms 2.0 min, depth 49.9 and 50.0 ppt), fold S/N 98; period -1.45 sigma from Gaia, epoch -0.049 cycles (-3.0 sigma) from conjunction A; both imaged sectors put the missing light on the target (0.4+-1.0 and 1.2+-1.2 arcsec; clearly not on the G=9.0 star 25.8 arcsec away, which I checked in the images), but a G=14.7 neighbour 4.7 arcsec away that could make the dip (45 percent deep) matches the pattern nearly as well (cosine 0.969 vs 0.994 and 0.957 vs 0.986): capped at probable. Agree with the automatic check.',
    'Gaia e=0.146+-0.050 predicts a secondary at phase 0.41: nothing there; only a 2.1+-0.8 ppt dip at phase 0.50 (2.6 sigma, not established). The three listed extra dips are noise near orbit gaps (scatter 5.7 ppt).',
    'Kostov25-T2 entries on the neighbours TIC 128063698 (4.6 arcsec) and TIC 128063702 (10.2 arcsec), most likely this same TESS signal; none on this TIC')
add('402719764', 'confirmed',
    'P=8.231223 d, depth 17 ppt, T14 2.0 h; 20 timed in 9 sectors (rms 3.2 min, chi2 23/18), fold S/N 54; period +2.7 sigma, epoch +0.031 cycles (2.1 sigma) from conjunction A; three imaged sectors on the star (0.7, 1.1, 4.0+-3.1 arcsec); the only rival fitting as well (2.6 arcsec) is too faint to make the dip; odd/even 2.7 sigma but the parity folds are identical. The 1.8 ppt "other dip" at phase 0.18 shows in 2 of 9 sectors only and the listed extra dips are gap edges or the primary itself.',
    'Gaia e=0.51, omega=132 predicts a secondary at 0.27+-0.03: none seen (below about 1.5 ppt).', '')
add('143047115', 'hold',
    'Real eclipse on the star at Gaia conjunction B (-0.006 cycles, -1.1 sigma), P=13.877374 d, 5 timed in 3 sectors (rms 10 min), fold S/N 26. Held because the period is +3.55 sigma from Gaia (13.873956+-0.000953 d) and the eclipse is not constant: depth 8.2 ppt (s36), 5.8 (s63), 2.6 (s100). Images on the star in s36 and s100 (3.1+-2.7, 2.1+-3.0 arcsec); the 12 arcsec offset in s63 is image motion (a star 70 arcsec away shows a plus/minus dipole in the same difference image); no Gaia source within 50 arcsec. Agree with the automatic hold.',
    'Eclipse fading and shortening monotonically over 5 years: depth 8.2+-0.5 ppt (s36, 2021-03-12), 5.81 and 5.84+-0.5 (s63, 2023-03-18 and 03-31), 2.7 and 2.4+-0.35 (s100, 2026-02-04 and 02-18); T14 9.0 -> ~7 -> ~5.5 h; missing-light area 45+-4 -> 25 and 29+-3 -> 10.0 and 10.3+-1.5 ppt*h (the two events inside a sector agree). Isolated field, so not dilution; Astra\'s 3x3-pixel depths (8.9, 5.6, 2.7 ppt) show the same. A grazing eclipse whose impact parameter is growing: orbital-plane precession, probably a third body. Linear trend reaches zero about 2028. Only the conjunction-B eclipse exists, as a grazing geometry with e sin(omega)=-0.095 predicts. Photometric period is 4.9 min per cycle longer than the Gaia period. Next eclipses: BTJD 4395.348 = 2026-12-20 20:20 UTC (+-20 min), then 2027-01-03 17:24 and 2027-01-17 14:27 UTC.', '')
add('287448499', 'confirmed',
    'P=8.625015 d, depth 76 ppt, T14 3.3 h; 4 primaries (rms 0.3 min) and 6 secondaries timed in 2 sectors, fold S/N 198; secondary 18 ppt at phase 0.6352 (Gaia predicts 0.596+-0.026); period -1.3 sigma, epoch -0.022 cycles (-1.4 sigma) from conjunction A; both imaged sectors on the star (0.5, 0.6 arcsec; S/N 123, 58), best rival cosine 0.54; Gaia G shows a 79 ppt deficit in its one core visit.',
    'Eccentric: secondary at 0.6352 (e cos omega = +0.21). Secondary phase 0.63485+-0.00014 in s15 against 0.63528+-0.00009 in s56 (2.6 sigma, 5 min in 3 years); my own timing gives secondary period minus primary period = +1.8+-1.0 s: a hint of apsidal motion, not significant.',
    'Kostov25-T2; Kostov25 table 2 flag; Gaia transit-candidate entry (2.1477 d = P/4.02)')
add('229055065', 'no eclipse recovered',
    'Box S/N 9.7 against 7.8 at unrelated periods; the single timed "event" (s1, t=1333.8) is a +25 ppt hump lasting 18 h followed by a -4.5 ppt sag (systematics), and nothing appears at that phase in s28 or s68; epoch 0.13 cycles from conjunction; no images. Agree with the automatic check.')
add('279042136', 'not an eclipse',
    'Heartbeat-like: at P=5.6788 d a 6 ppt V-shaped dip (14 h = 0.11 P) runs straight into a +6 ppt hump, the same in all 5 sectors; its "timing" wanders by 105 min rms; images on the star in s39 and s12 (3.5, 5.2 arcsec), 11 arcsec off in s65 in a 489-source field. Agree with the automatic check.',
    'Heartbeat star: dip -6 ppt then hump +6 ppt inside 0.3 P, stable from s12 to s103 (2019-2026); Gaia e=0.271+-0.067, omega=124; Gaia periastron falls +0.01+-0.04 cycles from the dip-to-hump crossing; Gaia G also sees a 5 ppt repeat deficit (7 core visits).', '')
add('192083684', 'not an eclipse',
    'P=1.3051 d wave made of two harmonics only (cos1 -8.0, cos2 -6.5 ppt; third and higher below 0.2 ppt): one broad minimum per orbit about 0.4 P wide, -14 to -18 ppt by sector, with maxima that change (+6 to +14): spot/reflection plus ellipsoidal wave, nothing eclipse-shaped (residual after 4 harmonics below 0.5 ppt); no images. Agree with the automatic check.')
add('194603334', 'no eclipse recovered',
    'Box S/N 7.6 against 6.8 at unrelated periods; the 2 ppt, 2.4 h dip at P=16.891 d measures 1.4 ppt (2.6 sigma) at fixed ephemeris and other phases are as deep (1.55 ppt at 0.60); K1=2.9 km/s; no images. Agree with the automatic check.')
add('36981301', 'confirmed',
    'Two near-equal eclipses per orbit, as the P2 tag expects: primary 44.3 ppt, secondary 38-42 ppt at phase 0.5009, T14 3.3 h, P=3.773030 d; 8 primaries (rms 0.6 min) and 7 secondaries (rms 1.3 min) timed in 2 sectors, fold S/N 191; period +1.2 sigma, epoch -0.009 cycles (-1.0 sigma) from conjunction A; both imaged sectors on the star (0.3, 0.5 arcsec), best rival cosine 0.66; Gaia G repeat deficit 31 ppt. The 5 ppt brightening before the secondary in the dossier is the orbit-start ramp of s91 (t=3788.6), not real.')
add('375582313', 'confirmed',
    'Flat-bottomed (total) eclipse 59 ppt, T14 5.3 h, P=9.588467 d: 3 primaries (rms 0.3 min) plus 3 secondaries (5.6, 6.2, 4.4 ppt, each above 5 sigma, at phase 0.6226 in both sectors) = 6 timed eclipses in 2 sectors, fold S/N 145; period +0.6 sigma, epoch +0.005 cycles (0.2 sigma) from conjunction A, secondary phase 0.6226 against Gaia prediction 0.683+-0.077; both imaged sectors on the star (1.9, 3.1 arcsec; S/N 64, 53), best rival cosine 0.48. Overturned from probable: the automatic check counts the 3 primaries only; revert if the rule means primaries.',
    'Eccentric: secondary at 0.6226, about 5 ppt and wider than the primary (7.8 h against 5.2 h).',
    'Kostov25-T2; Kostov25 table 2 flag')
add('33875946', 'no eclipse recovered',
    'Box S/N 6.7 against 7.2 at unrelated periods; both timed "events" are in s87 at the start of each orbit (t=3665.0 and 3678.3), where the QLP flux ramps down by about 50 ppt over a day; nothing in s6 or s33; no images. Agree with the automatic check.')
add('253446819', 'no eclipse recovered',
    'Box S/N 11.9 against 10.4 at unrelated periods; the three "events" (s64, s100, s101) each follow a data gap (6 h sags of 5-10 ppt and a step), scatter 107 min, period 6.7 sigma from Gaia, and four other covered cycles are flat; the images put the light 72 and 22 arcsec away (pattern match to the target 0.0 and 0.1). Nothing repeats at the orbit. Agree with the automatic check.')
add('441329700', 'no eclipse recovered',
    'The only signal is a -800 ppt excursion in the last hours of sector 1 (t=1352.3 to 1352.9, preceded by +160 ppt): an end-of-sector artifact; the three other covered cycles (s1, s27) are flat; box S/N 319 against 258 at unrelated periods; K1=5.5 km/s; no images. Agree with the automatic check.')
add('9392421', 'confirmed',
    'Flat-bottomed eclipse 6.5 ppt, T14 5.3 h, P=9.613667 d; 4 timed in 2 sectors (rms 3.1 min), fold S/N 71; period -2.7 sigma, epoch +0.015 cycles (1.3 sigma) from conjunction A; both imaged sectors on the star (1.8, 1.3 arcsec; S/N 5.3 and 10.5), no source within 60 arcsec able to make the dip; no secondary.',
    'K1=9.3 km/s with a 6.5 ppt total eclipse: a companion of roughly 0.1 solar mass (EBLM type); this is TOI-1822.01 (ExoFOP: APC). The four times scatter +3.2, -3.6, +3.2, -2.4 min against 1.2 min formal errors (chi2 24/2), but two events have 30-min cadence and one has a gap, and Astra\'s fit of the same events gives rms 1.6 min: not taken as a timing variation.',
    'Tarrants & Mendes 2023 (EB); ExoFOP TOI 1822.01 APC 9.6136615 d; TESS TCE 19.22354 d (= 2 P, not "at this period")')
add('417352285', 'not an eclipse',
    'Heartbeat-like: a +5 ppt hump followed by a -4 ppt dip (20 h = 0.12 P) at P=7.0396 d in all 8 sectors, amplitude changing between 3 and 8 ppt and "timing" wandering by 97 min rms (chi2 1911/21); images on the star in s16 (2.8 arcsec), 5.6 and 10.6 arcsec in s84 and s56 with no rival. Agree with the automatic check.',
    'Heartbeat star: hump +5 ppt then dip -4 ppt, repeating in 8 sectors (2019-2024); Gaia e=0.394+-0.113, omega=25. Gaia periastron lies 0.11 cycles before the dip if carried with the photometric period (0.26 with the Gaia period, +-0.06), i.e. at the hump; photometric period 7.03965 d against Gaia 7.03662+-0.00116 (+2.6 sigma).', '')
add('24843792', 'not an eclipse',
    'P=2.518 d wave made of two harmonics only (cos1 -15.7, cos2 -10.9 ppt; higher ones below 0.5 ppt): one broad minimum per orbit about 0.4 P wide whose depth changes from -20 ppt (s35) to -43 ppt (s99): spot wave near the orbital period; the automatic fit locked onto the inverted bump (depth -17 ppt, all 34 cycles rejected); a G=12.4 star at 18.8 arcsec; no images. Agree with the automatic check.')
add('200854862', 'probable',
    'Narrow V-shaped eclipse 9 ppt by a local fit (6.5 on the wave-removed fold, Astra 8.1), T14 2.0 h, on a 4.7 ppt orbital wave, P=2.227160 d; 17 timed in 2 sectors (rms 4.2 min, depth 8.9 and 9.4 ppt), fold S/N 38; period -0.9 sigma, epoch -0.006 cycles (-0.4 sigma) from conjunction A; both imaged sectors on the star (0.6, 1.0 arcsec) but a G=17.2 source 2.4 arcsec away that could make the dip (44 percent deep) fits equally (cosine 0.982 vs 0.985 and 0.975 vs 0.977, target share 0.75 and 0.62): capped at probable. Secondary 2.4 ppt at phase 0.50 at 3 sigma (Astra 2.7 ppt). Agree with the automatic check.')
add('51386095', 'confirmed',
    'Primary 187 ppt (T14 5.5 h) and secondary 66 ppt at phase 0.4968, P=7.404477 d; 7 primaries (rms 0.3 min) and 6 secondaries (rms 2.6 min) timed in 2 sectors, fold S/N 357; period -1.3 sigma, epoch -0.009 cycles (-0.9 sigma) from conjunction A, secondary phase as Gaia predicts (0.490+-0.027); both imaged sectors on the star (1.5, 1.4 arcsec; S/N 427, 248), best rival cosine 0.59; Gaia G repeat deficit 190 ppt.',
    'Eccentric with omega near 90 deg: the secondary sits at 0.4968 (e cos omega = -0.005) but lasts about 1.4 times longer than the primary (7.8 h against 5.2-5.7 h), the signature of Gaia\'s e=0.33, omega=93 (short eclipse at periastron, long one at apastron).',
    'ASAS-SN EA with P=3.7020 d (half the orbit); TESS TCE 7.40490 d (plus a second TCE at 3.70193 d = P/2 from the secondary)')
add('353769369', 'not an eclipse',
    'P=3.866 d: a 6-8 ppt dip 14 h wide (0.155 P) with a hump beside it, and the profile changes between sectors (s59: dip then +8 ppt hump; s19 and s86 differ), "timing" rms 106 min: continuous variation (heartbeat-like and/or spots); images on the star in s59 and s19 (0.2, 1.8 arcsec), s86 84 arcsec off at pattern match 0.32; the two listed extra dips are a ramp and sparse noise. Agree with the automatic check.',
    'Possible heartbeat: in s59 a -7 ppt dip is followed by a +8 ppt hump near Gaia periastron (e=0.26+-0.10; periastron 0.16-0.21+-0.08 cycles after the dip), but the shape is not stable across the three sectors.', '')

# ---------------- batch 18 ----------------
add('456039846', 'not an eclipse',
    'Bright SB2 (Tmag 7.9), P=1.44338 d: a smooth double wave (minima -8.6 and -3.3 ppt, maxima +6.5 and +3.2) that is identical in all 9 sectors s17-s85; after harmonics the residual is a +-0.5 ppt ripple with no eclipse. The 125 "residual dips" and the 6.9 ppt "other dip" in the dossier are the wave minimum that the automatic model failed to remove after locking onto the inverted bump; no images. Agree with the automatic check.',
    'Eccentric ellipsoidal variable: the wave is stable to better than 1 ppt over 5.1 years and its harmonics (k=2: 5.0 ppt, k=3: 1.75 ppt, k=4: 0.58 ppt) are in the ratios that tidal distortion on an eccentric orbit gives (k3/k2 = 3.5 e, k4/k2 = 8.5 e^2): e about 0.10-0.12 from the light curve alone, consistent with Gaia\'s SB2 e=0.118+-0.006 (a circular ellipsoidal wave also has a small k=3 term, so this is supporting, not proof); unusual at P=1.44 d.', '')
add('325716181', 'not an eclipse',
    'P=1.8931 d wave of two harmonics only (cos1 -10.7, cos2 -6.1 ppt; higher ones below 0.2 ppt), one broad minimum per orbit whose depth changes by sector (-14 to -24 ppt): spot wave; no eclipse-shaped residual (below 0.5 ppt); the automatic 3.2 ppt "dip" is 0.25 P wide; no images. Agree with the automatic check.')
add('111945904', 'not an eclipse',
    'P=1.6399 d wave of two harmonics only (cos1 -6.7, cos2 -4.6 ppt), broad minimum -10 to -16 ppt by sector; residual after 4 harmonics below 0.3 ppt, no eclipse; Tmag 9.1, no source within 60 arcsec able to matter; no images. Agree with the automatic check.')
add('467499602', 'confirmed',
    'Flat-bottomed total eclipses riding on a 27 ppt ellipsoidal wave, two per orbit as the P2 tag expects: primary about 15 ppt (12.3 on my wave-removed fold, 15.6 Astra; the raw fold steps from -15 to -44 ppt), secondary 5.6 ppt at phase 0.500, both 6.9 h long; P=2.220586 d; 80 primaries timed in 8 sectors (rms 8 min; O-C by sector within 3.6 min), fold S/N 96 (Astra 214); period -1.6 sigma, epoch -0.013 cycles (-0.9 sigma) from conjunction A; three imaged sectors on the star (0.4-0.8 arcsec, S/N 28-102), best rival cosine 0.77; Gaia G repeat deficit (6 core visits). Overturned from "not an eclipse": the "brightening beside the dip" is residue of the 3-harmonic wave removal next to a sharp-edged eclipse, and the profile is identical in every sector.',
    'Near-contact eclipsing binary: ellipsoidal wave of +-22 ppt with total (flat-bottomed, about 4 h) primary and secondary eclipses; K1 only 30.8 km/s for such a system.',
    'ATLAS J336.4630+52.0879 variable (class "dubious") at 0.0 arcsec')
add('377032346', 'not an eclipse',
    'P=1.3557 d wave whose amplitude (minimum from 0 to -23 ppt) and phase change from sector to sector over 9 sectors: spots; no eclipse-shaped residual (below 0.3 ppt after 4 harmonics); the one listed residual dip (s58) is a flux step across a gap; no images. Agree with the automatic check.')
add('177032372', 'not an eclipse',
    'A single sinusoid at the orbit, P=1.2655 d, half range 5.3 ppt (box S/N at half the orbit only 12, harmonics above the first below 1.2 ppt), no dip of any kind; no images. Agree with the automatic check.',
    'Pure once-per-orbit sinusoid, -6, -7, -5 ppt in s17, s57, s84 at the same phase over 5 years, minimum 0.10 cycles after conjunction A: reflection from a cool companion or a locked spot (K1=18 km/s).', '')
add('274941423', 'no eclipse recovered',
    'Box S/N 17.5 against 14.9 at unrelated periods; the s56 "event" is a +20 ppt step after a gap and the s76 one lies in a sector with +-20 ppt irregular systematics (all 7 listed residual dips are in s76); six other covered cycles are flat; epoch 0.24 cycles from conjunction; no images. Agree with the automatic check.',
    '', 'ATLAS J322.9226+41.2351 variable (class "dubious") at 0.6 arcsec')
add('129471253', 'not an eclipse',
    'P=2.5348 d wave of two harmonics only (cos1 -7.6, cos2 -6.6 ppt; higher ones below 0.3 ppt), broad minimum -12 to -18 ppt by sector; nothing eclipse-shaped; the automatic fit locked onto the inverted bump; no images. Agree with the automatic check.')
add('408273705', 'confirmed',
    'P=11.306074 d, depth 77 ppt, T14 3.3 h; 4 primaries (rms 0.5 min) and 3 secondaries timed in 2 sectors, fold S/N 155; secondary 11 ppt at phase 0.6631 (Gaia predicts 0.627+-0.026); period -0.4 sigma, epoch -0.025 cycles (-1.9 sigma) from conjunction A; both imaged sectors on the star (0.1, 0.3 arcsec; S/N 70, 82), no source within 60 arcsec able to make the dip.',
    'Eccentric: secondary at 0.6631 (e cos omega = +0.25).',
    'Kostov25-T2; Kostov25 table 2 flag; TESS TCE 18.80379 d (= 1.663 P, the spacing from a secondary to the next-but-one primary of this same star)')
add('44410350', 'hold',
    'A real eccentric eclipsing binary, not continuous variation: primary about 12 ppt with a 12 h flat bottom at P=18.0385 d (4 timed: s12, s66, s93, s103) and a flat-bottomed secondary of 10-11 ppt lasting about 22 h at phase 0.418 (5 timed: s39 twice, s66, s93, s103); my running median had eaten the 20 h secondary (dossier: 2.7 ppt). Period +0.4 sigma, epoch +0.026 cycles (1.4 sigma) from conjunction B, secondary 0.418 against the predicted 0.48+-0.05, and the duration ratio 1.8 is what Gaia\'s e=0.34, omega=275 gives (2.0). Held because Astra\'s two single-event images, built with T14=44 h, put the light 15.5 arcsec (s66, S/N 11, rivals cosine 0.81 against 0.54 for the target) and 7.1 arcsec (s103, rival 0.95 against 0.87) from the star in a 498-source field: re-image with both eclipses and the right durations. Overturned from "not an eclipse".',
    'Long eclipses of an evolved star tied to the Gaia orbit four ways: 12 h at periastron and 22 h at apastron, P=18.04 d, depths 13 and 10 ppt in the cleanest sector (s103); the primary sits inside a broader dip of about 6 ppt lasting 2 days (tidal signal at periastron?); eclipse times scatter 20-40 min on unstable baselines, so no timing claim.', '')
add('83422708', 'no eclipse recovered',
    'Box S/N 6.0 against 5.3 at unrelated periods, none of 6 covered cycles timed, K1=3.4 km/s; no images. Agree with the automatic check.')
add('41798219', 'not an eclipse',
    'P=1.6838 d wave of two harmonics (cos1 -18.9, cos2 -10.4 ppt), changing strongly between sectors (minimum -13 ppt in s12, -39 in s93; maximum +12 to +31): spot wave in an 878-source field; nothing eclipse-shaped; the automatic fit locked onto the inverted bump; no images. Agree with the automatic check.')
add('436569011', 'probable',
    'Shallow V-shaped eclipse 2.5-2.7 ppt, 2.4 h, at P=5.77798 d: all 14 covered cycles show it (1.9 to 4.2 ppt each) and so does each of the 4 sectors on its own (box depth 1.9, 1.8, 1.4, 1.0 ppt; z 4.9, 5.1, 3.9, 2.4); matched-filter z=9.0 against a maximum of 5.3 over 119 unrelated periods; it sits +0.006 cycles (0.7 sigma) from Gaia conjunction A with the period +2.7 sigma from Gaia (+3.2 by the dossier line fit). Only 3 cycles are individually timed and the images are too weak to place it (S/N 3.4-4.5), so probable at best. Overturned from "no eclipse recovered" (box S/N 8.7 against 4.8).',
    'Grazing eclipse of a K1=70.7 km/s SB1 (mass function 0.21 solar masses, so a companion of similar mass) found at conjunction A to 0.006 cycles; one eclipse per orbit only: nothing above 0.5 ppt at the predicted secondary phase 0.533.', '')
add('289561436', 'wrong star or blend',
    'The dips are the eclipses of PMAK V74 = TIC 289564387 (VSX EA+ROT, IJspeert24), 127.6 arcsec away: folded on its 0.91255 d period the curve shows the same eclipse at the same phase in every sector (21 ppt in s86, 8 in s19, 6 in s59, about 2 in s26, s52, s73) with its shallow secondary half a cycle later; Astra\'s 19.1636 d fold is exactly 21 x 0.91255 d; all three images put the light 43-46 arcsec off, at the stamp edge, with pattern match to the target -0.03 to -0.19, and the pixel check finds it 124 arcsec away. Nothing found at the Gaia orbit (19.19 d, K1=10.8 km/s). Overturned from "no eclipse recovered": the dips are real, just not this star\'s.')
add('64925609', 'confirmed',
    'P=16.029267 d, depth 27.5 ppt, T14 10 h; 5 timed in 4 sectors, fold S/N 45; period +0.7 sigma, epoch -0.032 cycles (-1.9 sigma) from conjunction A; three imaged sectors on the star (1.5, 3.2+-4.5, 2.4 arcsec; S/N 22-32), rival cosines 0.04-0.06 below the target\'s; Gaia G repeat deficit 25.6 ppt in 3 core visits. With a local baseline the five times fit a line to rms 5 min (chi2 2.5/3) and Astra finds 2.2 min, so the dossier\'s 16 min scatter (chi2 74/3) is a detrending artefact, not a timing variation; the 10 ppt "secondary" at phase 0.93 is a flux step in s75/s82/s55; no secondary at the predicted 0.30.')
add('380880865', 'no eclipse recovered',
    'Only one cycle is covered and it lies on the recovery ramp after a data gap in s97 (-25 ppt relaxing over 12 h, repeated after every gap of that sector); K1=1.9 km/s; the listed residual dip is the last hour before a gap; no images; the TIC-to-DR4 link is 2.05 arcsec. Agree with the automatic check.')
add('213748334', 'confirmed',
    'Narrow eclipse 12 ppt, T14 2.75 h, at the minimum of a 25 ppt orbital wave: a local fit times 15 of 15 covered cycles in 2 sectors (9.5 to 14 ppt each, 7-12 sigma; rms 4.3 min, chi2 10.7/13), P=2.0035697+-0.0000053 d, depth 12.4+-0.7 ppt (s54) and 11.8+-0.4 (s81); Astra: 14 primaries, fold S/N 34. Period +0.1 sigma, epoch +0.010 cycles (0.2 sigma) from conjunction A; both imaged sectors on the star (0.5, 1.2 arcsec; S/N 32, 18); the one rival that fits as well (2.8 arcsec) is too faint to make the dip; Gaia G deficit in 2 core visits. Overturned from "not an eclipse": the automatic wave removal lost the eclipse and fitted the inverted bump.',
    'Possible secondary of about 3 ppt near phase 0.5 (positive in all 14 covered cycles but only 2-3 sigma each, measured with a free time shift): not established.',
    'ATLAS J293.8048+04.3740 variable (class "dubious") at 0.2 arcsec')
add('437731898', 'not an eclipse',
    'A single sinusoid at the orbit, P=1.5631 d, half range 6.1 ppt (harmonics above the first below 0.8 ppt), same phase in 3 sectors, no dip; the "secondary" at 0.50 in the dossier is wave-removal residue whose phase drifts by sector; no images. Agree with the automatic check.',
    'Pure once-per-orbit sinusoid, -6, -8, -6 ppt in s17, s57, s84 with minimum 0.02 cycles after conjunction A: reflection from a cool companion or a locked spot (K1=18.5 km/s).', '')
add('290246289', 'not an eclipse',
    'P=1.2208 d saw-tooth wave (slow rise, fast fall), half range 10 ppt, amplitude changing by sector (-10 to -17 ppt), photometric period 3.1 sigma below the orbit: spot wave of a nearly synchronous star; nothing eclipse-shaped after 4 harmonics (below 0.5 ppt); no images. Agree with the automatic check.',
    '', 'TESS TCE 17.54305 d, 3.6 ppt, MES 8 (14.37 x the orbit: unrelated)')
add('391490080', 'not an eclipse',
    'P=1.75137 d double wave (cos1 -2.0, cos2 -3.2 ppt; minima -5.5 and -1 ppt), identical in all 4 sectors over 5 years when folded on the Gaia period: ellipsoidal-type orbital wave; residual after 4 harmonics below 0.3 ppt, no eclipse; the dossier line fit (5 of 44 cycles, rms 157 min) is meaningless; a G=12.5 star 21 arcsec away; no images. Agree with the automatic check.')

for b in (17, 18):
    txt = open(DOS % b).read()
    blocks = re.split(r'(?m)^(?==== TIC )', txt)
    rows = []
    for bl in blocks:
        m = re.match(r'=== TIC (\d+) ', bl)
        if not m:
            continue
        tic = m.group(1)
        a = re.search(r'AUTOMATIC CHECK \([^)]*\): ([^|]+?) \|', bl)
        auto = a.group(1).strip()
        assert auto in ALLOWED, (tic, auto)
        v = V[tic]
        rows.append([tic, v[0], v[1], v[2], v[3], auto])
    os.makedirs(os.path.dirname(OUT % b), exist_ok=True)
    with open(OUT % b, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['tic', 'verdict', 'reason', 'standout', 'prior', 'auto_verdict'])
        w.writerows(rows)
    print('batch', b, 'rows', len(rows))

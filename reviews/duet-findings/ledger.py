"""One ledger of the catalogue and paper changes these findings propose, one row per change.
Run from the repository root:  python3 reviews/duet-findings/ledger.py  [out.csv]

status: proposed   evidence is firm; the change is not applied yet
        favoured   the evidence leans this way; one more check would settle it
        open       the evidence does not decide yet; the basis says what would
        for decision  a choice for whoever owns that table or text
A period proposal whose target the host table already holds is marked applied.
"""
import sys
import pandas as pd

HT = 'reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv'
D = 'reviews/duet-findings/host-table/'
h = pd.read_csv(HT).set_index('review_id')
acc = set(pd.read_csv('accepted-systems.csv').review_id)
rows = {}   # (id, field) -> row; later entries replace earlier ones


SHOW = {'adopted_period_days', 'adopted_epoch_btjd', 'depth_ppt', 'secondary_phase', 'secondary_depth_ppt'}


def cur(rid, col):
    if rid in h.index and col in SHOW:
        v = h.loc[rid, col]
        return '' if pd.isna(v) else v
    return ''


def put(rid, field, col, proposed, status, basis, evidence, target='host-stars.csv'):
    rows[(rid, field)] = dict(id=rid, target=target, column=col, current=cur(rid, col) if target == 'host-stars.csv' else '',
                              proposed=proposed, status=status, basis=basis, evidence=evidence)


def P(rid):
    return float(h.loc[rid, 'adopted_period_days'])


# heartbeat stars and highly eccentric SB2 orbits
for pid, col, prop, st, basis, ev in [
    ('heartbeat-HD193389-sigma', 'Heartbeat stars and Table 3 (HD 193389 note)',
     "give HD 193389's eccentricity difference as 3.5 sigma: the light curve's e = 0.371 against Gaia's 0.3555 +- 0.0044",
     'proposed', 'Gaia SB1 e 0.3555 +- 0.0044 in the main-search Gaia rows; 0.016 / 0.0044 = 3.5',
     'reviews/duet-findings/heartbeats/tide-scale-output.txt'),
    ('heartbeat-438089101-rv', 'Heartbeat stars (TYC 8588-1489-1)',
     "replace 'The Gaia robust RV amplitude discrepancy also remains' with: Gaia's robust RV amplitude (112.8 km/s) is what 23 epochs of its own orbit give with the 13-15 km/s per-epoch noise its radial_velocity_error and K1 error imply (5-9% of draws), and the epoch scatter caps K1 at 37.5 km/s",
     'proposed', 'epoch scatter 25.7 km/s from radial_velocity_error; orbit alone 21.9 km/s; simulated robust amplitude 90.8 (78.9-103.9) km/s',
     'reviews/duet-findings/heartbeats/tide-scale-output.txt'),
    ('heartbeat-438089101-radius', 'Heartbeat stars (TYC 8588-1489-1)',
     "say that the TIC radius rests on the DR2 parallax, and that with the DR3 parallax over the paper's 6,800-7,700 K the tidal scale is 1.0-2.5 times the equilibrium expectation, the same law that gives HD 193389's amplitude to within 0.8-1.75",
     'favoured', 'DR3 parallax 0.699 mas against TIC 0.622; R1 3.0-4.3 Rsun for E(B-V) 0.10-0.20',
     'reviews/duet-findings/heartbeats/tide-scale-output.txt'),
    ('heartbeat-yield', 'Discussion (heartbeat stars) or Limits',
     "say that Gaia's orbits predict about 12 heartbeat signals above 2 ppt (44 above 1 ppt) around dwarf hosts on eccentric orbits of significance 20 or more in the main search, against the three the search reports, so the heartbeat channel is far from complete; the eleven likeliest are listed",
     'for decision', 'tidal model calibrated on HD 193389 and TIC 438089101; the three reported heartbeats rank in its top 4.4% (chance 8e-5)',
     'reviews/duet-findings/heartbeats/heartbeat-yield-output.txt'),
    ('sb2-high-e', 'Methods (Gaia DR3 orbits) or Limits',
     "say that Gaia SB2 solutions with e >= 0.6 fail where eclipses test them (R729 and R1819, mass sums 0.60 and 0.71 Msun) and are over-represented and under-massive in the target list (e >= 0.7 in 5.6-12% of SB2s against 0.1-0.5% of SB1s; M sin^3 i a median 0.37 of the photometric mass), so the windows of the 66 main-search SB2 targets with e >= 0.6 rest on doubtful orbits",
     'for decision', 'eclipsing SB2s: 2 of 2 with e >= 0.6 under 1 Msun, 0 of 37 below (p = 0.001); TIC 316880689 lacks the 20-56 ppt tide its e = 0.838 orbit needs',
     'reviews/duet-findings/gaia-errors/sb2-high-e-output.txt'),
]:
    put(pid, 'paper', col, prop, st, basis, ev, target='paper.html')


# 1. Rows that adopt 2P but leave the secondary columns blank
c = pd.read_csv(D + 'nov23-column-flags.csv')
for r in c[c.check == '2P adopted, secondary columns blank'].itertuples():
    put(r.review_id, 'secondary', 'secondary_phase, secondary_depth_ppt', 'fill from the alternate-dip measurement',
        'proposed', '2P adopted because alternate eclipses differ, so a secondary was measured', D + 'nov23-column-flags.csv')

# 2. Double-lined rows whose text prefers 2P while the table adopts P
for r in c[c.check == 'text prefers 2P, table adopts P'].itertuples():
    put(r.review_id, 'text', 'period_resolution, limitation', 'reword: "P adopted; 2P if the components are twins"',
        'for decision', 'text argues 2P, table adopts P; adopt 2P only after a fold shows no off-phase secondary',
        D + 'nov23-column-flags.csv')

# 3. Secondary columns that contradict their own rows
f = pd.read_csv(D + 'secondary-column-flags.csv')
for r in f.itertuples():
    rid = r.review_id
    if rid in ('R1003', 'R1132'):
        continue                      # real eccentric secondaries; keep the columns
    if rid in ('R1349', 'R1421', 'R1459', 'R1796'):
        put(rid, 'secondary', 'period_resolution', 'give the secondary phase as the column has it (1 - the phase in the text)', 'proposed',
            'the column is right: the text predates the audit moving the epoch to the deeper eclipse; Earthshine finds the secondary at the column phase',
            D + 'deeper-secondary-output.txt')
    else:
        put(rid, 'secondary', 'secondary_phase, secondary_depth_ppt', 'blank, or refit', 'proposed',
            str(r.flags), D + 'secondary-column-flags.csv')

# 4. Secondaries the visual review saw but the table lacks (P is the orbit)
MEAS = {'R1022': 0.292, 'R1029': 0.839, 'R1034': 0.544, 'R1634': 0.462, 'R1727': 0.771, 'R1757': 0.746}
s = pd.read_csv(D + 'secondary-seen-not-tabled.csv')
for r in s.itertuples():
    put(r.review_id, 'period', 'period_resolution', 'P: secondary seen; drop the 2P alternative', 'proposed',
        'visual note describes a secondary at P', D + 'secondary-seen-not-tabled.csv')
    if r.review_id in MEAS:
        put(r.review_id, 'secondary', 'secondary_phase, secondary_depth_ppt',
            f'phase {MEAS[r.review_id]}; depth from a fit', 'proposed', 'measured off the review sheet',
            D + 'secondary-seen-not-tabled.csv')

# 5. Equal-dip rows that are twins at 2P (a companion able to make the eclipse would show a secondary)
t = pd.read_csv(D + 'equal-dips-2P-test.csv')
for r in t.itertuples():
    if str(r.P_excluded_strict) == 'True':
        put(r.review_id, 'period', 'adopted_period_days', round(2 * r.P_d, 7), 'proposed',
            f'twin at 2P: P excluded (ratio {r.excl_ratio:.1f}, strict)', D + 'equal-dips-2P-test.csv')
    elif str(r.P_excluded_default) == 'True':
        put(r.review_id, 'period', 'period_resolution', f'2P favoured ({2 * r.P_d:.7g} d)', 'favoured',
            f'P excluded under default assumptions only (ratio {r.excl_ratio:.1f})', D + 'equal-dips-2P-test.csv')

# 5b. Equal-dip rows whose eclipse is too short for circular twins at 2P (these replace 5)
TD = D + 'twin-duration-2p.csv'
for r in pd.read_csv(TD).itertuples():
    if r.reading.startswith('2P excluded'):
        put(r.review_id, 'period', 'period_resolution', 'P: drop the 2P alternative (eclipse too short for twins at 2P; eccentric at P, secondary hidden)',
            'proposed', f'T14 {r.T14_h} h is {r.ratio} of the shortest circular-twin eclipse at 2P ({r.T14_twin_2P_h} h; '
            f'secondary-fixed calibration rows 0.86-1.99); twins at P need e >~ {r.e_min_at_P}', TD)
    elif r.reading == '2P disfavoured' and str(r.P_excluded_strict) == 'True':
        put(r.review_id, 'period', 'adopted_period_days', 'P or 2P', 'open',
            f'no visible secondary argues 2P, but T14 {r.T14_h} h is {r.ratio} of the circular-twin eclipse at 2P '
            f'({r.T14_twin_2P_h} h; calibration rows 0.86-1.99); P with e >~ {r.e_min_at_P} fits both', TD)

# 6. Individual readings, which replace the general rules above
TW = D + 'twins-premise-output.txt'
for rid, why in [('R1253', 'parity 37 sigma; alternate eclipses differ by 2.5%, so not twins'),
                 ('R1697', 'odd/even 99.9 vs 76.0 ppt; the visual "secondary" is the alternate eclipse')]:
    put(rid, 'period', 'adopted_period_days', round(2 * P(rid), 7), 'proposed', why, TW)
for rid, why in [('R1405', 'phase-0.5 events 26.6 ppt median against 14.6 ppt needed at P; P not excluded'),
                 ('R1352', 'reviewer saw a shallower secondary; read the sheet'),
                 ('R1042', 'reviewer saw a weaker secondary; best feature 13.4 ppt at 0.60 is 78 h wide; read the sheet')]:
    put(rid, 'period', 'adopted_period_days', 'P or 2P', 'open', why, TW)
put('R1488', 'period', 'period_resolution', f'2P favoured ({2 * P("R1488"):.7g} d)', 'favoured',
    'odd/even mid-times differ 9.5 min overall, but per-sector signs disagree', TW)
put('R1040', 'period', 'adopted_period_days', 'leave P; fill the secondary from a fit', 'proposed',
    'reviewer saw a weaker feature at the secondary phase, which the SB2 text asks for', TW)
put('R1684', 'period', 'period_resolution', 'P: drop the 2P alternative', 'proposed',
    'Earthshine: equal primaries (28.5, 28.6 ppt) and an eclipse-shaped secondary', TW)
put('R1684', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.520, 1.7 ppt', 'proposed',
    'Earthshine fit', TW)
put('R1692', 'period', 'period_resolution', 'P or 2P', 'open', 'visual note ambiguous; needs a fold', D + 'secondary-seen-not-tabled.csv')
put('R1022', 'period', 'period_resolution', 'P or 2P: odd cycles fall in the s91 gap', 'open',
    'alternate dips were never compared; 6.822 and 13.644 d both fit', D + 'secondary-seen-not-tabled.csv')
for rid, lo in [('R1727', 19), ('R1757', 24)]:
    put(rid, 'period', 'period_resolution', f'alias-limited; P >= about {lo} d', 'proposed',
        'one primary and one secondary per sector, years apart', D + 'secondary-seen-not-tabled.csv')
for rid in ['R991', 'R1084', 'R1120', 'R1529']:
    put(rid, 'period', 'adopted_period_days', round(2 * P(rid), 7), 'proposed',
        'TCE period is 2P and Earthshine parity confirms', D + 'tce-doubled-equal-dip-rows.csv')
put('R1090', 'period', 'period_resolution', f'2P favoured ({2 * P("R1090"):.7g} d)', 'favoured',
    'TCE period is 2P; parity untestable; twin test favours 2P', D + 'tce-doubled-equal-dip-rows.csv')
put('R1556', 'period', 'adopted_period_days', 'P or 2P', 'open', 'TCE period is 2P; parity does not confirm',
    D + 'tce-doubled-equal-dip-rows.csv')
put('R946', 'text', 'period_resolution', 'match the adopted 0.942508 d (Gaia SB2 orbit)', 'proposed',
    'text describes the shorter period; TCE and Gaia SB2 give the adopted one', D + 'tce-doubled-equal-dip-rows.csv')
put('R1737', 'period', 'adopted_period_days', 80.93, 'favoured',
    'a 252-ppt eclipse at 40.46 d needs a 96-ppt secondary that is not seen', D + 'twins-premise-output.txt')
put('R1758', 'period', 'period_resolution, limitation', 'P settled; drop the 2P twin and "P/2P degenerate"', 'proposed',
    'Earthshine: real 25 ppt secondary at phase 0.308 in odd and even cycles', D + 'earthshine-duration-results.csv')
put('R1758', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.308, 25 ppt', 'proposed',
    'Earthshine fit', D + 'earthshine-duration-results.csv')
put('R1034', 'epoch', 'adopted_epoch_btjd, depth_ppt, secondary_phase',
    'move T0 by 0.544 P to the deeper (156 ppt) eclipse; record the shallower (~100 ppt) one as the secondary',
    'proposed', 'tabled 296.75 ppt matches neither eclipse; Earthshine fit', D + 'earthshine-duration-results.csv')
put('R1505', 'period', 'period_resolution', 'P = 14.347781 d; drop the twin 2P preference. APOGEE SB2 (q = 0.95, separation up to 148.7 km/s) with the 2.56 h grazing eclipse and no secondary needs e = 0.47-0.75, periastron 20-70 deg from primary eclipse; 2P is excluded', 'proposed',
    '2P must be circular (equal dips): 5.6-6.0 h eclipse and 80 km/s largest separation; assumes the APOGEE pair is the eclipsing pair', D + 'r1505-orbit-output.txt')
put('R1117', 'period', 'adopted_period_days', 2.636664, 'proposed', 'alternate eclipses differ: B 2.4% shallower in 25 of 27 sectors against local flanks',
    'reviews/duet-findings/triples/r1117-depths-output.txt')
put('R1003', 'period', 'adopted_period_days, adopted_epoch_btjd, depth_ppt, secondary_depth_ppt',
    '2026 ephemeris: P 2.878860 d (s101 clock fault removed, errors calibrated on intra-sector scatter), T0 in s100, depths 144.4 / 76.5 ppt; note eclipses absent before 2026', 'proposed',
    'tabled epoch sits in an eclipse-free sector; tabled P is 29 sigma off the 2026 one', 'reviews/duet-findings/triples/r1003-scatter-errors-output.txt')

SC = D + 'spoc-secondary-check-output.txt'
put('R1512', 'secondary', 'secondary_depth_ppt', 9.1, 'proposed',
    'SPOC DV 10.96 ppt at 54 sigma and five second TCEs at phase 0.5 (11.4-12.7 ppt), scaled by the primaries (99.2/125.0); a main-sequence companion makes 11.4 ppt at the fitted primary', SC)
put('R1115', 'secondary', 'secondary_depth_ppt', 13.6, 'proposed',
    "SPOC DV 16.24 ppt at 118 sigma and a second TCE of 19.2 ppt, scaled by the primaries (122.5/146.3); Earthshine's QLP fit gives 17.9 ppt at phase 0.4996; a main-sequence companion makes 15.8 ppt", SC)
put('secondary-depths', 'secondary', 'secondary_depth_ppt',
    'remeasure R998, R1002, R1108, R1112, R1130, R1520, R1523, R1532, R1570: tabled secondaries 2-10x deeper than SPOC measures at the same phase', 'open',
    'all are close binaries ((R1/a)^3 0.041 against 0.003, p 3e-5), so the tabled depth probably includes the ellipsoidal minimum at phase 0.5; SPOC sits nearer the main-sequence expectation for R998 (0.9 against 0.6 ppt; table 7.8), R1002, R1520, R1523 and R1532', SC)

put('depth-dilution', 'text', 'depth_ppt', "say the host-table depths are diluted by TIC's contamination ratio (table/SPOC = 1.01 x 1/(1 + contratio) for 151 rows), so they can be corrected with it", 'for decision',
    "the paper says depths are diluted by any neighbour the pipeline does not correct; QLP depths are already deblended (qlp-depths-deblended)", D + 'depth-dilution-output.txt', target='paper.html')

TOI = 'reviews/duet-findings/novelty/toi-overlap-output.txt'
put('R558', 'paper', 'R558 row', 'name TOI-7093.01 and call it an EBLM (M2 = 0.23 Msun from Gaia), as the paper does for TOI-5149', 'for decision',
    'TOI-7093.01 is a QLP ambiguous planet candidate since 2024-10-24 at the same period; Gaia SB1 K1 21.0 km/s, significance 13.5', TOI, target='paper.html')
# 6b. Rows whose tabled secondary is the deeper eclipse in per-event fits (epoch should mark the deeper one)
for r in pd.read_csv(D + 'deeper-secondary.csv').itertuples():
    if r.review_id == 'R1034':
        continue   # its own entry above
    put(r.review_id, 'epoch', 'adopted_epoch_btjd, secondary_phase, depth_ppt, secondary_depth_ppt',
        f'T0 {r.new_epoch_btjd:.5f} (deeper eclipse, {r.sec_depth_ppt:.0f} ppt); secondary at phase {r.new_secondary_phase:.4f}, {r.depth_fit_ppt:.0f} ppt',
        'proposed' if r.z > 10 and r.ratio > 1.08 else 'favoured',
        f'trapezoid fits with per-event widths: secondary {r.ratio:.2f}x the primary ({r.z:.0f} sigma); table epoch marks the shallower eclipse',
        D + 'deeper-secondary-output.txt')

# 7. Paper, accepted-systems and methods text
PAPER = [
 ('novelty', 'paper.html, README.md', 'novelty headline',
  'take 49 systems out of "no prior identification" (2,039 -> 1,990) or give them their own row', 'for decision',
  "49 accepted systems are in Chopard-Vilhem's public September list; 6 were never reconciled",
  'reviews/duet-findings/novelty/chopard-september-overlap.csv'),
 ('TIC195525295', 'paper.html', 'faint-band conjunction search finds',
  'add TIC 195525295 as a confirmed appointment find: a 4.5-6.3 Rsun giant transited by its 0.19 Msun Gaia SB1 companion at conjunction A every covered cycle (P 26.0162 d)', 'proposed',
  'six clean 2.1-2.6 ppt, 27-31 h transits in 2019-2025, all deeper than every off-conjunction box; TESS period within 0.2 sigma of Gaia; the dips sit on the target pixels in full-frame images (yield/ffi-pixel-check-output.txt); visual triage had labelled it instrumental',
  'reviews/duet-findings/yield/tic195525295-transit-output.txt'),
 ('TIC398571726', 'paper.html', 'faint-band conjunction search finds',
  'add TIC 398571726 as a confirmed appointment find: a 6.8 Rsun giant transited by its >= 0.56 Msun Gaia SB1 companion (P 33.6403 d)', 'proposed',
  'three clean 5.2 ppt, 24 h transits in 2018, 2020 and 2025 on one linear ephemeris (1.6 sigma from Gaia), an occultation of 1.4 ppt half a period later; on full-frame-image pixels the transits sit on the target (5-6 ppt in its aperture, depth-map centroid 7" from its image centroid, as for control eclipsing binaries) and in no resolved neighbour; visual triage had labelled it instrumental',
  'reviews/duet-findings/yield/tic398571726-events-output.txt'),
 ('TIC273812442', 'paper.html', 'faint-band conjunction search finds',
  'add TIC 273812442 as a confirmed appointment find: its >= 0.59 Msun Gaia companion is occulted by the 4.7 Rsun giant at conjunction B (P 42.0457 d), the closer conjunction, with no transit at A', 'proposed',
  'three 2.5-2.7 ppt, 11 h dips 0.12-0.16 d after Gaia conjunction B (sigma 0.36 d), on one ephemeris to 0.3 h; null max 1.24 ppt; the companion gives about 3 ppt of the light, a third of one main-sequence star of that mass; the dips sit on the target pixels in full-frame images (yield/ffi-pixel-check-output.txt); both 2026 conjunctions B, forecast in advance, hold the dip within 0.06 d (2.4 and 2.1 ppt; yield/tic273812442-2026-output.txt)',
  'reviews/duet-findings/yield/tic273812442-events-output.txt'),
 ('TIC409052032', 'paper.html', 'faint-band conjunction search finds',
  'add TIC 409052032 as a confirmed appointment find: a 4.8 Rsun star transited by its >= 0.52 Msun Gaia SB1 companion at conjunction A (P 25.5405 d)', 'proposed',
  'three 5.5-6.4 ppt, 15-19 h dips on one ephemeris to 11 min over 1,456 d, 0.5 sigma from Gaia P, seen in QLP and TESS-SPOC; clean null max 1.63 ppt; the dips sit on the target pixels in full-frame images (yield/ffi-pixel-check-output.txt)',
  'reviews/duet-findings/yield/tic409052032-events-output.txt'),
 ('A73-chopard', 'paper.html', 'Chopard paragraph',
  'say his pipeline flagged seven A73 dips, all on the 17.54 d ephemeris', 'proposed',
  'independent support for the ephemeris and the fade', 'reviews/duet-findings/novelty/a73-chopard-dips.csv'),
 ('table4', 'paper.html', 'Table 4', 'add R716, R752, R787, R789 (24 contradicted orbits)', 'proposed',
  'eclipses land within 1-5 h of Gaia conjunctions at Gaia epoch; Gaia period > 3 sigma off',
  'reviews/duet-findings/gaia-errors/gaia-epoch-test-output.txt'),
 ('A29', 'paper.html', 'Table 4 note', 'note that conjunction B misses by 1.7 d at Gaia epoch', 'proposed',
  'A-sample Gaia-epoch test', 'reviews/duet-findings/gaia-errors/a-epoch-test-output.txt'),
 ('windows', 'paper.html', 'Section 2.2 window clause',
  'windows are about a 4.5-6 sigma correlated window; drop "costs sensitivity rather than correctness"', 'proposed',
  "Gaia's correlated conjunction errors run 1.3-1.7x small on the A sample",
  'reviews/duet-findings/gaia-errors/search-window-budget-output.txt'),
 ('R755', 'paper.html', 'R755 prediction windows', 'widen from +-0.05 d to about +-1 d', 'proposed',
  'third-body timing wander of hours; a two-eclipse prediction misses by a median 8-25 h after about two years',
  'reviews/duet-findings/triples/r755-prediction-miss-output.txt'),
 ('duration_h', 'methods.md', 'duration_h', 'say it is the detection box width, or replace with fitted T14', 'proposed',
  '459 of 855 values sit on 17 grid values; table is 0.41-0.83 of fitted T14',
  'reviews/duet-findings/host-table/nov23-column-flags.csv'),
 ('depth_ppt', 'methods.md', 'depth_ppt', 'say it is the mean depth inside the box (13% below the deepest point typically)',
  'proposed', '24% low for V-shaped eclipses, 2% for flat-bottomed', 'reviews/duet-findings/host-table/depth-column-output.txt'),
 ('tiers-gaia', 'R reviews', 'tier notes R716, R787, R789, R814',
  'Gaia tension no longer argues against association (right binary, wrong Gaia period)', 'for decision',
  'Gaia-epoch conjunction match', 'reviews/duet-findings/gaia-errors/gaia-epoch-test-output.txt'),
 ('tiers-conj', 'R reviews', 'tier notes R740, R816, R723, R755, R833',
  'held at probable for conjunction tension that a dozen confirmed A systems share, and that is within 2 sigma for all five once Gaia errors are scaled by goodness of fit', 'for decision',
  'Gaia-epoch test on the A sample; F2 error scale from 320 conjunctions', 'reviews/duet-findings/gaia-errors/fit-quality-scaling-output.txt'),
 ('R755-precession', 'paper.html', 'R755 note',
  "replace 'precession explanation unproved' with: Gaia's 300.8-d astrometric orbit is inclined at 66.9 deg, so the mutual inclination is >= 20 deg and nodal precession tilts the inner orbit fast enough (0.8-3.9 deg/yr against >= 0.5 needed)", 'favoured',
  'quadrupole precession from Gaia masses and the photocentre orbit; the s110-111 depths will test it', 'reviews/duet-findings/triples/r755-precession-output.txt'),
 ('yield-g11', 'paper.html, paper.pdf', 'Discussion, appointments yield',
  'print the G 11-11.5 sentence once and match Table 1: 45 of 50 reviewed, 42 confirmed, 1.6 per hundred, 5 unreviewed',
  'proposed', 'the sentence ("first twenty of fifty ... 0.8 per hundred ... thirty outstanding") is stale and appears three times in paper.html, twice in paper.pdf',
  'reviews/duet-findings/paper-text/paper-counts-output.txt'),
 ('s101-barycentre', 'review evidence, host tables', 'sector 101-104 eclipse times',
  'correct QLP s102-104 times by the full barycentric correction and s100-101 times by BC(t) - BC(TBJD 4069.5), then refit the 82 ephemerides that use s101+ events (24 move > 3 sigma)', 'proposed',
  's102-104 residuals track the Roemer delay (k = 1.02-1.08); s100-101 carry one correction frozen at TBJD 4069.5 (no free parameter: chi2 11.2/8 and 7.1/7 against 30.4 and 199 as barycentric)', 'reviews/duet-findings/timing/qlp-barycentre-periods.csv'),
 ('A1-caption', 'paper.html', 'Table A1 caption',
  'give A118 the cut-off of A119-A159 (after 2026 October 19), not October 14', 'proposed',
  "A118's printed next primary (2026-11-29) skips its 2026-10-18 primary; every other row matches its group's cut-off",
  'reviews/duet-findings/paper-text/next-primary-check-output.txt'),
 ('A1-loose', 'paper.html', 'Table A1 note, prediction precision',
  'add A116 (0.14 d), A25 (0.11 d), A51 (0.06 d), A26 and A118 (0.05 d), A80 (0.03 d), A53 (0.03 d) and A63, A130 (0.014 d) to the rows good only to more than a few minutes', 'proposed',
  "each row's own P and T0 errors carried to its printed date; 31 rows unlisted exceed 5 min",
  'reviews/duet-findings/paper-text/next-primary-check-output.txt'),
 ('A108-HP', 'paper.html', 'Table A1d, A108', 'add HP', 'proposed',
  "the Discussion has A108's eclipse on 258 Harvard plates (z = 19)", 'reviews/duet-findings/paper-text/plate-window-output.txt'),
 ('A37-period', 'paper.html', 'Table A1b, A37', 'adopt the plates P = 22.6131 +- 0.0002 d (next primary 54 min later, error 7 min instead of 1.6 h)', 'for decision',
  'the plates detect A37 over about 1,400 cycles; the kept TESS period is 0.55 of its own error from it', 'reviews/duet-findings/paper-text/plate-window-output.txt'),
 ('planet-null', 'paper.html', 'Discussion, null planet search',
  'state the single-transit shortfall to match its expectation (about 3 expected and none found is p = 0.05, 1.6 sigma; 2.5 sigma needs about 5) and the 95% bound as 7.0% (exact) or say rule of three', 'open',
  'Poisson and binomial arithmetic; the estimator is not in the release', 'reviews/duet-findings/paper-text/planet-null-stats-output.txt'),
 ('R558-TOI', 'paper.html', 'reclassified TOIs (with TOI-1897, TOI-5149, TOI-5394)',
  'add R558 = TOI-7093.01 (PC, TFOPWG APC): Gaia SB1 at the same period gives a companion of at least 0.23 Msun, so not a planet; note the prior TOI detection in its novelty entry', 'proposed',
  'Gaia SB1 P 2.837254 +- 0.000232 d against TOI 2.837194 d; eclipse 0.08 d from the Gaia conjunction (error 0.21 d)', 'reviews/duet-findings/novelty/toi-overlap-output.txt'),
 ('TOI-reviewed-13', 'paper.html', 'review table and reclassified TOIs',
  'name the 13 reviewed systems that are open TOIs (TOI-162, 759, 2819, 3006, 3155, 3260, 3756, 3904, 4792, 5761, 6568, 7093, 7584) and state that their Gaia orbits at the TOI period rule out planets; decide whether TOI status counts as prior knowledge', 'proposed',
  'minimum companion 0.069-0.83 Msun; periods agree to 0.2%', 'reviews/duet-findings/novelty/toi-reviewed-gaia-output.txt'),
 ('TOI-5156', 'paper.html', 'reclassified TOIs (with TOI-1897, TOI-5149, TOI-5394)',
  'add TOI-5156.01 (PC/PC) as a grazing occultation of an M-dwarf companion: Gaia SB1 at the same period, epoch at the conjunction with the companion behind', 'proposed',
  'P 22.85241 d against Gaia 22.8531 +- 0.0171 d; epoch 0.09 d from conjunction; companion >= 0.20 Msun; depth and 2.0 h duration fit b ~ 1.09 R1', 'reviews/duet-findings/novelty/toi-gaia-match-output.txt'),
 ('R725-period', 'paper.html', 'R725 unresolved 65-day period',
  'resolve in favour of 59.92 d: TOI-706.01 period 719.04 d = 12 x 59.920 d, Gaia AstroSpectroSB1 59.9213 +- 0.0090 d; 65 d does not divide 719.04 d', 'proposed',
  'TOI table and Gaia orbit in the repository', 'reviews/duet-findings/novelty/toi-gaia-match.csv'),
 ('toi-eb-unfound', 'review evidence', 'main-search finds',
  'explain why TOI-586.01, TOI-2008.01 and TOI-2544.01 (TFOPWG EB false positives at Gaia period, inside windows) are not finds', 'open',
  'epochs 1.1-3.1 d from Gaia conjunction against 5-7 d half-widths; z 20 and 29 for two of them', 'reviews/duet-findings/novelty/toi-gaia-match.csv'),
 ('s14-15-clock', 'review evidence', 'sector 14 and 15 eclipse times',
  'replace QLP s14-15 eclipse times with TESS-SPOC re-times (45 of 73 done); keep 1.5x Roemer plus 1.6 min error for the rest', 'proposed',
  'the QLP early-sector columns carry a barycentric correction for the wrong position, per star: errors -7.3 to +16.7 min, 0.4-4.1x the delay; a single 1.5x leaves 96 s rms', 'reviews/duet-findings/timing/clock-model-check-output.txt'),
 ('published-ephemerides', 'review tables (period_days, period_error_days, primary_epoch_btjd)', '82 ephemerides using s101+ events',
  'refit with corrected times before publishing predictions: 2028 primaries move a median 6.5 min, > 10 min in 29, beyond 2 sigma in 33', 'proposed',
  'same periods as their measurements.json; corrected periods move > 1 published sigma in 51', 'reviews/duet-findings/timing/published-ephemeris-shifts.csv'),
 ('methods-timing', 'methods.md', 'timing section',
  'state that all times are BJD_TDB and that the QLP s14-15 and s100-104 times were corrected or replaced by TESS-SPOC', 'proposed',
  'those sectors time as if their clocks differ (see s101-barycentre, s14-15-clock)', 'reviews/duet-findings/timing/qlp-barycentre-output.txt'),
 ('A204-etv', 'paper.html', 'A204 note', "replace the open 'third body or a pipeline systematic' with: the s99-s102 swing is the sector 101-102 clock fault in the house's QLP times (5.0 min predicted, about 6 seen)", 'proposed',
  'clock model leaves 0.6 min rms of 1.9', 'reviews/duet-findings/timing/a-system-etvs-output.txt'),
 ('A167-etv', 'paper.html', 'A167 note', 'drop the s100-s101 swing as evidence of a short outer period (it is the frozen s100-101 clock correction); keep the slower +-2 min variation as the third-body hint', 'proposed',
  'the clock predicts a -2.3 min step, seen -2.6 / -2.9', 'reviews/duet-findings/timing/a-system-etvs-output.txt'),
 ('sb2-masses', 'paper.html', 'Section 3.4 or a new table',
  'give dynamical masses for the 34 eclipsing Gaia SB2s whose orbits hold at the eclipse period (median 1.10 Msun per star, 3% errors); leave out A28, whose eclipse cannot hold its giant on Gaia\'s orbit', 'for decision',
  "eclipses fix sin i; masses reproduce the paper's A179 and A204 values and agree with TIC masses (median 0.98)",
  'reviews/duet-findings/masses/sb2-masses.csv'),
 ('R729', 'paper.html', 'Table 4', 'add R729 (25 with R716, R752, R787, R789): Gaia SB2 gives 0.30 + 0.31 Msun for a 5,800 K, 4.2 Lsun pair, and its period misses the eclipses',
  'proposed', 'masses 3.4x below the TIC mass; period and conjunctions already in tension',
  'reviews/duet-findings/masses/sb2-masses-output.txt'),
 ('R750', 'paper.html', 'Table 4', "add R750 (26 with R716, R729, R752, R787, R789): its secondary eclipses come 12.51 d after the primary where Gaia's SB2 e and omega put them at 15.88 d",
  'proposed', '9 eclipses of two kinds; primaries 0.15-0.18 d from Gaia conjunction A; A-to-B phase 0.416 against 0.528 +- 0.007, 5.7-8.6 sigma with errors scaled by sqrt(chi2/nu)',
  'reviews/duet-findings/gaia-errors/r750-secondary-output.txt'),
 ('266769521', 'paper.html', 'Table 5 (further corrections from the candidate checks)', "add: Prsa et al. (2022) list a 0.536167 d eclipsing binary at TIC 266769521; the eclipse is AA Cet, Gaia DR3 5134682575449602560 (TYC 6430-631-1), 6.6 arcsec away",
  'proposed', 'TESS difference centroids in s30 and s97 lean to the neighbour; VSX AA Cet (EB, 0.5361687 d) sits at its position; Hipparcos HIP 9258 AB saw 0.54 d (Fable)',
  'reviews/duet-findings/yield/catalogue-pixels.csv'),
 ('379806358', 'paper.html', 'Table 5 (further corrections from the candidate checks)', "add: Prsa et al. (2022) list a 0.430789 d eclipsing binary at TIC 379806358; the signal is WISE J170737.5-705248 (EW, 0.4307842 d), Gaia DR3 5804949605393190528 (G 13.4), 41.5 arcsec away",
  'proposed', 'pixel fits with injected controls place it 1.7-4.1 arcsec from the neighbour in s102 and s103; VSX position matches to 0.01 arcsec (Fable)',
  'reviews/duet-findings/yield/catalogue-pixels.csv'),
 ('148624083', 'paper.html', 'Table 5 (further corrections from the candidate checks)', "add: IJspeert et al. (2024) list 0.598952 and 0.142218 d eclipse signals at TIC 148624083 that TESS does not show",
  'proposed', 'nothing across the frame above 0.4-0.8 ppt at either period in s48 (the catalogue year) or s75; no VSX variable within 60 arcsec (Fable)',
  'reviews/duet-findings/yield/catalogue-pixels.csv'),
 ('168656470', 'paper.html', 'Table 5 (further corrections from the candidate checks)', "add: IJspeert et al. (2024) list a 0.116934 d eclipse signal at TIC 168656470 that TESS does not show",
  'proposed', 'nothing across the frame above 0.3-1.0 ppt in s31 (which holds the catalogue epoch) or s4; no VSX variable within 60 arcsec (Fable)',
  'reviews/duet-findings/yield/catalogue-pixels.csv'),
 ('R1819', 'R reviews', 'R1819 note', "say Gaia's SB2 cannot be right (e = 0.61 at 3.63 d; 0.35 Msun each for a BP-RP 0.78, M_G 3.8 pair); the eclipse period is Gaia's but not its K or e",
  'proposed', 'masses about 3x too small for the photometry; no other binary under 3 d is eccentric',
  'reviews/duet-findings/masses/sb2-masses-output.txt'),
 ('A108', 'paper.html', 'A108 note', 'call A108 a semi-detached Algol with a double-mode delta Scuti gainer (12.138 and 15.691 c/d); i = 73 deg, masses 1.70 + 0.47 Msun', 'proposed',
  'the pulsation dims in primary and not in secondary; the 47-49 ppt double wave is the companion\'s and needs a lobe-filling star; the Roche fit gives the gainer 2.1-2.4 Rsun, as its radial fundamental does',
  'reviews/duet-findings/masses/a108-roche-output.txt'),
 ('A45', 'paper.html', 'A45 note', "say the 21.68-d Gaia SB2 is a real 1 Msun twin pair (masses fit, i about 67-83 deg, not eclipsing), so the 31.15-d eclipser is a second pair", 'favoured',
  'M sin3 i 0.98 + 0.93 Msun against a TIC mass of 1.12; unlike A54 the Gaia orbit is physical', 'reviews/duet-findings/masses/sb2-masses.csv'),
 ('A28', 'paper.html', 'A28 note', "note that A28's eclipses and DR3 parallax need M_tot = 3.0-5.3 Msun, 1.8-3.0x Gaia's SB2 mass sum: Gaia's semi-amplitudes are too small by 17-31% or a third star gives about a third of the light", 'favoured',
 "limb-darkened eclipse geometries that reproduce the fitted T14 and ingress fractions give a = 84-101 Rsun against Gaia's a sin i = 69.6; Gaia's goodness of fit is 14.9; a new RV orbit or a spectroscopic light ratio would settle it",
 'reviews/duet-findings/masses/a28-output.txt'),
 ('A119', 'paper.html', 'A119 note', "note that A119 is a triple: the eclipsing pair's systemic velocity follows Gaia's 596-d astrometric orbit (DR4 epoch velocities, K 9.2 +- 0.9 km/s), so a tertiary of about 0.84 Msun orbits the 1.41 + 1.46 Msun pair; its 235-s light-travel swing is below what the TESS times can yet test", 'proposed',
  "36 DR4 double-lined epochs, components reassigned from |v1 - v2|; chi2 319 (constant) -> 78 for 34 on the astrometric orbit; DR4's own SB1 outer orbit (602 d, K 11.2 +- 1.6) and DR3's 601-d astrometric orbit agree",
  'reviews/duet-findings/triples/a119-gamma-output.txt'),
 ('A19-A72-A74', 'paper.html', 'A19, A72 and A74 notes', "add that Gaia's astrometric inclinations are edge-on within their errors (91.2 +- 2.4, 91.8 +- 3.0 and 90.3 +- 1.6 deg), as the eclipses require", 'proposed',
  'periods and conjunction times also agree with the eclipses; rms pull 0.91 over 12 checks on four astrometric orbits', 'reviews/duet-findings/gaia-geometry/astrometric-eclipsers-output.txt'),
 ('A95', 'paper.html', 'A95 note', "add that the timing follows Gaia's 541-d astrometric orbit in phase as well as period (amplitude 3.48 +- 0.25 min with Gaia's phase fixed; free phase within 9 deg)", 'proposed',
  "Gaia's elements fixed cut chi2 261.5 -> 61.6 with one parameter; the photocentre lower bound is 3.25 min", 'reviews/duet-findings/triples/a95-ltte-output.txt'),
 ('R630-etv', 'R reviews', 'R630 note', 'note a probable tertiary: curved timing (+-400 s), light-travel P3 1,440-2,580 d, m3 >= 0.54 Msun; TESS returns only in sectors 120-122 (2027), where it and a period change part by more than an hour', 'open',
  'linear chi2 373/18, quadratic 25.5/17, light-travel 14.8/15 on clock-clean times', 'reviews/duet-findings/timing/etv-orbits-output.txt'),
 ('R623-etv', 'R reviews', 'R623 note', "note a tertiary: an eccentric light-travel orbit (P3 >= 2,000 d, e about 0.5, semi-amplitude >= 350 s) fits all 160 TESS-SPOC eclipse times in 11 sectors; the short (2,000-2,500 d) and long (>= 3,500 d) branches part by about 33 min in sectors 121-123 and by 5-13 km/s in systemic velocity in 2018-19 (Gaia DR4)", 'favoured',
  "Earthshine's times: chi2 165/151 against 256,000 for linear ephemerides; Gaia DR3's conjunction and period do not separate the branches; the depths cap a main-sequence tertiary at about 0.4 Msun, so P3 beyond about 5,000 d needs a white dwarf",
  'reviews/duet-findings/timing/r623-gaia-branches-output.txt'),
 ('astrometric-triples', 'R reviews', 'R623, R630, R423 notes', "note that Gaia DR3 flags each as an astrometric binary (RUWE 3.0, 3.7, 1.7), independent evidence for the tertiary the timing shows; only 4 of 275 systems timed in three or more sectors carry the flag", 'proposed',
  'one-sided Fisher p = 4e-4 for 3 of 14 timing-variation candidates; an inner orbit of days cannot move the photocentre measurably', 'reviews/duet-findings/timing/astrometric-flag-output.txt'),
 ('sb1-triple-cut', 'paper.html', 'Discussion, third bodies (and the Limits paragraph)',
  "add that Gaia DR3 publishes SB1 orbits only below goodness of fit 3, so the SB1 input cannot hold an inner pair whose tertiary moves its systemic velocity by more than about one per-epoch RV error over 2014-17: it loses most pairs with a >= 0.5 Msun tertiary inside 2 yr and >= 1 Msun inside 4 yr, the triples with the largest light-travel signals; double-lined inputs have no such cut (A95 and A119 have goodness of fit 23)", 'proposed',
  'none of 1,312 Gaia SB1 rows in the repository reaches 3 (SB2s to 42); simulated DR3 RVs at the sample median N 22 and 3.7 km/s per epoch',
  'reviews/duet-findings/triples/sb1-triple-survival-output.txt'),
 ('R371-etv', 'R reviews', 'R371 note', 'note a probable tertiary on an eccentric orbit: light travel with e about 0.6, P3 2,700-5,200 d (7.5-14 yr), semi-amplitude 6-32 min, m3 >= 0.46 Msun; the 2026 eclipses rule out a steady period change and a circular orbit', 'favoured',
  'sector 110 (2026) eclipses 13 min early against the quadratic forecast and 5-15 min late against every circular light-travel forecast; refit chi2: quadratic 269/27, circular 29.0/25 (needs m3 about 2 Msun), eccentric 21.1/23',
  'reviews/duet-findings/timing/etv-2026-output.txt'),
 ('R423-etv', 'R reviews', 'R423 note', 'note a tertiary: periodic light-travel timing (+-150 s, P3 >= 1,440 d, m3 >= 0.18 Msun), which predicted the 2026 eclipses where a steady period change did not', 'proposed',
  'sectors 109-110 (2026): measured minus forecast -6 to -91 s for the circular light-travel orbits allowed by the pre-2026 times, -529 s for the quadratic, -275 s for linear; refit chi2 quadratic 387/20 against 2.5-3.0 for light travel',
  'reviews/duet-findings/timing/etv-2026-output.txt'),
 ('R417-precession', 'R reviews', 'R417 note', "note that R417's eclipses are fading: the orbit's inclination falls by 0.153 +- 0.016 deg/yr (88.86 deg in 2019, 87.57 in late 2026), both eclipses shorten (6.66 to 6.07 h and 8.03 to 6.93 h) and the line of apsides turns at 0.5-0.8 deg/yr, over 100 times what relativity and tides give; a third body on an orbit of about 4 yr or less drives both, and at the current rate eclipse B ends in about 13 yr and A in about 19", 'proposed',
  'QLP sectors 9-90 and SPOC full-frame images in sectors 99 and 110; duration drift -4.50 +- 0.18 min/yr, linear (chi2 4.4 for 4); FFI and QLP durations agree in s89-90; P_A - P_B = +34.8 +- 0.5 s per cycle; dilution cannot change a duration',
  'reviews/duet-findings/triples/r417-model-output.txt'),
 ('precession-discussion', 'paper.html', 'Discussion, third bodies', "add that an appointment holds only while the inner orbit's inclination does: R417 is a measured case (eclipses shortening 4.5 min per year, gone in 13-19 yr), beside R755's switch-on; among 446 systems timed in two or more sectors it is the only steady duration drift, so precession this fast is rare on TESS's 7-yr baseline", 'for decision',
  'durations are immune to the sector-to-sector QLP depth calibration (3% floor, +4% in s27-39, -3.5% in s94-104), so a duration drift is the clean test',
  'reviews/duet-findings/timing/depth-survey-output.txt'),
 ('abstract-methods', 'paper.html', 'Abstract, method totals',
  'Gaia-orbit period folds contribute 803 (not 804) and the mixed-method period-free follow-up 45 (not 46)', 'proposed',
  "current-accounting.json gives 803 and 45, summing with the other methods to 2,039; the Abstract's own mixed-method sentence says 45",
  'reviews/duet-findings/paper-text/paper-counts-output.txt'),
 ('tableA1-status', 'paper.html', 'A-labelled table, status column',
  'A74 confirmed; A30, A103, A125 and A157 marked as prior-known recoveries, not counted', 'proposed',
  'the release has A74 confirmed and excludes the other four; the column still says probable and confirmed (a note elsewhere explains)',
  'reviews/duet-findings/paper-text/paper-counts-output.txt'),
 ('table4-ecosw', 'paper.html', 'Table 4 and its rule',
  "count an e cos w failure only beyond 3 sigma of Gaia's error scaled by the solution's goodness of fit (1.24 exp(0.18 F2) for SB1s): A145 (4.6 sigma) and A65 (3.6) stand; A21, A63, A159 and A202 become tensions (1.7-2.2); A28 and A30 are SB2s with goodness of fit 14.9 and 23.7, so note that their contradictions are on poorly fitted solutions",
  'for decision', "Gaia's SB1 errors are right at F2 <= -1 and about 2x too small near F2 = 3 (conjunctions of 320 systems; the same scale brings circular short binaries' e/sigma to 0.95); 5.2 chance 3-sigma failures expected among 184 at the flat 1.37, 8 in Table 4",
  'reviews/duet-findings/gaia-errors/fit-quality-scaling-output.txt'),
 ('window-f2', 'paper.html', 'Limits (Gaia error calibration)',
  "add that Gaia DR3's SB1 errors grow with the solution's goodness of fit (about 1.0x at F2 = -1, 1.5x at 1, 2.1x at 3 on conjunctions and eccentricities), so appointment windows built from Gaia's errors are tight for poorly fitted orbits and generous for well-fitted ones; a window scaled by F2 calibrates every F2 quartile",
  'for decision', 'conjunction pulls at Gaia epoch widen with F2 (Spearman p = 0.001 for 155 A systems, 0.007 for 165 R systems); period pulls do not; the main search shows no yield cost (appointment finds flat with F2 at fixed depth, p = 0.47)',
  'reviews/duet-findings/gaia-errors/fit-quality-scaling-output.txt'),
  ('yield-depth', 'paper.html', 'Discussion (why the appointments method works, and its yield)',
  "add that the yield is set by eclipse depth and Gaia orbit quality: in the G 11.5-12 cohorts deep eclipses (60 ppt or more) on orbits of significance 30 or more are found at the geometric rate (18 against 18.3 expected), shallow ones at about 0.4 of it and the day-long eclipses of giants at about 0.1, and weak orbits (significance below 15) yield about a fifth; the main search's three bands have the same geometric expectation (6.4-6.6 per hundred), so their different per-hundred yields are not geometry",
  'for decision', '155 eclipsing systems expected from the Gaia rows against 61 found; deep share of finds 40/61 against 35% expected (p = 1e-6); robust to depth floor, masses, companion radii and coverage',
  'reviews/duet-findings/yield/fresh-band-yield-output.txt'),
  ('faint-band-channel', 'paper.html', 'Methods (faint-band conjunction and raw-event search)',
  "say that the review leads came from visual sheets of the period-free raw-event harvest alone, so all 66 accepted claims carry a raw-event dip flag and none rests on the conjunction windows; the 485 conjunction-only passes were not reviewed (and show no excess of repeated dips at a fixed conjunction offset)",
  'proposed', 'triage_fresh*.py plots only bulk_events.py dip windows; 61 of 61 Gaia-period finds are dip-flagged, 49 also pass the appointment test',
  'reviews/duet-findings/yield/fresh-band-channels-output.txt'),
  ('yield-bands', 'paper.html', 'Discussion (why the appointments method works, and its yield)',
  "replace the reading of 1.0 (G < 10) against 2.1 (G 10-11) per hundred as a property of the method: the Gaia orbits predict the same 6.4-6.6 eclipsing systems per hundred in every band, and most of the bright band's shortfall is eclipsers already catalogued (38 Prsa/IJspeert eclipsing binaries among the main-search targets are shown to be the Gaia orbit, 14 of them by a TESS fold on Gaia's period, and 14 more sit at Gaia's conjunctions in the TESS windows); counting these with the new finds, the three bands yield 0.37, 0.40 and 0.34 of the geometric expectation",
  'for decision', 'new finds alone: band-free fit predicts 27.7 at G < 10 against 14 (p = 0.003); band terms p = 0.032 (24 verified catalogued), 0.16 (38 with the TESS fold), 0.18 (45 with TESS window support), 0.32 (52 with both), 0.33 (76 not robustly contradicted), 0.30 (all 77 on the target); of the 9 catalogue entries robustly a different signal by phase (19 before scaling the Gaia errors by fit quality), TESS pixels, VSX and the event times put 4 off the target, 4 on the Gaia orbit and 1 on the target; the window statistic flags the same 48% of strong deep-eclipse stars in every band',
  'reviews/duet-findings/yield/catalogue-check-output.txt'),
  ('sample-m-giants', 'paper.html', 'Methods (main appointment search sample)',
  "say that about 80 of the 6,357 targets are M giants (M_G < -1) whose Gaia SB1 solutions (median K1 1.2 km/s, companions of about 0.02 Msun) would put the star outside its own Roche lobe, so these solutions are not binary orbits and cannot give an eclipse at Gaia's period; or drop them from the per-hundred denominators",
  'for decision', '91% overfill the Roche lobe at periastron and 81% are larger than the semi-major axis; giants of M_G 0-3 overfill in 0-1.4%; 107 overfilled orbits in all, carrying 2.6 of the detectable eclipse chance',
  'reviews/duet-findings/yield/significance-channels-output.txt'),
  ('yield-weak-orbits', 'paper.html', 'Discussion (why the appointments method works, and its yield)',
  "where the lower yield of weak Gaia orbits is mentioned, attribute it to shallower predicted eclipses and eclipsers already catalogued (G < 11.5) and to single events whose cycle a loose Gaia period cannot fix (G 11.5-12, where weak-orbit leads end plausible twice as often), not to spurious orbits",
  'for decision', 'appointment finds rise as significance^0.45 alone; catalogued eclipsers do not (^-0.10 +- 0.15; ^+0.18 +- 0.28 for the 24 verified at the Gaia period); with continuous predicted depth all eclipsers go as significance^0.09 +- 0.10; catalogued eclipsers reach window z >= 20 in 59% (weak) and 60% (strong) of cases, against 19-20% background; G 11.5-12 weak-orbit leads: 17/36 plausible against 23/102 (p = 0.009), refuted alike',
  'reviews/duet-findings/yield/significance-channels-output.txt'),
  ('appointment-null', 'paper.html', 'Methods (appointments: the null and z)',
  "say that the null holds the single-window statistic while the tested event is the best over all of a star's windows, so z and the no-null-window cut loosen with the number of windows (z >= 8 for 18% of main-search stars with no known eclipser and up to 3 windows, 62% with more than 20); or rebuild the null from the best event over as many random windows as the star has predicted ones",
  'proposed', 'G 11.5-12 results: per-window best SNRs sit at the null median (-0.17) and the tested best 10.7 above it; z median 1.9 to 11.1 with window count for stars without an accepted eclipse; main-search z median 1.2 to 11.9',
  'reviews/duet-findings/yield/window-null-output.txt'),
 ('coverage-z', 'paper.html', 'Methods (Coverage paragraph)',
  "say that z is blank for 991 of the 3,709 science stars at G < 11 (27%), not 756, and that what sets it is the room outside the predicted windows rather than full coverage: z is blank for 77% of stars whose two windows leave less than half a window width of the orbit free and 2% of those with more than five, so it is mostly an SB1 matter (31% blank, against 5% for SB2); the seven reported systems that never faced z are the ones with under 1.5 window widths of room",
  'proposed', 'z blank for 991 rows in the main-search Gaia rows; 80% of blank rows have room under 1.5 window widths; in the G 11.5-12 results with null summaries, MAD = 0 for 80-98% of nulls with fewer than 40 windows placed and 53% of full nulls with under 1.5 widths of room',
  'reviews/duet-findings/yield/blank-z-output.txt'),
 ('appointment-null-self', 'paper.html', 'Limits (completeness of the appointments search)',
  "in the Limits sentence on the null defect, say that the random windows could overlap any predicted window, the find's own included: a null window was kept only by its centre (hw + 1 d from each predicted centre) and a tie counted as an exceedance, so a single eclipse more than 1 d from its predicted conjunction could be matched by itself",
  'proposed', "of the 19 null-vetoed period-free finds at Gaia's period, 9 veto themselves (Earthshine's re-run of appoint.py): all 9 lie 1.3-6.2 d from the conjunction, and 9 of the 16 finds more than 1 d out with a null are vetoed this way against 0 of 12 within 1 d; in 'overlap' mode all 9 go to 0 exceedances",
  'reviews/duet-findings/yield/null-self-match-output.txt'),
 ('appointment-sb2-windows', 'paper.html', 'Limits (completeness of the appointments search)',
  "say that the windows use Gaia's quoted conjunction errors, which for double-lined solutions leave out their poor fit, so on poorly fitted SB2 orbits the windows are too narrow: appointment finds fall from 0.42 of the detectable chance in the best-fitted third of SB2 targets to 0.13 and 0.12 above, while eclipsers counted without the windows hold at 0.39-0.44; or widen SB2 windows by sqrt(chi2/nu)",
  'for decision', "errors scaled by sqrt(chi2/nu) (median 1.5, 2.7, 5.2 by fit-quality tercile) leave 92%, 71% and 43% of eclipses inside the windows, predicting 8.3-9.1 finds in the upper two terciles against 4 (P = 0.05-0.09); R750, R752 and TIC 236647148 have eclipses outside their windows",
  'reviews/duet-findings/yield/fit-quality-yield-output.txt'),
 ('appointment-omega-centring', 'paper.html', 'Methods (appointment windows) and Limits',
  "say that where Gaia's omega is poorly constrained the windows are not centred on the conjunctions: appoint.py draws T_p and omega independently, so for omega errors near 90 degrees and above the drawn conjunctions spread over the whole orbit and both windows land near T_p + P/2 with a spread of P/sqrt(12); the centre is the median of the drawn conjunctions, each placed in the cycle after its own drawn periastron; this affects 343 main-search targets with omega errors above 60 degrees (159 above 90), where the window misses Gaia's nominal conjunction for 13% of conjunctions at 60-90 degrees and about half above 90, putting 5.6 of their 19.6 expected detections outside the windows, and is how R763 was missed; or centre these windows on the conjunction time computed from the nominal elements, which Gaia's correlated errors fix to about 2 d (median sigma) against 10-11 d on the independent errors",
  'proposed', "in 2,406 fresh-band targets run through the same appoint.py, the window centre's median distance from T_p is 0.49 P and sig/P 0.30 for omega errors of 120 degrees and above (uniform: 0.5 and 0.289), and A and B centres coincide within 0.05 P for 74-100%; R763's main-search window sits at T_p + 0.506 P, 11.6 d from nominal B, while its eclipses are within 0.4 d of nominal A, and R779's fresh-band eclipses, 0.8 d from nominal A, fell outside both of its windows; at omega errors of 90 degrees and above the search found 0 against 2.2 predicted (P = 0.11); the median rule matches all 4,761 saved fresh-band centres to within the 5,000-draw seed scatter and puts R763's main-search window at T_p - 0.498 P (observed -0.494 P)",
  'reviews/duet-findings/gaia-errors/window-centring-output.txt; reviews/duet-findings/gaia-errors/window-rule-output.txt'),
 ('appointment-astrospectro-omega', 'paper.html', 'Methods (appointment windows) and Limits',
  "say how AstroSpectroSB1 orbits were windowed: Gaia gives their omega only through the Thiele-Innes constants, and appoint.py set omega = 0 with Gaia's eccentricity (median 0.31) for the 93 such main-search targets, so for most of them both windows missed both conjunctions (61% of orientations); or rebuild their windows with omega = atan2(C, H) and re-search them",
  'proposed', "all 145 fresh-band windows of the 16 flagged targets sit within 0.15 d of the omega = 0 conjunctions; R756's main-search window is on the omega = 0 conjunction A (half-width 1.4 d) and its eclipses lie 1.6-2.0 d before it, 0.09-0.47 d from the conjunction with omega = 39.6 deg from C and H; 6 of the 7 other targets with Thiele-Innes rows here have both windows 2.3-6.1 d from both true conjunctions",
  'reviews/duet-findings/gaia-errors/astrospectro-omega-output.txt'),
 ('R493-attribution', 'reviewed-extension.csv', 'R493 next_check and attribution',
  'attribution resolved on target: the stacked difference image of seven eclipses sits 0.25 +- 0.14 px from the target, and a point source at the 1.16-px G = 12.96 neighbour is worse by delta chi2 1905 (errata); odd/even agree to 7% (2 sigma); no secondary below 0.41-0.46 ppt (3 sigma)',
  'proposed', 'errata pixel analysis, Nov 28 (Duet/2026-11-28-opus-r493-pixel); report still says unresolved',
  'reviews/duet-findings/masses/r493-consistency-output.txt'),
 ('R493-companion', 'paper.html', 'R493 / TOI-7584.01 description',
  'describe the companion as most likely a star at the hydrogen-burning limit (about 0.084 Msun): the limb-darkened fit gives k = 0.1087 (+-0.002), so R2 = 1.00 +- 0.02 R_Jup on the parallax radius, about 20% large for an old brown dwarf of the 69 (56-83) M_Jup that Gaia K1 gives, while an old 0.084 Msun star fits with K1 1.7 sigma above Gaia; a third star sharing the light (which the transit density hints at) leaves R2 at k times the parallax radius',
  'favoured', "errata's MCMC transit fit; the transit-density host (0.73-0.78 Rsun) needs third light, which dilutes the eclipse by the factor it shrinks the host; an RV orbit and a spectrum settle it",
  'reviews/duet-findings/masses/r493-transit-output.txt'),
 ('qlp-depths-deblended', 'paper.html', 'Methods (depth columns)',
  'say which depths are diluted: the host table (R946-R1802) gives depth in the measured flux, diluted by blended light (methods), while depths measured on QLP light curves (bright follow-up reports) are deblended by construction, because QLP sets each star\'s baseline from its TIC magnitude (Huang et al. 2020), and fall short only by the PSF light outside the aperture (R493: 10.44 against 13.1 ppt on the target, x1.25, where 1 + contratio is 1.74)',
  'proposed', 'QLP method paper; over 376 review reports QLP/TESScut-3x3 depth goes as (1 + contratio)^0.93; Gaia-companion radii from 264 tabled R-system depths are flat in contratio (gaia-geometry/depth-dilution-physics-output.txt); errata R493 absolute-flux depth',
  'reviews/duet-findings/host-table/qlp-deblending-output.txt'),
 ('appointment-circular-giants', 'paper.html', 'Methods (appointment box widths) and Limits',
  "say that the 14-h maximum box cannot hold the eclipses of the giants whose Gaia orbits are tidally circularised: beyond R1/R_L of about 0.27 (803 of the 1,683 main-search giants) the orbits are circular and every modelled eclipse lasts more than 14 h (91% more than 30 h), and the search found 9 of 79.5 expected there against 23 of 63.9 below the edge, while the period-free screen found 15 there; or search orbits beyond the edge with boxes of up to (P / pi)(R1 / a), about 20-60 h at 20-60 d",
  'proposed', "Gaia's own eccentricities mark the edge: e > 0.05 at 5 sigma in 66% of giant orbits below R1/R_L 0.265 and 13% above (5% at 0.4-0.6), median e 0.23 to 0.03; 9 of the 10 period-free finds at Gaia's period beyond the edge with saved cuts fail the maximum-box rule; omega errors exceed 60 degrees for 16% of the circularised giants, 125 of the 343 targets the window-centring entry concerns",
  'reviews/duet-findings/circularisation/giant-edge-output.txt'),
]
for pid, target, col, prop, st, basis, ev in PAPER:
    put(pid, 'paper', col, prop, st, basis, ev, target=target)


# 8. Expanded-search and later hosts (R1820-R1867), in their own host tables
XS = 'reviews/2026-11-24-expanded-search/host-stars.csv'
XD = 'reviews/duet-findings/expanded-search/'
xs = pd.read_csv(XS).set_index('review_id')
for rid, field, col, prop, st, basis, ev in [
    ('R1820', 'period', 'period_days', '8.4459289 (epoch 2871.975381)', 'proposed',
     "the tabled 8.446010 d is the box period, 22 sigma off a fit to the record's own ten eclipses (+-0.0000036 d), which match Gaia's SB1 8.44591 d; the tabled ephemeris misses s16 by +14 min, s84 by -12 min and BTJD 5000 by 31 min",
     XD + 'host-clock-output.txt'),
    ('R1821', 'period', 'period_days', '5.906889 (epoch 3034.953155), with the s101 times corrected for the frozen clock', 'proposed',
     'QLP s101 times carry the frozen correction (Timing); corrected, the period moves 1.7 sigma and the tabled ephemeris misses the corrected one by 5.1 min at BTJD 5000',
     XD + 'host-clock-output.txt'),
    ('R1842', 'text', 'interpretation',
     "say that the eclipse timing shows Gaia's 281-d orbit as a light-travel delay of 252 s (outer period 248-287 d from the timing alone), so the system is a triple with a tertiary of at least about 1 Msun, and a linear ephemeris is good to about +-4 min",
     'proposed', 'circular light-travel term at Gaia\'s period: chi2 175 against 539 linear, 331 per-sector offsets, 508 parabola; primaries and secondaries move together',
     XD + 'r1842-ltte-output.txt'),
    ('R1850', 'text', 'interpretation',
     "say that the eclipse timing follows a light-travel orbit at Gaia's 910-d astrometric period (timing alone 912.9 d, 909-915 d; semi-amplitude 549 s), so the system is a triple with a tertiary of about the pair's mass, and that a linear ephemeris is good only to about +-9 min",
     'proposed', 'sectors 11-93 forecast the 2026 sector-100 eclipses to -5 +- 7 s (linear misses by 13 min); 258 times, chi2 538 against 16,209 linear',
     XD + 'r1850-s100-output.txt'),
    ('R1831', 'period', 'period_days', '4.632931 (epoch 1334.44346): a 31 ppt secondary sits at phase 0.500 of the 4.633-d spacing', 'proposed',
     'secondary 30.6 +- 0.3 ppt at phase 0.500 in the fold, 27-37 ppt in each of the six sectors (1, 13, 27, 67, 94, 95); at 9.27 d it would be a fourth dip per orbit; alternate primaries equal (192 vs 186 +- 6 ppt, 3.56 vs 3.52 +- 0.03 h)',
     'reviews/duet-findings/host-table/ground-sb2-events-output.txt'),
    ('R1827', 'period', 'period_status', 'adopted: P = 20.232938 d (epoch 1905.66810) on an eccentric orbit (e >= about 0.5), not twins at 2P', 'proposed',
     'fitted T14 3.05 h is 0.44 of the shortest circular-twin eclipse at 2P (calibration: 0.86-1.99 for circular twins, 0.92-1.62 for 2P rows, 0.46-0.59 for eccentric rows at P) and 0.55 at P; phases 0.38-0.58 are not covered by sectors 22 and 48',
     'reviews/duet-findings/host-table/ground-sb2-2p-output.txt'),
    ('R1828', 'period', 'period_status', 'adopted: P = 21.235848 d (epoch 1818.04691) on an eccentric orbit (e >= about 0.45), not twins at 2P', 'proposed',
     'fitted T14 5.76 h is 0.48 of the shortest circular-twin eclipse at 2P; no secondary at any phase above 2.3 ppt (S/N 4.3; 0.3 +- 0.4 ppt at phase 0.5)',
     'reviews/duet-findings/host-table/ground-sb2-2p-output.txt'),
    ('R1832', 'period', 'period_status', 'adopted: P = 14.527846 d (epoch 1658.39081) on an eccentric orbit (e >= about 0.4), not twins at 2P', 'proposed',
     'fitted T14 3.98 h is 0.52 of the shortest circular-twin eclipse at 2P; no secondary at any phase above 2.5 ppt (S/N 4.1; -0.7 +- 0.6 ppt at phase 0.5)',
     'reviews/duet-findings/host-table/ground-sb2-2p-output.txt'),
]:
    rows[(rid, field)] = dict(id=rid, target=XS, column=col,
                              current=xs.loc[rid, col] if col in ('period_days', 'period_status') else '', proposed=prop, status=st, basis=basis, evidence=ev)

put('R969', 'text', 'interpretation',
    "say that Gaia's edge-on 1389-d orbit (photocentre 8.4 mas, about 1.4 au) is too large for a faint third star, so the system is a triple in which Gaia most likely sees a brighter tertiary (or a dark companion of at least 1.3 Msun), and that the eclipse times should carry a light-travel delay of about +-12-14 min",
    'proposed', "Thiele-Innes photocentre size against the total light of a main-sequence triple; a clean SB1 velocity orbit and the short eclipses favour the bright tertiary",
    'reviews/duet-findings/triples/r969-tertiary-output.txt')

# Double-lined rule rows whose own secondary at P excludes 2P (sb2_rule_scope.py); individual readings above stay
SR = D + 'sb2-rule-scope.csv'
for r in pd.read_csv(SR).itertuples():
    if r.evidence == 'own secondary at P' and (r.review_id, 'period') not in rows:
        put(r.review_id, 'period', 'period_resolution, limitation',
            'P: drop the twin 2P preference; the light curve shows its own secondary at P', 'proposed' if r.sec_snr >= 50 else 'favoured',
            f'Earthshine: real secondary, {r.sec_depth_ppt:g} ppt, SNR {r.sec_snr:g}; any eclipse off phase 0 of P would be a third and fourth eclipse per orbit at 2P', SR)
put('R1692', 'period', 'period_resolution', 'P: drop the 2P alternative', 'proposed',
    'Earthshine: 301.9 ppt secondary at phase 0.5045 (SNR 553) against a 391.9 ppt primary; at 2P that dip would fall at 0.25 or 0.75', SR)
put('R1648', 'period', 'period_resolution, limitation',
    'P = 11.896523 d; drop the factor-of-two alternative from the limitation. LAMOST SB2 orbit (Guo et al. 2025) at P, 2P 19 sigma off; eccentric (e about 0.37-0.43), secondary hidden',
    'proposed', 'spectroscopic period 11.903 +- 0.624 d; the duration with K1+K2 = 125.71 km/s needs e sin w = +0.26 to +0.43 for 0.9-1.2 Msun dwarfs',
    D + 'r1648-orbit-output.txt')
put('R1683', 'period', 'period_resolution, limitation',
    'P = 6.292617 d, circular: replace "no secondary found ... eccentric, secondary eclipse absent" and drop the factor-of-two alternative',
    'proposed', 'Earthshine: 157.8 +- 1.5 ppt secondary at phase 0.5005 (SNR 175), e cos w 0.001; seen midway between primaries in sector 20 on the review sheet',
    D + 'r1683-secondary-output.txt')
put('R1683', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.5005, 157.8 ppt (primary 237.5 ppt)', 'proposed',
    'Earthshine fit', D + 'r1683-secondary-output.txt')

put('R1754', 'period', 'adopted_period_days', 'P (eccentric, e >~ 0.15) favoured over the twin 2P', 'favoured',
    'T14 6.33 h is 0.68 of the circular-twin eclipse at 2P (calibration rows 0.86-1.99), and one GALAH spectrum separates the components by 109.4 km/s, 1.16 times the generous circular ceiling at 2P (1 of 48 controls reaches that at its own P)',
    D + 'survey-velocity-2p-output.txt')
for rid, txt in [('R1775', '142.3 km/s in one GALAH spectrum: 1.59 times the circular-twin ceiling at 2P (no control above 1.38), 1.26 at P')]:
    put(rid, 'period', 'period_resolution', 'P favoured over the twin 2P (eccentric at P)', 'favoured',
        txt + '; every photometrically tested equal-dip row above 1.1 has light curves against twins at 2P',
        D + 'survey-velocity-2p-output.txt')

put('R1497', 'period', 'adopted_period_days', '18.85190 (epoch 2801.32854); one eclipse per orbit, no secondary above 2.7 ppt in the 91% of phases covered', 'proposed',
    'the four eclipses (s55, s82) are 18.851, 716.373 and 18.853 d apart; the tabled period puts an eclipse at BTJD 3545.98 between the two s82 ones, '
    'where QLP has 35 points in the eclipse core at 0.4 +- 1.0 ppt and full-frame-image photometry -2.2 +- 1.5 ppt, against 149 ppt eclipses; '
    'GALAH\'s 146.1 km/s separation, 1.39 times the circular ceiling at 18.85 d, then means an eccentric orbit',
    D + 'r1497-period-output.txt')
put('R1775', 'period', 'period_resolution', 'adopted: P = 18.140942 d (epoch 2036.6484) on an eccentric orbit (e >= about 0.35), not twins at 2P', 'proposed',
    'fitted T14 3.69 +- 0.04 h over five eclipses (QLP s27, s67; FFI s105) is 0.55 of the shortest circular-twin eclipse at 2P and 0.69 at P '
    '(calibration: 0.86-1.99 for circular twins, 0.92-1.62 for 2P rows); GALAH 142.3 km/s, 1.59 times the circular-twin ceiling at 2P, agrees',
    D + 'r1775-duration-output.txt')
put('R1768', 'period', 'adopted_period_days', '21.78187 (epoch 1824.8241); secondary at phase 0.8376, 265 ppt and 11.0 h against the primary\'s 409 ppt and 5.3 h (e cos w about +0.53, e about 0.6)', 'proposed',
    'deep eclipses at BTJD 1824.824, 2913.917 and 2935.700 (cycles 0, 50, 51; residuals under 1 min) and shallow ones 3.54 d before two of them, in QLP s19 and s59; '
    'the tabled 12.623433 d joins the s19 and s59 deep eclipses across 88 cycles instead of 51 and misses s59\'s other two eclipses, and its epoch (BTJD 3289.138, s73) has no eclipse (3.7 +- 1.9 ppt); '
    'P/2 is excluded by 8 covered predictions with no eclipse', D + 'r1768-period-output.txt')
put('R1768', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.8376, 265 ppt (QLP)', 'proposed',
    'two shallow eclipses (s19, s59) at the same phase, both twice as long as the primaries', D + 'r1768-period-output.txt')
put('R1768', 'attribution', 'attribution', 'on target in the two sectors with eclipses (s19, s59: 1.1-1.2 arcsec); the s73 "neighbour preferred" difference image was taken at a predicted time with no eclipse', 'for decision',
    'no R1768 eclipse falls on s73 data at the true period (the predicted ones fall in the data gaps and before the sector start)', D + 'r1768-period-output.txt')

# Equal-dip rows at 10 d and beyond: the double-eclipse rows' eccentricities predict as many single-eclipse
# rows as the table holds, so the invisible-secondary 2P test, which assumes a circular orbit at P, does not apply there
ES = D + 'eccentric-singles-output.txt'
for rid in ['R1064', 'R1653']:
    put(rid, 'period', 'period_resolution', 'P or 2P (replaces "2P favoured")', 'open',
        'no visible secondary, but at 10-21 d the double-eclipse rows predict 38 (33-41) eccentric single-eclipse rows against 33 '
        'no-secondary rows, and singles fill the "consistent with 2P" duration class too (4.8 expected, 4 seen; twins at most 3.2 of 20 at 90%)', ES)
put('R1036', 'period', 'adopted_period_days', 'P or 2P (replaces 57.081)', 'open',
    'P excluded only by the circular-orbit invisible-secondary test, which fails for all six strict rows at 10 d and beyond that '
    'have a duration test (R1414, R1422, R1444, R1463 eccentric at P; R1127, R1754 disfavour 2P); a subgiant with no TIC mass; the twin duration ratio is 0.57-0.72 for 1-2 Msun with each twin at half its TIC radius, leaning to P', ES)
put('R1127', 'period', 'adopted_period_days', 'P (eccentric, e >~ 0.18) favoured over the twin 2P', 'favoured',
    'T14 4.96 h is 0.66 of the circular-twin eclipse at 2P; at 10-21 d the disfavoured duration class holds the eccentric singles the '
    'double-eclipse rows predict (3.6 expected, 4 seen)', ES)
for rid, ratio, e in [('R1429', 0.63, 0.23), ('R1688', 0.65, 0.20)]:
    put(rid, 'period', 'period_resolution', f'P (eccentric, e >~ {e}) favoured; drop the twin 2P argument', 'favoured',
        f'T14 is {ratio} of the circular-twin eclipse at 2P; at 10-21 d the disfavoured duration class holds the eccentric singles '
        'the double-eclipse rows predict (3.6 expected, 4 seen)', ES)
# 8. Appendix A predictions and the observing card
for pid, target, col, prop, st, basis, ev in [
 ('tableA1-A30-time', 'paper.html', 'Table A1b, A30 next primary',
  '2026-10-28 12:50 UTC (not 12:43), and the Supplement\'s A times BTJD 4342.032 and 4369.979 (not 4342.028, 4369.975), or a T0(A) that gives those', 'proposed',
  "A30's own T0(A) + 84P gives 12:50 (CHECKCARD.csv: 12:50:05; 1 sigma 3 min); the table's 12:43 is the Supplement's 4342.028, 6 min early on that ephemeris; every other timed row agrees within 3 min",
  'reviews/duet-findings/paper-text/next-eclipses-output.txt'),
 ('A37-plate-period', 'paper.html', 'Discussion (DASCH plates, A37)',
  'say the plates detect A37 at 22.6131 +/- 0.0002 d, fourteen times tighter than the TESS value (22.6115 +/- 0.0029), not twenty; optionally give the next-eclipse time on the plate period as well, 54 min later than Table A1b\'s on 2026 Oct 22', 'proposed',
  'ratio 0.00285/0.0002 = 14.3; the two periods differ by 0.55 sigma; 24 cycles from T0 2460793.300 times 0.00156 d',
  'reviews/duet-findings/paper-text/next-eclipses-output.txt'),
 ('tableA1-caption-dates', 'paper.html', 'Table A1 caption, prediction dates',
  'after 2026 October 19 for A118-A159 (A118 is in that block, not the October 14 one)', 'proposed',
  "A118's tabled 2026-11-29 06:34 is one cycle after its first eclipse past October 14 (October 18 09:52) and matches CHECKCARD.csv, generated October 19",
  'reviews/duet-findings/paper-text/next-eclipses-output.txt'),
 ('tableA1-precision-note', 'paper.html', 'Table A1 note and Discussion (prediction precision)',
  'list the predictions uncertain by more than 0.02 d from their own P and T0 errors: A116 (0.14 d), A25 (0.11), A40 (0.09), A37 (0.07), A51 (0.06), A26, A118 (0.05), A31 (0.04), A80, A53 (0.03), A32, A35, A41, A38 (0.02); drop A36 (0.009 d) from that list; 27 rows exceed 10 min', 'proposed',
  'the note names A31, A32, A35-A38, A40 and A41 and leaves out A116, A25, A51, A26, A118, A80 and A53; uncorrelated propagation of the tabled P and T0 errors over the cycles to the next eclipse',
  'reviews/duet-findings/paper-text/next-eclipses-output.txt'),
 ('checkcard-g-rows', 'CHECKCARD.csv', 'depth_primary_pct, duration_h (A18, A32, A33, A38, A47, A57, A60, A62, A67, A69)',
  "give the deeper eclipse's depth (Table A1c primary: 3.75, 1.3-1.4, 9, 8.7, 36, 5.8, 0.8, 2.1, 3.8, 17%) and its duration (Supplement; A47 16 h), since T0 and next_primary_UTC are that eclipse's", 'proposed',
  "the card's depth on these rows is Table A1c's secondary; Gaia's orbits put each T0 within 0.025 in phase of a conjunction, and for A47 (e 0.44) at the apoastron-side one, where the eclipse lasts 2.4x the other: the card's 6.9 h is the total eclipse, the 2026 November 2 event the 16-h annular transit",
  'reviews/duet-findings/paper-text/a1-vs-checkcard-output.txt'),
 ('checkcard-A1', 'CHECKCARD.csv', 'A1 depth_primary_pct',
  "1.85 (the shallower eclipse, which T0 and next_primary_UTC are), not 2.28; or move T0 by P/2 to the deeper eclipse as Table A1b's footnote a does", 'proposed',
  'Supplement: epoch BTJD 1629.45849 is the shallower eclipse (1.85%); the card note says so too but lists 2.28%',
  'reviews/duet-findings/paper-text/next-eclipses-output.txt'),
 ('A151-apsidal', 'Supplement', 'A151 entry (possible apsidal motion)',
  'say that P_sec - P_prim = +0.46 s per cycle is the size and sign tidal and relativistic apsidal motion predict for this orbit (+0.28 to +1.55 s; 0.14-0.77 deg per year), so the drift is probably apsidal motion and its continued timing measures the primary\'s k2; full-frame-image times through 2026 give +0.55 +- 0.17 s per cycle', 'favoured',
  'P = 3.916 d, a = 12.8 Rsun, R1 2.2-2.6 Rsun, e 0.11, omega 333 deg; tides dominate GR by 3-25x',
  'reviews/duet-findings/timing/apsidal-rates-output.txt'),
 ('A47-apsidal', 'Supplement', 'A47 entry (eclipse-interval drift)',
  'say that full-frame-image times of both eclipses in sectors 2, 29, 69 and 106 give a steady drift of +0.93 +- 0.08 min per year (+3.7 +- 0.3 s per cycle), confirming the larger measured rate, and that it is twice what relativity plus tides give (0.40-0.49 min per year), so a larger primary radius or a third body is needed', 'proposed',
  'chi2 0.3 for 2 about a line over 7.9 yr; GR alone 0.36 min per year for Gaia masses 1.10 + 1.22 Msun',
  'reviews/duet-findings/timing/ffi-apsidal-output.txt'),
 ('A48-plates', 'Supplement', 'A48 open issues (Harvard-plate shift)',
  "drop 'or apsidal motion': apsidal motion moves one eclipse by about 10 min over the 830 cycles, not 3.8 h, so the shift is the period's error", 'proposed',
  'GR 1.3e-6 rad per cycle at a = 66 Rsun, e 0.17; tides negligible', 'reviews/duet-findings/timing/apsidal-rates-output.txt'),
 ('A49-PAPB', 'Supplement', 'A49 open issues (PA and PB)',
  "drop 'possibly slow apsidal motion': apsidal motion gives P_B - P_A of +0.011 s per cycle, against the +9.5 +- 3.5 s seen", 'proposed',
  'GR 1.4e-6 rad per cycle, e 0.086; the 2.7-sigma difference is 860 times the apsidal rate', 'reviews/duet-findings/timing/apsidal-rates-output.txt'),
 ('A110-interval', 'paper.html', 'A110 entry (timing hint)',
  'add that apsidal motion gives at most 0.006 min per year in the primary-to-secondary interval, so the -0.144 min per year hint is not apsidal if real', 'proposed',
  'e 0.04 at P = 22.04 d; GR 2.1e-6 rad per cycle', 'reviews/duet-findings/timing/apsidal-rates-output.txt'),
 ('A113-gr', 'Supplement', 'A113 timing note (GR plus tidal apsidal motion)',
  "replace 'about 0.01 min over this baseline' with 'under 1 min for omega near 20 deg, under 9 min for any e sin omega up to 0.5'; the 14-min drift still needs a third body", 'for decision',
  'only e cos omega = 0.28 is known; the interval change scales with e sin omega', 'reviews/duet-findings/timing/apsidal-rates-output.txt'),
 ('followup-apsidal', 'paper.html', 'Discussion, Predicted eclipses and follow-up',
  'add that timing both eclipses measures apsidal motion: by 2028 general relativity and tides should move the primary-to-secondary interval by more than 2 min in about 35 A systems, led by A154 (17-37 min; 7.7 from GR alone) and A151 (8-23 min, matching its measured drift), with A44, A61 and A147 the cleanest relativistic cases (GR 3-5 min, tides under a quarter of it; A47, once on that list, drifts at twice its forecast rate)', 'for decision',
  '96 A systems with a same-period Gaia orbit, e >= 0.1 and e/sigma >= 5; GR + classical tidal term, k2 0.002-0.006 (evolved 0.0003-0.002)',
  'reviews/duet-findings/timing/apsidal-forecast-output.txt'),
 ('R1571-triple', 'Supplement', 'R1571 entry (timing)',
  "add that the eclipse times repeat a 65-min sawtooth every 474 d, primaries and secondaries together, too large for light travel (f(m3) 164 Msun): the pull of a tertiary that Gaia DR4 sees directly. DR4's double-lined velocities (the brighter component is the tertiary) and its astrometric orbit agree on the outer orbit, and one three-body model of times and velocities gives M12 2.2-2.3 Msun (1.35 + 0.97), m3 1.3-1.4 Msun, m3/M123 0.37, e_out 0.52, mutual inclination about 3 deg; the tertiary gives about 56% of the light; next catch-up BTJD 4488-4560 (TESS sectors 117-118)", 'proposed',
  'times chi2 51.8 for 180 (0.63 min rms), velocities 48.3 for 44; DR4 astrometry P 471.63 d, e 0.488, omega 316.7 deg against the velocities 471.5, 0.558, 315.4', 'reviews/duet-findings/triples/r1571-nbody-dr4-output.txt'),
 ('R1552-dr4', 'Supplement', 'R1552 entry (timing)',
  "add that the eclipse times follow Gaia DR4's AstroSpectroSB1 outer orbit with the eclipsing pair as DR4's 2.1-Msun companion (delay in antiphase to the RVS star, 18.6 min), at an outer period of about 2,900 d (DR4 2,514 +- 250)", 'proposed',
  'times chi2 17.9 for 12 with DR4 elements as priors; joint times + DR4 epoch velocities P 2,885 +- 22 d, m1/M12 0.63 +- 0.06', 'reviews/duet-findings/triples/r1552-dr4-output.txt'),
 ('R1188-ltt', 'Supplement', 'R1188 entry (timing)',
  'add that both eclipses swing together by 31 min across seven TESS sectors 2018-2025, a light-travel orbit of 12 yr or more (Gaia DR4 epoch velocities rule out the circular 6-yr orbit)', 'proposed',
  'line chi2 3,913 for 11; DR4 velocity swing scale -0.13 +/- 0.21 of the 6-yr prediction; times + DR4 acceleration + velocities: 8 yr costs delta chi2 24, 12-40 yr fit', 'reviews/duet-findings/triples/band10-dr4-jerk-output.txt'),
 ('R417-dr4rv', 'Supplement', 'R417 entry (tertiary)',
  "add that Gaia DR4's epoch velocities show the tertiary's pull on the pair (K3 2.37 +- 0.68 km/s on DR4's astrometric orbit), giving a12 sin i 0.073 au, the photocentre's value, and m3 about 0.12 Msun", 'proposed',
  'velocities and astrometry agree; 3.5 sigma against a constant systemic velocity', 'reviews/duet-findings/triples/dr4-orbit-epoch-rv-output.txt'),
 ('heartbeats-gaia-periastron', 'paper.html', 'Table 3 (heartbeats) and the heartbeat paragraph',
  "add TIC 252527211 (1.05 ppt, SB2, 21.35 d, e 0.59) and TIC 180670084 (1.17 ppt, SB2, 23.18 d, e 0.57) as heartbeats found at Gaia's periastron, with TIC 245641254 (about 12 ppt, SB1, 37.65 d) as likely", 'for decision',
  'tidal shape on Gaia P, e, omega fitted at periastron; none of 60 random orbital phases as large for the two SB2s (0.03 for TIC 245641254); 8, 4 and 4 passages', 'reviews/duet-findings/heartbeats/heartbeat-candidates-tess-output.txt'),
 ('TIC316045876-triple', 'CHECKCARD.csv', 'TIC 316045876 note',
  "add that the 5.855-d eclipsing pair is the unseen companion on Gaia's 198.9-d orbit, a hierarchical triple with the RV star outside; the withdrawal as a 197-d eclipser stands", 'proposed',
  'no 5.854-d reflex in the DR4 velocities; the eclipsed star gives 0.29 +- 0.05 of the light where the photocentre needs 0.25-0.27 for the companion; a three-body model with no free amplitude fits the eclipse times at chi2 95-111 for 23 (a line 1,066)', 'reviews/duet-findings/triples/tic316045876-nbody-output.txt'),
]:
    put(pid, 'paper', col, prop, st, basis, ev, target=target)
# rows whose TIC host cannot be the eclipsed star (Roche lobe at the eclipse period)
he = pd.read_csv('reviews/duet-findings/circularisation/host-edge.csv').set_index('review_id')
for rid in he.index[he.fill_generous > 1]:
    r = he.loc[rid]
    why = ('eccentric (|e cos w| %.2f) with the TIC host overfilling its lobe' % abs(r.ecosw)) if r.ecc else (
        'TIC host larger than the orbit (R/a %.2f)' % r.R1_over_a if r.R1_over_a > 1 else 'TIC host overfills its lobe')
    put(rid, 'host', 'limitation', 'add: the eclipsed star is not the TIC host as characterised; TIC radius wrong, or the eclipse is on a denser star blended with it',
        'proposed', '%s at P = %.3f d (TIC R %.1f Rsun, a %.1f Rsun; fill %.2f with the largest lobe any companion allows)' % (why, r.P_d, r.rad, r.a_Rsun, r.fill_generous),
        'reviews/duet-findings/circularisation/host-edge-output.txt')
HG = 'reviews/duet-findings/circularisation/host-gaia-output.txt'
for rid, R, src, mfit, pf in (('R1154', 11.32, 'FLAME', 3.5, 1.05), ('R1394', 9.56, 'FLAME (GSP-Phot 9.50)', 3.1, 1.01)):
    r = he.loc[rid]
    put(rid, 'host', 'limitation', 'add: the eclipsed star is probably not the %.0f K, %.1f Rsun giant host: on an orbit this eccentric it would fill its Roche lobe at periastron, and tides would have circularised it; the eclipse is likely on a denser star blended with it' % (r.teff, R),
        'favoured', 'Gaia DR3 %s radius %.2f Rsun (errata) agrees with TIC; |e cos w| %.2f (a lower bound on e) gives %.2f of the largest lobe at periastron, so it fits only for M1 >= %.1f Msun with a companion of 0.05 M1; beyond the edge 1 of 22 cool evolved hosts and 13%% of Gaia giant orbits are eccentric' % (src, R, abs(r.ecosw), pf, mfit),
        HG)
put('R1539', 'host', 'limitation', 'add: the eclipse is inside the target\'s saturated image but not on the 78 Rsun giant, which is larger than the 6.37-d orbit: an uncatalogued close binary blended with it; the 34-44 arcsec free-fit offsets are the saturation trail, not a source position',
    'proposed', "Sol's TESScut pixel fits (s54, s80, s81): 7.1-7.6 ppt removed from the whole cutout, 95% of the deficit on the saturated footprint, fitted position moves 44-53 arcsec with the CCD; all TIC stars within 40 arcsec hold 4.2 ppt of the target's flux; Gaia DR3 parallax 74 sigma, RUWE 0.98 (errata)", HG)
put('R1136', 'host', 'limitation', 'add: the host is uncharacterised: Gaia DR3 RUWE 7.22 breaks the astrometric solution (FLAME 7.90 against GSP-Phot 32.85 Rsun; TIC 10,224 K against GSP-Phot 6,199 K), the poor fit points to an unresolved companion, and the eclipsed star is not the host as characterised by any of the three',
    'proposed', 'eccentric (|e cos w| 0.18); generous lobe at periastron filled 1.09-4.5 times with the FLAME or GSP-Phot radius (1.27 with TIC); the equal 77 ppt eclipses need a pair holding >= 15% of the light with its larger star <= 0.27 rho_sun (an A or late-B twin), which fits TIC\'s hot Teff beside GSP-Phot\'s cool one (circularisation/blend-budget-output.txt)', HG)

# fold checks on every TESS sector (host-table/fold_checks.py); these replace the open readings above
FC = D + 'fold-checks-output.txt'
put('R1042', 'period', 'period_resolution', 'P = 14.083794 d; drop the twin 2P preference (eccentric, secondary at phase 0.335)', 'proposed',
    'two clean 6-7 ppt secondaries at phase 0.335 in consecutive s6 QLP cycles (background quiet), against a 30 ppt primary there; the s98 secondaries fall in scattered-light gaps', FC)
put('R1042', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.335, 6.5 ppt (s6 QLP; dilution as that sector)', 'proposed', 'box depths of the two s6 events 5.7 and 4.7 ppt, peaks 6-7 ppt', FC)
put('R1405', 'period', 'period_resolution', 'P = 2.347086 d; drop the twin 2P preference', 'proposed',
    'secondary at phase 0.499 in all 18 TESS-SPOC events of s70-71 (19-24 ppt), with a 13 ppt reflection and 4 ppt ellipsoidal term out of eclipse', FC)
put('R1405', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.499, 21 ppt', 'proposed', 'box depth 21.3 +- 0.2 ppt, odd and even cycles alike', FC)
put('R1724', 'period', 'adopted_period_days', 'keep 21.782 d: the cycle count holds through s86', 'proposed',
    'the primary recurs at the predicted time in s86 (30% dip at BTJD 3656.1, in QLP cadences flagged for scattered light) after s19 and s73', FC)
put('R1749', 'secondary', 'secondary_phase', 'keep the column (0.519); a fit at 0.338 is not supported', 'favoured',
    'QLP fold: 6.6 +- 0.7 ppt at 0.519, nothing above 3 ppt near 0.338; box depths elsewhere swing by +-4 ppt', FC)

put('Q025', 'verdict', 'physical_verdict', 'CONFIRMED (TOI-2008.01, TIC 70887357: occultation-only eclipser at Gaia conjunction B, P = 51.70228 +- 0.00005 d, T0 = BTJD 1454.3374); novelty stays KNOWN', 'proposed', 'third target-localised event in FFI sector 106 at the 2019-21 ephemeris (1.8 min); both 2019-21 dips at Gaia conjunction B (1.9 sigma); occultation fits, transit excluded (delta chi2 >= 2,500); no transit at conjunction A in sector 109', 'reviews/duet-findings/novelty/toi2008-ffi-output.txt', target='period-free-review.csv')
put('R1633', 'period', 'adopted_period_days', '11.0862 +- 0.0053 (type-A eclipse at BTJD 3492.59): near-twin eclipses with the secondary at phase 0.5085', 'proposed',
    'in s80 the full eclipses are 11.081 and 5.647 d apart (QLP; 11.091 and 5.640 on full-frame images), so one period near 5.57 d misses by 2.3 h (chi2 6395 for 1); '
    'the full-frame depths (190 ppt) and T14 (7.25 h) are the same for all three (QLP\'s 182-242 ppt drift is its own), so the two types are near-twins with e cos w about +0.013',
    D + 'r1633-period-output.txt')
put('R1724', 'period', 'adopted_period_days', 'keep 21.782 d: of the periods its good-quality eclipses allow (1481.24/n), only n = 68 predicts both the 33% eclipse at the start of s73 (BTJD 3285.85) and the 30% dip in flagged s86 cadences (3656.15)', 'proposed',
    'deep and shallow eclipses 4.06 d apart in s19, shallow in s73; P = 87.13/k (k = 1-4) all predict the s86 dip, and only k = 4 the s73-start eclipse',
    D + 'r1724-aliases-output.txt')
put('R1039', 'limitation', 'limitation', 'say that the eclipses allow 46 periods, 733.659/n d (10.33-733.7 d), four of them shorter than the tabled 17.468 d (10.333, 11.645, 11.833, 17.062), not only the factor of two', 'proposed',
    'two full eclipses (s24, s51) and a partial one at the start of s78; every other covered prediction checked for flat data', D + 'alias-search-output.txt')
put('R1778', 'limitation', 'limitation', 'replace the factor-of-two alternative (8.686 d, which the flat s59 excludes, as period_resolution says) with: longer periods 1824.18/n remain (21 values, 18.24-364.8 d); the tabled 17.373 d is the shortest the eclipses allow', 'proposed',
    'three equal eclipses (s19, s59, s86); every other covered prediction checked for flat data', D + 'alias-search-output.txt')
put('R978', 'period', 'adopted_period_days', '44.33372 +- 0.00008 (deeper eclipse at BTJD 2896.674); shallower eclipse at phase 0.2535, about 190 against 250 ppt', 'proposed',
    'shallower eclipses at cycles 0, 25 and 42 (QLP s18, FFI s58, s86) fit to under 3 min, the deeper ones (FFI s58, s86) at phase 0.7465 of them; '
    'P/2 and P/4 predict eclipses on flat full-frame images (+0.5 +- 0.8 and -1.2 +- 1.4 ppt), every P/j to j = 44 one on flat QLP data; the tabled 11.0835 d is P/4',
    D + 'r978-period-output.txt')
put('R978', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.2535, about 190 ppt (with the deeper eclipse as the epoch); the tabled 0.2454, 4.9 ppt is not an eclipse', 'proposed',
    'the two eclipse types alternate 11.24 and 33.09 d apart', D + 'r978-period-output.txt')
put('R1680', 'period', 'adopted_period_days', '24.29157 +- 0.00002 (epoch 1798.1711, the shorter eclipse); equally deep longer eclipse at phase 0.6064 (e cos w about 0.17, e sin w about 0.20)', 'proposed',
    'eclipses alternate 14.73 and 9.56 d apart in s18 and s19 (and 14.73 in s59), equal in depth (385-399 ppt) and alternating 5.5-5.9 and 8.5-9.4 h; '
    'neither 14.5748 nor 29.1496 d fits the times; one period alone fits with no flat prediction', D + 'sparse-period-fix-output.txt')
put('R1680', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.6064, depth equal to the primary\'s (0.97 of it)', 'proposed',
    'three long eclipses at phase 0.6063-0.6064', D + 'sparse-period-fix-output.txt')
put('R1680', 'limitation', 'limitation', 'drop the factor-of-two alternative (29.149638 d): the eclipse times exclude it', 'proposed',
    'the period is 24.2916 d', D + 'sparse-period-fix-output.txt')
put('R1697', 'period', 'adopted_period_days', '31.30542 +- 0.00001 (epoch 1907.1812); shallower eclipse (0.52 of the depth, 1.38 times longer) at phase 0.7034 (e cos w about 0.32)', 'proposed',
    'deep eclipses in s22, s49 and s76 fit to under 0.5 min; the s22 eclipse falls at phase 0.61 of the tabled 9.230941 d and neither it nor 18.461882 d fits the times; one period alone fits with no flat prediction',
    D + 'sparse-period-fix-output.txt')
put('R1697', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.7034, about 135 ppt (TESS-SPOC)', 'proposed',
    'shallower eclipses in s49 and s76 at phase 0.7034 and 0.7033', D + 'sparse-period-fix-output.txt')
put('R1697', 'limitation', 'limitation', 'replace the double-lined twin reading and the factor-of-two alternative: a secondary eclipse exists at phase 0.7034 of 31.305 d', 'proposed',
    'the period is 31.3054 d', D + 'sparse-period-fix-output.txt')
put('R1785', 'period', 'adopted_period_days', '29.25469 +- 0.00002 (epoch 2047.8078, the short eclipse); long eclipse (2.9-3.0 times longer, 0.7-0.8 of the depth) at phase 0.5227 (e sin w about 0.5)', 'proposed',
    'short eclipses in s27, s67 and s94 are 37 and 25 cycles apart (48 tabled cycles miss by 10 h); the long ones, on full-frame images and QLP SAP flux, at phase 0.5227 in s67 and s94; '
    'both predicted in s105 (2026) and seen there 1.0 and 15 min from prediction', D + 'r1785-period-output.txt')
put('R1785', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.5227, 280-300 ppt on full-frame images', 'proposed',
    'long eclipses 9.6-10.0 h at half depth in s67, s94 and s105', D + 'r1785-period-output.txt')
put('R1785', 'limitation', 'limitation', 'replace the factor-of-two alternative (30.49095 d) with: an eccentric orbit, e at least 0.5', 'proposed',
    'the period is 29.2547 d', D + 'r1785-period-output.txt')
put('R1737', 'period', 'adopted_period_days', '64.32857 +- 0.00001 (epoch 1637.8306, the deeper eclipse); shallower eclipse at phase 0.6273 (e cos w about 0.20)', 'proposed',
    'six eclipses on full-frame images of s12-s104 fit 64.32857 d at two phases (O-C within 0.7 min, chi2 2.5 for 3), and no other period from 1 to 1200 d '
    'avoids predicting an eclipse on flat data (32.16 d predicts 7); neither 40.463836 nor 80.927672 d fits', D + 'r1737-ffi-output.txt')
put('R1737', 'secondary', 'secondary_phase, secondary_depth_ppt', 'phase 0.6273, about 265 ppt (deeper eclipse about 330 ppt) on an 8-px full-frame aperture', 'proposed',
    'shallower eclipses in s13, s39 and s104 at 1678.1833, 2385.7969 and 4186.9969', D + 'r1737-ffi-output.txt')
put('R1737', 'duration', 'duration_h', 'about 12.8 (deeper) and 12.0 (shallower), trapezoid T14', 'proposed',
    'full-frame-image fits of all six eclipses: 12.6-13.0 h and 11.9-12.0 h', D + 'r1737-ffi-output.txt')
put('R1737', 'limitation', 'limitation', 'replace the factor-of-two alternative and the twin reading with: an eccentric orbit of 64.33 d whose two eclipses differ in depth', 'proposed',
    'the period is 64.32857 d; the flux deficit at each eclipse sits on the star\'s own light (0.03-0.14 px); the QLP dip at 2388.92 is not in the star (no deficit within 8 px)',
    D + 'r1737-ffi-output.txt')
put('R1643', 'duration', 'duration_h', 'about 27 (half depth, sectors 58 and 85)', 'proposed',
    'QLP SAP, TESS-SPOC and full-frame images agree at all three predicted eclipses (53-58 ppt, 25-28 h)', D + 'r1643-depth-output.txt')
put('R1643', 'secondary', 'secondary_phase, secondary_depth_ppt', 'none: the tabled phase 0.9682 falls inside the primary eclipse, 0.78 d before its centre', 'proposed',
    'the eclipse lasts about 27 h at half depth', D + 'r1643-depth-output.txt')
put('R972', 'host', 'limitation', 'add: the eclipses are in a fainter pair of K/M dwarfs (about 18% of the TESS light) that orbits the G dwarf the TIC row describes every 5.1 yr (Gaia DR3 AstroSpectroSB1); the tabled depths are diluted about 5.5 times and the TIC Teff, radius and mass are the third star\'s', 'favoured',
    'eclipse shape gives third light 0.82 (0.80-0.84); measured ellipsoidal 0.5 +- 0.35 ppt against 2.3-4.6 for an undiluted pair; Gaia epoch-RV scatter 10.7 km/s against 40-66 if the G dwarf were in the 1.66-d pair',
    'reviews/duet-findings/triples/r972-light-output.txt, r972-gaia-output.txt')
put('R1318', 'host', 'limitation', 'add: the eclipses are in a fainter pair (about 20% of the TESS light) beside the F star the TIC row describes, which is a third star; the tabled depths are diluted about five times', 'favoured',
    'eclipse shape gives third light 0.80; measured ellipsoidal 0.24 +- 0.09 ppt against 3.2-6.5 for an undiluted pair; Gaia epoch-RV scatter 13 km/s against 67 if the F star were in the 2.4-d pair',
    'reviews/duet-findings/triples/third-light-survey-output.txt')
put('R1608', 'host', 'limitation', 'add: a third star gives about 60% of the light (the tabled depths are diluted about 2.5 times) and dominates the spectrum Gaia measured', 'favoured',
    'eclipse shape gives third light 0.60 (0.55-0.62); Gaia epoch-RV scatter 10.3 km/s against 45 for a pair-dominated spectrum; DR3 astrometric acceleration (RUWE 5.5)',
    'reviews/duet-findings/triples/third-light-survey-output.txt')
put('R968', 'host', 'limitation', 'add: a third star gives about 60% of the light and dominates the spectrum Gaia measured; the tabled depths are diluted about 2.5 times', 'favoured',
    'eccentric eclipse-shape fit gives third light 0.60 (no third light worse by scaled chi2 3546); Gaia epoch-RV scatter 5.4 km/s against 52 for a pair-dominated spectrum',
    'reviews/duet-findings/triples/third-light-survey-output.txt')
put('R1314', 'host', 'limitation', 'add: the evolved A star the TIC row describes is a third star giving about 70% of the light; the eclipses are in a fainter pair', 'favoured',
    'eccentric eclipse-shape fit gives third light 0.70; Gaia epoch-RV scatter 6.3 km/s against 40 for a pair-dominated spectrum',
    'reviews/duet-findings/triples/third-light-survey-output.txt')
put('R1346', 'host', 'limitation', 'add: a close third star: both eclipses swing together by up to 97 min within 196 days (2019-2024), too fast for light travel, so the outer orbit is short (about 0.3-2 yr) and the eclipse times are not on a linear ephemeris', 'favoured',
    'sector means +38, -13, -43, +53 min (primaries), secondaries within 1-2 min of them; light travel would need at least 170 Msun; QLP SAP and TESS-SPOC agree to 0.1 min',
    'reviews/duet-findings/triples/compact-triple-etv-output.txt')
put('R1094', 'host', 'limitation', 'add: a close third star: eclipse times span 141 min over 2018-2025 and the two eclipses move apart by up to 24 min per cycle within a year, so the adopted linear ephemeris predicts eclipses only to about an hour', 'favoured',
    '33 sectors on QLP SAP, TESS-SPOC and SPOC flux (products agree to 1 min); dynamical delay of a third star on a 2-14 yr orbit; the earlier lone-sector dismissal came from QLP detrended flux',
    'reviews/duet-findings/triples/compact-triple-etv-output.txt')
put('R994', 'host', 'limitation', 'add: the eclipsing pair is a faint companion (about 7% of the light) of the brighter single star the TIC row describes, on Gaia DR3\'s 330-d AstroSpectroSB1 orbit; light travel moves the eclipses by up to 9 min peak to peak each orbit', 'favoured',
    'eclipse-time drifts inside s27, s67, s94 match the pair\'s velocity on Gaia\'s orbit (k = M1/M2 0.84 +- 0.14); third light 0.93 from the eclipse shape, L3 >= 0.90 from the ellipsoidal term; bright star\'s epoch RVs span only the outer orbit',
    'reviews/duet-findings/triples/astrospectro-ltte-output.txt')
put('R954', 'host', 'limitation', 'add: the eclipsing pair is a faint companion (about 7% of the light) of the brighter single star the TIC row describes, on Gaia DR3\'s 337-d eccentric AstroSpectroSB1 orbit; light travel moves the eclipses by up to 15 min peak to peak each orbit', 'favoured',
    'six sector means (-4.9 to +2.5 min) fit Gaia\'s orbit, scaled chi2 230 -> 91; third light 0.90-0.93 from the eclipse shape, L3 >= 0.90 from the ellipsoidal term',
    'reviews/duet-findings/triples/astrospectro-ltte-output.txt')
put('R756', 'host', 'limitation', 'add: an eclipsing G8 dwarf + M dwarf (about 0.49 Msun, 0.40 Rsun) on Gaia\'s 26.54-d AstroSpectroSB1 orbit; grazing primary, and no secondary eclipse because Gaia\'s e 0.48 and omega 40 deg put the secondary conjunction at phase 0.740 with impact parameter 1.55', 'favoured',
    'eclipse fit with Gaia e, omega: k 0.44, b 0.82, |90 - i| 1.7 deg against Gaia\'s 2.0; flat light at four covered secondary conjunctions',
    'reviews/duet-findings/triples/r756-calibrator-output.txt')
put('R1549', 'host', 'limitation', 'add: a compact triple on Gaia DR3\'s 276-d astrometric orbit: the tertiary\'s pull makes the eclipses jump 50-70 min late at each outer periastron and drift early between, so a linear ephemeris misses them by up to 40 min', 'favoured',
    '255 eclipses in 32 sectors; leading dynamical delay chi2 440,511 -> 1,104; timing alone gives P2 277.8 +- 0.2 d against Gaia\'s 276.0 +- 0.6; m3/M123 >= 0.44',
    'reviews/duet-findings/triples/orbital-timing-output.txt')
put('R1243', 'host', 'limitation', 'add: a triple: light travel on Gaia DR3\'s 1,020-d astrometric orbit moves the eclipses by up to +-13 min; tertiary of about 1.5-2 Msun', 'favoured',
    'seven sectors; light travel on Gaia\'s orbit chi2 10,293 -> 186 for 188 eclipses, 1.83 +- 0.08 times the photocentre amplitude, f(m3) 0.38 Msun; the same orbit carries the ASAS-SN V seasons of 2015-2017 at their mean epochs (chi2 4.0 for 3)',
    'reviews/duet-findings/triples/r1243-long-baseline-output.txt')
put('R808', 'host', 'limitation', 'add: Gaia DR4 orbits the eclipsing pair itself at e 0.745 (1.43 + 0.80 Msun): the one eclipse per orbit is the companion crossing the brighter star near periastron, and the other conjunction (phase 0.824) is too wide for a secondary eclipse', 'proposed',
    'DR4 AstroSpectroSB1 conjunction -0.08 +- 0.11 d from the TESS ephemeris; projected separations 1.0 and 4.0 Rsun at the two conjunctions',
    'reviews/duet-findings/triples/r808-dr4-output.txt')
put('R1233', 'host', 'limitation', 'add: a triple on Gaia DR4\'s 1,462-d orbit: the eclipsing pair (1.39 Msun) gives only about 15% of the light beside a 1.02 Msun tertiary, so the tabled 38 and 8 ppt depths are diluted about 6.6 times, and light travel moves the eclipses by up to +-12 min', 'proposed',
    'twelve TESS-SPOC sector means on DR4\'s orbit, chi2 9,188 -> 10.4 for 8, A -714 +- 9 s; 47 DR4 epoch velocities K 15.1 +- 0.7 km/s of opposite sign; photocentre gives the light fraction; DR4 NssMasses 1.00 and 1.50 Msun',
    'reviews/duet-findings/triples/r1233-dr4-masses-output.txt')
put('R1253', 'host', 'limitation', 'add: a triple: light travel on Gaia DR4\'s eccentric 1,233-d orbit moves the eclipses by up to +-9 min, so a linear ephemeris misses them by that much', 'proposed',
    '76 primaries 2019-2024, chi2 10,663 for a line, 137 on DR4\'s orbit with only the amplitude free (A +557 s), 95 for a free eccentric orbit near it (1,340 d, e 0.48)',
    'reviews/duet-findings/triples/dr4-batch2-timing-output.txt')
put('R1125', 'host', 'limitation', 'add: a triple on Gaia DR4\'s 6.9-yr orbit with a dark tertiary of about 0.6 Msun; the eclipse times also need a slow period change of -0.74 min per yr^2', 'favoured',
    'DR4 epoch velocities give K3 3.4 +- 0.6 km/s on the astrometric orbit (light travel 372 s); sixteen sector means on that fixed orbit chi2 251 -> 11.4 for 12 with the quadratic term',
    'reviews/duet-findings/triples/dr4-batch2-timing-output.txt')
R22 = 'reviews/duet-findings/host-table/r1022-eccentric-output.txt'
put('R1022', 'period', 'adopted_period_days', 13.633594, 'proposed',
    'two conjunctions of one eccentric orbit (e 0.599, w 169.6): TESS s91 times give 13.6335 d and Gaia DR4 G epochs at both eclipses fix 13.633594 (+-0.00001) over 3,500 d; DR4 SB1 13.63181 +- 0.0010', R22)
put('R1022', 'secondary', 'adopted_epoch_btjd, secondary_phase, depth_ppt, secondary_depth_ppt',
    'T0 3779.61106 (331 ppt); secondary at phase 0.14602 of 13.633594 d, 205 ppt; eccentric (e 0.599, w 169.6 from the eclipses)',
    'proposed', 'trapezoid and eccentric two-sphere fits to the four s91 eclipses', R22)
put('R1022', 'host', 'limitation', 'add: eccentric orbit; the secondary sits 1.991 d after the primary, so a P/2 fold shows it at phase 0.292',
    'proposed', 'eclipse model and Gaia DR4 SB1 agree on the eccentricity (0.599 against 0.630 +- 0.010)', R22)
# December 19 fold review: saturated stars, twice-counted eclipses
FR = 'reviews/2026-12-19-dr4-fold-review/'
FP = 'reviews/duet-findings/ffi-pixels/'
put('A20', 'fold-review', 'outcome', 'passes on the star: saturated (G 6.3); the missing light is at the ends of the bleed trail, not on a neighbour', 'proposed',
    'whole cutout loses 17.0-17.3 ppt in all three sectors; unsaturated near-wing pixels lose 0.85-1.10 of that (neighbour model 0.62-0.80); offsets point N, N, S along each sector\'s column', FP + 'fold-review-bleed-output.txt', target=FR + 'confirmed-audit.csv')
put('R1000', 'fold-review', 'outcome', 'saturated (G 6.4): bleed, not a neighbour; placement untested by the difference-image centroid', 'proposed',
    'whole cutout loses 4.1-4.5 ppt; near-wing pixels 1.01-1.02 of that; offsets at position angles 144, 290 and 324 deg, each along its sector\'s column', FP + 'fold-review-bleed-output.txt', target=FR + 'probable-recheck.csv')
put('R1539', 'fold-review', 'outcome', 'saturated (G 6.1): open; the offsets (45-48 arcsec N) and the columns point the same way in all three sectors', 'open',
    'near-wing pixels lose 1.00-1.21 of the cutout depth (neighbour model 0.75-0.95); a Gaia source of G <= 11.6 near RA 288.5748, Dec +11.7244 would be needed for a neighbour', FP + 'fold-review-bleed-output.txt', target=FR + 'probable-recheck.csv')
for rid in ('R1671', 'R1792', 'R1796'):
    put(rid, 'fold-review', 'outcome', 'falls short: three timed eclipses (each counted once)', 'proposed',
        'the same eclipse timed from QLP and from the full-frame cube was counted twice', FP + 'fold-review-duplicates.csv', target=FR + 'probable-recheck.csv')
put('R733', 'fold-review', 'why, alternate_dips_differ', 'two QLP eclipses (sectors 27, 101); no sign of twice the period', 'proposed',
    'the sector-101 cube time duplicates the QLP time of the same eclipse and is 410 min early (22-h eclipse); that pair makes the 213-min scatter and the +13.7 sigma odd-even', FP + 'fold-review-duplicates.csv', target=FR + 'confirmed-audit.csv')
put('R1915', 'fold-review', 'outcome', 'not measured: the fold took a smooth 6.318-d wave (24.6-h "eclipse", 239-min timing rms, a "secondary" at phase 0.25), not the 3.2-h eclipse of the TESS-SPOC TCEs; its mixed placement says nothing about the eclipse', 'proposed',
    "the review's own fold_prim for TIC 193395724 is a sinusoid-like wave; QLP sectors 41-82 folded at 6.32010 d with a 3.2-h box show the eclipse (1-3 ppt after 1-d detrending)", FR + 'stars/193395724/phot.json', target=FR + 'confirmed-audit.csv')
# a period decision replaces the general rewording of the same row
for rid, field in list(rows):
    if field == 'text' and (rid, 'period') in rows:
        del rows[(rid, field)]
L = pd.DataFrame(rows.values())


def applied(r):
    if r.target == 'host-stars.csv' and r.column == 'adopted_period_days':
        try:
            return abs(float(r.current) / float(r.proposed) - 1) < 1e-4
        except (TypeError, ValueError):
            return False
    return False


L.loc[L.apply(applied, axis=1), 'status'] = 'applied'
L['in_accepted'] = [('yes' if i in acc else 'no') if t.endswith('host-stars.csv') else '' for i, t in zip(L.id, L.target)]
key = L.id.map(lambda v: (0, int(v[1:])) if v[:1] == 'R' and v[1:].isdigit() else (1, 0))
L = L.iloc[key.argsort(kind='stable')]
L.to_csv(sys.argv[1] if len(sys.argv) > 1 else 'reviews/duet-findings/ledger.csv', index=False)
print('changes:', len(L), ' host-table rows touched:', L[L.target == 'host-stars.csv'].id.nunique())
print(L.groupby(['target', 'status']).size().to_string())

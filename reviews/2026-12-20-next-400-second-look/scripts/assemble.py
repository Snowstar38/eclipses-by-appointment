"""Build verdicts.csv from the reviewers' batch files, the second-look records and Astra's staged tables.

    python assemble.py <staged-folder> <second-look-out-folder> <verdict-batch-folder> <verdicts.csv>
"""
import csv, json, sys, glob
from pathlib import Path
ROOT, OUT, VER, DEST = (Path(a) for a in sys.argv[1:5])


def read(p):
    with open(p, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def r(v, nd):
    return '' if v is None else format(float(v), f'.{nd}f')


# Timed secondaries on the same ephemeris count toward the four timed eclipses a confirmed row needs.
# Five reviewers applied that; these four rows were left at probable by reviewers who counted primaries only.
PROMOTE = {
    '113543347': '2 primaries and 3 secondaries timed',
    '251083502': '3 primaries and 2 secondaries timed',
    '68814850': '2 primaries and 2 secondaries timed',
    '408274851': '2 primaries and 3 secondaries timed',
}
ALLOWED = {'confirmed', 'probable', 'wrong star or blend', 'alias or wrong period', 'not an eclipse', 'no eclipse recovered', 'hold'}
V = {}
for f in sorted(glob.glob(str(VER / 'batch*.csv'))):
    for row in read(f):
        V[row['tic']] = row
AUTO = {x['tic']: x for x in read(OUT / 'auto.csv')}
START = {x['tic']: x for x in read(ROOT / 'start.csv')}
PHOT = {x['tic']: x for x in read(ROOT / 'trial/phot.csv')}
rows = []
for q in read(ROOT / 'queue.csv'):
    tic = q['tic']; v = V[tic]; a = AUTO[tic]; R = json.load(open(OUT / 'json' / f'{tic}.json')); ph = PHOT[tic]
    verdict = v['verdict'].strip(); reason = ' '.join(v['reason'].split())
    assert verdict in ALLOWED, (tic, verdict)
    if tic in PROMOTE and verdict == 'probable':
        verdict = 'confirmed'
        reason += f' Raised from probable when the batches were merged: {PROMOTE[tic]} on one ephemeris make four timed eclipses.'
    seen = v['auto_verdict'].strip()
    eclipse = verdict in ('confirmed', 'probable', 'hold')
    fit_ok = 'error' not in R and not (eclipse and seen in ('no eclipse recovered', 'not an eclipse')) and R.get('line') is not None
    line = R.get('line') or {}; o = R.get('orbit') or {}; sec = R.get('secondary') if R.get('secondary_detected') else None
    rows.append(dict(
        rank=START[tic]['rank'], batch=q['batch'], tic=tic, gaia_dr4=q['dr4_id'], verdict=verdict, reason=reason,
        standout=' '.join(v['standout'].split()), prior=' '.join(v['prior'].split()),
        astra_screen=START[tic]['fit_screen'], automatic_check=seen, overturned='yes' if seen != v['verdict'].strip() else '',
        gaia_solution=o.get('solution', ''), gaia_period_d=q['gaia_period_d'], gaia_e=r(o.get('e'), 3), gaia_k1_kms=r(q['dr4_K1'] or None, 1),
        astra_period_d=ph['period_days'] if ph['status'] == 'ok' else '', astra_depth_ppt=r(ph['depth_ppt'] or None, 2) if ph['status'] == 'ok' else '',
        fit_usable='yes' if fit_ok else '',
        period_d=r(line.get('P'), 7) if fit_ok else '', period_err_d=r(line.get('eP'), 7) if fit_ok else '', epoch_btjd=r(R.get('T0'), 5) if fit_ok else '',
        depth_ppt=r(R.get('depth_ppt'), 2) if fit_ok else '', t14_h=r(R.get('T14_h'), 2) if fit_ok else '',
        timed_primaries=R.get('n_good', '') if fit_ok else '', timed_secondaries=R.get('n_good_secondary', '') if fit_ok else '',
        sectors_timed=line.get('nsec', '') if fit_ok else '', timing_rms_min=r(line.get('rms_min'), 2) if fit_ok else '',
        dP_sigma=r(R.get('dP_sigma'), 2) if fit_ok else '', conjunction=o.get('conj', '') if fit_ok else '',
        dphi_cycles=r(o.get('dphi'), 4) if fit_ok else '', z_phase=r(o.get('z_phase'), 2) if fit_ok else '',
        secondary_phase=r(sec['phase'], 4) if (fit_ok and sec) else '', secondary_depth_ppt=r(sec['depth_ppt'], 2) if (fit_ok and sec) else '',
        gaia_secondary_phase=r(o.get('pred_sec'), 3), gaia_secondary_phase_err=r(o.get('sig_sec'), 3),
        wave_half_range_ppt=r((R.get('harmonics_ppt') or {}).get('half_range'), 2), measured_on=R.get('measured_on', '') if fit_ok else '',
        images=a.get('imaged', ''), images_on_star=a.get('on', ''), images_off_star=a.get('off', ''), images_neighbour_fits_as_well=a.get('ambiguous', '')))
assert len(rows) == 400 and len({x['tic'] for x in rows}) == 400
with open(DEST, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
import collections
print(collections.Counter(x['verdict'] for x in rows))
print('overturned', sum(x['overturned'] == 'yes' for x in rows), 'standouts', sum(bool(x['standout']) for x in rows))
for vv in ('confirmed', 'probable'):
    sub = [x for x in rows if x['verdict'] == vv]
    print(vv, len(sub), 'no prior', sum(not x['prior'] for x in sub), 'fit usable', sum(x['fit_usable'] == 'yes' for x in sub))

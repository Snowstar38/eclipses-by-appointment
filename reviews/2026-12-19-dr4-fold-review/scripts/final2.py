"""Standing of every lead after the eye pass and the cross-checks against earlier house decisions, the TOI/CTOI
lists and the kit's catalogue flags. Reads final.json; writes master.json (one record per TIC, all queues)."""
import sys, json, os, csv, math, collections
sys.path.insert(0, '/home/user/work')
import numpy as np
import final as F1
D = '/home/user/data'; KIT = '/home/user/kit'; J = F1.J

# By eye on the folded curves (sheets2): kept as real dips but not confirmed.
EYE = {
 '450020603': 'strong wave through the whole orbit with the dip riding on it; heartbeat-like shape not excluded',
 '311284709': 'dip sits on a slope beside a flare-like jump; six events',
 '317263572': 'wide ragged primary and a broad V-shaped dip at phase 0.39; shape unclear',
 '275073967': 'shallow 3.8 ppt dip barely above the fold scatter',
 '1981138792': 'rounded dip on a strong orbital wave at P = 2.05 d; ellipsoidal light not separated from an eclipse',
 '238664042': 'narrow dip followed by a brightening twice its depth; heartbeat-like shape not excluded',
 '239996236': 'saw-tooth wave with a 17 h dip; continuous variation not excluded',
 '28291395': 'asymmetric dip (sharp fall, slow recovery) in four events',
 '364637540': 'shallow dip on a sloping, noisy fold; 47 of 82 covered events timed',
 '376990428': 'fold scatter comparable to the dip',
 '224829786': 'eclipse times scatter by an hour in a noisy fold',
}
# By eye (sheets3): not accepted.
EYE_OUT = {
 '318206891': 'wide dip on a strong wave in one sector, odd and even depths differ; continuous variation not excluded',
 '142391960': 'ten-hour dip on a wandering baseline with a broad second dip; continuous variation not excluded',
 '357529891': 'eighteen-hour dip on a strong wave, eclipse times scatter by 45 min; continuous variation not excluded',
}
# Earlier house decisions for these stars (repo at a898c9d9).
KNOWN_NOV = {'25635446', '302970997', '85021288', '165403820', '187203061', '200652105', '446010270', '172106737', '257918358', '376990428', '385015920'}
NOV_CAND = {'69273084', '387370433', '373896170', '73245133', '218233981'}
HOLD = {
 '13982168': 'SPOC screen hold in the November 24 shortlist; prior literature (2017A&A...608A.129T)',
 '211376134': 'SPOC screen hold in the November 24 shortlist; prior literature (Triaud et al. 2017; Martin et al. 2019)',
 '229608810': 'November 24 expanded search: hold, primary localisation inconclusive or capable close companion',
 '362220946': 'November 24 paired review: unresolved, a Gaia neighbour can supply the variation',
 '219466076': 'November 24 paired review: unresolved, shape, clock or source not yet established',
 '194310833': 'November 22 review: source hold, competing sources at TESS resolution',
 '246801303': 'November 23 review: eclipse attributed to a neighbour by the difference images',
}

def fnum(x, d=math.nan):
    try: return float(x)
    except Exception: return d

def m2min(P, K, e, M1):
    """Minimum companion mass (sin i = 1) from the SB1 mass function, in solar masses."""
    f = 1.036149e-7 * (1 - e * e) ** 1.5 * K ** 3 * P
    m = 0.1
    for _ in range(200): m = (f * (M1 + m) ** 2) ** (1 / 3.)
    return f, m

if __name__ == '__main__':
    FIN = J(f'{D}/final.json'); rows = F1.leads(); TG = J(f'{KIT}/short-targets.json'); TOI = J(f'{D}/toi_hits.json'); CH = J(f'{D}/choice.json')
    out = {}
    for t, f in FIN.items():
        row = rows[t]; g = TG[t]['gaia']; tr = TG[t]
        m = dict(f); m['lane'] = 'dr4-orbit-fold'
        m['ra'] = fnum(g.get('ra')); m['dec'] = fnum(g.get('dec')); m['gaia_id'] = row['dr4_id']; m['G'] = fnum(g.get('phot_g_mean_mag')); m['tmag'] = fnum(row['tmag'])
        m['contratio'] = fnum(row['contratio']); m['sol'] = g.get('nss_solution_type')
        m['toi'] = TOI.get(t, [])
        if t in EYE_OUT and m['tier'] in ('confirmed', 'probable'):
            m['tier'] = 'not_established'; m['why'] = 'by eye: ' + EYE_OUT[t]
        if t in EYE and m['tier'] == 'confirmed':
            m['tier'] = 'probable'; m['why'] = 'by eye: ' + EYE[t]
        tier = m['tier']
        # light budget from the TIC contamination ratio: can the neighbours' whole light account for the dip?
        if tier in ('confirmed', 'probable'):
            P = J(f'{D}/pix/{t}.json'); aps = [s['ap_depth_ppt'] for s in (P or {}).get('sectors', []) if s.get('ap_depth_ppt') is not None and s.get('ap_edepth_ppt') and s['ap_depth_ppt'] / s['ap_edepth_ppt'] >= 5]
            dmin = min([m['depth']] + aps); c = m['contratio']
            if math.isfinite(c):
                m['neigh_ppt'] = 1e3 * c / (1 + c); m['budget_excludes'] = bool(dmin > 1.2 * m['neigh_ppt'])
            else: m['neigh_ppt'] = None; m['budget_excludes'] = None
        # standing
        toi_eb = [x for x in m['toi'] if 'TESS=EB' in x or 'SEB' in x]
        if tier in ('confirmed', 'probable'):
            if t in HOLD: m['standing'] = 'earlier-hold'; m['standing_note'] = HOLD[t]
            elif t in KNOWN_NOV: m['standing'] = 'known'; m['standing_note'] = 'November 23 review: earlier eclipse identification found'
            elif toi_eb: m['standing'] = 'known'; m['standing_note'] = toi_eb[0].split(' disp ')[0] + ' is dispositioned as an eclipsing binary by TESS/TFOP'
            elif m['flags'] in ('catalogue_within_30as', 'ASASSN_EB_id_or_near', 'Dec18_work'):
                m['standing'] = 'catalogue-flag'; m['standing_note'] = {'catalogue_within_30as': 'the kit flags a catalogue entry within 30 arcsec', 'ASASSN_EB_id_or_near': 'the kit flags an ASAS-SN eclipsing binary at or near the position', 'Dec18_work': 'already in the December 18 work'}[m['flags']]
            else:
                m['standing'] = 'candidate-addition'; m['standing_note'] = ''
                if t in NOV_CAND: m['standing_note'] = 'November 23 review listed it as a machine candidate without enough timed events'
        else: m['standing'] = 'not-accepted'; m['standing_note'] = ''
        # companion mass for stars on the planet-candidate lists
        K = fnum(g.get('semi_amplitude_primary')); e = fnum(g.get('eccentricity'), 0.0); Pg = fnum(g.get('period'))
        if math.isfinite(K) and math.isfinite(Pg):
            M1 = fnum(tr.get('mass')); M1u = M1 if math.isfinite(M1) and M1 > 0 else 1.0
            fm, m2 = m2min(Pg, K, e if math.isfinite(e) else 0.0, M1u)
            m['K1'] = K; m['eK1'] = fnum(g.get('semi_amplitude_primary_error')); m['e_gaia'] = e; m['fm'] = fm; m['m2min'] = m2; m['M1'] = M1u; m['M1_assumed'] = not (math.isfinite(M1) and M1 > 0)
        out[t] = m
    json.dump(out, open(f'{D}/master.json', 'w'))
    c = collections.Counter((v['tier'], v['standing']) for v in out.values())
    for k, v in sorted(c.items()): print(v, k)
    acc = [v for v in out.values() if v['standing'] == 'candidate-addition']
    print('candidate additions', len(acc), collections.Counter((v['tier'], v['kostov']) for v in acc))
    print('budget excludes neighbours', collections.Counter((v['tier'], v['budget_excludes']) for v in acc))
    print('with TOI/CTOI', sum(1 for v in acc if v['toi']))

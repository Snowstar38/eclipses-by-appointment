"""Join the second look, the image check and Astra's staged tables into one text dossier
per star and one row of automatic checks.

    python dossier.py <staged-folder> <second-look-out-folder>
"""
import csv, json, sys, math
from pathlib import Path
ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])


def read(p):
    with open(p, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def group(rows, key='tic'):
    d = {}
    for r in rows:
        d.setdefault(r[key], []).append(r)
    return d


def fl(v, nd=2):
    try:
        return f'{float(v):.{nd}f}'
    except (TypeError, ValueError):
        return '-'


Q = read(ROOT / 'queue.csv'); START = {r['tic']: r for r in read(ROOT / 'start.csv')}
PHOT = {r['tic']: r for r in read(ROOT / 'trial/phot.csv')}; PHYS = {r['tic']: r for r in read(ROOT / 'trial/physical.csv')}
ORB = {r['tic']: r for r in read(ROOT / 'orbits/orbit-inputs.csv')}
SECT = group(read(ROOT / 'placement/sectors.csv')); RIV = group(read(ROOT / 'placement/rivals.csv'))
FIELD = group(read(ROOT / 'placement/field-members.csv')); TARG = {r['tic']: r for r in read(ROOT / 'placement/targets.csv')}
COV = {r['tic']: r for r in read(ROOT / 'catalogs/coverage.csv')}
VSX = group(read(ROOT / 'catalogs/variables.csv')); GN = group(read(ROOT / 'catalogs/gaia-neighbours.csv')); OBAF = group(read(ROOT / 'catalogs/obaf.csv'))
MATCH = group(read(ROOT / 'catalogs/matches.csv')); PAPERS = group(read(ROOT / 'catalogs/papers.csv')); REG = group(read(ROOT / 'catalogs/register.csv'))
SURV = group(read(ROOT / 'catalogs/survey.csv')); SIMB = group(read(ROOT / 'catalogs/simbad.csv')); TESS = {r['tic']: r for r in read(ROOT / 'catalogs/tess.csv')}
TCE = group(read(ROOT / 'catalogs/all-tces.csv')); GG = {r['tic']: r for r in read(ROOT / 'trial/gaia-g.csv')}
Q_BY = {r['tic']: r for r in Q}
PLACE = json.load(open(OUT / 'placement.json'))


def ratio_note(p, P):
    try:
        p = float(p)
    except (TypeError, ValueError):
        return ''
    if p <= 0:
        return ''
    for num, den in ((1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2), (1, 4), (4, 1)):
        if abs(p / P - num / den) < 0.002 * num / den:
            return f' [= {num}/{den} of our P]'
    return f' [ratio {p / P:.4f}]'


ECL = ('E', 'EA', 'EB', 'EW', 'ELL', 'EC', 'ED', 'ESD')


def prior(tic, P):
    out = []
    for r in REG.get(tic, []):
        out.append(f"house register {r['review_id']}")
    cov = COV[tic]
    if cov['veb_dr3'] not in ('', '0'):
        out.append('Gaia DR3 eclipsing list')
    if cov['veb_dr4'] not in ('', '0'):
        out.append('Gaia DR4 eclipsing list')
    for r in VSX.get(tic, []):
        if float(r['sep_as']) <= 6 and any(t in ECL for t in r['type'].replace('/', '|').replace('+', '|').split('|')):
            out.append(f"VSX {r['name']} ({r['type']})")
    for r in PAPERS.get(tic, []):
        out.append(f"{r['source']} ({r['classification']})")
    for r in MATCH.get(tic, []):
        if r['same_id'] == '1':
            out.append(r['table'])
    te = TESS.get(tic)
    if te and te['exofop']:
        out.append('ExoFOP ' + te['exofop'][:40])
    if any(abs(float(r['period_days']) / P - k) < 0.003 * k for r in TCE.get(tic, []) for k in (0.5, 1, 2)):
        out.append('TESS TCE at this period')
    if Q_BY[tic].get('Kostov_table2') == 'True':
        out.append('Kostov25 table 2 flag')
    return list(dict.fromkeys(out))


def placement(tic):
    cap = {r['source_id'] for r in FIELD.get(tic, []) if r['capable'] == 'True' and r['source_id'] != TARG[tic]['gaia_dr3']}
    capsep = {r['source_id']: float(r['dist_arcsec']) for r in FIELD.get(tic, [])}
    on = off = amb = 0; rivals = set(); ap = 0
    for r in SECT.get(tic, []):
        if tic == '120295227' and r['sector'] in ('56', '83'):
            continue
        try:
            sn = float(r['signal_noise']); d = float(r['target_reg_offset']); fe = float(r['formal_error'] or 0)
        except ValueError:
            continue
        try:
            if float(r['ap_depth_ppt']) >= 5 * float(r['ap_error_ppt']):
                ap += 1
        except ValueError:
            pass
        if sn >= 5 and d <= max(5.25, min(3 * fe, 10.5)):
            on += 1
            ct = float(r['cosine_target'] or 0)
            rv = [x for x in RIV.get(tic, []) if x['sector'] == r['sector'] and x['source_id'] in cap and float(x['cosine_rival'] or -1) >= ct - 0.03]
            if rv:
                amb += 1; rivals.update(x['source_id'] for x in rv)
        elif sn >= 8 and d > 10.5 and d > 3 * fe:
            off += 1
    pix_ok = sum(1 for r in PLACE.get(tic, []) if 'error' not in r and not r.get('clipped') and r['peak_sn'] >= 5 and r['peak_px_from_star'] <= 1.5)
    pix_far = sum(1 for r in PLACE.get(tic, []) if 'error' not in r and not r.get('clipped') and r['peak_sn'] >= 8 and r['peak_px_from_star'] > 1.5)
    return dict(on=on, off=off, ambiguous=amb, imaged=len(SECT.get(tic, [])), ap5=ap, pix_ok=pix_ok, pix_far=pix_far, rival_seps=sorted(round(capsep.get(x, -1), 1) for x in rivals))


def auto(R, tic):
    """Automatic checks. Returns verdict, list of reasons, and counts."""
    if 'error' in R:
        return 'hold', [R['error']], {}
    sc = R['scan']; why = []
    c = placement(tic); on, off = c['on'], c['off']
    line = R.get('line'); ng = R.get('n_good', 0)
    depth = R['depth_ppt']; T14 = R['T14_h']; wave = R['harmonics_ppt']['half_range']
    box = sc['snr'] >= 12 and sc['snr'] >= 1.5 * sc['ctrl_max']
    if not box:
        return 'no eclipse recovered', [f"box S/N {sc['snr']:.0f} against {sc['ctrl_max']:.0f} at unrelated periods"], c
    br = R.get('brightening_ratio') or 0; brz = R.get('brightening_z') or 0
    if R['measured_on'] == 'wave-removed' and (ng < 2 or line is None or depth < 1.0):
        return 'not an eclipse', [f'orbital wave of {wave:.1f} ppt half range and no eclipse left once it is removed'], c
    if R['frac_duration'] > 0.15 or (T14 > 12 and depth < 15):
        return 'not an eclipse', [f'dip {T14:.1f} h wide ({R["frac_duration"]:.3f} P), {depth:.1f} ppt: continuous variation'], c
    if br > 0.30 and brz > 5 and depth < 80:
        return 'not an eclipse', [f'brightening beside the dip is {br:.2f} of its depth: heartbeat-like'], c
    if ng < 2 or line is None:
        return 'no eclipse recovered', [f'{ng} timed eclipses of {R.get("n_covered", 0)} covered'], c
    if off >= 2 or (off >= 1 and on == 0):
        return 'wrong star or blend', [f'{off} imaged sectors put the missing light more than 10.5 arcsec from the star, {on} on it'], c
    o = R['orbit']; dps = R.get('dP_sigma')
    tie = (dps is None or abs(dps) <= 3.5) and (abs(o['dphi']) <= 0.03 or abs(o['z_phase'] or 99) <= 3.5)
    if not tie:
        return 'hold', [f"eclipse off the Gaia conjunction: period {fl(dps,1)} sigma from Gaia, epoch {o['dphi']:+.3f} cycles from conjunction {o['conj']} ({fl(o['z_phase'],1)} sigma)"], c
    if line['rms_min'] > 15 and line['rms_min'] > 0.15 * T14 * 60:
        return 'hold', [f"eclipse times scatter by {line['rms_min']:.0f} min"], c
    if ng >= 4 and line['nsec'] >= 2 and sc['snr'] >= 20 and on >= 2 and off == 0 and c['ambiguous'] < on and c['ap5'] >= 2:
        return 'confirmed', [], c
    if ng < 4:
        why.append(f'{ng} timed eclipses')
    if line['nsec'] < 2:
        why.append('one sector')
    if sc['snr'] < 20:
        why.append(f"fold S/N {sc['snr']:.0f}")
    if on < 2:
        why.append(f'{on} sectors place it on the star' if c['imaged'] else 'no difference images')
    if off:
        why.append(f'{off} sector off the star')
    if on and c['ambiguous'] >= on:
        why.append(f"a neighbour able to make the dip fits the missing light as well ({', '.join(str(x) for x in c['rival_seps'])} arcsec away)")
    if c['ap5'] < 2 and on >= 2:
        why.append('aperture depth above 5 sigma in fewer than two sectors')
    return 'probable', why, c


def dossier(q):
    tic = q['tic']; R = json.load(open(OUT / 'json' / f'{tic}.json'))
    st = START[tic]; ph = PHOT[tic]; py = PHYS[tic]; orow = ORB[tic]; cov = COV[tic]
    L = []
    L.append(f"=== TIC {tic} | rank {q['rank']} batch {q['batch']} | Tmag {fl(q['tmag'])} | RA {fl(q['ra_deg'],4)} Dec {fl(q['dec_deg'],4)} | Gaia DR4 {q['dr4_id']}")
    L.append(f"ASTRA SCREEN: {st['fit_screen']}; reason: {st['reason'] or '-'}; catalogue check: {st['check'] or '-'}; Gaia G visits: {st['gaia_g'] or '-'}; image fits {st['image_fits'] or 0}, median offset {st['median_offset_as'] or '-'} arcsec")
    L.append(f"GAIA DR4 ORBIT: {orow['solution']} P={float(orow['period']):.6f}+-{float(orow['period_error']):.6f} d, e={fl(orow['eccentricity'],3)}+-{fl(orow['eccentricity_error'],3)}, omega={fl(orow['arg_periastron'],0)}+-{fl(orow['arg_periastron_error'],0)} deg, K1={fl(q['dr4_K1'],1)} km/s; shortlist tag {q['tag']} (P2 = shortlist folded on half the orbit); TIC contamination ratio {q['contratio'] or '-'}")
    if 'error' in R:
        L.append('SECOND LOOK FAILED: ' + R['error'])
        return '\n'.join(L), R, ('error', [R['error']], {})
    sc = R['scan']; o = R['orbit']; line = R.get('line')
    L.append('SECOND LOOK (independent of Astra\'s fit; orbit period fold):')
    L.append(f"  points {R['n_points']} in sectors {R['sectors']}; scatter {R['sigma_ppt']:.2f} ppt per 10-min point")
    L.append(f"  box search +-0.3% around Gaia P: S/N {sc['snr']:.1f} at P={sc['P']:.6f} (unrelated-period controls: median {sc['ctrl_median']:.1f}, max {sc['ctrl_max']:.1f}; at half the orbit {sc['snr_half']:.1f}; at twice {sc['snr_double']:.1f})")
    L.append(f"  trapezoid: depth {R['depth_ppt']:.2f} ppt, T14 {R['T14_h']:.2f} h (= {R['frac_duration']:.4f} P), flat fraction {R['fin']}, measured on {R['measured_on']} curve; wave-removed depth {R['depth_wave_removed_ppt']:.2f} ppt, plain depth {R['depth_plain_ppt']:.2f} ppt")
    if line:
        L.append(f"  timed primaries: {R['n_good']} good of {R['n_covered']} covered, in {line['nsec']} sectors; line P={line['P']:.7f}+-{line['eP']:.7f} d, T0={R['T0']:.5f} BTJD; timing rms {line['rms_min']:.2f} min, chi2/dof {line['chi2']:.1f}/{line['dof']}")
        L.append('  O-C by sector, min (mean+-err, n): ' + '; '.join(f"s{k} {v[0]:+.2f}+-{v[1]:.2f} ({v[2]})" for k, v in R['oc_by_sector_min'].items()))
    else:
        L.append(f"  timed primaries: {R.get('n_good',0)} good of {R.get('n_covered',0)} covered: NO LINE FIT; scan epoch T0={R['T0']:.4f}")
    if R.get('depth_by_sector_ppt'):
        L.append('  depth by sector, ppt (mean+-err, n): ' + '; '.join(f"s{k} {v[0]:.2f}+-{v[1]:.2f} ({v[2]})" for k, v in R['depth_by_sector_ppt'].items()) + f"; event amplitude chi2_red {fl(R.get('amp_chi2_red'),1)}")
    oe = R.get('odd_even')
    if oe:
        L.append(f"  odd/even cycles: even {oe['even'] and [round(x,2) for x in oe['even']]}, odd {oe['odd'] and [round(x,2) for x in oe['odd']]} (ppt, err, n); difference {fl(oe['sigma'],1)} sigma")
    ev = R.get('events') or []
    if ev and len(ev) <= 40:
        L.append('  events (cycle:sector:amp/err:good): ' + ' '.join(f"{e['n']}:s{e['sector']}:{e['amp']:.2f}/{e['eamp']:.2f}:{'Y' if e['good'] else 'n'}" for e in ev))
    s2 = R.get('secondary')
    if s2:
        L.append(f"  deepest other dip: phase {s2['phase']:.4f}, depth {s2['depth_ppt']:.2f} ppt, T14 {s2['T14_h']:.2f} h, S/N {s2['snr']:.1f} (box z {s2['box_z']:.1f}, noise of box z {fl(R.get('sec_noise_z'),1)}); counted as secondary: {R['secondary_detected']}; Gaia e and omega predict secondary at {o['pred_sec']:.3f}+-{o['sig_sec']:.3f}")
    if R.get('sec_phase_by_sector'):
        L.append('  secondary phase by sector (phase+-err, n): ' + '; '.join(f"s{k} {v[0]:.5f}+-{v[1]:.5f} ({v[2]})" for k, v in R['sec_phase_by_sector'].items()))
    h = R['harmonics_ppt']
    L.append(f"  out-of-eclipse wave at the orbit: half range {h['half_range']:.2f} ppt (cos1 {h['cos1']:+.2f}, sin1 {h['sin1']:+.2f}, cos2 {h['cos2']:+.2f}, sin2 {h['sin2']:+.2f}); brightening beside dip / depth = {fl(R.get('brightening_ratio'),3)} (z {fl(R.get('brightening_z'),1)})")
    L.append(f"  orbit tie: photometric minus Gaia period = {fl(R.get('dP_sigma'),2)} sigma; epoch is {o['dphi']:+.4f} cycles from Gaia conjunction {o['conj']} (error {o['sig_phase']:.4f}, z {fl(o['z_phase'],2)}); from the other conjunction {o['other_dphi']:+.4f}")
    L.append(f"  residual dips away from the eclipses (>=40 min, >=9 sigma): {R['n_extra_dips']}" + (': ' + '; '.join(f"t={d['t']} ph={d['phase']} {d['depth_ppt']}ppt {d['dur_h']}h z={d['z']} s{d['sector']}" for d in R['extra_dips'][:8]) if R['extra_dips'] else ''))
    fp = R['fold_primary']
    L.append('  primary fold, hours:ppt  ' + ' '.join(f"{h_:+.1f}:{'-' if p is None else format(p,'.1f')}" for h_, p in zip(fp['hours'], fp['ppt'])))
    if R.get('fold_secondary'):
        fs = R['fold_secondary']
        L.append('  other-dip fold, hours:ppt  ' + ' '.join(f"{h_:+.1f}:{'-' if p is None else format(p,'.1f')}" for h_, p in zip(fs['hours'], fs['ppt'])))
    L.append('  full orbit, 50 bins from phase 0, ppt (not wave-removed): ' + ' '.join('-' if p is None else format(p, '.1f') for p in R['fold_full_50']))
    L.append('  parity folds at twice the period, +-1 T14, 12 bins, ppt: even ' + ' '.join('-' if p is None else format(p, '.1f') for p in R['fold_parity0']) + ' | odd ' + ' '.join('-' if p is None else format(p, '.1f') for p in R['fold_parity1']))
    L.append(f"ASTRA FIT: status {ph['status']}, tier {ph['tier']}, P={ph['period_days'][:11]}, depth {fl(ph['depth_ppt'])} ppt, T14 {fl(ph['duration_h'])} h, {ph['primary_events']} primaries in {ph['sectors']} sectors, rms {fl(ph['timing_rms_min'])} min, secondary phase {fl(ph['secondary_phase'],4)} depth {fl(ph['secondary_depth_ppt'])} ppt (S/N {fl(ph['secondary_snr'],1)}), mode {ph['mode']}, wave {fl(ph['wave_ppt'])} ppt, brightening {fl(ph['brightening_ratio'],3)}, fold S/N {fl(ph['fold_snr'],0)}, odd/even {fl(ph['odd_even_sigma'],1)} sigma; orbit dP {fl(py.get('dP_sigma'),2)} sigma, conj {py.get('conjunction') or '-'} dphi {fl(py.get('dphi'),4)} z {fl(py.get('z_phase'),2)}")
    pl = PLACE.get(tic, [])
    L.append(f'PLACEMENT (my Gaussian fits to Astra\'s 11x11 images; 21 arcsec per pixel): {len(pl)} imaged sectors')
    for r in pl:
        if 'error' in r:
            L.append(f"  s{r['sector']}: fit failed"); continue
        L.append(f"  s{r['sector']}{' CLIPPED' if r['clipped'] else ''}: {r['n_events']} events, missing-light peak S/N {r['peak_sn']:.1f} ({r['peak_px_from_star']:.1f} px from star pixel; S/N at star pixel {fl(r['star_pixel_sn'],1)}), centre {r['off_expected_as']:.1f} arcsec from catalogue position, {r['off_image_as']:.1f} from the star's own image (image is {r['star_image_from_expected_as']:.1f} from catalogue position); 3x3 aperture depth {fl(r['ap_depth_ppt'],1)}+-{fl(r['ap_edepth_ppt'],1)} ppt")
    for r in SECT.get(tic, []):
        L.append(f"  Astra s{r['sector']} ({r['reference']}): S/N {fl(r['signal_noise'],1)}, offset {fl(r['target_reg_offset'])}+-{fl(r['formal_error'])} arcsec, pattern match to target {fl(r['cosine_target'],3)} vs best rival {fl(r['max_cosine_rival'],3)}, least target share {fl(r['min_target_share'],3)}, peak at global max {r['peak_global']}")
    fm = [r for r in FIELD.get(tic, []) if r['source_id'] != TARG[tic]['gaia_dr3']]
    cap = [r for r in fm if r['capable'] == 'True']
    cap.sort(key=lambda r: float(r['dist_arcsec']))
    L.append(f"  Gaia DR3 sources within 60 arcsec: {len(fm)}; able to make the dip by eclipsing fully or less: {len(cap)}" + (': ' + '; '.join(f"{float(r['dist_arcsec']):.1f}\" G={fl(r['phot_g_mean_mag'],1)} (flux {float(r['relative_g']):.3f} of target, needs {float(r['required_fraction']):.2f} deep)" for r in cap[:8]) if cap else ''))
    L.append('CATALOGUES:')
    P = R['P']
    L.append(f"  Gaia variability: DR3 eclipsing list {cov['veb_dr3']}, DR4 eclipsing list {cov['veb_dr4']}, DR3 class '{cov['class_dr3']}', Gaia transit {cov['gaia_transit_days'] or '-'}; link to DR4 {cov['probable_match']} (sep {fl(cov['dr4_sep_as'],2)} arcsec)")
    for r in sorted(VSX.get(tic, []), key=lambda r: float(r['sep_as']))[:8]:
        L.append(f"  VSX {float(r['sep_as']):.1f}\": {r['name']} type {r['type']} P={r['period'] or '-'}{ratio_note(r['period'], P)}")
    for r in GN.get(tic, []):
        L.append(f"  Gaia DR4 eclipsing neighbour {float(r['sep_as']):.1f}\": P={float(r['period_days']):.5f}{ratio_note(r['period_days'], P)}, G={fl(r['g_median'],1)}, source {r['source_id']}")
    for r in OBAF.get(tic, []):
        L.append(f"  IJspeert24 {float(r['sep_as']):.1f}\": TIC {r['record_tic']} {r['series']} P={float(r['period_days']):.5f}{ratio_note(r['period_days'], P)}")
    for r in MATCH.get(tic, []):
        L.append(f"  local table {r['table']} {fl(r['sep_as'],1)}\": same_id {r['same_id']}, TIC {r['catalogue_tic']} {r['details'][:160]}")
    for r in PAPERS.get(tic, []):
        L.append(f"  paper {r['source']} {r['row']}: {r['id']} class {r['classification']} P={r['period_days'] or '-'} {r['report']}")
    for r in REG.get(tic, []):
        L.append(f"  REGISTER {r['review_id']}: {r['physical_verdict']}, count_addition {r['count_addition']}, {r['scientific_group']}; {r['report']}")
    for r in SURV.get(tic, [])[:6]:
        L.append(f"  survey {r['source']} {fl(r['sep_as'],1)}\": {r['id']} type {r['type']} P={r['period'] or r['ztf_g_days'] or '-'}{ratio_note(r['period'] or r['ztf_g_days'], P)}")
    for r in SIMB.get(tic, [])[:5]:
        L.append(f"  SIMBAD {fl(r['sep_as'],1)}\": {r['main_id']} otype {r['otype']} ({r['nbref']} refs)")
    te = TESS.get(tic)
    if te and (te['exofop'] or te['dvt_count'] not in ('', '0')):
        L.append(f"  TESS: {te['dvt_count']} DV products, ExoFOP: {te['exofop'] or '-'}")
    seen = set()
    for r in TCE.get(tic, []):
        key = round(float(r['period_days']), 3)
        if key in seen:
            continue
        seen.add(key)
        L.append(f"  TCE P={float(r['period_days']):.5f}{ratio_note(r['period_days'], P)} depth {float(r['depth_ppm'])/1000:.2f} ppt dur {fl(r['duration_h'],1)} h MES {fl(r['mes'],0)}")
    g = GG.get(tic)
    if g:
        L.append(f"  Gaia G epoch photometry: {g['good_visits']} visits, {g['core_visits']} in eclipse core, median deficit {g['core_median_ppt']} ppt, scatter {g['scatter_ppt']} ppt, result: {g['result']}")
    v, why, counts = auto(R, tic)
    pr = prior(tic, P)
    L.append('PRIOR SIGNALS ON THIS STAR: ' + ('; '.join(pr) if pr else 'none found in the staged tables'))
    L.append(f"AUTOMATIC CHECK (my rules, for you to confirm or overturn): {v}" + (' | ' + '; '.join(why) if why else '') + f" | Astra's registered fits: on star {counts.get('on')}, off {counts.get('off')}, of which a capable neighbour fits as well {counts.get('ambiguous')}, imaged {counts.get('imaged')}; my pixel check: peak within 1.5 px in {counts.get('pix_ok')}, farther in {counts.get('pix_far')}")
    return '\n'.join(L), R, (v, why, counts)


if __name__ == '__main__':
    (OUT / 'dossiers').mkdir(exist_ok=True)
    rows = []
    by_batch = {}
    for q in Q:
        q['rank'] = START[q['tic']]['rank']
        text, R, (v, why, counts) = dossier(q)
        by_batch.setdefault(q['batch'], []).append(text)
        rows.append(dict(rank=q['rank'], batch=q['batch'], tic=q['tic'], astra_screen=START[q['tic']]['fit_screen'], auto_verdict=v, auto_reason='; '.join(why), prior='; '.join(prior(q['tic'], R.get('P') or float(q['gaia_period_d']))), **{k: (' '.join(str(x) for x in v_) if isinstance(v_, list) else v_) for k, v_ in counts.items()}))
    for b, texts in by_batch.items():
        (OUT / 'dossiers' / f'batch{b}.txt').write_text('\n\n'.join(texts) + '\n')
    with open(OUT / 'auto.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for r in rows for k in r)), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    import collections
    print(collections.Counter(r['auto_verdict'] for r in rows))
    print(collections.Counter((r['astra_screen'], r['auto_verdict']) for r in rows))

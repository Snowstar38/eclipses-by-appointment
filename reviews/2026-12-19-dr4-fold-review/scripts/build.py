"""Write the review folder: tables, per-star reports, plots. python3 -I build.py <outdir>"""
import sys, os, json, csv, math, shutil, collections, re
sys.path.insert(0, '/home/user/work')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import final as F1
D = '/home/user/data'; KIT = '/home/user/kit'; J = F1.J
OUT = sys.argv[1]
FONT = ImageFont.load_default()
POP = 'Gaia DR4 spectroscopic orbits with P < 20 d at 10 ≤ G < 13, shortlist chunks 4 to 8'
POPG = 'Spectroscopic binaries in ground-based surveys, November probable rows not selected for the December 18 image review'
BASIS_M = 'earlier public machine or TESS pipeline detection'
BASIS_N = 'pending: not in Kostov et al. (2025) table 2 or the TOI/CTOI snapshots; other catalogues not yet screened'
NOTSCREENED = 'Not screened from here: SIMBAD, live VSX, the Gaia DR3 and DR4 eclipsing-binary lists, ASAS-SN, TESS data-validation products.'


def sig(x, n=3):
    return f'{x:.{n}g}'


def sub(d, x0, y0, w, h, ys, col=(20, 20, 20), vline=None, title=''):
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=(150, 150, 150))
    v = np.array([np.nan if q is None else q for q in (ys or [])], float)
    d.text((x0 + 3, y0 + 2), title, fill=(90, 90, 90), font=FONT)
    if not np.isfinite(v).any(): return
    lo, hi = np.nanmin(v), np.nanmax(v)
    if hi - lo < 1e-6: hi = lo + 1e-6
    pad = 0.08 * (hi - lo); lo -= pad; hi += pad
    if lo < 1 < hi:
        yy = y0 + h - (1 - lo) / (hi - lo) * h; d.line([x0, yy, x0 + w, yy], fill=(200, 200, 230))
    if vline is not None:
        xx = x0 + vline * w; d.line([xx, y0 + 12, xx, y0 + h], fill=(235, 205, 205))
    for i, q in enumerate(v):
        if np.isfinite(q):
            xx = x0 + (i + 0.5) / len(v) * w; yy = y0 + h - (q - lo) / (hi - lo) * h
            d.ellipse([xx - 1, yy - 1, xx + 1, yy + 1], fill=col)
    d.text((x0 + 3, y0 + h - 12), f'{(1 - lo) * 1e3:.1f} ppt', fill=(150, 0, 0), font=FONT)


def stamp(im, d, x0, y0, arr, marks, title, S=10):
    a = np.array(arr, float); n = a.shape[0]
    lo, hi = np.nanpercentile(a, 5), np.nanmax(a)
    if hi <= lo: hi = lo + 1
    g = np.clip((a - lo) / (hi - lo), 0, 1) ** 0.6
    g8 = (255 - 215 * g).astype(np.uint8)
    t = Image.fromarray(g8, 'L').resize((n * S, n * S), Image.NEAREST).transpose(Image.FLIP_TOP_BOTTOM)
    im.paste(t.convert('RGB'), (x0, y0 + 12))
    d.text((x0, y0), title, fill=(60, 60, 60), font=FONT)
    for (mx, my, kind) in marks:
        if mx is None or not (math.isfinite(mx) and math.isfinite(my)): continue
        px = x0 + (mx + 0.5) * S; py = y0 + 12 + (n - (my + 0.5)) * S
        if kind == 'cat': d.line([px - 6, py, px + 6, py], fill=(0, 90, 220)); d.line([px, py - 6, px, py + 6], fill=(0, 90, 220))
        else: d.ellipse([px - 5, py - 5, px + 5, py + 5], outline=(220, 30, 30))


def plot(path, R, P, head):
    W = 800; H = 20 + 150 + 12 + 125
    im = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    d.text((4, 3), head, fill=(0, 0, 0), font=FONT)
    sub(d, 4, 20, 330, 150, R.get('fold_full'), title='orbital phase -0.5 to 0.5')
    sub(d, 340, 20, 226, 150, R.get('fold_prim'), vline=0.5, title='primary, +-3 T14')
    sub(d, 572, 20, 224, 150, R.get('fold_sec'), vline=0.5, col=(0, 110, 0), title=f"phase {R.get('fold_sec_phase', 0.5):.3f}, +-3 T14")
    x = 4
    for s in (P or {}).get('sectors', [])[:3]:
        if not s.get('diff') or not s.get('direct'): continue
        w = s.get('wcs_xy') or [None, None]; f = s.get('diff_fit') or [None, None]
        stamp(im, d, x, 182, s['direct'], [(w[0], w[1], 'cat')], f"s{s['sector']} image")
        stamp(im, d, x + 116, 182, s['diff'], [(w[0], w[1], 'cat'), (f[0], f[1], 'fit')], 'missing light')
        x += 240
    d.text((728, 196), 'cross: Gaia', fill=(0, 90, 220), font=FONT); d.text((728, 210), 'ring: dip', fill=(220, 30, 30), font=FONT)
    im.quantize(48).save(path, optimize=True)


def secondary(R):
    sf = R.get('secondary_fit')
    if not sf or not R.get('secondary_detected'): return None
    if sf.get('snr', 0) < 7 or sf['depth_ppt'] <= 0: return None
    if not (R['T14_h'] / 3 <= sf.get('T14_h', R['T14_h']) <= R['T14_h'] * 3): return None
    return sf


def pix_text(P, m=None):
    parts, aps = [], []
    for s in (P or {}).get('sectors', []):
        if s.get('offset_wcs_arcsec') is None or not s.get('diff_fit'): continue
        o_ = s.get('offset_sky_arcsec', s['offset_wcs_arcsec'])
        parts.append(f"s{s['sector']} {o_:.1f}″ (S/N {s.get('diff_peak_snr', 0):.0f}, {s.get('n_events_imaged', 0)} events" + (f", cube WCS {s['pointing_arcsec']:.0f}″ from the star's image" if s.get('pointing_arcsec', 0) > 8 else '') + ')')
        if s.get('ap_depth_ppt') is not None: aps.append(f"{s['ap_depth_ppt']:.1f}")
    return ('Difference-image offsets from the catalogue position: ' + ', '.join(parts) + '. ' if parts else 'No usable difference image. ') + (f"3×3 pixel aperture depths {'|'.join(aps)} ppt. " if aps else '')


def phot_json(R):
    keep = ('P', 'eP', 'T0', 'eT0', 'depth_ppt', 'edepth_ppt', 'depth_snr', 'T14_h', 'fin', 'good_events', 'covered_events', 'sectors_with_eclipse', 'timing_rms_min', 'timing_chi2',
            'timing_dof', 'odd_even', 'secondary', 'secondary_fit', 'secondary_detected', 'ooe', 'harm_amp_ppt', 'wave_ppt', 'prewhitened', 'scatter_ppt', 'sectors_data', 'baseline_d', 'scan', 'gaia',
            'fold_sec_phase', 'P_list', 'P_gaia_list', 'ffi', 'ffi_sectors', 'P_qlp', 'eP_qlp', 'T0_qlp', 'good_events_qlp', 'joint_with_ffi')
    o = {k: R[k] for k in keep if k in R}
    for k in ('fold_full', 'fold_prim', 'fold_sec'):
        o[k] = [None if (q is None or not math.isfinite(q)) else round(q, 5) for q in R.get(k, [])]
    o['events_columns'] = ['cycle', 'time_btjd', 'time_err_d', 'depth_scale', 'sector', 'used', 'source']
    o['events'] = [[e['n'], e['tc'], e['et'], e['amp'], e['sector'], int(e['good']), e.get('src', 'qlp')] for e in R.get('events', [])]
    return o


def diff_json(P):
    o = dict(P=P.get('P'), T0=P.get('T0'), T14_h=P.get('T14_h'), sectors=[])
    for s in P.get('sectors', []):
        q = {k: v for k, v in s.items() if k not in ('diff', 'direct')}
        if s.get('diff'): q['diff'] = [[round(v, 2) for v in row] for row in s['diff']]
        if s.get('direct'): q['direct'] = [[round(v, 1) for v in row] for row in s['direct']]
        o['sectors'].append(q)
    return o


def clean(o):
    if isinstance(o, float): return None if not math.isfinite(o) else o
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return clean(float(o))
    if isinstance(o, (np.integer,)): return int(o)
    return o


def gaia_text(g, R):
    if g.get('dP_sigma') is None or not math.isfinite(g.get('P_gaia', math.nan)): return ''
    c = g.get('conj', 'A'); dph = g.get('dphi_' + c)
    t = f"Gaia DR4 {g.get('sol')}, P = {g['P_gaia']:.7f} ± {g['eP_gaia']:.7f} d. TESS differs by {g['dP_sigma']:+.2f}σ."
    if dph is not None: t += f" Conjunction {c}, phase offset {dph:+.5f} (expected error {g.get('sig_est', float('nan')):.5f} from the velocity amplitude and eccentricity errors; orbit covariance not used)."
    return t


def write_star(sd, tic, R, P, m, lines, head):
    os.makedirs(sd, exist_ok=True)
    json.dump(clean(phot_json(R)), open(f'{sd}/phot.json', 'w'), separators=(',', ':'))
    if P and P.get('sectors'): json.dump(clean(diff_json(P)), open(f'{sd}/diff.json', 'w'), separators=(',', ':'))
    json.dump(clean({k: v for k, v in m.items()}), open(f'{sd}/row.json', 'w'), indent=1)
    plot(f'{sd}/plot.png', R, P, head)
    open(f'{sd}/REPORT.md', 'w').write('\n\n'.join(lines) + '\n')


if __name__ == '__main__':
    M = J(f'{D}/master.json'); TG = J(f'{KIT}/short-targets.json')
    os.makedirs(f'{OUT}/stars', exist_ok=True)
    host, idx, rec, flg, hold, non, pc, tsc = [], [], [], [], [], [], [], []
    order = sorted(M, key=lambda t: ({'confirmed': 0, 'probable': 1}.get(M[t]['tier'], 2), -(M[t].get('snr') or 0)))
    for t in order:
        m = M[t]; tier = m['tier']
        mode = m['mode']; R = J(f"{D}/res{'_pw' if mode == 'pw' else ''}/{t}.json"); P = J(f'{D}/pix/{t}.json')
        g = (R or {}).get('gaia', {}) if R else {}
        if P: F1.pix_summary(P)            # adds the pointing-corrected offsets to the sector records
        if tier not in ('confirmed', 'probable'):
            outc = {'not_eclipse': 'not an eclipse: heartbeat-like or continuous variation', 'not_established': 'not established', 'off_target': 'held: missing light off the star',
                    'none': 'no repeating eclipse recovered in the QLP light curves'}[tier]
            gg = TG[t]['gaia']
            non.append(dict(tic=t, outcome=outc, reason=m.get('why', ''), period_days=(f"{m['P']:.6f}" if m.get('P') else ''), depth_ppt=(f"{m['depth']:.2f}" if m.get('depth') else ''),
                            duration_h=(f"{m['T14_h']:.2f}" if m.get('T14_h') else ''), gaia_period_days=gg.get('period', '')[:10], gaia_eccentricity=gg.get('eccentricity', '')[:6],
                            kostov_table2=m['kostov'], queue=m['queue']))
            continue
        sf = secondary(R); oe = R['odd_even']; secs = '|'.join(str(s) for s in R['sectors_with_eclipse'])
        h_ = R.get('harm_amp_ppt') or [0, 0, 0]; wave = math.hypot(h_[0], h_[1])
        interp = 'Discrete repeating eclipses.'
        if mode == 'pw': interp += (f' Measured after removing an orbital wave of {wave:.1f} ppt.' if wave >= 0.5 else ' Measured on the light curve with the orbital harmonics removed (wave under 0.5 ppt).')
        if m.get('hb') and m['hb'][0] > 0.12: interp += ' A brightening beside the eclipse suggests tidal (heartbeat) light on an eccentric orbit.'
        if sf: interp += f" Secondary eclipse of {sf['depth_ppt']:.2f} ppt at phase {sf['phase']:.4f}."
        if tier == 'probable': interp += ' Probable: ' + m['why'] + '.'
        pstat = f"Photometric period from {R['good_events']} eclipse times; Orbit comparison: " + gaia_text(g, R)
        c = m.get('contratio')
        if m.get('neigh_ppt') is None: bud = 'No TIC contamination ratio.'
        elif m['budget_excludes']: bud = f"TIC contamination ratio {c:.3f}: all neighbours together hold {m['neigh_ppt']:.1f} ppt of the light, too little for the dip."
        else: bud = f"TIC contamination ratio {c:.3f}: neighbours hold {m['neigh_ppt']:.1f} ppt of the light, so the light budget alone does not exclude them; placement rests on the difference images and the orbit tie."
        fsec = [x for x in R.get('ffi_sectors', []) if R.get('ffi', {}).get(str(x), {}).get('timed')] if 'ffi' in R else [int(k) for k, v_ in R.get('meta', {}).items() if v_.get('src') == 'ffi']
        qsec = [x for x in R['sectors_data'] if str(x) not in {str(k) for k, v_ in R.get('meta', {}).items() if v_.get('src') == 'ffi'}]
        ffi_txt = ''
        if fsec:
            nf = sum(1 for e in R['events'] if e.get('good') and e.get('src') == 'ffi') if 'ffi' in R else None
            ffi_txt = f" Aperture photometry from the full-frame cubes adds sectors {'|'.join(map(str, sorted(fsec)))}" + (f" with {nf} of the timed eclipses" if nf else '') + '.'
            if 'P_qlp' in R: ffi_txt += f" QLP alone gave P = {R['P_qlp']:.7f} d from {R['good_events_qlp']} eclipses."
            if R.get('joint_with_ffi'): ffi_txt += ' QLP alone did not give two timed eclipses; the clock comes from both together.'
        ev = (f"QLP light curves in {len(qsec)} sectors ({min(qsec) if qsec else '-'} to {max(qsec) if qsec else '-'}).{ffi_txt} Fitted {R['good_events']} of {R['covered_events']} covered primaries, timing RMS {R['timing_rms_min']:.2f} min. "
              + (f"Odd/even depths {oe['odd_ppt']:.1f} and {oe['even_ppt']:.1f} ppt ({oe['sigma']:+.1f}σ). " if oe.get('sigma') is not None else '') + f"Duration {R['T14_h']:.2f} h. " + pix_text(P) + bud)
        prior = ('Kostov et al. (2025) table 2 machine flag. ' if m['kostov'] else 'Not in Kostov et al. (2025) table 2. ') + (' '.join(x.split(' disp ')[0] + ' (' + x.split(' disp ')[1].split(' P=')[0] + ').' if ' disp ' in x else x.split(' P=')[0] + '.' for x in m['toi']) + ' ' if m['toi'] else '') \
            + (m['standing_note'] + '. ' if m['standing_note'] else '') + NOTSCREENED
        basis = BASIS_M if (m['kostov'] or any(x.startswith('TOI') for x in m['toi'])) else BASIS_N
        row = dict(tic=t, gaia_dr3=m['gaia_id'], ra_deg=m['ra'], dec_deg=m['dec'], tier=tier, lane='dr4-orbit-fold', population=POP, period_days=f"{R['P']:.9f}", epoch_btjd=f"{R['T0']:.7f}",
                   period_status=pstat, depth_ppt=f"{R['depth_ppt']:.2f}", primary_events=R['good_events'], sectors=secs, claim_basis=basis, prior_evidence=prior, interpretation=interp, evidence=ev,
                   review_id='', period_err_days=sig(R['eP']), secondary_phase=(f"{sf['phase']:.5f}" if sf else ''), secondary_depth_ppt=(f"{sf['depth_ppt']:.2f}" if sf else ''),
                   duration_h=f"{R['T14_h']:.2f}", kostov_table2=m['kostov'], standing=m['standing'], gaia_dp_sigma=(f"{g['dP_sigma']:+.2f}" if g.get('dP_sigma') is not None else ''),
                   gaia_dphase=(f"{m['dph']:+.5f}" if m.get('dph') is not None else ''), pixel_sectors_on='|'.join(map(str, m['pix_on'])), tic_contratio=(f'{c:.4f}' if c == c else ''), measured_on=('wave-removed' if mode == 'pw' else 'plain'))
        st = m['standing']
        if st == 'candidate-addition': host.append(row)
        elif st == 'known': rec.append(dict(tic=t, prior_identification=m['standing_note'], evidence=f"Recovered here at P = {R['P']:.6f} d, {R['depth_ppt']:.1f} ppt, {R['good_events']} timed eclipses; tier {tier}. " + ev))
        elif st == 'catalogue-flag': flg.append(dict(tic=t, tier=tier, flag=m['flags'], note=m['standing_note'], period_days=row['period_days'], depth_ppt=row['depth_ppt'], primary_events=row['primary_events'], kostov_table2=m['kostov'], evidence=ev))
        elif st == 'earlier-hold': hold.append(dict(tic=t, earlier_decision=m['standing_note'], tier_here=tier, period_days=row['period_days'], depth_ppt=row['depth_ppt'], orbit_comparison=gaia_text(g, R), evidence=ev))
        idx.append((t, tier, st, row['period_days'], row['depth_ppt'], R['good_events']))
        if tier == 'confirmed' and R['good_events'] >= 8 and R['timing_rms_min'] >= 5 and R.get('timing_dof', 0) > 0 and R['timing_chi2'] / R['timing_dof'] >= 25 and R['depth_snr'] >= 30:
            by = {}
            for e in R['events']:
                if e['good']: by.setdefault(e['sector'], []).append((e['tc'] - R['T0'] - e['n'] * R['P']) * 1440)
            tsc.append(dict(tic=t, period_days=row['period_days'], depth_ppt=row['depth_ppt'], timed_eclipses=R['good_events'], timing_rms_min=f"{R['timing_rms_min']:.1f}", reduced_chi2=f"{R['timing_chi2'] / R['timing_dof']:.0f}",
                            baseline_d=f"{R.get('baseline_d', 0):.0f}", gaia_eccentricity=f"{g.get('e', float('nan')):.3f}", measured_on=('wave-removed' if mode == 'pw' else 'plain'),
                            sector_median_residual_min=' '.join(f"s{s_}:{np.median(v):+.0f}" for s_, v in sorted(by.items()))))
        standing_txt = {'candidate-addition': 'candidate addition; catalogue screen pending', 'known': 'known eclipsing system (recovery)', 'catalogue-flag': 'catalogue flag to resolve before any count',
                        'earlier-hold': 'earlier house hold; new orbit comparison offered'}[st]
        lines = [f'# TIC {t}',
                 f'**Tier:** {tier}. **Standing:** {standing_txt}. **Claim basis if counted:** {basis}.',
                 f"**Ephemeris:** P = {R['P']:.9f} ± {sig(R['eP'])} d, T0 = BTJD {R['T0']:.7f}; primary {R['depth_ppt']:.2f} ppt, {R['T14_h']:.2f} h, {R['good_events']} timed eclipses in {len(R['sectors_with_eclipse'])} sectors"
                 + (f"; secondary {sf['depth_ppt']:.2f} ppt at phase {sf['phase']:.5f}" if sf else '') + f'; sectors {secs}.',
                 f'**Interpretation.** {interp}', f'**Evidence.** {ev}', f'**Orbit comparison.** {gaia_text(g, R)}', f'**Prior evidence.** {prior}',
                 '**Files:** [plot.png](plot.png) · [phot.json](phot.json) · [diff.json](diff.json) · [row.json](row.json)']
        head = f"TIC {t}  {tier}  P {R['P']:.6f} d  {R['depth_ppt']:.1f} ppt  {R['T14_h']:.1f} h  {R['good_events']} timed eclipses  Gaia dP {g.get('dP_sigma', float('nan')):+.1f} sigma"
        write_star(f'{OUT}/stars/{t}', t, R, P, m, lines, head)
    # planet-candidate lists
    for t, m in M.items():
        if not m['toi'] or m.get('K1') is None: continue
        per = [float(x) for s_ in m['toi'] for x in re.findall(r' P=([0-9.]+)', s_)]
        Pg = float(TG[t]['gaia']['period']); match = any(abs(p / Pg - 1) < 0.01 or abs(p / Pg - 0.5) < 0.005 or abs(p / Pg - 2) < 0.02 for p in per) if per else None
        pc.append(dict(tic=t, designation='; '.join(x.split(' disp ')[0].split(' P=')[0] for x in m['toi']), disposition='; '.join((x.split(' disp ')[1].split(' P=')[0] if ' disp ' in x else 'CTOI') for x in m['toi']),
                       listed_period_days='; '.join(f'{p:.5f}' for p in per), gaia_period_days=f'{Pg:.5f}', period_match=('' if match is None else match), gaia_solution=m['sol'], K1_kms=f"{m['K1']:.2f}", K1_err_kms=f"{m['eK1']:.2f}",
                       eccentricity=f"{m['e_gaia']:.3f}", mass_function_msun=sig(m['fm']), primary_mass_msun=f"{m['M1']:.2f}", primary_mass_source=('assumed' if m['M1_assumed'] else 'TIC'),
                       companion_min_mass_msun=f"{m['m2min']:.3f}", tier_here=m['tier'], standing=m['standing'], period_here=(f"{m['P']:.6f}" if m.get('P') else ''), depth_ppt_here=(f"{m['depth']:.2f}" if m.get('depth') else '')))
    # ground-survey leads
    G = []
    grow = {r['tic']: r for r in csv.DictReader(open(f'{KIT}/03-ground.csv', encoding='utf-8-sig'))}
    import pix_ground as PG
    for t, r0 in grow.items():
        a = J(f'{D}/res_g/{t}.json'); b = J(f'{D}/res_g_pw/{t}.json')
        mode, R = PG.pick(t); P = J(f'{D}/pix_g/{t}.json')
        base = dict(tic=t, gaia_dr3=r0['gaia_dr3'], ra_deg=r0['ra_deg'], dec_deg=r0['dec_deg'], november_period_days=r0['P_adopted'], november_twin_days=r0['P_twin_alternative'], november_depth_ppt=r0['depth_ppt'])
        if not R or R.get('status') != 'ok':
            G.append(dict(base, outcome='not measured: fewer than two timed eclipses in the QLP light curves', reason=f"{(R or {}).get('status')}; QLP sectors {len((R or {}).get('sectors_data', []))}")); continue
        ps = F1.pix_summary(P); T14 = R['T14_h'] / 24; oe = R['odd_even']
        why = []
        tim_ok = R['timing_rms_min'] <= max(15.0, 0.10 * T14 * 1440)
        if not tim_ok: why.append(f"eclipse times scatter by {R['timing_rms_min']:.0f} min")
        if R['good_events'] < 4: why.append(f"{R['good_events']} timed eclipses")
        if len(R['sectors_with_eclipse']) < 2: why.append('one sector')
        if oe.get('sigma') is not None and abs(oe['sigma']) > 4: why.append(f"alternate dips differ by {oe['sigma']:+.1f}σ: twice the period is likely")
        if abs(R['P'] / float(r0['P_adopted']) - 1) > 3e-4: why.append('the fitted period moved from the November value')
        if len(ps['far']) >= 2 or (ps['far'] and not ps['on']): outc = 'off target: the missing light sits on a neighbour'
        elif len(ps['on']) >= 2 and not ps['far'] and not why: outc = 'physically confirmed here: recurring eclipses placed on the star in two or more sectors'
        elif len(ps['on']) >= 1 and not ps['far']: outc = 'probable: ' + '; '.join(why + ([f"placed on the star in {len(ps['on'])} sector(s)"] if len(ps['on']) < 2 else []))
        else: outc = 'unresolved: ' + '; '.join(why + ['placement mixed between sectors' if ps['far'] else 'no usable placement'])
        sf = secondary(R)
        alt = J(f'{D}/res_g/{t}_alt.json')
        G.append(dict(base, outcome=outc, period_days=f"{R['P']:.9f}", period_err_days=sig(R['eP']), epoch_btjd=f"{R['T0']:.7f}", depth_ppt=f"{R['depth_ppt']:.2f}", duration_h=f"{R['T14_h']:.2f}",
                      primary_events=R['good_events'], sectors='|'.join(map(str, R['sectors_with_eclipse'])), timing_rms_min=f"{R['timing_rms_min']:.2f}", odd_even_sigma=(f"{oe['sigma']:+.1f}" if oe.get('sigma') is not None else ''),
                      secondary_phase=(f"{sf['phase']:.5f}" if sf else ''), secondary_depth_ppt=(f"{sf['depth_ppt']:.2f}" if sf else ''), pixel_sectors_on='|'.join(map(str, ps['on'])), pixel_sectors_off='|'.join(map(str, ps['far'])),
                      evidence=pix_text(P), measured_on=('wave-removed' if mode == 'pw' else 'plain')))
        lines = [f'# TIC {t}', f'**Ground-survey lead.** {outc}.', f"**Ephemeris:** P = {R['P']:.9f} ± {sig(R['eP'])} d, T0 = BTJD {R['T0']:.7f}; primary {R['depth_ppt']:.2f} ppt, {R['T14_h']:.2f} h, {R['good_events']} timed eclipses; sectors {'|'.join(map(str, R['sectors_with_eclipse']))}.",
                 f"**Evidence.** " + (f"Aperture photometry from the full-frame cubes adds sectors {'|'.join(str(k) for k, v_ in sorted(R.get('ffi', {}).items()) if v_.get('timed'))}. " if any(v_.get('timed') for v_ in R.get('ffi', {}).values()) else '') + f"Timing RMS {R['timing_rms_min']:.2f} min. " + (f"Odd/even depths {oe['odd_ppt']:.1f} and {oe['even_ppt']:.1f} ppt ({oe['sigma']:+.1f}σ). " if oe.get('sigma') is not None else '') + pix_text(P),
                 f"**November record.** P = {r0['P_adopted']} d, {r0['depth_ppt']} ppt. {r0['reason']}", '**Files:** [plot.png](plot.png) · [phot.json](phot.json) · [diff.json](diff.json)']
        head = f"TIC {t}  ground-survey lead  P {R['P']:.6f} d  {R['depth_ppt']:.1f} ppt  {R['T14_h']:.1f} h  {R['good_events']} timed eclipses"
        write_star(f'{OUT}/stars/{t}', t, R, P, dict(base, outcome=outc), lines, head)

    def wcsv(name, rows, cols=None):
        if not rows: return
        cols = cols or list(rows[0].keys())
        for r in rows:
            for k in r:
                if k not in cols: cols.append(k)
        with open(f'{OUT}/{name}', 'w', newline='') as f:
            w = csv.DictWriter(f, cols, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    wcsv('host-stars.csv', host); wcsv('recoveries.csv', rec); wcsv('catalogue-flags.csv', flg); wcsv('earlier-holds.csv', hold); wcsv('non-eclipse.csv', non)
    wcsv('planet-candidates.csv', sorted(pc, key=lambda r: r['designation'])); wcsv('timing-scatter.csv', sorted(tsc, key=lambda r: -float(r['timing_rms_min']))); wcsv('ground-survey.csv', G)
    with open(f'{OUT}/index.md', 'w') as f:
        f.write('# Measurements and evidence\n\n| TIC | Tier | Standing | Period (d) | Depth (ppt) | Timed |\n|---|---|---|---:|---:|---:|\n')
        for t, tier, st, p, dpt, n in idx: f.write(f'| [{t}](stars/{t}/REPORT.md) | {tier} | {st} | {p} | {dpt} | {n} |\n')
    summ = dict(leads=len(M), tiers=collections.Counter(m['tier'] for m in M.values()), standing=collections.Counter((m['tier'], m['standing']) for m in M.values() if m['tier'] in ('confirmed', 'probable')),
                host=collections.Counter((r['tier'], r['kostov_table2']) for r in host), host_basis=collections.Counter((r['tier'], r['claim_basis'][:7]) for r in host),
                budget=collections.Counter((m['tier'], m.get('budget_excludes')) for m in M.values() if m['standing'] == 'candidate-addition'),
                non=collections.Counter(r['outcome'] for r in non), heartbeat=sum(1 for r in non if 'heartbeat-like' in r['reason']), ground=collections.Counter(r['outcome'].split(':')[0] for r in G),
                pc=len(pc), pc_match=collections.Counter(str(r['period_match']) for r in pc), pc_m2=[float(r['companion_min_mass_msun']) for r in pc], tsc=len(tsc), secondaries=sum(1 for r in host if r['secondary_phase']),
                pw=sum(1 for r in host if r['measured_on'] == 'wave-removed'))
    json.dump({k: ({str(a): b for a, b in v.items()} if isinstance(v, dict) else v) for k, v in summ.items()}, open(f'{D}/build-summary.json', 'w'), indent=1)
    for k, v in summ.items(): print(k, v if k != 'pc_m2' else (min(v), np.median(v), max(v)))

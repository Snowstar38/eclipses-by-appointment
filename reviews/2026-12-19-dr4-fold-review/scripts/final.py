"""Final tiers for the Gaia DR4 fold leads: combine the chosen QLP measurement, the pixel check, the Gaia tie,
catalogue flags and earlier house decisions. Writes /home/user/data/final.json (one record per TIC)."""
import sys, json, os, glob, math, csv, collections
sys.path.insert(0, '/home/user/work')
import numpy as np
D = '/home/user/data'; KIT = '/home/user/kit'


def J(p):
    return json.load(open(p)) if os.path.exists(p) else None


def leads():
    rows = {}
    for f, q in (('01-eye-read.csv', '01'), ('02-needs-eye-review.csv', '02')):
        for r in csv.DictReader(open(f'{KIT}/{f}', encoding='utf-8-sig')):
            if r['tic'] not in rows: r['queue'] = q; rows[r['tic']] = r
    return rows


def hb_ratio(r):
    """Largest brightening beside the dip, as a fraction of its depth, from the +-3 T14 fold (60 bins)."""
    if not r or r.get('status') != 'ok' or not r.get('fold_prim'): return None
    v = np.array([np.nan if q is None else q for q in r['fold_prim']], float)
    x = (np.arange(60) + 0.5) / 60 * 6 - 3           # in units of T14
    base = np.nanmedian(v[np.abs(x) > 2.2]); dep = base - np.nanmin(v[np.abs(x) < 0.5]) if np.isfinite(v[np.abs(x) < 0.5]).any() else np.nan
    if not np.isfinite(dep) or dep <= 0: return None
    L = np.nanmean(v[(x > -1.7) & (x < -0.65)]) - base; R = np.nanmean(v[(x > 0.65) & (x < 1.7)]) - base
    return float(max(L, R) / dep), float(min(L, R) / dep)


_W = {}


def sky_offsets(p):
    """Offset of the missing light from the star, per sector, robust against a cube whose mid-sector WCS does not
    describe the pointing at the eclipse times. In sky coordinates (cube CD matrix) the star's own image sits at a
    fixed vector b from its catalogue position (zero for an isolated star, a blend's pull otherwise), the same in
    every sector; b is the median over the star's sectors, and the offset is (missing light - star image) + b.
    Returns per sector that offset and how far the star's image is from where b puts it (the cube's pointing error).
    pix_summary uses the plain WCS offset unless the pointing error exceeds 8 arcsec."""
    if not _W: _W.update(json.load(open(f'{D}/wcs.json')))
    recs = []
    for s in p.get('sectors', []):
        w = _W.get(f"{s.get('sector')}-{s.get('cam')}-{s.get('ccd')}") if 'cam' in s else None
        if not w or 'CD1_1' not in w or not s.get('diff_fit') or not s.get('direct_fit') or not s.get('wcs_xy'): continue
        cd = np.array([[w['CD1_1'], w['CD1_2']], [w['CD2_1'], w['CD2_2']]]) * 3600.0
        star = cd @ (np.array(s['direct_fit'][:2]) - np.array(s['wcs_xy'])); dif = cd @ (np.array(s['diff_fit'][:2]) - np.array(s['direct_fit'][:2]))
        recs.append((s['sector'], star, dif))
    if len(recs) < 2: return {}
    stars = np.array([r[1] for r in recs])
    if len(recs) == 2: b = stars[int(np.argmin(np.hypot(stars[:, 0], stars[:, 1])))]
    else: b = np.median(stars, axis=0)
    return {r[0]: (float(np.hypot(*(r[2] + b))), float(np.hypot(*(r[1] - b)))) for r in recs}


def pix_summary(p):
    out = dict(n=0, on=[], far=[], weak=[], ap=[], rows=[], pointing=[])
    if not p or 'sectors' not in p: return out
    so = sky_offsets(p)
    for s in p['sectors']:
        if 'error' in s or s.get('n_events_imaged', 0) == 0 or not s.get('diff_fit'): continue
        out['n'] += 1
        off = s.get('offset_wcs_arcsec'); snr = s.get('diff_peak_snr', 0); er = s.get('offset_err_arcsec') or 0.0
        suspect = False
        if s['sector'] in so and so[s['sector']][1] > 8.0 and off is not None:
            # this cube's WCS puts the star more than 8 arcsec from where its image sits relative to the star's other
            # sectors: measure against the star's own image instead, and never call such a sector off the star
            off2, perr = so[s['sector']]; s['pointing_arcsec'] = perr
            if off2 < off: off = off2; s['offset_sky_arcsec'] = off2       # the smaller of the two: either reference may be the faulty one
            out['pointing'].append(s['sector']); suspect = True
        glob_pk = s.get('diff_peak_all_xy') == s.get('diff_peak_xy')
        rec = dict(sector=s['sector'], off=off, offd=s.get('offset_arcsec'), err=s.get('offset_err_arcsec'), snr=snr, nev=s['n_events_imaged'], glob=glob_pk,
                   ap=s.get('ap_depth_ppt'), eap=s.get('ap_edepth_ppt'))
        out['rows'].append(rec)
        if off is None: continue
        if snr >= 5 and off <= max(5.25, 3 * er): out['on'].append(s['sector'])
        elif snr >= 8 and off > max(10.5, 3 * er) and not suspect: out['far'].append(s['sector'])
        else: out['weak'].append(s['sector'])
        if s.get('ap_depth_ppt') is not None and s.get('ap_edepth_ppt') and s['ap_depth_ppt'] / s['ap_edepth_ppt'] >= 5: out['ap'].append(s['sector'])
    return out


def decide(t, row, ch, R, Rstd, P, hits, toi):
    f = dict(tic=t, queue=row['queue'], chunk=row['chunk'], kostov=row['Kostov_table2'] == 'True', flags=row['review_flags'], mode=ch['mode'], cls=ch['cls'])
    if R is None or R.get('status') != 'ok':
        f['tier'] = 'none'; f['why'] = 'no ephemeris: fewer than two timed eclipses or no discrete dip'; return f
    g = R['gaia']; T14 = R['T14_h'] / 24
    hb = hb_ratio(Rstd if (Rstd and Rstd.get('status') == 'ok') else R)
    ps = pix_summary(P)
    conj = g.get('conj', 'A'); dph = g.get('dphi_' + conj, 9.0)
    f.update(P=R['P'], eP=R['eP'], T0=R['T0'], depth=R['depth_ppt'], snr=R['depth_snr'], T14_h=R['T14_h'], ev=R['good_events'], cov=R['covered_events'],
             nsec=len(R['sectors_with_eclipse']), rms=R['timing_rms_min'], dP=g.get('dP_sigma'), dph=dph, zph=g.get('z_est'), conj=conj,
             oe=R['odd_even']['sigma'], hb=hb, wave=R.get('wave_ppt'), pix_on=ps['on'], pix_far=ps['far'], pix_weak=ps['weak'], pix_ap=ps['ap'], pix_n=ps['n'])
    reasons = []
    # 1. is it a discrete, repeating eclipse?
    notecl = []
    if hb and hb[0] > 0.30 and R['depth_ppt'] < 80: notecl.append(f'brightening beside the dip ({hb[0]:.2f} of its depth): heartbeat-like')
    if R['T14_h'] > 12 and R['depth_ppt'] < 15: notecl.append('wide shallow dip (over 12 h, under 15 ppt)')
    if T14 / R['P'] > 0.15: notecl.append('dip wider than 0.15 of the period: continuous variation')
    if R['timing_rms_min'] > max(15.0, 0.15 * T14 * 1440): notecl.append('eclipse times scatter beyond 15 min and 0.15 T14')
    if R['depth_snr'] < 12: notecl.append('fold depth below 12 sigma')
    if R['depth_ppt'] < 3.0 and R['depth_snr'] < 40: notecl.append('under 3 ppt at low significance')
    f['notecl'] = notecl
    # 2. the Gaia tie
    tieP = g.get('dP_sigma') is not None and abs(g['dP_sigma']) <= 5
    tiePh = abs(dph) <= max(0.04, 4 * g.get('sig_est', 0))
    f['tieP'] = bool(tieP); f['tiePh'] = bool(tiePh)
    # 3. tiers
    if notecl:
        f['tier'] = 'not_eclipse' if any('heartbeat' in x or 'wide' in x or 'continuous' in x for x in notecl) else 'not_established'
        f['why'] = '; '.join(notecl); return f
    if not tieP or not tiePh:
        f['tier'] = 'not_established'; f['why'] = 'clock does not match the Gaia orbit (' + ('period ' if not tieP else '') + ('phase' if not tiePh else '') + ')'; return f
    if len(ps['far']) >= 2 or (ps['far'] and not ps['on']):
        f['tier'] = 'off_target'; f['why'] = 'missing light centred more than 10.5 arcsec from the star in sectors ' + '|'.join(map(str, ps['far'])); return f
    strong = (R['good_events'] >= 4 and len(R['sectors_with_eclipse']) >= 2 and R['depth_snr'] >= 20 and (R['odd_even']['sigma'] is None or abs(R['odd_even']['sigma']) <= 4)
              and abs(g['dP_sigma']) <= 3.5 and abs(dph) <= max(0.03, 3.5 * g.get('sig_est', 0)))
    placed = len(ps['on']) >= 2 and not ps['far'] and len(ps['ap']) >= 2
    if strong and placed: f['tier'] = 'confirmed'; f['why'] = ''
    else:
        ok_min = R['good_events'] >= 2 and R['depth_snr'] >= 12
        if not ok_min: f['tier'] = 'not_established'; f['why'] = 'fewer than two timed eclipses'; return f
        why = []
        if R['good_events'] < 4: why.append(f"{R['good_events']} timed eclipses")
        if len(R['sectors_with_eclipse']) < 2: why.append('one sector')
        if R['depth_snr'] < 20: why.append('fold depth under 20 sigma')
        if R['odd_even']['sigma'] is not None and abs(R['odd_even']['sigma']) > 4: why.append(f"odd and even depths differ by {R['odd_even']['sigma']:+.1f} sigma")
        if abs(g['dP_sigma']) > 3.5: why.append(f"period {g['dP_sigma']:+.1f} sigma from Gaia")
        if abs(dph) > max(0.03, 3.5 * g.get('sig_est', 0)): why.append(f'phase {dph:+.3f} from the conjunction')
        if len(ps['on']) < 2: why.append(f"missing light placed on the star in {len(ps['on'])} sector(s)")
        if ps['far']: why.append('one sector places it off the star')
        if len(ps['ap']) < 2: why.append(f"aperture depth above 5 sigma in {len(ps['ap'])} sector(s)")
        f['tier'] = 'probable'; f['why'] = '; '.join(why)
    return f


if __name__ == '__main__':
    rows = leads(); CH = J(f'{D}/choice.json'); hits = J(f'{D}/repo_hits.json'); toi = J(f'{D}/toi_hits.json')
    out = {}
    for t, row in rows.items():
        ch = CH[t]; R = J(f"{D}/res{'_pw' if ch['mode'] == 'pw' else ''}/{t}.json"); Rs = J(f'{D}/res/{t}.json'); P = J(f'{D}/pix/{t}.json')
        out[t] = decide(t, row, ch, R, Rs, P, hits, toi)
    json.dump(out, open(f'{D}/final.json', 'w'))
    c = collections.Counter(v['tier'] for v in out.values()); print(c)
    print('probable reasons', collections.Counter(x for v in out.values() if v['tier'] == 'probable' for x in [w.split(' in ')[0] if 'sector(s)' in w else w for w in v['why'].split('; ')]).most_common(12))
    print('not_eclipse', collections.Counter(x.split('(')[0].split(':')[0] for v in out.values() if v['tier'] in ('not_eclipse', 'not_established') for x in v['why'].split('; ')).most_common(12))

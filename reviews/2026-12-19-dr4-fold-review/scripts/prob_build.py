"""The catalogue's probable rows measured again (QLP on the mirror, full-frame sectors 99-111, pixel check against
the table position): which ones pass the physical tests here.  GBASE=p GCSV=.../prob/list.csv python3 -I prob_build.py <outdir>"""
import sys, os, json, csv, math, collections
sys.path.insert(0, '/home/user/work')
import numpy as np
import final as F1, build as B, pix_ground as PG
D = '/home/user/data'; J = F1.J; OUT = sys.argv[1]

# By eye on the folds of the passing rows that are shallow, wide, wave-removed or sparse (232 looked at).
EYE_P = {
 '119170373': '1.6 ppt dip on a larger orbital wave',
 '282792989': '2.1 ppt dip on a larger orbital wave',
 '232631356': '5 ppt dip 28 h wide with eclipse times scattering by 21 min',
 '280692653': 'four events on a stepped baseline, asymmetric dip',
 '372989764': 'wandering baseline around an 11 h dip, four of six events timed',
}

if __name__ == '__main__':
    rows = PG.rows; out = []; idx = []
    os.makedirs(f'{OUT}/stars', exist_ok=True)
    for t, r0 in rows.items():
        base = dict(row_id=r0['row_id'], tic=t, table_period_days=r0['P_adopted'], table_depth_ppt=r0['depth_ppt'], method=r0['method'], added=r0['added'])
        a = J(f'{D}/res_{PG.GB}/{t}.json')
        if not a or a.get('status') in ('no_data', 'error', None):
            out.append(dict(base, outcome='not measured: no QLP light curve on the mirror', why='')); continue
        mode, R = PG.pick(t); P = J(f'{D}/pix_{PG.GB}/{t}.json')
        if R.get('status') != 'ok':
            out.append(dict(base, outcome='not measured: fewer than two timed eclipses', why=f"QLP sectors {len(R.get('sectors_data', []))}")); continue
        ps = F1.pix_summary(P); T14 = R['T14_h'] / 24; oe = R['odd_even']; hb = F1.hb_ratio(J(f'{D}/res_{PG.GB}/{t}.json') if a.get('status') == 'ok' else R)
        why = []; twin = False
        if hb and hb[0] > 0.30 and R['depth_ppt'] < 80: why.append(f'brightening beside the dip ({hb[0]:.2f} of its depth): heartbeat-like')
        if T14 / R['P'] > 0.15: why.append('dip wider than 0.15 of the period')
        if R['timing_rms_min'] > max(15.0, 0.10 * T14 * 1440): why.append(f"eclipse times scatter by {R['timing_rms_min']:.0f} min")
        if R['good_events'] < 4: why.append(f"{R['good_events']} timed eclipses")
        if len(R['sectors_with_eclipse']) < 2: why.append('one sector')
        if R['depth_snr'] < 20: why.append('fold depth under 20 sigma')
        if oe.get('sigma') is not None and abs(oe['sigma']) > 4: twin = True
        dP = R['P'] / float(r0['P_adopted']) - 1
        if abs(dP) > 3e-4: why.append(f'fitted period differs from the table by {dP * 100:+.3f}%')
        if len(ps['on']) < 2: why.append(f"missing light placed on the star in {len(ps['on'])} sector(s)")
        if len(ps['ap']) < 2: why.append(f"aperture depth above 5 sigma in {len(ps['ap'])} sector(s)")
        if len(ps['far']) >= 2 or (ps['far'] and not ps['on']): outc = 'off the star: the missing light sits on a neighbour'
        elif ps['far']: outc = 'unresolved: placement mixed between sectors'
        elif not why and t in EYE_P: outc = 'still probable'; why.append('by eye: ' + EYE_P[t])
        elif not why: outc = 'passes the physical tests here'
        else: outc = 'still probable'
        fsec = [int(k) for k, v in R.get('ffi', {}).items() if v.get('timed')] if 'ffi' in R else [int(k) for k, v in R.get('meta', {}).items() if v.get('src') == 'ffi' and int(k) in R['sectors_with_eclipse']]
        sf = B.secondary(R)
        rec = dict(base, outcome=outc, why='; '.join(why), alternate_dips_differ=(f"{oe['sigma']:+.1f} sigma: twice the period is likely" if twin else ''), period_days=f"{R['P']:.9f}", period_err_days=B.sig(R['eP']), epoch_btjd=f"{R['T0']:.7f}",
                   depth_ppt=f"{R['depth_ppt']:.2f}", duration_h=f"{R['T14_h']:.2f}", primary_events=R['good_events'], sectors='|'.join(map(str, R['sectors_with_eclipse'])), sectors_2026='|'.join(map(str, sorted(fsec))),
                   timing_rms_min=f"{R['timing_rms_min']:.2f}", odd_even_sigma=(f"{oe['sigma']:+.1f}" if oe.get('sigma') is not None else ''), secondary_phase=(f"{sf['phase']:.5f}" if sf else ''),
                   secondary_depth_ppt=(f"{sf['depth_ppt']:.2f}" if sf else ''), pixel_sectors_on='|'.join(map(str, ps['on'])), pixel_sectors_off='|'.join(map(str, ps['far'])), evidence=B.pix_text(P),
                   measured_on=('wave-removed' if mode == 'pw' else 'plain'), ra_deg=r0['ra_deg'], dec_deg=r0['dec_deg'])
        out.append(rec)
        if outc.startswith(('off', 'unresolved') if os.environ.get('PB_KIND') == 'confirmed' else ('passes', 'off', 'unresolved')):
            lines = [f"# TIC {t} ({r0['row_id']})", f'**Catalogue {os.environ.get('PB_KIND', 'probable')} row, measured again.** {outc}.' + (' ' + rec['alternate_dips_differ'] + '.' if twin else ''),
                     f"**Ephemeris:** P = {R['P']:.9f} ± {B.sig(R['eP'])} d, T0 = BTJD {R['T0']:.7f}; primary {R['depth_ppt']:.2f} ppt, {R['T14_h']:.2f} h, {R['good_events']} timed eclipses; sectors {rec['sectors']}." + (f" Sectors from 2026 full-frame images: {rec['sectors_2026']}." if fsec else ''),
                     f"**Evidence.** Timing RMS {R['timing_rms_min']:.2f} min. " + (f"Odd/even depths {oe['odd_ppt']:.1f} and {oe['even_ppt']:.1f} ppt ({oe['sigma']:+.1f}σ). " if oe.get('sigma') is not None else '') + B.pix_text(P),
                     f"**Catalogue row.** {r0['row_id']}, P = {r0['P_adopted']} d, {r0['depth_ppt']} ppt, {r0['method']}, added {r0['added']}.", '**Files:** [plot.png](plot.png) · [phot.json](phot.json) · [diff.json](diff.json)']
            head = f"TIC {t}  {r0['row_id']}  P {R['P']:.6f} d  {R['depth_ppt']:.1f} ppt  {R['T14_h']:.1f} h  {R['good_events']} timed eclipses"
            B.write_star(f'{OUT}/stars/{t}', t, R, P, rec, lines, head)
    cols = []
    for r in out:
        for k in r:
            if k not in cols: cols.append(k)
    with open(f"{OUT}/{os.environ.get('PB_OUT', 'probable-recheck.csv')}", 'w', newline='') as f:
        w = csv.DictWriter(f, cols, lineterminator='\n'); w.writeheader(); w.writerows(out)
    c = collections.Counter(r['outcome'].split(':')[0] for r in out); print(c)
    print(collections.Counter((r['method'][:30], r['outcome'].split(':')[0][:20]) for r in out).most_common(30))
    print('pass with 2026 sectors', sum(1 for r in out if r['outcome'].startswith('passes') and r.get('sectors_2026')), 'twin flags among passes', sum(1 for r in out if r['outcome'].startswith('passes') and r.get('alternate_dips_differ')))
    print(collections.Counter(w.split(' in ')[0][:40] if 'sector(s)' in w else w[:25] for r in out if r['outcome'] == 'still probable' for w in r['why'].split('; ')).most_common(12))

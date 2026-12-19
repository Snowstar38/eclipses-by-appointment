"""Physical tier ceilings. Use jointly with placement and prior evidence."""
import math
import numpy as np

def split_times(p):
    # Common slope and separate intercepts for the two sets of eclipses.
    events=[ev for ev in p['events'] if ev[5]]
    n,t,s,amp,sec=np.array([ev[:5] for ev in events]).T
    A=np.array([np.ones(len(n)),n,n%2]).T
    if len(n)<4 or np.linalg.matrix_rank(A)<3: return {}
    y=(t-p['T0']-p['P']*n)*1440
    w=np.maximum(.0002,s)**-2
    cov=np.linalg.inv(A.T@(w[:,None]*A))
    b=cov@(A.T@(w*y))
    res=y-A@b
    eb=np.sqrt(np.diag(cov)*max(1440**2,(w*res**2).sum()/(len(n)-3)))
    pairs=[]
    for q in sorted(set(sec)):
        m=(sec==q)&(n%2==1)
        v=(sec==q)&(n%2==0)
        if not (m.any() and v.any()): continue
        z=y-b[1]*n
        dt=np.median(z[m])-np.median(z[v])
        dd=(np.median(amp[m])-np.median(amp[v]))*p['depth_ppt']
        pairs.append(f's{int(q)} {dt:+.2f} {dd:+.2f}')
    return dict(alternate_lag_min=b[2],lag_z=b[2]/eb[2],pair_rms_min=np.mean(res**2)**.5,
                pair_P=2*(p['P']+b[1]/1440),pair_eP=2*eb[1]/1440,pair_T=p['T0']+b[0]/1440,
                sector_lag_min_depth_ppt=' | '.join(pairs))

def choose(x,p,d):
    t=x['tic']
    ground=d['lane']=='ground'
    for k in ('period_days','period_err_days','epoch_btjd','depth_ppt','primary_events','sectors','secondary_phase','secondary_depth_ppt','duration_h'):
        d[k]=x[k]
    d['timing_rms_min']=p['timing_rms_min']
    d['period_basis']='fold review'
    if ground: d.update(split_times(p))
    if not ground: return p
    doubles={'372730144':0,'319440860':0,'258638495':1,'445596566':1,'317896420':0,'245501969':1,'251174535':0,'409899510':0}
    if t in doubles:
        parity=doubles[t]
        phase=.5+d['alternate_lag_min']/1440/d['pair_P']
        prim=[ev for ev in p['events'] if ev[5] and ev[0]%2==parity]
        d.update(period_days=d['pair_P'],period_err_days=d['pair_eP'],epoch_btjd=d['pair_T']+parity*phase*d['pair_P'],
                 depth_ppt=d[f'depth{parity}'],secondary_depth_ppt=d[f'depth{1-parity}'],secondary_phase=phase if not parity else 1-phase,
                 primary_events=len(prim),sectors='|'.join(str(v) for v in sorted({ev[4] for ev in prim})),timing_rms_min=d['pair_rms_min'],
                 period_basis='2P from alternate times' if abs(d['lag_z'])>4 else '2P from alternate depths')
    elif not x['secondary_phase'] and t!='322811096':
        d['period_basis']='dip spacing, 2P open'
    if d['period_basis'].startswith(('2P from','18 cycles')):
        return dict(P=d['period_days'],eP=d['period_err_days'],T0=d['epoch_btjd'],eT0=p['eT0'],
                    secondary_detected=bool(d['secondary_phase']),secondary_fit={'phase':d['secondary_phase']})
    return p

def vet(x,p,d):
    t=x['tic']
    notes=[]
    d['use_secondary']=int(bool(d['secondary_phase']))
    if d['period_basis']=='new event fit':
        d['tier']='probable'
        d['reason']={
            '207079645':'The QLP and sector 105 TESScut timings select 48.503 d. Two primary and three secondary times anchor the fit. The shorter fold predicts missing eclipses.',
            '129685882':'Seven eclipses fit one clock, with four primary and three secondary times. The 5.306 d DR4 SB1 solution conflicts with the eclipse period.',
            '220144004':'Three primary and two secondary times support the new clock. The sector gap leaves the cycle count less secure.',
            '104878765':'The Gaia SB1 period selects 18 cycles from sector 59 to 86. A partially sampled event in sector 19 agrees 27 cycles earlier.'
        }[t]
        return
    if d['lane']=='dr4':
        assert abs(d['dP_sigma'])<=5 and abs(d['dphi'])<=max(.04,4*d['sigma_phase'])
        if d['tier']=='confirmed':
            assert abs(d['dP_sigma'])<=3.5 and abs(d['dphi'])<=max(.03,3.5*d['sigma_phase'])
            assert int(d['primary_events'])>=4 and len(d['sectors'].split('|'))>=2 and d['fold_snr']>=20
        if d['tier']=='probable':notes.append(x['interpretation'].split('Probable: ')[-1].rstrip('.')+'.')
        if d['use_secondary'] and (abs(d['secondary_delta'])>max(.035,4*d['sigma_separation'])):
            d.update(use_secondary=0,secondary_phase='',secondary_depth_ppt='')
            notes.append('Omit the secondary fit. Its separation conflicts with the orbit.')
        if abs(d['z_phase'])>4: notes.append('Phase tension above four formal errors despite passing the absolute phase tolerance.')
        if t=='224292846':
            d['tier']='probable'
            notes.append('Only five of eleven covered events timed. The binned primary recovers about 61% of the fitted depth.')
        if t in {'21663775','404516445'}:
            d['tier']='probable'
            notes.append('An extra deep dip is inconsistent with the expected second conjunction.')
        if d['n_used']!=d['n_tabled'] or abs(d['refit_rms_min']-p['timing_rms_min'])>.05:
            notes.append('Archived event flags or RMS differ after clipping. Refitting all flagged times reproduces the period within one error scale.')
        assert abs(d['dP_refit_sigma'])<1
    else:
        comments={'319440860':'The timing alternation recurs in two sectors. Scatter remains 13 min and depths change between sectors.',
                  '317896420':'The timing alternation recurs in two sectors. Only three events in the deeper set.',
                  '251174535':'Four sectors show the timing alternation. About six minutes of timing scatter remain.',
                  '409899510':'Even events run deeper in sectors 61, 88 and 99. Depths also vary strongly across sectors.',
                  '322811096':'The photometric clock is 4.35 formal period errors from the DR4 SB1 solution.',
                  '189582118':'The DR4 SB1 period disagrees with the eclipse clock. Source association needs further work.',
                  '431965792':'Four primary times scatter by 12 minutes.',
                  '410252856':'Odd and even dips differ but no sector covers both. Dilution can mimic the difference.',
                  '302970997':'The revised period supersedes the November trial and matches both the Gaia DR4 SB1 period and conjunction.',
                  '369681441':'Two timed primaries. Additional periodicities in earlier searches leave the cycle count uncertain.'}
        if x['outcome'].startswith('off target'):
            d['tier']='hold'
            notes.append(x['outcome'])
        else:
            d['tier']='confirmed'
            if t in comments:notes.append(comments[t])
            if d['period_basis']=='dip spacing, 2P open':
                notes.append('No secure secondary. The orbital period may be twice the measured spacing.')
                d['tier']='probable'
            if int(d['primary_events'])<4:
                d['tier']='probable'
                if t not in comments:notes.append('Fewer than four primary events. Other cycle counts remain possible.')
            if t in comments and t!='302970997': d['tier']='probable'
            if d['period_basis'].startswith('2P from'):
                notes.append('Joint timing fit to alternating dips. Depths use median event amplitudes. Duration uses the original mixed template.')
            if d['tier']=='confirmed':
                assert d['fold_snr']>=20 and len(d['sectors'].split('|'))>=2
    d['reason']=' '.join(notes)

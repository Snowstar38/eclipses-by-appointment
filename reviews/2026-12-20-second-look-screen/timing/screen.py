"""Reconcile the two measurement sets and rerun the orbital comparison on the adopted clock."""
import os, sys, json, gzip, zipfile, csv, math
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get('REVIEW_ROOT',HERE.parents[1]))
A=ROOT/'2026-12-20-next-400'
S=ROOT/'2026-12-20-next-400-second-look'
sys.path.insert(0,str(A))
from physical import orbit,wrap

def index(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        items=list(csv.DictReader(stream))
    assert len(items)==len({r['tic'] for r in items})==400
    return {r['tic']:r for r in items}

V=index(S/'verdicts.csv')
O=index(A/'orbits/orbit-inputs.csv')
Q=index(A/'queue.csv')
with gzip.open(S/'measurements.jsonl.gz') as stream:
    M={r['tic']:r for r in map(json.loads,stream)}
with zipfile.ZipFile(A/'trial/fits.zip') as z:
    Z={t:json.loads(z.read(t+'.json')) for t in V}
assert V.keys()==M.keys()==Z.keys()==Q.keys()==O.keys()
assert all(O[t]['source_id']==V[t]['gaia_dr4']==Q[t]['dr4_id'] for t in V)
targets=[t for t,r in V.items() if r['verdict'] in ('confirmed','probable','hold')]

def write(name,rows):
    with (HERE/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        w.writeheader();w.writerows(rows)

# reviewer-identified failures of automated measurements
staged={'1989681813','199955559','300394159','140015010','200854862','1340608','207581780','258340407','10666171','139675071'}
# Initial clocks from the alternate fits and the reviewers' individual checks.
seeds={
    '88846309':(18.397,2463.74,5.,5.9,.0001,5,4,None,None),
    '301891357':(19.36197,1338.329,6.6,71,.00003,1,1,.372,9),
    '67300566':(4.4234447,3288.4449,1.3,10,.0000047,15,4,None,None),
    '97987137':(15.9687567496,3133.187863,5.5,17,.00006,4,3,None,None),
    '156878282':(17.2804,3522.0934,4.8,63,.0054,1,1,.282,5.2),
    '372102262':(18.338348,3011.75576,23.52,6.2,.000039,9,8,.394,1.73),
    '30684040':(3.077286,3148.14917,2.5,3.7,.000007,21,5,.5025,3.5),
    '259151170':(17.32294,2894.70835,4.,278,.00005,1,1,.298,47.3),
    '258976854':(16.56927,2867.702,4.,37,.0001,2,2,.603,1.28),
    '44410350':(18.0385,3115.66,13.,12,.0003,4,4,.418,10.5),
    '359321688':(2.73407,2842.784,1.8,2.8,.000006,0,0,None,None)
}
notes={
'1989681813':'The second-look scan locked onto corrupt data in sectors 27 and 67. Only sectors 94 and 104 enter the timing fit.',
'199955559':'The second-look cycle alias misses the early eclipse. The staged period fits sectors 6 and 98.',
'300394159':'The staged clock excludes the artifacts in sectors 99 and 100 from its timed events.',
'207581780':'Use sectors 11, 38 and 65. Flux in sectors 99 to 102 is corrupt.',
'1340608':'The eclipse deepens from roughly 1 to 2 ppt in sector 62 to 15 to 18 ppt in sector 89. Sector 99 is unusable in QLP.',
'143047115':'The eclipse fades and shortens. Its mean period is about 3.6 standard errors above Gaia.',
'444131502':'Photometric period exceeds Gaia by about 4.4 standard errors. The phase test passes.',
'428067995':'The period differs from Gaia by 4.9 standard errors. Both minima move, so this is an average clock.',
'44410350':'Revised durations give two discrete dips on a varying background. Source identification needs the new images.',
'285396965':'Eclipses are credible but the epoch is 7.5 errors and 0.045 cycles from conjunction.',
'239208882':'The mean clock masks timing variations. The secondary moves near phase 0.34 to 0.35.',
'242908800':'The published eccentricity predicts the wrong secondary spacing and conjunction. The circular comparison at fixed mean longitude agrees with the epoch.',
'13495201':'The period is about 3.7 standard errors above Gaia. The epoch agrees.',
'301891357':'One primary. Repeated secondaries establish the period.',
'156878282':'One deep event in sector 81. Two weaker events set the spacing. A predicted shallow event is absent in sector 92.',
'259151170':'One full primary, a partial primary and repeated secondary events.',
'258976854':'One full primary and one interrupted primary. Weak recurring secondary.',
'88846309':'A bright spike just before one eclipse was excluded.',
'30684040':'Two near-equal dips. Exclude large ramps at the start of the sector 94 segments.',
'372102262':'A wide flat eclipse lasts about a day. The staged six-hour profile is too short.',
'359321688':'A narrow shallow eclipse sits on a broad wave. The staged duration describes the wave.',
'67300566':'The second-look period search locked onto spikes. The narrow dip repeats at the shorter period.',
'97987137':'The apparent secondary at phase 0.30 comes from a sector 94 ramp.',
'32445737':'The apparent secondary at phase 0.88 comes from the start of sector 94.'
}
def base(t):
    v=V[t];m=M[t];a=Z[t]
    if t in seeds:
        p,T,h,d,ep,n,k,sp,sd=seeds[t]
        return dict(source='local',P=p,T0=T,eP=ep,eT0=.002,timing_pivot=0.,depth_ppt=d,T14_h=h,
                    good_events=n,nsec=k,timing_rms_min=None,fold_snr=None,secondary_phase=sp,secondary_depth_ppt=sd,
                    secondary_events=None)
    if v['fit_usable']=='yes' and t not in staged:
        l=m['line']
        assert abs(l['P']-m['P'])<1e-7,t
        pivot=(l['Tpiv']-m['T0'])/l['P']
        sec=m['secondary'] if m.get('secondary_detected') else {}
        return dict(source='second-look',P=l['P'],T0=m['T0'],eP=l['eP'],eT0=math.hypot(l['eT'],pivot*l['eP']),timing_pivot=pivot,
             depth_ppt=m['depth_ppt'],T14_h=m['T14_h'],good_events=m['n_good'],nsec=l['nsec'],timing_rms_min=l['rms_min'],
             fold_snr=m['scan']['snr'],secondary_phase=sec.get('phase'),secondary_depth_ppt=sec.get('depth_ppt'),
             secondary_events=m.get('n_good_secondary') if sec else None)
    assert a['status']=='ok',t
    sec=a.get('secondary_fit') or {}
    if sec.get('snr',0)<8 or t in ('32445737','199955559','200854862'):sec={}
    return dict(source='staged',**{k:a[k] for k in ('P','T0','eP','eT0','timing_pivot','depth_ppt','T14_h','good_events','timing_rms_min')},
             nsec=len(a['sectors_with_eclipse']),fold_snr=a['depth_snr'],secondary_phase=sec.get('phase'),
             secondary_depth_ppt=sec.get('depth_ppt'),secondary_events=None)


from collections import defaultdict
from physical import conj

notes.update({
 '344416349':'Weak secondary at the predicted phase. The signal is visible in the fold and cannot be timed reliably on individual orbits.',
 '60676064':'Spot modulation affects the apparent secondary depth. Adopt the reviewed depth above the wave.',
 '453043633':'The shallow secondary sits on a wave. Its phase differs from the eccentric solution.',
 '203099252':'Secondary near phase 0.50, consistent with a lower eccentricity.',
 '387732536':'The repeated secondary is near phase 0.50. Sector 54 also contains a day-long scattered light ripple.',
 '156109439':'Three timed primaries in two sectors.',
 '423903685':'Period 3.46 standard errors above Gaia. The epoch agrees within its uncertainty.',
 '10666171':'Mask sector 25 in the local check. The unaffected sectors support the staged timing.',
 '139675071':'Four clean events in sectors 6 and 87. Sector 33 is unusable.',
 '258340407':'Use the staged clock. Drop sectors 26 and 53 from the local check.',
 '1340608':'Depth and duration are changing. Seven deep minima in sectors 89 and 99 give a recent period. This clock need not extrapolate to the weaker sector 62 events.',
 '249765926':'Epoch offset exceeds the strict cut. Eclipse spacing near 0.5 also disagrees with the eccentric solution. A circular comparison reduces the offset.',
 '152086766':'Masked a 6.3322 d neighbouring binary, which caused the false phase 0.17 secondary.',
 '456771841':'The phase 0.68 dip is a ramp. A much weaker secondary repeats near 0.50.',
 '268374531':'The phase 0.46 dip belongs to TIC 268374499. A single dip near phase 0.53 remains unverified.',
 '346347643':'Omit a noisy second dip in sector 93. Corrected depth is much larger than in raw pixels.',
 '187970316':'Three primaries, all on even cycles. No secure repeated secondary.',
 '329884699':'A brightening adjacent to eclipse compromises the automated secondary fit.',
 '155400576':'The phase 0.66 feature is unreliable.',
 '64925609':'Local baseline removes much of the timing scatter. The phase 0.93 dip is unreliable.',
 '90640204':'Removed a 0.567366 d contaminant before timing. Different dilution affects both dips.',
 '2489019':'The reference eclipse is the shallower one. Only egress of a deeper dip is covered near phase 0.494.',
 '191851104':'Width estimated from the reviewed profile. Times of the wide shallow dip are imprecise.',
 '43112423':'A 50 ppt baseline variation dominates single-event fits. Duration is approximate.',
 '91775881':'Depth depends on the model for a strong ellipsoidal wave. Values use the out-of-eclipse wave estimate.',
 '44410350':'Both dips are long. Depth ranking depends on local background. The reference is the shorter eclipse.',
 '143047115':'The eclipse fades and shortens. The mean period is about 3.5 standard errors above Gaia.',
 '156878282':'One deep event in sector 81. Two weaker events there set the spacing. Coverage at the predicted secondary in sector 92 is inconclusive.',
 '359321688':'A narrow shallow eclipse sits on a broad wave. The staged duration describes the wave. The period is near the wider Gaia limit.',
 '88846309':'Rejected a spike-contaminated sector 70 timing. The dip repeats at four other epochs.',
 '301891357':'One near-complete primary. Four repeated secondaries establish the period.',
 '327350030':'A weak secondary near the predicted phase is tentative. A scattered-light plateau affects sector 85.',
 '253011191':'Omit a discrepant event near 3286.06 on a variable baseline.',
 '348804216':'Local baselines reduce artifacts in the earlier comparison of depths and times.',
 '156203304':'A sector 86 ramp affects the uncorrected timing scatter.',
})
suppress={'329884699','187970316','155400576','64925609','346347643','268374531','2489019'}
small={'301891357','259151170','156878282','258976854'}
redo=set(seeds)|{'1340608','152086766','235043865','90640204','32445737','64925609','250297978',
    '156203304','253011191','348804216','450327768','327350030','76688005'}
new_secondary=set(seeds)|{'152086766','456771841','90640204','235043865','250297978'}
# Rejecting a secondary here means that the table contains no reliable single measurement for it.
# Reviewed secondaries that failed one pipeline's global search threshold.
recover_staged=set('23003802 238737351 187270044 350341103 312983434 28091547 284792409 259182910 63834969 113842246 371334465 215301435 24885219 466816844 8886647 387732536 141110149 429061827 242681986 254300468'.split())
recover_second=set('207737770 60676064 453043633 344416349 455246424 436243305 203099252 436953003'.split())
def alternative(t):
    if t in recover_staged:return Z[t]['secondary_fit']
    if t in recover_second:return M[t]['secondary']

def read_events():
    events=defaultdict(list)
    with (HERE/'events.csv').open(encoding='utf8',newline='') as f:
        for r in csv.DictReader(f):
            for k,v in r.items():
                if k in ('tic','kind'): continue
                if k=='edge':r[k]=v=='True'
                elif k in ('n','sector','good','partial','used_for_clock'):r[k]=int(v)
                else:r[k]=float(v)
            events[r['tic'],r['kind']].append(r)
    return events

def select(t,events,k):
    def take(r):
        if t=='301891357' and k=='primary':return r['snr']>20 and not r['edge']
        if not r['good']:return False
        if t=='1340608':return r['sector'] in (89,99)
        if t=='156878282':return r['sector']==81
        if t=='88846309':return r['sector']!=70
        if t=='253011191':return abs(r['btjd']-3286.06)>.25
        if t=='90640204' and k=='primary':return r['n'] in (-99,-57,-1,1,2,3,4)
        return True
    return [r for r in events[t,k] if take(r)]

def line(e):
    n,u,s=np.array([[r[k] for r in e] for k in ('n','btjd','time_error_min')])
    assert len(n)>=2 and len(set(n))==len(n)
    w=(1440/s)**2
    pivot=np.average(n,weights=w);n0=round(pivot)
    U=np.average(u,weights=w)
    den=w@((n-pivot)**2)
    P=(w*(n-pivot))@(u-U)/den
    res=u-U-P*(n-pivot)
    sc=max(1,w@(res*res)/max(1,len(n)-2))**.5
    eP=sc/den**.5
    return dict(P=P,T0=U+P*(n0-pivot),eP=eP,eT0=math.hypot(sc/w.sum()**.5,eP*(n0-pivot)),
                timing_pivot=pivot-n0,timing_rms_min=np.mean(res**2)**.5*1440)

def snr_fixed(e):
    if not e:return None
    return sum(r['fixed_depth']/r['fixed_err'] for r in e)/math.sqrt(len(e))

def inspect(t,ev):
    x=base(t)
    prim,sec=[select(t,ev,k) for k in ('primary','secondary')]
    allprim=[r for r in ev[t,'primary'] if not r['partial']]
    allsec=[r for r in ev[t,'secondary'] if not r['partial']]
    x.update(local_timed=len(prim),local_secondary_timed=len(sec),
             local_snr=snr_fixed(allprim),local_secondary_snr=snr_fixed(allsec),
             period_from='primary',profile=x['source'])
    if t in redo:
        if t in small:
            assert len(prim)==1
            b=line(sec)
            x.update(T0=prim[0]['btjd'],P=b['P'],eP=b['eP'],eT0=prim[0]['time_error_min']/1440,
                     timing_pivot=0,timing_rms_min=None,period_from='secondary')
        else:x.update(line(prim))
        x.update(source='local+FFI' if t=='1340608' else 'local',good_events=len(prim),nsec=len({r['sector'] for r in prim}))
        if t in seeds or t in ('1340608','152086766','90640204','235043865','32445737','64925609','250297978'):
            x.update(profile='local',T14_h=np.median([r['width_h'] for r in prim]),
                     depth_ppt=np.median([r['depth_ppt'] for r in prim]))
            if t=='359321688':
                x['depth_ppt']=np.mean([r['fixed_depth'] for r in allprim])
    if t in ('191851104','43112423','2211590','91775881','44410350'):
        d,h={'191851104':(3.7,12),'43112423':(18,9),'2211590':(8.5,3),'91775881':(14.7,8.6),'44410350':(12,13)}[t]
        x.update(depth_ppt=d,T14_h=h,profile='review estimate')
    if t in seeds or t in ('1340608','235043865','406115330'):
        x['fold_snr']=x['local_snr'] if t!='301891357' else snr_fixed(prim)
        x['snr_source']='local'
    else:x['snr_source']=base(t)['source']
    alt=alternative(t)
    x['secondary_source']=base(t)['source']
    if alt:
        x.update(secondary_phase=alt['phase'],secondary_depth_ppt=alt['depth_ppt'],secondary_events=len(sec),
                 secondary_source='staged' if t in recover_staged else 'second-look')
    if t in suppress:
        x.update(secondary_phase=None,secondary_depth_ppt=None,secondary_events=None)
    elif t in new_secondary and sec:
        x.update(secondary_source='local',secondary_phase=np.median([((r['btjd']-x['T0'])/x['P'])%1 for r in sec]),
                 secondary_depth_ppt=np.median([r['depth_ppt'] for r in sec]),secondary_events=len(sec))
    elif x['secondary_phase'] is not None and x['secondary_events'] is None:
        x.update(secondary_events=len(sec))
    if t=='91775881': x.update(secondary_depth_ppt=4.3,secondary_phase=.4998)
    if t=='44410350': x.update(secondary_depth_ppt=10.5)
    if t=='239208882':x.update(secondary_phase=None,secondary_depth_ppt=None,secondary_events=None)
    if t in ('91775881','44410350','207737770','60676064','453043633'):
        if t=='60676064':x.update(secondary_depth_ppt=3.5)
        if t=='453043633':x.update(secondary_depth_ppt=1.75)
        x.update(secondary_source='review estimate')
        if t=='207737770':x.update(secondary_phase=.41,secondary_depth_ppt=6.2)
    if x['secondary_phase'] is None:
        x.update(secondary_source=None,local_secondary_snr=None,local_secondary_timed=None)
    return x

def circular(row,s,d):
    q=[float(row[k]) for k in ('period','eccentricity','arg_periastron','t_periastron')]
    q[2]=np.deg2rad(q[2]);q[3]+=936.875
    q0=[q[0],0,*q[2:]]
    return wrap(d+(conj(q,s)-conj(q0,s))/q[0])

def decision(t,x,g):
    tight=(abs(g['dP_sigma'])<3.5 and abs(g['dphi'])<=max(.03,3.5*g['sigma_phase']))
    wide=(abs(g['dP_sigma'])<5 and abs(g['dphi'])<=max(.04,4*g['sigma_phase']))
    note=notes.get(t,'')
    if t=='242908800':
        assert abs(circular(O[t],g['conjunction'],g['dphi']))<.01
        return 'confirmed',note
    if not wide:return 'hold',note or 'No satisfactory orbital tie.'
    if not tight:
        return 'probable',note+' Wider orbit cut only.'
    if t in small or t in ('43112423','191851104','359321688','2489019'):return 'probable',note
    if x['nsec']<2 or x['good_events']+(x['secondary_events'] or 0)<4:
        return 'probable',(note+' Fewer than four timed eclipses across two sectors.').strip()
    snr=x['fold_snr'] if x['fold_snr'] is not None else x['local_snr']
    if snr<20:
        return 'probable',(note+' Fold signal to noise below 20.').strip()
    if x['good_events']<4:note=(note+' Includes repeated or independently timed secondary minima in the event count.').strip()
    return 'confirmed',note or 'Repeated eclipse at the orbital period and conjunction.'


def build():
    ev=read_events()
    rows=[]
    for t,v in V.items():
        tier=v['verdict']; reason=notes.get(t,'')
        row=dict(tic=t,tier='hold',reason=reason or tier)
        if t not in targets:
            rows.append(row)
            continue
        x=inspect(t,ev)
        x['secondary_detected']=x['secondary_phase'] is not None
        x['secondary_fit']=dict(phase=x['secondary_phase'])
        g=orbit(O[t],x)
        tier,reason=decision(t,x,g)
        row.update(tier=tier,reason=reason,period_days=x['P'],epoch_btjd=x['T0'],period_err_days=x['eP'],depth_ppt=x['depth_ppt'],duration_h=x['T14_h'],
             primary_events=x['good_events'],sectors=x['nsec'],secondary_phase=x['secondary_phase'],secondary_depth_ppt=x['secondary_depth_ppt'],
             timing_rms_min=x['timing_rms_min'],source=x['source'],epoch_err_days=x['eT0'],secondary_events=x['secondary_events'],
             fold_snr=x['fold_snr'],**g,timing_pivot=x['timing_pivot'],period_from=x['period_from'],profile=x['profile'],
             local_timed=x['local_timed'],local_snr=x['local_snr'],local_secondary_timed=x['local_secondary_timed'],
             local_secondary_snr=x['local_secondary_snr'],snr_source=x['snr_source'],secondary_source=x['secondary_source'],circular_dphi=circular(O[t],g['conjunction'],g['dphi']))
        rows.append(row)
    for r in rows:r['verdict']=V[r['tic']]['verdict']
    return rows

if __name__=='__main__':
    import collections
    rows=build()
    write('timing.csv',rows)
    print(collections.Counter(r['tier'] for r in rows))
    for r in rows:
        if 'dphi' in r and (abs(r['dP_sigma'])>3.5 or abs(r['dphi'])>max(.03,3.5*r['sigma_phase']) or abs(r['z_phase'])>4 or abs(r['secondary_delta'] or 0)>max(.035,4*r['sigma_separation'])):
            print(r['tic'],r['tier'],r['source'],*(round(r[k] or 0,4) for k in ('dP_sigma','dphi','z_phase','secondary_phase','predicted_secondary','sigma_separation')))

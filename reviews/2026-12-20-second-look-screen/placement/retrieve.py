"""Reimage all covered events in the selected fields, preserving times and fits."""
from base import *
import numpy as np
from concurrent.futures import ThreadPoolExecutor,as_completed
import shutil
cache=Path(os.environ.get('PIX_CACHE',here/'scratch'))
cache.mkdir(exist_ok=True)
os.environ['PIX_CACHE']=str(cache)
sys.path.insert(0,str(stage/'timing'))
import qlp_clock
sys.path.insert(0,str(first/'placement'))
from pixels import E,QLP,DATA,do_sector
from wcsmeta import meta
survey=packed(second/'measurements.jsonl.gz')
fields=set("88846309 366443576 301891357 67300566 417644279 26173467 97987137 12036590 388089437 24856056 156878282 372102262 30684040 111014008 196556831 436569011 259151170 258976854 44410350".split())
overrides={
"301891357":(19.36197,1338.329,6.6,71,.35),
"67300566":(4.4234447,3288.4449,1.3,10,.85),
"156878282":(17.2804,3522.0934,4.8,63,.35),
"259151170":(17.32294,2894.70835,4,278,.45),
"258976854":(16.56927,2867.702,4,37,.95),
"372102262":(18.338348,3011.75576,23.5,6.2,.22),
"30684040":(3.077286,3148.14917,2.5,3.7,.95),
"44410350":(18.0385,3115.66,12,12,.35)}
secondary={'44410350':(.418,22,10),'30684040':(.5025,2.5,3.7),'372102262':(.394,23.5,1.73),
           '259151170':(.298,4,47.3),'301891357':(.372,6.5,9),'156878282':(.282,4.5,5)}
masks={"88846309":[(3217.6,3217.9)],"30684040":[(3856.5,3857.3),(3869.4,3870.4)]}
raw_read=E.read_table
def masked(p):
    h,h1,c=raw_read(p)
    for lo,hi in masks.get(Path(p).parent.name,[]):
        c['QUALITY'][(c['TIME']>=lo)&(c['TIME']<=hi)]=1
    return h,h1,c
E.read_table=masked

def clock(t):
    if t in overrides:vals=overrides[t]
    elif t in ('366443576','196556831','97987137','88846309','417644279'):
        vals=[survey[t][k] for k in ('P','T0','T14_h','depth_ppt','fin')]
    else:
        vals=[float(staged[t][k]) for k in ('period_days','epoch_btjd','duration_h','depth_ppt','fin')]
    return dict(zip(('P','T0','T14_h','depth_ppt','fin'),vals))

def sectors(t):
    rec=clock(t)
    defs={'primary':rec}
    if t in secondary:
        phase,dur,depth=secondary[t]
        defs['secondary']=dict(rec,T0=rec['T0']+phase*rec['P'],T14_h=dur,depth_ppt=depth)
    a={k:[] for k in defs}
    for p in sorted((QLP/t).glob('s*.fits')):
        s=int(p.stem[1:])
        h,h1,c=masked(p)
        ok=(c['QUALITY']==0)&np.isfinite(c['TIME'])&(c['SAP_FLUX']>0)
        if ok.sum()<50:continue
        m=dict(x=float(np.nanmedian(c['SAP_X'][ok])),y=float(np.nanmedian(c['SAP_Y'][ok])),
               ra=float(h['RA_OBJ']),dec=float(h['DEC_OBJ']),cam=int(h['CAMERA']),ccd=int(h['CCD']))
        if not (5<=round(m['x']-.5)<2131 and 5<=round(m['y']-.5)<2073):continue
        time=qlp_clock.correct(t,s,c['TIME'][ok],m['ra'],m['dec'])
        for kind,q in defs.items():
            cyc=np.rint((time-q['T0'])/q['P']).astype(int)
            dt=time-q['T0']-q['P']*cyc
            centers=np.unique(cyc[np.abs(dt)<max(q['T14_h']/96,.012)])
            if not len(centers):continue
            rr=dict(q,meta={str(s):m},events=[dict(sector=s,n=int(n),good=True) for n in centers])
            z=do_sector(t,rr,s)
            a[kind].append(z)
    return dict(tic=t,clocks=defs,stacks=a)

if __name__=='__main__':
    chosen=sys.argv[1:] or sorted(fields)
    staged={r['tic']:r for r in read(cache/'staged.csv')} if (cache/'staged.csv').exists() else {r['tic']:r for r in read(here/'staged.csv')}
    with ThreadPoolExecutor(4) as ex:
        jobs={ex.submit(sectors,t):t for t in chosen}
        for j in as_completed(jobs):
            t=jobs[j]
            try:
                o=j.result()
                (cache/(t+'.json')).write_text(json.dumps(o,allow_nan=False))
                print(t,[(s['sector'],round(s.get('diff_peak_snr',0),1)) for s in o['stacks']['primary']],flush=True)
            except Exception as e:print("error",t,repr(e),flush=True)

"""Pick, per star, the standard or the wave-removed measurement; write /home/user/data/final/<tic>.json links."""
import sys, json, os, glob, math, collections, csv
sys.path.insert(0,'/home/user/work')
import numpy as np
D='/home/user/data'
def load(d,t):
    p=f'{D}/{d}/{t}.json'
    return json.load(open(p)) if os.path.exists(p) else None
def crit(r):
    if r is None or r['status']!='ok': return None
    g=r['gaia']; T14=r['T14_h']/24; c={}
    c['events']=r['good_events']>=3
    c['sectors']=len(r['sectors_with_eclipse'])>=2
    c['snr']=r['depth_snr']>=12
    c['shape']=T14/r['P']<=0.15
    c['timing']=r['timing_rms_min']<=max(15.0,0.15*T14*1440)
    c['tieP']=abs(g.get('dP_sigma',99))<=5
    dph=min(abs(g.get('dphi_A',9)),abs(g.get('dphi_B',9)))
    c['tiePhase']=dph<=max(0.04,4*g.get('sig_est',0))
    oe=r['odd_even']['sigma']; c['oe']=(oe is None) or abs(oe)<=4
    return c
def choose(t):
    a=load('res',t); b=load('res_pw',t)
    ca=crit(a); cb=crit(b)
    if cb is None: return 'std',a,ca
    h=b.get('harm_amp_ppt') or [0,0,0]; wave=math.hypot(h[0],h[1])
    b['wave_ppt']=wave
    if ca is None: return 'pw',b,cb
    fa=[k for k,v in ca.items() if not v]; fb=[k for k,v in cb.items() if not v]
    if wave>=0.25*b['depth_ppt'] or wave>=3.0 or (fa and not fb): return 'pw',b,cb
    a['wave_ppt']=wave
    return 'std',a,ca
if __name__=='__main__':
    tics=[os.path.basename(p)[:-5] for p in glob.glob(f'{D}/res/*.json')]
    cnt=collections.Counter(); out={}
    for t in tics:
        m,r,c=choose(t)
        cl='noeph' if c is None else ('A' if all(c.values()) else 'B:'+','.join(k for k,v in c.items() if not v))
        out[t]=dict(mode=m,cls=cl)
        cnt[(m,'A' if cl=='A' else ('noeph' if cl=='noeph' else 'B'))]+=1
    print(cnt)
    old=json.load(open(f'{D}/cls.json'))
    tr=collections.Counter((('A' if old[t]=='A' else ('noeph' if old[t]=='noeph' else 'B')),('A' if out[t]['cls']=='A' else ('noeph' if out[t]['cls']=='noeph' else 'B')),out[t]['mode']) for t in tics)
    for k,v in sorted(tr.items()): print(k,v)
    json.dump(out,open(f'{D}/choice.json','w'))

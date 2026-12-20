import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
from raw import show
for tc in (3604.4327,3402.7939,3565.1288,2832.07): show('324806391',tc,0.5,w=1/24.,note='dip')
show('446738470',4052.5567,0.4,w=1/24.,note='s99 dip')
for tc in (1388.9064,1393.2768,1401.8885): show('24885219',tc,0.7,w=2/24.,note='s3 dip')
# heartbeat checks: fold with per-segment cubic baseline fitted outside +-wide mask
import csv
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
for tic,halfmask in (('319238051',1.3),('446738470',1.0)):
    j=json.load(open('/home/user/work/out/json/%s.json'%tic));P=j['P'];T0=j['T0']
    t,f,s,g=load(Q[tic]['batch'],tic);seg=s*100+g
    y=np.full(len(t),np.nan)
    for k in np.unique(seg):
        i=np.where(seg==k)[0];x=t[i]-t[i].mean();m=np.abs(wrap((t[i]-T0)/P))*P>halfmask
        if m.sum()<50: continue
        deg=min(6,max(2,int(np.ptp(t[i])/2.5)))
        cf=np.polyfit(x[m],f[i][m],deg);y[i]=f[i]/np.polyval(cf,x)-1
    ok=np.isfinite(y)
    c,m_,n=fold(t[ok],y[ok],P,T0,nb=50,lo=-0.5,hi=0.5)
    print(tic,'fold (poly baseline, +-%.1f d masked) phase:ppt'%halfmask,' '.join(f'{a:+.2f}:{b*1e3:.1f}' for a,b in zip(c,m_)))
    for sec in np.unique(s):
        i=ok&(s==sec);c,m_,n=fold(t[i],y[i],P,T0,nb=24,lo=-0.24,hi=0.24)
        print('   s%d'%sec,' '.join(f'{b*1e3:.1f}' for b in m_))
    o=O[tic];print('   e',o['eccentricity'],'omega',o['arg_periastron'])

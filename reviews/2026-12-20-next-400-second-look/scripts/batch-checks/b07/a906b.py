import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b07')
from lib import *
tic='90640204'
t,f,s,g=load(tic); seg=s*100+g
P=17.3549143; T0=4067.60076
ph=wrap((t-T0)/P)
inecl=(np.abs(ph)*P<0.50)|(np.abs(wrap(ph-0.4575))*P<0.50)
y=f/runmed(t,f,seg,2.5,inecl)-1
# refine contaminant period globally on oot data
m=~inecl
best=None
for Pc in np.arange(0.56720,0.56755,0.000002):
    # allow per-sector amplitude: fit separately? use s38+s65 only where strong
    mm=m&((s==38)|(s==65))
    c,mod=lsq_sin(t[mm],y[mm],[k/Pc for k in range(1,7)]); chi=((y[mm]-mod)**2).sum()
    if best is None or chi<best[0]: best=(chi,Pc)
Pc=best[1]; print('contaminant P=%.6f'%Pc)
yc=y.copy()
for s_ in np.unique(s):
    mm=(s==s_)
    c,mod=lsq_sin(t[mm&m],y[mm&m],[k/Pc for k in range(1,9)])
    cols=[np.ones(mm.sum())]
    for k in range(1,9): cols+=[np.cos(2*np.pi*k/Pc*t[mm]),np.sin(2*np.pi*k/Pc*t[mm])]
    yc[mm]=y[mm]-np.vstack(cols).T@c+c[0]
    print(' s%d oot sig before %.2f after %.2f ppt'%(s_,mad(y[mm&m])*1e3,mad(yc[mm&m])*1e3))
# event-by-event: print each primary's profile in 1.5h bins
n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
def show(yv,label,phase0,halfw=0.75,nb=24):
    for n in range(n0,n1+1):
        tn=T0+(n+phase0)*P
        mm=np.abs(t-tn)<halfw
        if mm.sum()<30: continue
        prof,c=binfold(t[mm]-tn,yv[mm]*1e3,nb,-halfw,halfw)
        print(' %s n=%4d s%d tn=%.3f:'%(label,n,np.bincount(s[mm]).argmax(),tn),pr(prof,'%.0f'))
print('PRIMARY raw (bins of 1.5 h, +-18h)'); show(y,'raw',0)
print('PRIMARY cleaned'); show(yc,'cln',0)
print('SECONDARY cleaned'); show(yc,'sec',0.4575)
np.save('/home/user/work/agent_out/b07/906_yc.npy',yc)
# template from s99-s102 primaries (clean sectors)
late=s>=99
tx,ty=template(t[late],yc[late],P,T0,0.6,nb=72)
print('template (late sectors) hours:ppt',' '.join('%.1f:%.1f'%(a*24,b*1e3) for a,b in zip(tx[::3],ty[::3])))
ty=ty-np.median(ty[np.abs(tx)>0.45]); 
for lab,yv in (('raw',y),('cln',yc)):
    print(lab)
    res=[]
    for n in range(n0,n1+1):
        tn=T0+n*P
        mm=np.abs(t-tn)<0.9
        inn=(np.abs(t-tn)<0.3).sum()
        if mm.sum()<40 or inn<50: continue
        r=time_event(t,yv,tn,tx,ty,0.9,0.05,order=1)
        # ingress/egress coverage
        cov_in=((t-tn>-0.40)&(t-tn<-0.20)).sum(); cov_eg=((t-tn>0.20)&(t-tn<0.40)).sum()
        print('  n=%4d s%d dt=%+7.2f min +-%.2f amp=%.3f rms=%.2f ppt  (ingress pts %d egress pts %d)'%(n,np.bincount(s[mm]).argmax(),r['dt']*1440,(r['et'] or np.nan)*1440,r['amp'],r.get('rms',np.nan)*1e3,cov_in,cov_eg))

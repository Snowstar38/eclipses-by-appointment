import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic='68156849'
t,f,s,g=load(tic); seg=s*100+g
P=5.0537357; T0=2903.68331
ph=wrap((t-T0)/P)
mask=(np.abs(ph)<0.035)|(np.abs(wrap(ph-0.5))<0.035)
y=f/runmed(t,f,seg,0.75,mask)-1
sig=mad(y[~mask]); print('sig ppt',sig*1e3, 'cadence by sector',{int(sec):round(np.median(np.diff(t[s==sec]))*1440,1) for sec in np.unique(s)})
# build template from all primaries / secondaries (fine fold), then fit shift per event
def template(off):
    x=wrap((t-T0)/P-off)*P*24
    m=np.abs(x)<5
    edges=np.linspace(-5,5,101); cen=0.5*(edges[1:]+edges[:-1])
    idx=np.digitize(x[m],edges)-1
    prof=np.array([np.median(y[m][idx==k]) if (idx==k).sum()>1 else np.nan for k in range(100)])
    good=np.isfinite(prof)
    return cen[good],prof[good]
res={}
for kind,off in (('prim',0.0),('sec',0.5)):
    cen,prof=template(off)
    n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
    out=[]
    for n in range(n0,n1+1):
        tc0=T0+(n+off)*P
        m=np.abs(t-tc0)<4.5/24
        x=(t[m]-tc0)*24
        if m.sum()<20 or (np.abs(x)<2.6).sum()<0.8*5.2*60/10*0.9: continue
        # need both ingress and egress
        if (x<-1).sum()<8 or (x>1).sum()<8: continue
        yy=y[m]
        grid=np.arange(-12,12.01,0.1)/60  # hours
        chis=[]
        for dt in grid:
            mod=np.interp(x-dt,cen,prof,left=0,right=0)
            M=np.vstack([np.ones_like(x),x,mod]).T
            c,*_=np.linalg.lstsq(M,yy,rcond=None)
            chis.append(((yy-M@c)**2).sum())
        chis=np.array(chis); j=int(np.argmin(chis))
        s2=max(chis[j]/(len(x)-4),sig**2)
        a,b,c_=chis[j-1],chis[j],chis[j+1]; den=a-2*b+c_
        dt=grid[j]-0.5*(c_-a)/den*(grid[1]-grid[0]); et=math.sqrt(2*s2/(den/(grid[1]-grid[0])**2))
        out.append((n,int(np.bincount(s[m]).argmax()),dt*60,et*60,math.sqrt(chis[j]/(len(x)-4))*1e3))
    res[kind]=out
    print(kind)
    for o in out: print(f'   n={o[0]:5d} s{o[1]} O-C {o[2]:6.2f}+-{o[3]:.2f} min  rms {o[4]:.2f} ppt')
    for sec in np.unique(s):
        v=[(o[2],o[3]) for o in out if o[1]==sec]
        if v:
            w=np.array([1/e**2 for _,e in v]); mu=(w*np.array([a for a,_ in v])).sum()/w.sum()
            print(f'   s{sec}: mean O-C {mu:6.2f}+-{1/math.sqrt(w.sum()):.2f} min  (n={len(v)}) scatter {np.std([a for a,_ in v]):.2f}')

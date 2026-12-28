"""eclipse clock by sector: each half sector's phase against the star's own folded light; then line + k * Gaia's delay"""
import os;os.environ['OMP_NUM_THREADS']='1'
from types import SimpleNamespace as SN
import sys,numpy as np,pandas as pd,coh,bls
from concurrent.futures import ProcessPoolExecutor
from orbit import delay
W=bls.W
def basis(x,H): h=np.arange(1,H+1);a=2*np.pi*x[:,None]*h;return np.concatenate([np.cos(a),np.sin(a)],1)
def times(t,r,s,P,T0,D,k,H,smooth=True):
    """template on times corrected by k D; then a shift and size for each half sector: rows of (t, shift d, err d, size)"""
    tt=t-k*D;x=(tt-T0)/P;B=basis(x,H);w=1/np.array([np.var(r[s==u]) for u in s]) if 0 else None
    sd=pd.Series(r).groupby(s).transform(lambda v:1.4826*np.median(np.abs(v-np.median(v)))).values
    A=B/sd[:,None];c=np.linalg.solve(A.T@A+1e-3*np.eye(2*H)*len(t)/np.median(sd)**2*0+1e-9*np.eye(2*H),A.T@(r/sd));O=[]
    for u in np.unique(s):
        m=s==u;tm=t[m];br=np.argmax(np.diff(tm));cut=[m.copy()]
        q=np.flatnonzero(m);halves=[q[:br+1],q[br+1:]] if len(q)>300 and P<6 else [q]
        for h in halves:
            if len(h)<80: continue
            g=np.arange(-.12,.1201,.004);y=r[h]-r[h].mean();best=[];Bh=None;xx=x[h];hh=np.arange(1,H+1);C=np.cos(2*np.pi*xx[:,None]*hh);S=np.sin(2*np.pi*xx[:,None]*hh)
            for d in g:   # shift later by d (phase)
                ca,sa=np.cos(2*np.pi*hh*d),np.sin(2*np.pi*hh*d);f=(C*ca+S*sa)@c[:H]+(S*ca-C*sa)@c[H:];f=f-f.mean();b=(f@y)/(f@f);best.append((((y-b*f)**2).sum(),b))
            z=np.array([v[0] for v in best]);j=int(z.argmin())
            if j in(0,len(g)-1) or best[j][1]<.15: continue
            cf=np.polyfit(g[j-1:j+2],z[j-1:j+2],2);d0=-cf[1]/2/cf[0];s2=z[j]/len(h)
            # correlated noise: variance of 3-h means against white
            ca,sa=np.cos(2*np.pi*hh*d0),np.sin(2*np.pi*hh*d0);f=(C*ca+S*sa)@c[:H]+(S*ca-C*sa)@c[H:];e=y-best[j][1]*(f-f.mean());n=len(e)//6*6;rn=max(1.,6*np.var(e[:n].reshape(-1,6).mean(1))/np.var(e))
            O.append((u,t[h].mean(),d0*P,np.sqrt(s2*rn/cf[0])*P,best[j][1]))
    return np.array(O),c
def line(O,D,ks=None):
    """weighted fit a + b t (+ k D), errors with a floor of 0.5 min and a jitter that makes chi2/dof <= 1 for the full model"""
    t,y,e=O[:,1],O[:,2],np.hypot(O[:,3],.5/1440);t0=t.mean();X=np.c_[np.ones(len(t)),(t-t0)/1000,D]
    def f(X,j): w=1/np.sqrt(e**2+j**2);c,*_=np.linalg.lstsq(X*w[:,None],y*w,rcond=None);r=(y-X@c);return c,((r*w)**2).sum(),np.linalg.pinv((X*w[:,None]).T@(X*w[:,None]))
    j=0
    if len(t)>3:
        for j in np.r_[0,np.geomspace(1e-5,.05,60)]:
            if f(X,j)[1]<=len(t)-3: break
    c,q,V=f(X,j);c0,q0,_=f(X[:,:2],j);return dict(n=len(t),k=c[2],ek=np.sqrt(V[2,2]),chi=q,chi0=q0,jit=j*1440,b=c[1]/1000,a=c[0]-c[1]*t0/1000,raw=f(X,0)[1],raw0=f(X[:,:2],0)[1])
def star(a,full=False):
    q,c,r=a
    try:
        L=coh.light(q,c.source_id);t,l,y,s=coh.joined(L);l=np.clip(l,-12*np.std(l[np.abs(y)<3]),None) if 0 else l;P=c.P;T0=c.T0+np.round((t.mean()-c.T0)/P)*P;H=int(np.clip(1.6*P/max(c.w_d,.05),4,24));D=delay(t,r);k=0.;res=None
        for it in range(5):
            O,_=times(t,l,s,P,T0,D,k,H)
            if len(O)<4: return dict(source_id=c.source_id,n=len(O))
            Dm=delay(O[:,1],r);O2=O.copy();O2[:,2]+=k*Dm;f=line(O2,Dm)
            # move the ephemeris; take up k only if it matters
            P=P*(1+f['b']) ;T0=T0+f['a']+f['b']*T0
            k=np.clip(f['k'],-5,5) if it>0 and f['chi0']-f['chi']>6 else 0.
        O2[:,2]=O2[:,2];base=line(O2,Dm);o=dict(source_id=c.source_id,P=P,T0=T0,H=H,amp=1440*np.ptp(delay(np.linspace(0,r.period,300),r))/2,**{x:base[x] for x in('n','k','ek','chi','chi0','jit','raw','raw0')},med_err=1440*np.median(O[:,3]))
        ctl=[]
        for sh in(.15,.3,.45,.6,.75,.9): g=line(O2,delay(O2[:,1],r,sh));ctl.append(g['raw0']-g['raw'])
        o['ctl']=max(ctl);o['size_sd']=np.std(O[:,4]);o['span']=np.ptp(O[:,1])/r.period
        return (o,O2,Dm) if full else o
    except Exception as e: return dict(source_id=c.source_id,err=repr(e)[:90])
def table(): return pd.read_pickle(W+'sample.pkl').drop_duplicates('source_id').set_index('source_id')
if __name__=='__main__':
    c=pd.concat([pd.read_csv(f) for f in sys.argv[2:]]).drop_duplicates('source_id');I=coh.index();s=table()
    with ProcessPoolExecutor(4) as p: o=pd.DataFrame(list(p.map(star,[(I[int(x.source_id)],SN(**x._asdict()),SN(**s.loc[x.source_id].to_dict())) for x in c.itertuples(index=False)],chunksize=4)))
    o.to_csv(sys.argv[1],index=False);print(len(o))

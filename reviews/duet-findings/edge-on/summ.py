"""per star: clean events, refined period, scatter"""
import os,pandas as pd,numpy as np
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'))
def lin(c,N,e):
    A=np.c_[np.ones(len(N)),N];w=1/e;p,*_=np.linalg.lstsq(A*w[:,None],c*w,rcond=None);C=np.linalg.inv((A*w[:,None]).T@(A*w[:,None]));return p,np.sqrt(np.diag(C)),c-A@p
def summarise(e,s):
    e=e.copy();e['sn']=np.sqrt(e.dchi.clip(0));e['ok']=(e.sn>5)&(e.d>3*e.sg)&(e.nin>=3)&(e.nl>3)&(e.nr>3)&(e.d>0)&(e.ec<.2)
    R=[]
    for (t,k),g in e.groupby(['tic','kind']):
        a=g[g.ok];r=dict(tic=t,kind=k,cov=len(g[(g.nl>3)&(g.nr>3)]),ok=len(a),nsec=a.sector.nunique(),ncyc=a.N.nunique())
        if len(a):
            md,mT=np.median(a.d),np.median(a['T']);b=a[(abs(a.d/md-1)<.5)&(abs(np.log(a['T']/mT))<.6)];r.update(d=np.median(b.d) if len(b) else md,T=np.median(b['T'])*24 if len(b) else mT*24,same=len(b),same_cyc=b.N.nunique(),ds=np.std(b.d)/md if len(b)>1 else np.nan)
            if b.N.nunique()>1:
                p,ep,res=lin(b.c.values,b.N.values.astype(float),np.hypot(b.ec.values,.003));rm=1.48*np.median(abs(res-np.median(res)));r.update(t0=p[0],Pe=p[1],ePe=ep[1],rms=res.std()*1440,mad=rm*1440)
        R.append(r)
    r=pd.DataFrame(R);A=r[r.kind=='A'].set_index('tic').drop(columns='kind');B=r[r.kind=='B'].set_index('tic').drop(columns='kind').add_prefix('B_');return s.join(A,how='inner').join(B)
if __name__=='__main__':
    e=pd.read_parquet(W+'events.parquet');s=pd.read_parquet(W+'best.parquet').drop(columns=['T','d'],errors='ignore');x=summarise(e,s);x.to_parquet(W+'summ.parquet')

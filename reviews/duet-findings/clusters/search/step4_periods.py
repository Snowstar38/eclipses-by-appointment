"""Step 4. Stars whose dips outnumber their bumps, and a period for each from the dips' times: the one whose every covered epoch dips.  Run: python3 step4_periods.py  (writes periods.csv in ~/.cache/duet-clusters)"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import pickle,numpy as np,pandas as pd,sys
from multiprocessing import Pool
def norm(L,E):
    # events re-measured on each light curve; blends share times
    return E
def period(a):
    tic,E,L=a
    t=np.concatenate([x[1] for x in L]);y=np.concatenate([x[2] for x in L]).astype(float);sd=np.concatenate([np.full(len(x[1]),x[3]) for x in L]);o=np.argsort(t);t,y,sd=t[o],y[o],np.maximum(sd[o],3e-4)
    ev=np.array([(x[1],x[2],x[3]/48.,x[2]/max(x[4],3e-4)) for x in E]);ev=ev[ev[:,1]>.33*np.percentile(ev[:,1],90)]
    if len(ev)<2: return None
    big=ev[np.argsort(-ev[:,3])][:14];T0=big[0,0];w=np.median(ev[:,2]);cand=set()
    for i in range(len(big)):
        for j in range(i):
            d=abs(big[i,0]-big[j,0])
            if d<.3: continue
            for n in range(1,int(min(d/.35,400))+1):
                if d/n<60: cand.add(round(d/n,5))
    C=np.array(sorted(cand));dep=np.median(ev[:,1]);dt=ev[:,0][:,None]
    # quick score: events explained
    tol=max(.03,.35*w);q=np.zeros(len(C))
    for i0 in range(0,len(C),4000):
        c=C[i0:i0+4000][None,:];p=np.abs(((dt-T0)/c+.5)%1-.5)*c;q[i0:i0+4000]=(p<tol).mean(0)
    best=[]
    for P in C[np.argsort(-q,kind='stable')][:500]:
        x=((t-T0)/P+.5)%1-.5;k=np.abs(x)*P<.25*w;n=np.round((t[k]-T0)/P)
        if k.sum()<4: continue
        u,j=np.unique(n,return_inverse=True);m=np.bincount(j,y[k])/np.bincount(j);hit=(m<-.35*dep).mean();out=(np.abs(x)*P>.75*w);ex=np.abs(((ev[:,0]-T0)/P+.5)%1-.5)*P<tol
        best.append((hit*ex.mean()+.02*np.log(P)*(hit>.9),P,hit,ex.mean(),len(u),(m<-.35*dep).sum(),m[m<-.35*dep].std() if (m<-.35*dep).sum()>1 else 0,-np.median(m)))
    if not best: return None
    b=max(best);P=b[1]
    # refine on event times
    n=np.round((ev[:,0]-T0)/P);ok=np.abs(ev[:,0]-T0-n*P)<tol
    for _ in range(3):
        if ok.sum()>=2 and np.ptp(n[ok])>0: P,T0=np.polyfit(n[ok],ev[ok,0],1)
        n=np.round((ev[:,0]-T0)/P);ok=np.abs(ev[:,0]-T0-n*P)<tol
    x=(((t-T0)/P)%1);k=np.abs((x+.5)%1-.5)*P<.25*w;d1=-np.median(y[k]) if k.any() else np.nan;s1=0
    # other eclipse
    z=(0,np.nan,0)
    for ph in np.arange(.08,.921,min(.01,.3*w/P)):
        k=np.abs((x-ph+.5)%1-.5)*P<.3*w
        if k.sum()>5:
            m=np.median(y[k]);s=-m/(np.median(sd[k])*1.25/np.sqrt(k.sum()))
            if s>z[0]: z=(s,ph,-m)
    # odd / even
    c=np.round((t-T0)/P);k=np.abs(((t-T0)/P+.5)%1-.5)*P<.2*w;oe=[-np.median(y[k&(c%2==r)]) if (k&(c%2==r)).sum()>1 else np.nan for r in (0,1)]
    return tic,P,T0,b[2],b[3],b[4],b[5],1e3*d1,24*w,z[1],1e3*z[2],z[0],1e3*oe[0],1e3*oe[1],len(ev)
if __name__=='__main__':
    m=pd.read_csv(K+'/sel-tic.csv').drop_duplicates('tic').set_index('tic');cat=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),usecols=['tic','row_id']).set_index('tic').row_id.to_dict()
    R=[]
    f=open(K+'/ev_0.pkl','rb')
    while True:
        try: tic,ns,E,L=pickle.load(f)
        except EOFError: break
        if not E: continue
        B=0
        for s,t,y,sd in L:
            q=y>max(4.5*sd,.0012);i=np.flatnonzero(q[:-2]&q[1:-1]&q[2:]);B+=len(i) and (np.diff(i)>3).sum()+1
        e=np.array([x[2] for x in E]);w=np.array([x[3] for x in E]);z=e/np.array([x[4] for x in E]);R.append((tic,cat.get(tic,''),ns,len(E),int(B),np.median(e)*1e3,np.median(w)/2,np.median(z)))
    d=pd.DataFrame(R,columns='tic row nsec ndip nbump depth_ppt dur_h z'.split());d.to_csv(K+'/ana.csv',index=False);d=d[(d.ndip>=2)&(d.nbump<=.4*d.ndip)&(d.z>5)];d.to_csv(K+'/keep.csv',index=False)
    k=set(pd.read_csv(K+'/keep.csv').tic);J=[];f=open(K+'/ev_0.pkl','rb')
    while True:
        try: tic,ns,E,L=pickle.load(f)
        except EOFError: break
        if tic in k: J.append((tic,E,L))
    with Pool(4) as p: R=[r for r in p.imap_unordered(period,J,chunksize=4) if r]
    pd.DataFrame(R,columns='tic P T0 hit explained ncov nhit depth dur_h sec_phase sec_depth sec_snr even odd nev'.split()).to_csv(K+'/per.csv',index=False);print(len(J),len(R))


"""every good dip of a star: do they sit at one or two phases of Gaia's period, or keep a clock of their own?"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import pandas as pd,numpy as np,search as S
W=S.W;b=pd.read_parquet(W+'best.parquet');T=S.table().set_index('tic').sP;x=pd.read_parquet(W+'summ.parquet');
e=pd.read_parquet(W+'events.parquet');e['sn']=np.sqrt(e.dchi.clip(0));e=e[(e.sn>7)&(e.d>3.5*e.sg)&(e.nin>=3)&(e.nl>3)&(e.nr>3)&(e.d>0)&(e.ec<.1)];m=e.tic.map(e.groupby('tic').d.median());
ok=x[(x.same_cyc>=2)].index;e=e[e.tic.isin(ok)];
o=pd.read_parquet(W+'ones_good.parquet');q=pd.read_parquet(W+'extras.parquet');q=q[q.good&(q.asy<.15)]
A=pd.concat([e.assign(src='own'),o[~o.tic.isin(ok)].assign(src='one'),q.assign(src='extra')])[['tic','sector','c','d','T','ec','sn','src','cx','cy']]
R=[];K=[]
for t,g in A[A.tic.map(b.period)>5].groupby('tic'):
    g=g.sort_values('sn',ascending=False);kp=[]
    for r in g.itertuples():
        if all(abs(r.c-k.c)>max(.3,.6*r.T) for k in kp): kp.append(r)
    k=pd.DataFrame(kp[:24]).sort_values('c');P=b.period[t];sP=max(T[t],1e-3);c=k.c.values;n=len(c);best=None;own=x.Pe.get(t,np.nan) if x.same_cyc.get(t,0)>=2 else np.nan
    if n>=2:
        span=c[-1]-c[0];tol=max(.35*np.median(k['T']),.06);dP=min(max(tol/3/(span/P+1),1e-5),sP);G=P+np.arange(-int(5*sP/dP)-1,int(5*sP/dP)+2)*dP
        if len(G)>1500: G=np.linspace(P-5*sP,P+5*sP,1500)
        if own==own: G=own+np.arange(-6,7)*tol/4/(span/P+1)
        for p in G:
            ph=(c%p);S_=[]
            left=np.ones(n,bool);grp=[]
            for _ in range(2):
                if not left.any(): break
                D=abs((ph[:,None]-ph[None]+p/2)%p-p/2)<tol;w=(D&left).sum(1)*left;j=w.argmax();h=D[j]&left;grp.append(h);left&=~h
            N=left.sum();s=[np.std((ph[h]-ph[h][0]+p/2)%p) for h in grp];key=(N,abs(len(grp)-0),sum(s))
            if best is None or key<best[0]: best=(key,p,grp,left.copy())
        k['ph']=0
        for i,h in enumerate(best[2]): k.loc[k.index[h],'ph']=i+1
        a=[int(h.sum()) for h in best[2]]+[0];R.append(dict(tic=t,n=n,nA=a[0],nB=a[1] if len(a)>1 else 0,left=best[0][0],Pbest=best[1],depA=k.d[k.ph==1].median(),depB=k.d[k.ph==2].median()))
    else: k['ph']=1;R.append(dict(tic=t,n=1,nA=1,nB=0,left=0,Pbest=np.nan,depA=k.d.iloc[0],depB=np.nan))
    K.append(k)
r=pd.DataFrame(R).set_index('tic');k=pd.concat(K);k.to_parquet(W+'dips.parquet');r=r.join(b[['source_id','solution_type','period','eccentricity','dur','pe','eP','g','R1','m1','m2_dark','ra','dec','Tmag']]);r.to_parquet(W+'class.parquet')
u=r[r.eP.isna()];print(len(u),'uncatalogued with dips');print('repeat at P (nA>=2 or nB>=2), nothing left',((u.nA>=2)&(u.left==0)).sum(),'| A and B once each',((u.nA==1)&(u.nB==1)&(u.left==0)).sum(),'| single',(u.n==1).sum(),'| with leftovers',(u.left>0).sum())

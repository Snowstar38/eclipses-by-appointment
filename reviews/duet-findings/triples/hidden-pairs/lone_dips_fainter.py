"""Lone dips of 2-20 h in the light the hidden pairs R7661 on leave once their own eclipses are out, for passages across a third star; dates on which many stars of a sector dip together are dropped.
python3 lone_dips_fainter.py    -> lone-dips-fainter.csv   (after second_clocks_fainter.py; 1 min on four cores)"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import second_clocks_fainter as X,numpy as np,pandas as pd
SC=X.SC
def dips(a):
    tic,D=a;r=SC.resid(tic,D)
    if r is None: return []
    out=[]
    for s in np.unique(r[0]):
        k=r[0]==s;t,g,e=r[1][k],r[2][k],r[3][k][0];n=len(t);S=pd.Series(g);sg=max(e,1.48*np.median(abs(g-np.median(g))));best=[]
        for w in(2,4,8,16):                                    # hours
            h=w/48;c=np.r_[0,np.cumsum(g)];a=np.searchsorted(t,t-h/1);b=np.searchsorted(t,t+h/1);m=(c[b]-c[a])/np.maximum(b-a,1);
            for i in np.flatnonzero((b-a>=max(3,.55*2*w))&(m<-4.5*sg/np.sqrt(np.maximum(b-a,1)/2))&(m<-.006)): best.append((m[i]*np.sqrt(b[i]-a[i])/sg,t[i],w,-m[i]))
        best.sort()
        U=[]
        for z in best:
            if all(abs(z[1]-u[1])>.6 for u in U): U.append(z)
        for sn,x,w,d in U:
            o=(abs(t-x)>w/48+.1)&(abs(t-x)<w/48+.8);side=[((t<x)&o).sum(),((t>x)&o).sum()]
            if min(side)<8: continue
            sd=np.median(abs(g[o]-np.median(g[o])))*1.48;base=np.median(g[o]);lr=abs(np.median(g[o&(t<x)])-np.median(g[o&(t>x)]))
            if d+base>4*lr and d+base>2.2*sd: out.append((tic,int(s),round(x,3),w,round(d+base,4),round(-sn,1),len(U)))
    return out
if __name__=='__main__':
    R=[];N={}
    for i in range(X.NP):
        D={k:v for k,v in X.light(i).items() if k in SC.d.index}
        for t,v in D.items():
            for s in v: N[s]=N.get(s,0)+1
        with X.ProcessPoolExecutor(4) as p: R+=[y for x in p.map(dips,list(D.items()),chunksize=16) for y in x]
    r=pd.DataFrame(R,columns='tic sector btjd hours depth sn dips_in_sector'.split());r['crowd']=[((r.sector==a.sector)&(abs(r.btjd-a.btjd)<.35)).sum()-1 for a in r.itertuples()];r['of']=r.sector.map(N)
    r=r[(r.crowd<=np.maximum(1,.015*r.of))];q=SC.d;r.insert(0,'row',q.review_id.reindex(r.tic).values);r['pair']=q.period_days.reindex(r.tic).round(4).values;r['gaia_period']=q.dr4_period_days.reindex(r.tic).round(1).values
    n=r.groupby('tic').btjd.transform('size');r['dips']=n;r.sort_values('sn',ascending=False).to_csv(X.B+'lone-dips-fainter.csv',index=False);print(len(r),r.tic.nunique(),(n<=4).sum())

"""K2's eclipses against TESS's: does a straight clock fitted to TESS (2018-2025) alone foretell 2014-2018, does one line fit both, and have depth or length changed?
Run from the repository root:  python3 reviews/duet-findings/k2/oc.py > reviews/duet-findings/k2/oc-output.txt   (writes oc.csv, from events.csv)"""
import os,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__));d=pd.read_csv(D+'/events.csv');d=d[(d.depth>0)&d.err_min.notna()];C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id')
def groups(g):                                # sector or campaign means against the row's own line
    o=[]
    for s,q in g.groupby('seg'):
        m=q.depth.median();q=q[(q.depth>.6*m)&(q.depth<1.5*m)&(q.err_min<4*q.err_min.median())]
        if not len(q): continue
        w=1/np.hypot(q.err_min,.15*q.err_min.median())**2;c=np.median(q.oc);r=q.oc-c;k=np.abs(r)<=max(5*1.4826*np.median(np.abs(r)),4*q.err_min.median(),.5);q,w=q[k],w[k];mu=(w*q.oc).sum()/w.sum();e=w.sum()**-.5
        if len(q)>1: e*=max(1,np.sqrt((w*(q.oc-mu)**2).sum()/(len(q)-1)))
        o.append((s,(w*q.N).sum()/w.sum(),(w*q.btjd).sum()/w.sum(),mu,np.hypot(e,.15 if s[0]=='c' else .25),len(q),q.depth.median()))
    return o
O=[]
for r,g in d.groupby('row_id'):
    P,T0=g.P0.iloc[0],g['T0'].iloc[0];S={}
    for k,q in g.groupby('kind'):
        e=q[q.set=='tess'];
        if not len(e): continue
        q=q.copy();q['N']=q.n;c=((e.btjd-T0)/P-e.n).median();q['oc']=(q.btjd-T0-(q.n+c)*P)*1440;S[k]=groups(q)
    for k,G in S.items():
        a=np.array([(n,m,e) for s,n,t,m,e,c,dp in G if s[0]=='s']);b=[x for x in G if x[0][0]=='c']
        if len(a)<2 or not b or np.ptp(a[:,0])*P<25: O.append(dict(row_id=r,kind=k,P0=P,tess=len(a),k2=len(b)));continue
        def fit(a):
            A=np.c_[np.ones(len(a)),a[:,0]-a[:,0].mean()]/a[:,2:];V=np.linalg.inv(A.T@A);p=V@A.T@(a[:,1]/a[:,2]);return p,V,(((a[:,1]-p[0]-p[1]*(a[:,0]-a[:,0].mean()))/a[:,2])**2).sum()
        p,V,c=fit(a);f=max(1,np.sqrt(c/max(len(a)-2,1)));x=np.array([(n,m,e) for s,n,t,m,e,q,dp in b]);u=x[:,0].mean()-a[:,0].mean();off=x[:,1].mean()-p[0]-p[1]*u;er=np.hypot(f*np.sqrt(V[0,0]+2*u*V[0,1]+u*u*V[1,1]),np.sqrt((x[:,2]**2).sum())/len(x));z=np.r_[a,x];pj,Vj,cj=fit(z);res=z[:,1]-pj[0]-pj[1]*(z[:,0]-z[:,0].mean())
        t=lambda s,c:g[(g.kind==k)&(g.set==s)][c].median();O.append(dict(row_id=r,kind=k,P0=P,tess=len(a),k2=len(b),span=np.ptp(a[:,0])*P/365.25,gap_yr=(np.min(a[:,0])-x[:,0].mean())*P/365.25,chi2_tess=c,foretold_off_min=off,off_err=er,sigma=off/er,chi2_all=cj,dof=len(z)-2,max_res=np.abs(res).max(),P=P+pj[1]/1440,P_err=np.sqrt(Vj[1,1])/1440*max(1,np.sqrt(cj/max(len(z)-2,1))),tabled_off_h=((float(C.eclipse_period_d[r])-(P+pj[1]/1440))*2900/P)*24,T_tess=t('tess','T14_h'),T_k2=t('k2','T14_h'),d_tess=t('tess','depth'),d_k2=t('k2','depth')))
o=pd.DataFrame(O);o.round(7).to_csv(D+'/oc.csv',index=False,lineterminator='\n');print(o.round(dict(P=6,P_err=7)).round(4).drop(columns=['P0']).to_string())

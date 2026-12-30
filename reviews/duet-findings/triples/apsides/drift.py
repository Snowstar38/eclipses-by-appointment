"""Does the second eclipse move against the first?  Every hidden pair and two-orbit star with both eclipses timed in the same sectors: one clock, each sector free to run late as a whole, and a steady slide of the second eclipse.
python3 reviews/duet-findings/triples/apsides/drift.py   (10 s) -> drift.csv: phase of the second eclipse, slide in minutes a year"""
from common import *
def drift(g,P):
    r=[u[['sector','cycle','btjd','err_d']].to_numpy() for u in kinds(g)];S=sorted(set(r[0][:,0])&set(r[1][:,0]))
    if min(map(len,r))<3 or len(S)<2: return
    a,b=[x[np.isin(x[:,0],S)] for x in r];n,tm=[np.r_[a[:,i],b[:,i]] for i in(1,2)];e=np.hypot(np.r_[a[:,3],b[:,3]],.4/1440);two=np.r_[np.zeros(len(a)),np.ones(len(b))];sec=np.r_[a[:,0],b[:,0]];n=n-np.round(np.median(n));T0=np.median(tm);y=tm-T0-n*P
    X=np.c_[np.array([(sec==s)*1. for s in S]).T,n/200,two,two*(tm-T0)/365.25/3];u=np.ones(len(y));k=X.shape[1]
    if len(y)<k+2: return
    for _ in range(12):
        W=u/e;A=X*W[:,None];c=np.linalg.lstsq(A,y*W,rcond=1e-10)[0];q=(y-X@c)/e;u=1/np.sqrt(1+(q/3)**2)
    s=max(1,1.48*np.median(abs(q))*np.sqrt(len(y)/(len(y)-k)),np.sqrt(18*(np.sqrt(1+(q/3)**2)-1).sum()/(len(y)-k)));return dict(n=len(y),sectors=len(S),span_yr=np.ptp(tm)/365.25,phase2=c[-2]/P+np.median(b[:,1]%1),slide=c[-1]*480,slide_err=np.sqrt(np.linalg.pinv(A.T@A)[-1,-1])*480*s,scale=s)
if __name__=='__main__':
    a,b=hosts();O=[]
    for t,g in times().groupby('tic'):
        if t not in a.index and t not in b.index: continue
        P=a.period_days[t] if t in a.index else b.P[t];r=drift(g,P)
        if r: O.append(dict(tic=t,row=a.review_id[t] if t in a.index else b.row[t],P=P,**r))
    x=pd.DataFrame(O);x.round(5).to_csv(H+'drift.csv',index=False,lineterminator='\n');c=abs(x.phase2-.5)<.004;z=abs(x.slide/x.slide_err);print(len(x),'pairs; second eclipse half way:',c.sum(),'of which sliding at 5 sigma',(z[c]>5).sum(),'; off centre:',(~c).sum(),'and',(z[~c]>5).sum())

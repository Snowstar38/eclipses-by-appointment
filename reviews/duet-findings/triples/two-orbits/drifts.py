"""Stars whose second orbit Gaia saw only as a steady drift of velocity (SB1TrendSB1, SB2TrendSB1): a pair speeding away at a ticks along (a/2c) t^2.  Does the curve of its eclipse clock match Gaia's drift?  k = curve seen over curve foretold.
python3 reviews/duet-findings/triples/two-orbits/drifts.py > reviews/duet-findings/triples/two-orbits/drifts-output.txt   (10 s; $EDGE as for clocks.py)"""
import clocks as C,numpy as np,pandas as pd;Q=C.Q
s=pd.read_parquet(C.W+'sample.parquet').merge(pd.read_csv(C.W+'tic.csv',dtype={'source_id':str})[['source_id','tic']],on='source_id');s=s[s.first_derivative_velocity.notna()].set_index('tic');d=pd.read_csv(C.H+'times.csv.gz');O=[]
for t,g in d.groupby('tic'):
    if t not in s.index: continue
    r=s.loc[t];z=C.data(g)
    if z is None or len(z[0])<8 or np.ptp(z[1])<900: continue
    n,T,e,Z=z;y=.5*r.first_derivative_velocity/299792.458*(T-T.mean())**2;rr=Q.rob(Z,T,e)[1];sec=np.floor(T/27);s2=[]
    for u in np.unique(sec):
        k=sec==u
        if k.sum()>3: q=rr[k]-np.median(rr[k]);s2+=list((q*np.sqrt(k.sum()/(k.sum()-1)))**2)
    sc=max(1,np.sqrt(np.median(s2)/.4549)) if len(s2)>5 else 1.;X=np.c_[Z,y];r0=Q.rob(Z,T,e*sc,12)[1];c,r2,w=Q.rob(X,T,e*sc,12);W=w/e/sc;ek=np.linalg.inv((X*W[:,None]).T@(X*W[:,None]))[-1,-1]**.5
    O.append((t,r.g,r.period,r.first_derivative_velocity*365.25,r.first_derivative_velocity_error*365.25,len(T),len(np.unique(np.floor(T/50))),np.ptp(T)/365.25,c[-1]*np.ptp(y)*1440,c[-1],ek*np.sqrt(max(1,Q.cost(r2)/max(len(T)-X.shape[1],1))),Q.cost(r0),Q.cost(r2)))
o=pd.DataFrame(O,columns='tic G P drift_kms_yr err n epochs years bend_min k ek straight bent'.split()).sort_values('ek');print(len(o),'stars timed over 2.5 years or more\n'+o.round(3).to_string(index=False))
for lim in(.2,.5,1): q=o[o.ek<lim];print('k known to better than',lim,':',len(q),'stars; same sign as Gaia',int((q.k>0).sum()),'; median k',round(q.k.median(),2),'; within 0.5-1.5:',int(q.k.between(.5,1.5).sum()))

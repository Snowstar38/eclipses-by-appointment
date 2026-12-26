"""The measured pairs against the Hurley tracks (old-stars/tracks.py): one age and one metal content for both stars, from both masses, the sum of the radii, each radius and the hotter star's temperature.
Run from the repository root:  python3 reviews/duet-findings/masses/both-stars/models.py > reviews/duet-findings/masses/both-stars/models-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../old-stars'];import numpy as np,pandas as pd,tracks as TR
I=TR.load();r=pd.read_csv(H+'results.csv').set_index('row_id');rng=np.random.default_rng(0);n=150000;O=[]
for k,x in r[r[['Mp','Ms']].max(axis=1)<1.6].iterrows():
    age=rng.uniform(.05,13.5,n);fe=np.clip(rng.normal(0,.2,n),-1,.19);z=np.log10(.014)+fe;Mp=rng.normal(x.Mp,x.Mp_e,n);Ms=Mp*(x.Ms/x.Mp)*rng.normal(1,.01,n);c=0;R=[]
    for M,ro,e in((Mp,x.Rp,x.Rp_e),(Ms,x.Rs,x.Rs_e)): v=10**I[0](np.c_[z,M,age]);R.append(v);c=c+((v-ro)/np.hypot(e,.01*ro))**2
    c=c+((R[0]+R[1]-x.Rsum)/np.hypot(x.Rsum_e,.01*x.Rsum))**2;T=[10**I[2](np.c_[z,M,age]) for M in(Mp,Ms)];c=c+((T[0]-x.Tp)/150)**2
    c=np.where(np.isfinite(c),c,1e9);w=np.exp(-.5*(c-c.min()));q=lambda v:np.interp([.16,.5,.84],np.cumsum(w[np.argsort(v)])/w.sum(),np.sort(v));a=q(age);O.append(dict(row_id=k,chi=c.min(),age=a[1],lo=a[0],hi=a[2],fe=q(fe)[1],Rp_m=q(R[0])[1],Rs_m=q(R[1])[1]))
O=pd.DataFrame(O).set_index('row_id').join(r[['P','e','Mp','Mp_e','Ms','Ms_e','Rp','Rp_e','Rs','Rs_e','Tp','Ts','i','L3']]);O.round(4).to_csv(H+'models.csv',lineterminator='\n');print(O.round(3).to_string())

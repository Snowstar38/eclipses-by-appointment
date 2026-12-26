"""Joins the two treatments of fit.py into results.csv (rows of the latest runs replace their old values).   Run from the repository root:  python3 reviews/duet-findings/masses/both-stars/assemble.py"""
import os,pickle,pandas as pd,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/both-stars-')
g=lambda f:pd.DataFrame([dict(row_id=z[0],**z[2]) for z in pickle.load(open(f,'rb')) if z[1] is not None]).set_index('row_id')
A=g(C+'1.pkl');B=g(C+'2.pkl');o=B.copy()
for r in B.index:
    ok=r in A.index and A.chi[r]<5 
    for c in('Rp','Rs','Tp','Ts','es'):
        if ok: o.loc[r,c]=(A.loc[r,c]+B.loc[r,c])/2;o.loc[r,c+'_e']=np.hypot((A.loc[r,c+'_e']+B.loc[r,c+'_e'])/2,(A.loc[r,c]-B.loc[r,c])/2)
        else: o.loc[r,c+'_e']=1.5*B.loc[r,c+'_e']
    if ok: S=A.Rp[r]+A.Rs[r];o.loc[r,'Rsum_e']=np.hypot(B.Rsum_e[r],(S-B.Rsum[r])/2);o.loc[r,'Rsum']=(S+B.Rsum[r])/2
o['two_treatments']=[r in A.index and A.chi[r]<5 for r in o.index];o=o[['P','T0','ph','side','chi','e','ec','es','es_e','es0','ses','i','i_e','L3','Mp','Mp_e','Ms','Ms_e','Rp','Rp_e','Rs','Rs_e','Rsum','Rsum_e','Tp','Tp_e','Ts','Ts_e','two_treatments']];o=o.round(5);old=pd.read_csv(H+'results.csv').set_index('row_id');o=pd.concat([old[~old.index.isin(o.index)],o]);o.to_csv(H+'results.csv',lineterminator='\n')
print(o[['Mp','Ms','Rp','Rp_e','Rs','Rs_e','Rsum','Rsum_e','es','es_e','es0']].round(3).to_string())

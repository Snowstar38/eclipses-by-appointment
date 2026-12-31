"""The fits of R5792 and R5731, made from TESS alone, against dips that ASAS-3 (2000-2009) and ASAS-SN (2012-2026) saw: archive-dips.csv, single visits over 5% deep, pulled and listed by the house.
Each visit's own moment is asked of the model (three stars under gravity); the best shift in time within 40 minutes is given too.
python3 reviews/duet-findings/triples/turning/archive.py   -> archive.csv, archive-output.txt (1 min)"""
import sys,os,importlib,json,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
H0=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H0)
def one(a):
    star,k,c,q,t=a;W=importlib.import_module('r5792');K=importlib.import_module(star) if star!='r5792' else W;W.NAME=star
    if star=='r5731': W.P0,W.E0,W.TE=17.2074556,3569.05206,3569.052
    S=W.make9();q=np.array(q);G=np.arange(-40,41,5)/1440;T=(t[:,None]+G).ravel();o=np.argsort(T);m=np.empty(len(T));m[o]=S.light(q,T[o]);p=W.el(q,False);R,U,g0=W.M.path(p,W.TE,t.min()-3,max(t.max(),W.TE)+3,.15);sep=[]
    for u in t:
        r=W.M.at(R,U,g0,.15,u);A=[np.hypot(*(r[i]-r[j])[:2]) for i,j in((1,2),(0,1),(0,2))];sep.append(A)
    return star,k,c,100*(1-m.reshape(len(t),-1)),np.array(sep)
if __name__=='__main__':
    d=pd.read_csv(H0+'archive-dips.csv');J=[];O=[]
    for s,g in d.groupby('star',sort=False):
        for k,(c,q) in enumerate(json.load(open(H0+s+'.json'))[:4]): J.append((s,k,c,q,g.btjd.to_numpy(float)))
    with ProcessPoolExecutor(4) as p: R=list(p.map(one,J))
    for s,g in d.groupby('star',sort=False):
        M=np.array([r[3] for r in R if r[0]==s]);now=M[:,:,8];i=g.index;d.loc[i,'model']=np.median(now,0).round(1);d.loc[i,'model_lo']=now.min(0).round(1);d.loc[i,'model_hi']=now.max(0).round(1);best=M[0]-g.depth.to_numpy()[:,None];j=abs(best).argmin(1);d.loc[i,'best_shift_min']=(j-8)*5;d.loc[i,'model_shifted']=M[0][np.arange(len(j)),j].round(1);d.loc[i,'model_peak']=M[0].max(1).round(1)
        Z=[r[4] for r in R if r[0]==s][0];d.loc[i,'gap_pair']=Z[:,0].round(2);d.loc[i,'gap_third']=Z[:,1:].min(1).round(1)
    d['year']=(2014.94+d.btjd/365.25).round(1);d.to_csv(H0+'archive.csv',index=False)
    for s,g in d.groupby('star',sort=False):
        O.append(s.upper()+'  year    BTJD survey  seen  foretold (range over fits)  best within 40 min: shift, depth')
        for r in g.sort_values('btjd').itertuples(): O.append(f'  {r.year:.1f} {r.btjd:9.2f} {r.survey:9s} {r.depth:3.0f}+-{r.error:.0f}  {r.model:5.1f} ({r.model_lo:.1f}-{r.model_hi:.1f})  {r.best_shift_min:+4.0f} {r.model_shifted:5.1f}   third star {r.gap_third:.0f} Rsun off')
    open(H0+'archive-output.txt','w').write('\n'.join(O)+'\n');print('\n'.join(O))

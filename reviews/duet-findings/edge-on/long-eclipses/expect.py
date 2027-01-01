"""Eclipses that chance and TESS's coverage foretell among the stars of long expected eclipses, beside those found.   python3 expect.py   (after rows.py and the light)"""
import json,numpy as np,pandas as pd,os,sys
C=os.path.expanduser('~/.cache/duet-longlight/');q=pd.read_csv(C+'rows.csv').set_index('row_id')
F={}
for s in('plan.json','plan1.json'):
    for j in json.load(open(C+s)): F.setdefault(j[0],[]).append(j[3])
# sector start and end from the cubes read
import glob
T={}
for f in glob.glob(C+'lc*/*.npz'):
    if 'tmp' in f: continue
    s=int(os.path.basename(f).split('-')[0])
    if s not in T: t=np.load(f)['t'];T[s]=(t[0],t[-1])
def cover(r):
    P=q.period[r];x=np.arange(0,1,.002);c=np.zeros(len(x),bool)
    for s in F.get(r,[]):
        if s not in T: continue
        a,b=T[s][0],T[s][1];n=(b-a)/P;ph=(a/P)%1
        if n>=1: return 1.
        c|=((x-ph)%1)<n
    return c.mean()
q['cov']=[cover(r) for r in q.index]
new=set(pd.read_csv('ev2.csv').row)
k=(q.outcome!='none');q['ecl']=k|q.index.isin(new)|q.index.isin(set(pd.read_csv('../../circumbinary/edge-on-stars/new-eclipsers.csv').tic.map(lambda t:'Q%d'%t)))
for lo,hi in((14,24),(24,40),(40,70),(70,999)):
    g=q[(q.dur>=lo)&(q.dur<hi)];print(lo,hi,len(g),'expected',(g.pe*(1-(1-g['cov'])**2*1)).sum().round(0),(g.pe*g['cov']).sum().round(0),'found',g.ecl.sum(),'of which new',g.index.isin(new).sum(),'R med',g.R.median().round(1))

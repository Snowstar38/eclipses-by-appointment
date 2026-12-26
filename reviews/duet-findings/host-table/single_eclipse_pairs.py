"""The December 23 review's 86 uncounted single-eclipse stars, whose list gives no epoch: every dip over 9 times the noise in their QLP light is paired with every other of like depth and length whose spacing fits Gaia's period, with no covered window empty.
Prints five pairs; looked at by eye, only TIC 173465028's is two eclipses (the others are single bad frames or a background ramp).   Run from the repository root:  python3 reviews/duet-findings/host-table/single_eclipse_pairs.py   (2 min)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,healpy as hp
from multiprocessing import Pool
sys.path[:0]=['reviews/duet-findings/host-table','reviews/duet-findings/long-orbits'];sys.argv=['x','rows'];import gaia_only_periods as G
x=pd.read_csv('reviews/2026-12-23-long-appointments/excluded.csv');x=x[x.outcome.str.startswith('plaus')];cat=set(pd.read_csv('catalogue/systems-table.csv',low_memory=False).tic);x=x[~x.tic.isin(cat)]
x['ra_deg'],x['dec_deg']=hp.pix2ang(4096,x.gaia_dr4.astype('int64').values>>35,nest=True,lonlat=True)
def dips(D):
    O=[]
    for s,t,y in D:
        for w in(3,5,8,14,24):
            T=w/24;c=np.arange(t[0]+.3*T,t[-1]-.3*T,1/48);v=np.array([G.dip(t,y,u,T) for u in c],dtype=float);ok=(v[:,1]>0)&np.isfinite(v[:,0])
            if ok.sum()<100: continue
            sd=1.4826*np.median(np.abs(v[ok,0]-np.median(v[ok,0])));z=np.where(ok,v[:,0]/sd,0)
            while True:
                i=z.argmax()
                if z[i]<9: break
                O.append((s,c[i],w,v[i,0],z[i]));z[np.abs(c-c[i])<1.3*T+.1]=0
    O.sort(key=lambda o:-o[4]);K=[]
    for o in O:
        if all(abs(o[1]-k[1])>.6 for k in K): K.append(o)
    return K[:14]
def one(r):
    D=G.light(int(r['tic']),r['ra_deg'],r['dec_deg']);P=r['period_days'];s=max(.003,1.5e-5*P*P);K=dips(D);B=[]
    for i,a in enumerate(K):
        for b in K[i+1:]:
            dt=abs(b[1]-a[1]);n=round(dt/P)
            if n<1 or abs(dt/n-P)>4.5*s+.12/n: continue
            if not .6<a[3]/b[3]<1.65 or not .45<a[2]/b[2]<2.2: continue
            q=dt/n;c=a[1];miss=0;hit=0
            for se,t,y in D:
                for m in range(int(np.floor((t[0]-c)/q)),int(np.ceil((t[-1]-c)/q))+1):
                    u=c+m*q
                    if t[0]<u<t[-1]: d,k=G.dip(t,y,u,a[2]/24); hit+=(d>.6*a[3]);miss+=(d<.3*a[3]) if k==2 else 0
            if miss==0: B.append((min(a[4],b[4]),q,n,hit,a[0],a[1],a[3],a[2],b[0],b[1],b[3],b[2],(q-P)/s))
    if not B: return None
    b=max(B);return (int(r['tic']),P,*b)
if __name__=='__main__':
    with Pool(4) as p: O=[o for o in p.imap_unordered(one,x.to_dict('records')) if o]
    d=pd.DataFrame(O,columns='tic Pgaia z P n hits s1 t1 d1 w1 s2 t2 d2 w2 sig'.split()).sort_values('z',ascending=False).round(4);print(len(x),len(d));print(d.to_string(index=False))

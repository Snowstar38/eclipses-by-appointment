"""Does a red giant's own ringing run early and late as Gaia's orbit says?  Kepler's light is moved in time by k times the giant's distance behind the centre of mass,
and the whole four years' spectrum is taken again: where k is right the long-lived modes grow sharp.  The giant's own modes want k = -1, a partner's k > 0, chance neither.
LIGHT=cache/ python3 ring.py kepler-giants.csv ring.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
import waves as W
from multiprocessing import Pool
K=np.round(np.arange(-3,3.01,.1),2);DT=.0025
def prepare(s):
    z=np.load('light/%d.npz'%s);t=z['t'];y=z['y'];Y=np.zeros(len(t));e=np.zeros(len(t),bool);b=np.r_[0,np.flatnonzero((np.diff(t)>.4)|(np.diff(z['q'])!=0))+1,len(t)]
    for i,j in zip(b[:-1],b[1:]):
        if j-i<60: e[i:j]=1;continue
        h=W.hp(t[i:j],y[i:j]);sg=W.mad(h);Y[i:j]=np.clip(h,-4*sg,4*sg);e[i:i+7]=1;e[j-7:j]=1
    return t[~e],Y[~e]
def sharp(t,Y,z,ks,lo=3.6,hi=24.4,full=False,top=40):
    n=int(1500/DT);n=2**int(np.ceil(np.log2(n)));f=np.fft.rfftfreq(n,DT);g=(f>lo)&(f<hi);O=[];ps=[]
    for k in ks:
        x=(t-t[0]+5+k*z)/DT;i=x.astype(int);r=x-i;a=np.bincount(i,Y*(1-r),n)+np.bincount(i+1,Y*r,n);p=abs(np.fft.rfft(a)[g])**2
        if not ps: m=len(p)//400;nb=np.array([p[q*400:(q+1)*400].mean() for q in range(m)]);nb=np.convolve(np.pad(nb,10,'edge'),np.ones(21)/21,'valid');nn=np.interp(np.arange(len(p)),(np.arange(m)+.5)*400,nb)
        p=p/nn;ps.append(1);O.append((np.clip(p,0,None)**2).sum()/len(p) if not full else p)
    return np.array(O) if not full else (f[g],np.array(O))
def go(s):
    o=W.q.loc['G%d'%s];t,Y=prepare(s)
    if len(t)<20000: return None
    z=W.z1(t,o);q=sharp(t,Y,z,K);return s,len(t),np.ptp(t)/o.period,o.a1_s,o.f,q
if __name__=='__main__':
    m=pd.read_csv(sys.argv[1])
    with Pool(4) as p: R=[x for x in p.imap_unordered(go,m.source_id,chunksize=2) if x]
    d=pd.DataFrame([dict(source_id=r[0],n=r[1],laps=r[2],a1_s=r[3],f=r[4],**{'k%.1f'%k:v for k,v in zip(K,r[5])}) for r in R]);d.to_csv(sys.argv[2],index=False);print(len(d))

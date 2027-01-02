"""TIC 86252824: the second swing in Gaia DR4's 23 velocities (velocities.csv.gz, pulled by Fable): every outer period beside the pair's, round orbits, and the same on shuffled leftovers.
python3 swing.py > swing-output.txt   (10 s)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,gzip,csv
from multiprocessing import Pool
R=[r for r in csv.DictReader(gzip.open('velocities.csv.gz','rt'))]
t=np.array([float(r['obs_time_rv'])-1802.5 for r in R]);v=np.array([float(r['radial_velocity']) for r in R]);s=np.array([float(r['radial_velocity_error']) for r in R])
P1=np.arange(12.45,12.68,.0015);f3=np.arange(1/1200,1/45,1/1700/8)
def chi(A): 
    x,_,_,_=np.linalg.lstsq(A/s[:,None],v/s,rcond=None);return (((v-A@x)/s)**2).sum(),x
def inner(p,d): 
    a=2*np.pi*(t-1000)/p;c=[np.cos(a),np.sin(a)]
    if d: c+=[c[0]*(t-800)/900,c[1]*(t-800)/900]
    return c
def go(a):
    f,d,vv=a;b=(1e9,)
    for p in P1:
        q=2*np.pi*t*f;A=np.c_[tuple([np.ones(len(t))]+inner(p,d)+[np.cos(q),np.sin(q)])]
        w=A/s[:,None];y=vv/s;Q,_=np.linalg.qr(w);c=(y**2).sum()-((Q.T@y)**2).sum()
        if c<b[0]: b=(c,p)
    return b
P1b=np.arange(12.545,12.580,.0025);f3b=np.arange(1/1000,1/45,1/1700/5)
one=np.c_[tuple([np.ones(23)]+inner(12.5625,0))]/s[:,None];x=np.linalg.lstsq(one,v/s,rcond=None)[0];fit=one@x*s;res=(v-fit)
g=np.random.default_rng(1);N=4000;Y=[v/s]
for i in range(N): Y.append((fit+g.permutation(res/s)*s)/s)
Y=np.array(Y).T
def shuf(f):
    b=np.full(Y.shape[1],1e9);q=2*np.pi*t*f
    for p in P1b:
        A=np.c_[tuple([np.ones(23)]+inner(p,0)+[np.cos(q),np.sin(q)])]/s[:,None];Q=np.linalg.qr(A)[0];b=np.minimum(b,(Y**2).sum(0)-((Q.T@Y)**2).sum(0))
    return b
if __name__=='__main__':
    for d in(0,1):
        b=min((chi(np.c_[tuple([np.ones(len(t))]+inner(p,d))])[0],p) for p in P1);print('one orbit, drift',d,b)
        with Pool(4) as P: O=P.map(go,[(f,d,v) for f in f3],chunksize=4)
        c=np.array([o[0] for o in O]);i=np.argsort(c)
        seen=[]
        for k in i:
            if all(abs(f3[k]-f3[j])>1/1700 for j in seen): seen.append(k)
            if len(seen)==12: break
        for k in seen: print('  P3 %.1f chi2 %.1f P1 %.4f'%(1/f3[k],*O[k]))
    with Pool(4) as p: B=np.array(p.map(shuf,f3b,chunksize=5)).min(0)
    print('real',B[0],'shuffled: min',B[1:].min(),'1%,50%',np.percentile(B[1:],[1,50]),'as good:',(B[1:]<=B[0]).sum(),'of',N)

"""The four firm rows of beats.py the strict way: twenty waves on steady pitches through all sectors at once, picked afresh with the star's light delayed by its orbit and with no delay.  strict-light.npz: their light, eclipses and slow changes out.
python3 strict.py -> strict-output.txt (1 min)"""
import sys,os;os.environ['OMP_NUM_THREADS']='1';D8=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D8,D8+'../../masses/beats']
import a192 as A9,beats as BT,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
O=pd.read_csv(D8+'orbits.csv').set_index('row');Z=dict(np.load(D8+'strict-light.npz'));DL=pd.read_csv(D8+'delays.csv.gz')
def go(r):
    o=O.loc[r];t=int(o.tic);x,y,s=[Z[f'{r}_{k}'].astype(float) for k in 'tys'];P=o.pair_d;lim=24 if 24*np.median([np.median(np.diff(x[s==q])) for q in np.unique(s)])>0 and max(np.median(np.diff(x[s==q])) for q in np.unique(s))>.012 else 45
    f=min((BT.fit(t,DL[DL.tic==t],u) for u in(0.,.5)),key=lambda f:f['l']);tn=0. if BT.fit(t,DL[DL.tic==t],0.)['l']==f['l'] else .5
    v=f['p'][:4];a0=f['a']
    A9.orb=lambda u,a,ec=None,es=None,dT=0.: BT.roemer(u,BT.W.loc[t],v,tn)/1440*a
    class G(A9.Fit):
        def grow(s,n):
            h=1/360;T0=s.t.min()-1;N=1<<21;fr=np.fft.rfftfreq(N,h);k=(fr>3)&(fr<lim)
            for q in range(1,200): k&=~((abs(fr-q/P)<.012)&(P<8))
            while len(s.F)<n:
                R=s.solve(s.a,s.F)[3] if s.F else s.y*s.w;u=s.t-A9.orb(s.t,s.a);A=abs(np.fft.rfft(np.bincount(np.round((u-T0)/h).astype(int),R*s.w,minlength=N)))*k;s.F=list(s.solve(s.a,s.F+[fr[A.argmax()]],2)[1])
    out=[];X=np.arange(0,2.6,.1)*a0;C=[]
    for start in(a0,0.):
        q=object.__new__(G);q.t,q.y,q.sec=x,y,s;q.w=np.empty(len(x))
        for u in np.unique(s): q.w[s==u]=1/np.std(y[s==u])
        q.F=[];q.a=start;q.grow(20);C.append(np.array([q.solve(a,q.F,2)[0] for a in X]))
    n=len(x)/C[0].min();c,c0=[v*n for v in C];k=c<c.min()+9;return f"{r}: weekly {a0:.2f} au; twenty waves picked with the orbit, best {X[c.argmin()]:.2f} ({X[k].min():.2f}-{X[k].max():.2f}), no delay +{c[0]-c.min():.0f}; twenty picked with no delay, their best +{c0.min()-c.min():.0f} (at {X[c0.argmin()]:.2f} au)"
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(go,('R8617','R5705','R10047','R5543')))
    print('\n'.join(R));open(D8+'strict-output.txt','w').write('\n'.join(R)+'\n')

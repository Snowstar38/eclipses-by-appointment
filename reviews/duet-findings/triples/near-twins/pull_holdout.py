"""R8998 with one TESS visit left out at a time: do the orbit and the straight clocks foretell the eclipses of that visit?  Then every orbit within 6 of the best chi-square, and the coming swings.
python3 pull_holdout.py > pull-holdout-output.txt   (2 min on 4 processes)"""
import pull as Q,mutual as M,numpy as np
from multiprocessing import Pool
ROW='R8998';D=M.D[M.D.row==ROW].copy();PP=[np.polyfit(D[D.kind==k].turn,D[D.kind==k].btjd,1)[0] for k in('1m','2m')]
def setup(d,ref):                                                      # clocks counted from the same turn for a visit left out
    K=sorted(ref.kind.unique());t=d.btjd.values;y=np.zeros(len(d));B=np.zeros((len(d),2*len(K)))
    for i,k in enumerate(K):
        m=(d.kind==k).values;r=ref[ref.kind==k];p=np.polyfit(r.turn,r.btjd,1);u=d.turn.values[m];y[m]=1440*(t[m]-np.polyval(p,u));B[m,2*i]=1;B[m,2*i+1]=u/100.
    return t,(d.kind.str[0]=='1').values,y,1440*np.hypot(d.err.values,1.2/1440),B,K
def solve(p,S,lo=1300,hi=2600,n=12,step=.025):
    rng=np.random.default_rng(1);J=[(S,PP,True,np.array([np.log(P),rng.uniform(.3,.75),rng.uniform(0,6.28),rng.uniform(0,P)+1500,rng.uniform(.8,2),rng.uniform(.8,2)]),0) for P in np.exp(np.arange(np.log(lo),np.log(hi),step)) for _ in range(n)]
    return sorted(p.map(Q.run,J,chunksize=12),key=lambda z:z[0])
def clocks(S,q):
    s=S[3];return np.linalg.lstsq(S[4]/s[:,None],(S[2]-Q.model(S,q,PP))/s,rcond=None)[0]
if __name__=='__main__':
    D=D[D.err<.008];V={'2019 (s12-13)':(12,13),'2021 (s39)':(39,),'2023 (s66)':(66,),'2025 (s93)':(93,),'2026 (s100-102)':(100,101,102)}
    with Pool(4) as p:
        for n,s in V.items():
            a=D[~D.sector.isin(s)];b=D[D.sector.isin(s)];S=setup(a,a);X=setup(b,a);R=solve(p,S,n=5,step=.04);O=[(c,q) for c,q in R if c<R[0][0]+4]
            F=np.array([Q.model(X,q,PP)+X[4]@clocks(S,q) for c,q in O]);st=np.sqrt(np.mean(X[2]**2));dv=X[2]-F[0]
            print(f'without {n}: straight clocks miss by {st:5.1f} min rms, the best orbit by {np.sqrt(np.mean(dv**2)):5.1f} (orbits within 4 of it: {min(np.sqrt(np.mean((X[2]-f)**2)) for f in F):.1f} to {max(np.sqrt(np.mean((X[2]-f)**2)) for f in F):.1f}); best P {np.exp(O[0][1][0]):.0f} d',flush=True)
        S=setup(D,D);R=solve(p,S,n=14);O=[(c,q) for c,q in R if c<R[0][0]+6];q=np.array([x[1] for x in O]);P=np.exp(q[:,0]);w=np.exp(-.5*(np.array([c for c,_ in O])-R[0][0]))
    print(f'\nall visits: best chi2 {R[0][0]:.1f} for {len(D)-8-6}; {len(O)} orbits within 6');T0=q[:,3]+np.ceil((4400-q[:,3])/P)*P
    for l,v in(('period d',P),('e',q[:,1]),('pair 1 Msun',q[:,4]),('pair 2 Msun',q[:,5]),('mass ratio 2/1',q[:,5]/q[:,4]),('next closest pass BTJD',T0),('one before it',T0-P)): print(f'  {l:24s} {v[0]:8.2f}   {v.min():8.2f} to {v.max():8.2f}')

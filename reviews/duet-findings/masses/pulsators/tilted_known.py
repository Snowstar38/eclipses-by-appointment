"""The search of tilted_wide.py on eclipsing binaries already known to pulsate: 436 stars read from the 3,324-star list of Zenodo record 15514549 (EB_Pul_Catalogz; TIC and position, tilted-known-pool.csv;
its bright, non-Kepler part), with no period taken from it. The orbital period comes blind from the light curve: the fold with the least scatter over 0.45-8 d in the last sectors, refined on a sector pair,
then the shortest of P/3, P/2, P, 2P that folds as well (within 8%). Everything after that is tilted_wide.py's, false spacings included.   Writes tilted-known-pairs.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/tilted_known.py > reviews/duet-findings/masses/pulsators/tilted-known-output.txt   (network; 5 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H];from tilted_wide import *
def disp(t,f,P,n):
    b=((t/P)%1*n).astype(int);c=np.bincount(b,minlength=n);m=np.bincount(b,f,minlength=n)/np.maximum(c,1);ok=c[b]>1;return np.sum((f-m[b])[ok]**2)/max(ok.sum()-(c>1).sum(),1)
def period(L):
    X=[]
    for s,(t,f,dt) in L[-3:]:
        f=f.copy()
        for a,b in segs(t,.8):
            if b-a>50: f[a:b]/=np.polyval(np.polyfit(t[a:b]-t[a],f[a:b],1),t[a:b]-t[a])
        k=np.floor(t/.014).astype(int);u,i=np.unique(k,return_index=True);c=np.diff(np.r_[i,len(t)]);X.append((np.add.reduceat(t,i)/c,np.add.reduceat(f,i)/c))
    fr=np.arange(.125,2.2,.0035);Q=sum(np.array([disp(t,f,1/x,40) for x in fr])/np.var(f) for t,f in X);x=fr[Q.argmin()];t,f=max(X,key=lambda z:np.ptp(z[0]))
    def fine(P):
        g=1/np.linspace(1/P-.004,1/P+.004,81);q=[disp(t,f,p,60) for p in g];j=int(np.argmin(q));return g[j],q[j]
    P=1/x;C=[fine(p) for p in(P/3,P/2,P,2*P) if .45<p<9];m=min(c[1] for c in C);return min(c[0] for c in C if c[1]<1.08*m)
def run(a):
    tic,S=a
    try:
        L=[(s,x) for s in S for x in [raw(tic,s)] if x and np.ptp(x[0])>10];S=[s for s,_ in L]
        if not L: return tic,'no light',0,[]
        m=first((tic,S)) if max(S)>=56 else 9
        if m<5.5: return tic,'no peak',0,[]
        P=period(L);return tic,'searched',P,job((tic,P,S,KF)) or []
    except Exception as e: return tic,'failed '+repr(e)[:50],0,[]
if __name__=='__main__':
    T=pd.read_csv(os.path.join(H,'tilted-known-pool.csv'))
    with Pool(4) as p:
        S=dict(zip(T.tic,p.map(secs,list(zip(T.ra_deg,T.dec_deg)),chunksize=20)));get([(t,s) for t in T.tic for s in S[t]]);R=list(p.imap(run,[(t,S[t]) for t in T.tic],chunksize=1))
    z=pd.DataFrame([o for r in R for o in r[3]],columns='tic P0 P T0 rms_d range d2 kf f1 f2 A1 A2 n n_sec phase_deg scatter_deg sectors'.split())
    z['ok']=(z.n>=2)&(z.n>=.6*z.n_sec);z['locked']=z.ok&(z.scatter_deg<20)&(abs(np.sin(np.radians(z.phase_deg)))<.5)&(z.f1>11);z[z.kf==1].sort_values(['tic','f1']).round(5).to_csv(os.path.join(H,'tilted-known-pairs.csv'),index=False,lineterminator='\n')
    pd.DataFrame([(r[0],r[1],r[2]) for r in R],columns=['tic','status','P']).round(6).to_csv(os.path.join(H,'tilted-known-periods.csv'),index=False,lineterminator='\n')
    q=z[z.ok&(z.f1>11)];print(len(T),'stars;',pd.Series([r[1] for r in R]).str[:8].value_counts().to_dict(),'\n\nspacing over 2 f_orb: pairs in 3 or more sectors | of them locked | pairs in 2 sectors | locked')
    for k in KF: g=q[q.kf==k];print(f'  {k:.2f}: {(g.n>2).sum()} | {(g[g.n>2].locked).sum()} | {(g.n==2).sum()} | {(g[g.n==2].locked).sum()}')

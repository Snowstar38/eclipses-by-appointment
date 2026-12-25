"""R935 (TIC 84090323, 2.391194 d): how much third light its eclipse shape allows, from two photometries of TESS sector 65 at 200 s (QLP's SAP flux; the full-frame cube, 3x3 pixels), and what that leaves for DR4's outer orbit.
Whole primaries, each centred by itself with a quadratic baseline, stacked in 4-min bins; r3091_thirdlight.py's limb-darkened disc crossed by a dark one, third light L3 stepped, limb darkening within 0.08 (or 0.3) of (0.30, 0.26).
dchi2 is divided by the best fit's reduced chi2.  a/R1 is for a circular orbit (the second eclipse is half an orbit away to 0.0003).  Then the masses of the third body, dark, over the errors of a0, parallax, P and the pair.
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/r935_shape.py > reviews/duet-findings/triples/substellar/r935-shape-output.txt   (network, under a minute; writes r935-stack.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,math,numpy as np,pandas as pd
from scipy.optimize import least_squares
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','timing'),os.path.join(H,'..','..','long-orbits')];_a,sys.argv=sys.argv,['x']
from r3091_thirdlight import tr
import cube_retime as CR,qlp
sys.argv=_a;P,T0,T=2.391193678,3446.9499134,2.96/24;RA,DE,TIC=238.183784,-54.290051,84090323;U=(.30,.26)
def stack(t,f):
    X=[];Y=[]
    for n in range(math.floor((t[0]-T0)/P),math.ceil((t[-1]-T0)/P)+1):
        c=T0+n*P;m=np.abs(t-c)<T/2+.14
        if m.sum()<.9*(T+.28)*432: continue
        x,y=t[m]-c,f[m]/np.median(f[m])
        def q_(p): q=np.clip((T*12*p[2]-np.abs((x-p[0])*24))/(p[3]*T*12),0,1);B=np.c_[1-p[1]*q,x,x*x];return y-B@np.linalg.lstsq(B,y,rcond=None)[0]
        z=min((least_squares(q_,[d,.15,1,.5],x_scale=[.002,.01,.05,.1]) for d in(-.004,.004)),key=lambda q:q.cost);x=x-z.x[0];o=np.abs(x)>T/2+.01;X.append(x*24);Y.append(y/np.polyval(np.polyfit(x[o],y[o],2),x))
    x,y=np.concatenate(X),np.concatenate(Y);b=np.floor(x*15).astype(int);u=np.unique(b);u=u[np.abs(u/15)<(T/2+.12)*24];w=np.abs(x)>T*12+.3;s=1.4826*np.median(np.abs(y[w]-np.median(y[w])));return np.array([(x[b==k].mean(),y[b==k].mean(),s/(b==k).sum()**.5) for k in u]),len(X)
def model(p,x,L): return p[5]+p[6]*x-(1-L)*tr(x-p[7],*p[:3],p[3],p[4])
def fit(a):
    nm,A,L,sl=a;x,y,e=A.T;b=None
    for b0 in(.15,.5,.8):
        k0=min(.95,math.sqrt(.13/(1-L)));z=least_squares(lambda p:np.r_[(y-model(p,x,L))/e,(p[3]-U[0])/sl,(p[4]-U[1])/sl],[k0,b0,math.sqrt((1+k0)**2-b0**2)/(T*12),*U,1,0,0],bounds=([.05,0,.05,-.2,-.6,.98,-.01,-.1],[1.3,2,3,1,1,1.02,.01,.1]),x_scale=[.05,.1,.05,.1,.1,.001,.001,.01])
        if b is None or z.cost<b.cost: b=z
    ar=b.x[2]*P*12/math.pi;return nm,L,sl,2*b.cost,len(x),b.x,ar,.01343*ar**3/P**2
if __name__=='__main__':
    D={'QLP':stack(*qlp.lc(TIC,65)),'cube':stack(*CR.cube_lc(65,RA,DE)[:2])};LS=(0,.05,.1,.15,.2,.3,.36,.44)
    with Pool(4) as p: R=p.map(fit,[(n,D[n][0],L,s) for n in D for s in(.08,.3) for L in LS],chunksize=1)
    out=[]
    for i in range(0,len(R),len(LS)):
        G=R[i:i+len(LS)];c=min(r[3] for r in G);red=max(1,c/(G[0][4]-8));print(f'{G[0][0]}: {D[G[0][0]][1]} primaries, limb darkening held to {G[0][2]}, best chi2 {c:.0f}/{G[0][4]}')
        for r in G: print(f'   L3 {r[1]:.2f}: dchi2 {(r[3]-c)/red:6.1f}  R2/R1 {r[5][0]:.3f} b {r[5][1]:.2f}  a/R1 {r[6]:.2f}  M12/R1^3 {r[7]:.2f}')
        if G[0][2]==.08:
            A=D[G[0][0]][0]
            for a in A: out.append([G[0][0],*a]+[model(r[5],np.array([a[0]]),r[1])[0] for r in G if r[1] in(0,.36)])
    pd.DataFrame(out,columns='light,hours,flux,err,model_dark,model_twin'.split(',')).round(6).to_csv(os.path.join(H,'r935-stack.csv'),index=False,lineterminator='\n')
    rng=np.random.default_rng(2);n=40000;N=lambda a,b:rng.normal(a,b,n)
    for nm,pl in(('DR4',3.41905),('DR3',3.492)):
        M=N(1.0,.08)+N(.40,.04);f=(np.maximum(N(.362865,.019427),.01)/N(pl,.02))**3/(N(1552.86,53.29)/365.25)**2;m=np.full(n,.05)
        for _ in range(60): m=(f*(M+m)**2)**(1/3)
        q=np.percentile(m,[2.5,16,50,84,97.5]);print(f'third body, dark, {nm} parallax: {q[2]:.4f} (68% {q[1]:.4f}-{q[3]:.4f}, 95% {q[0]:.4f}-{q[4]:.4f}) Msun = {q[2]*1047.6:.0f} Jupiter masses')
    f=(.362865/3.41905)**3/(1552.86/365.25)**2;print(f'the pair would have to weigh {(.075**3/f)**.5-.075:.2f} Msun for a third body of 0.075')

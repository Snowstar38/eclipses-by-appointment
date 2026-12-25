"""R1150 (TIC 406731362, 5.4312 d): a held-out test of the near-twin.  Its primaries' times in the full-frame cubes of TESS sectors 38-102 (one eclipse shape, quadratic baselines, cube clock); three-body runs (clock_nbody.py) on Gaia DR4's 1,295-d orbit are fitted to sectors 38-93 only,
DR4's elements free within their errors and the outer node stepped by 30 deg (the pair edge-on, DR4's inclination 52.6: mutual tilts of 37 to 143 deg), and foretell sectors 100-102.  Third mass 0 (a line), 0.17 (dark, what DR4's photocentre asks beside 0.92 Msun) and 0.45-1.2 Msun (light nearly cancelling the photocentre); then all sectors fitted together.
Each sector's error has 0.15 min added.  Run from the repository root:  python3 reviews/duet-findings/triples/substellar/r1150_heldout.py > reviews/duet-findings/triples/substellar/r1150-heldout-output.txt   (offline, about two minutes on four cores, from r1150-times.csv; --times measures that file anew, network, two minutes)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,inspect,numpy as np,pandas as pd
from scipy.optimize import least_squares
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import clock_nbody as N
P,T0=5.431204,2350.085407;F=os.path.join(H,'r1150-times.csv');M=(.72,.20)
def measure():
    import r1296_times as X;X.P,X.T0,X.RA,X.DE,X.TIC=P,T0,223.776328,-78.008446,406731362;exec(inspect.getsource(X.times).replace('[.118,.1,.3]','[.082,.2,.3]'),X.__dict__)
    with Pool(4) as p: L=p.map(X.load,[(s,'cube') for s in(38,39,65,66,93,100,101,102)],chunksize=1)
    E=X.times([a for a in L if a],False);pd.DataFrame([[int(s),int(c),t,e,(t-T0-c*P)*1440] for s,c,t,e in E],columns='sector,cycle,btjd,err_min,oc_min'.split(',')).round(5).to_csv(F,index=False,lineterminator='\n')
def fit(a):
    m,br,om,last=a;z,c,y,e,s=Z;k=s<=last;W=1/e[k];B=np.c_[np.ones(k.sum()),c[k]]*W[:,None]
    def co(u): v=N.curve(z,z[0]+z[1]*u,M,m,br,om) if m else np.zeros(len(c));q=np.linalg.lstsq(B,W*(y-v)[k],rcond=None)[0];return v+q[0]+q[1]*c
    def r(u): return np.r_[W*(y-co(u))[k],u]
    q=least_squares(r,np.zeros(4) if om in np.radians(np.arange(0,360,30)) else np.array([-.5,-.2,.5,-.1]),diff_step=.05,x_scale=1.,max_nfev=8) if m else None;u=q.x if m else np.zeros(4);return a,(r(u)**2).sum(),u.round(1),co(u)
if '--times' in sys.argv: measure()
d=pd.read_csv(F);g=[]
for s,x in d.groupby('sector'): v=1/x.err_min**2;g.append((s,round(x.cycle.mean()),(v*x.oc_min).sum()/v.sum(),np.hypot(max(v.sum()**-.5,x.oc_min.std(ddof=1)/len(x)**.5),.15),len(x)))
s,c,y,e,n=np.array(g).T;z=list(N.load('R1150'));z[3],z[4],z[5]=P,T0,c;Z=(z,c,y,e,s)
if __name__=='__main__':
    q=np.polyfit(c,y,1,w=1/e);print('minutes against one period through all sectors:',', '.join(f's{int(a)} {b:+.2f} +- {g_:.2f} ({int(k)})' for a,b,g_,k in zip(s,y-np.polyval(q,c),e,n)))
    MS=(0,.17,.6,.75,.9,1.2);NO=np.radians(np.arange(0,360,30))
    with Pool(4) as p: R=p.map(fit,[(m,b,o,l) for l in(93,102) for m in MS for b in((0,180) if m==.17 else (180,)) for o in(NO if m else (0.,))],chunksize=1)
    for l in(93,102):
        print(f'fitted to sectors 38-{l}:')
        for m in MS:
            a,x,u,v=min((r for r in R if r[0][0]==m and r[0][3]==l),key=lambda r:r[1]);k=s>93;print(f'   m3 {m:.2f} Msun: chi2 {x:.1f} for {int((s<=l).sum())-2}, pulls {u}, node {np.degrees(a[2]):.0f}, omega +{a[1]}'+(f'; sectors 100-102 measured minus foretold {(y-v)[k].round(2)} +- {e[k].round(2)} min, chi2 {(((y-v)/e)[k]**2).sum():.0f} for 3' if l==93 else ''))
        if l==102:
            with Pool(4) as p: Q=sorted(p.map(fit,[(m,180,np.radians(o),102) for m in(.5,.55,.6,.65,.7) for o in(315.1,322,330.1,338,345)],chunksize=1),key=lambda r:r[1])
            print('finer, near the best:');[print(f'   m3 {a[0]:.2f} node {np.degrees(a[2]):.0f} (mutual tilt {np.degrees(np.arccos(np.sin(z[2])*np.cos(a[2]))):.0f} deg): chi2 {x:.1f} for 6, pulls {u}') for a,x,u,v in Q if x<Q[0][1]+4]

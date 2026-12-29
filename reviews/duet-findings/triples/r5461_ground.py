"""R5461 with the house's ASAS-SN light (r5461-asassn.csv: means of each camera's visit, 0.6% added): the crossing of 2019 January, seen a day before the six old solutions put it, goes into the fit; every other night stays out and judges.
  python3 r5461_ground.py fit   the six old solutions carried on, clocks of the pair and of the wide orbit shifted first (some 40 min, 4 processes) -> r5461-ground.json
  python3 r5461_ground.py say   chi2 of the nights left out, masses, dates                                                                  -> r5461-ground-output.txt"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';sys.argv,V=[sys.argv[0],'x'],sys.argv[1:]
import numpy as np,json,r5461 as R;from scipy.optimize import least_squares
from multiprocessing import Pool
S,M,k,H=R.S,R.M,R.k,R.H
A=np.genfromtxt(H+'r5461-asassn.csv',delimiter=',',names=True,dtype=None,encoding=None);A=A[A['btjd']>1450];JAN=(A['btjd']>1500)&(A['btjd']<1504.5)
def model(q,t): o=np.argsort(t);y=np.empty(len(t));y[o]=S.light(k,q,t[o],1450,4400)[0];return y
def ground(q,m): return (A['light'][m]-model(q,A['btjd'][m]))/A['err'][m]
TT=np.r_[R.T,A['btjd'][JAN]];OO=np.argsort(TT);FF=np.r_[R.F,A['light'][JAN]];EE=np.r_[S.Z['e'+k],A['err'][JAN]]
FULL={'t'+k:TT[OO],'f'+k:FF[OO],'e'+k:EE[OO]};G=(OO>=len(R.T))
def res(q,s=1.): S.Z=FULL;r=R.S.res(k,q,s);return np.where(np.isfinite(r),r,50.)
def start(a):
    """one start: the wide period lengthened by d days (2026's crossing held), the January nights weighted up first"""
    n,q,d=a;q=np.array(q);q[9]+=d;fr=[i for i in range(20) if i!=8];lo,hi,sc=R.LO+1e-7,R.HI-1e-7,np.array(R.SC);w=np.ones(len(TT))
    for up,s,l,nf in((4.,3.,'soft_l1',8),(2.,2.,'soft_l1',6),(1.,1.,'linear',8)):
        def f(y): x=q.copy();x[fr]=y;r=res(x,s);r[:len(TT)][G]*=up;return r
        q=np.clip(q,lo,hi);q[fr]=least_squares(f,q[fr],bounds=(lo[fr],hi[fr]),x_scale=sc[fr],loss=l,max_nfev=nf).x
    r=res(q);print(n,d,round((r**2).sum(),1),'January',round((r[:len(TT)][G]**2).sum(),1),'of',G.sum(),flush=True);return n,(r**2).sum(),q.tolist()
def do_fit():
    J=json.load(open(H+'r5461-solutions.json'));O={'forward':[],'backward':[]}
    with Pool(4) as p:
        for n,c,q in p.imap_unordered(start,[(n,J[n][0],d) for d in(.055,.085,.03,.11) for n in O],chunksize=1): O[n].append((c,q));O[n].sort();json.dump(O,open(H+'r5461-ground.json','w'))
def _j(a):
    n,c,q=a;q=np.array(q);O=~JAN;m=model(q,A['btjd']);W=(m<.99)&O;r=(A['light']-m)/A['err'];f=(A['light']-1)/A['err'];h=lambda x:np.minimum(x*x,16).sum();return n,c,q.tolist(),h(r[O]),h(f[O]),h(r[W]),h(f[W]),int(W.sum()),m.tolist()
def do_say():
    J=json.load(open(H+'r5461-ground.json'));OLD=json.load(open(H+'r5461-solutions.json'))
    with Pool(4) as p: Z=p.map(_j,[(n,c,q) for n in J for c,q in J[n] if c<1750]+[(n+' (TESS alone)',0,OLD[n][0]) for n in OLD],chunksize=1)
    print(f'{(~JAN).sum()} visits of ASAS-SN left out of the fit; chi2 of each visit capped at 16')
    for n,c,q,a,b,x,y,w,m in Z:
        q=np.array(q);print(f'{n}: chi2 {c:.0f}; left-out visits {a:.0f} (no eclipses at all: {b:.0f}); {w} of them where it wants over 1% missing: {x:.0f} (no eclipses: {y:.0f}); mean wide period {R.mean_period(q):.3f}; speed {R.speed(q):.2f} km/s; '+' '.join(f'{a_}={b_:.4g}' for a_,b_ in zip(S.NAMES,q) if a_!='-'))
    B={s:[z for z in Z if z[0]==s] for s in J};F,K=[np.array(B[n][0][8]) for n in('forward','backward')];d=(F<.975)|(K<.975)
    print('\nvisits in the crossings, 2019 January fitted, the others not (seen; model turning forward, backward)')
    for x,f,k_ in zip(A[d],F[d],K[d]): print(f"  {x['btjd']:.3f} {x['camera']} {x['band']}  {x['light']:.3f} +- {x['err']:.3f}   {f:.3f} {k_:.3f}")
    for n in J:
        E=[S.wide(k,np.array(z[2]),1300,5300) for z in B[n][:3]];print(f'\n{n}: passages (BTJD; the other solutions)')
        for t,w,dp,h in E[0]:
            if dp>4: print(f"  {t:.2f} ({' '.join('%.2f'%min((x[0] for x in e if x[1]==w),key=lambda x:abs(x-t),default=np.nan) for e in E[1:])})  {S.day(t)}  {w}  {dp:.1f}%  {h:.0f} h")
if __name__=='__main__': globals()['do_'+V[0]](*V[1:])

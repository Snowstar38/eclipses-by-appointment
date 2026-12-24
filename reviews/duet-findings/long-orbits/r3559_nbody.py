"""Three-body fit of R3559 (TIC 323135338): its 7 cube primaries and secondaries' times and T14s with sector 94, sector 11's secondary
and sector 66's primary from QLP (r3559-events.csv; 16 times, 16 T14s; floors 1.5 min and 0.08 h).
Newtonian integration (rebound IAS15). Star 1 the 1.7-Msun subgiant (Gaia DR3: M_G 1.9, 6,600 K, 2.7 Rsun), star 2 0.53 Msun from DR4's
e 0.222 and K1 22.7 km/s; A = star 2 in front. An eclipse is the least sky separation b, its T14 the chord 2 sqrt(R^2 - b^2)
over the sky speed with one summed radius R (prior 3.3 +- 0.4 Rsun); light travel of the pair included; e1 prior 0.2215 +- 0.03.
Free: the pair's P1, e cos w, e sin w, mean longitude, cos i; the third star's P2, e2, w2, longitude, cos i2, node, mass (at most
1.2 Msun, since a heavier one would show in the light), and R.
Modes: (none) two-body reference, then random starts over P2 300-3,000 d for BUDGET seconds (default 600); writes r3559-nbody.json
       flat     the best chi2 with the mutual inclination held under 1, 5, 10, 20 deg
       forecast eclipse times and lengths from the solutions within 9 of the best
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3559_nbody.py > reviews/duet-findings/long-orbits/r3559-nbody-output.txt
Needs numpy, pandas, scipy, rebound."""
import sys,os,math,json,time,numpy as np,pandas as pd,rebound,multiprocessing as mp
from scipy.optimize import least_squares
HERE=os.path.dirname(os.path.abspath(__file__)); JS=os.path.join(HERE,'r3559-nbody.json'); BUDGET=float(os.environ.get('BUDGET',600))
BEST=dict(p=[29.574,.147,-.043,-3.093,.012,975.7,-.093,.423,.129,-.155,-.545,-.478,3.077])   # starting inner orbit
seeds=json.load(open(JS)) if os.path.exists(JS) else []
G=2.959122082855911e-4;C=173.1446;RS=0.00465047
M1,M2=1.7,0.53
d=pd.read_csv(os.path.join(HERE,'r3559-events.csv'))
# cube where present, QLP for s94, s11 B and s66 A (cube gap)
use=d[((d.src=='cube')&~((d.sector==66)&(d.kind=='A'))&~((d.sector==11)))|((d.src=='qlp')&(((d.sector==94))|((d.sector==66)&(d.kind=='A'))|(d.sector==11)))].sort_values('btjd')
TT=use.btjd.values;K=use.kind.values;E=np.hypot(use.err_min.values,1.5)/1440;D=use.T14_h.values/24;ED=np.hypot(use.eT14_h.values,.08)/24
EP=2700.;t0s=TT
PAR=['P1','ec','es','l1','ci1','P2','a2','b2','l2','ci2','Om2','lm3','R']
XS=np.array([2e-3,.01,.02,.01,.01,2,.05,.05,.1,.1,.1,.05,.1])
LO=np.array([29.4,-.5,-.5,-20,-.06,100,-.9,-.9,-20,-1,-4,-2.2,2.0]);HI=np.array([29.75,.5,.5,20,.06,8000,.9,.9,20,1,4,.08,5.0])
def sim_(p):
    q=dict(zip(PAR,p));e=math.hypot(q['ec'],q['es']);e2=q['a2']**2+q['b2']**2
    if e>.6 or e2>.85: return None
    s=rebound.Simulation();s.G=G;s.integrator='ias15'
    s.add(m=M1);s.add(m=M2,P=q['P1'],e=e,omega=math.atan2(q['es'],q['ec']),l=q['l1'],inc=math.acos(q['ci1']),Omega=0.)
    s.add(m=10**q['lm3'],P=q['P2'],e=e2,omega=math.atan2(q['b2'],q['a2']),l=q['l2']+q['Om2'],inc=math.acos(q['ci2']),Omega=q['Om2'])
    s.move_to_com();s.t=EP;return s
def st(s):
    a,b=s.particles[0],s.particles[1];return np.array([b.x-a.x,b.y-a.y,b.z-a.z,b.vx-a.vx,b.vy-a.vy,b.vz-a.vz,(M1*a.z+M2*b.z)/(M1+M2),b.ax-a.ax,b.ay-a.ay])
def ev(p,ts,ks):
    s=sim_(p);out=np.full((len(ts),2),np.nan)
    if s is None: return out
    o=np.argsort(np.abs(ts-EP));fw=[i for i in np.argsort(ts) if ts[i]>=EP];bw=[i for i in np.argsort(-ts) if ts[i]<EP]
    for lst in(fw,bw):
        s=sim_(p)
        for i in lst:
            t=ts[i]
            for it in range(12):
                try: s.integrate(t,exact_finish_time=1)
                except Exception: return out
                r=st(s)
                g=r[0]*r[3]+r[1]*r[4];gd=r[3]**2+r[4]**2+r[0]*r[7]+r[1]*r[8]
                dt=-g/gd if gd>0 else -r[0]/r[3]
                dt=max(-2,min(2,dt));t+=dt
                if abs(dt)<1e-6: break
            if (r[2]>0)!=(ks[i]=='A'): continue
            b2=r[0]**2+r[1]**2;v=math.hypot(r[3],r[4]);R=p[-1]*RS
            out[i]=t-r[6]/C, 2*math.sqrt(max(R*R-b2,1e-9))/v
    return out
def res(p,full=False):
    o=ev(p,TT,K);r=np.r_[(TT-o[:,0])/E,(D-o[:,1])/ED]
    r=np.where(np.isfinite(r),np.clip(r,-1e3,1e3),60)
    ex=[(math.hypot(p[1],p[2])-.2215)/.03,(p[-1]-3.3)/.4]
    return np.r_[r,ex]
def free(a):
    seed,P2=a;rng=np.random.default_rng(seed);p=np.array(BEST['p'])
    p[5]=P2;p[6:8]=rng.uniform(-.45,.45,2);p[8]=rng.uniform(-3.14,3.14);p[9]=rng.uniform(-.7,.7);p[10]=rng.uniform(-.8,.8)+(np.pi if rng.random()<.35 else 0);p[11]=rng.uniform(-1.3,0)
    lo,hi=LO.copy(),HI.copy();lo[5],hi[5]=P2*.9,P2*1.11
    try:
        for nf,cut in((12,8000),(20,300),(80,1e9)):
            q=least_squares(res,np.clip(p,lo+1e-6,hi-1e-6),x_scale=XS,bounds=(lo,hi),loss='soft_l1',f_scale=3,max_nfev=nf);p=q.x
            c=float((res(p)**2).sum())
            if c>cut: break
        return c,p.tolist(),P2
    except Exception: return 1e9,None,P2
def mj(p): 
    s1,s2=np.sqrt(1-p[4]**2),np.sqrt(1-p[9]**2);return np.degrees(np.arccos(np.clip(p[4]*p[9]+s1*s2*np.cos(p[10]),-1,1)))
def flat(a):
    jmax,seed,P2=a;rng=np.random.default_rng(seed);p=np.array(BEST['p']);p[5]=P2
    if seed%2: p=np.array(seeds[seed%len(seeds)][1]);p[5]=np.clip(p[5],300,4000)
    else: p[6:8]=rng.uniform(-.45,.45,2);p[8]=rng.uniform(-3.14,3.14)
    p[4]=.015+.02*rng.random();p[9]=p[4]+np.radians(jmax)*.5*rng.uniform(-1,1);p[10]=np.radians(jmax)*.5*rng.uniform(-1,1);p[11]=rng.uniform(-1,0)
    f=lambda q:np.r_[res(q),max(0,mj(q)-jmax)/.3,0.]
    lo,hi=LO.copy(),HI.copy()
    try:
        for nf,cut in((15,8000),(60,1e9)):
            q=least_squares(f,np.clip(p,lo+1e-6,hi-1e-6),x_scale=XS,bounds=(lo,hi),loss='soft_l1',f_scale=3,max_nfev=nf);p=q.x;c=float((res(p)**2).sum())
            if c>cut: break
        return jmax,c,p.tolist(),float(mj(p))
    except Exception: return jmax,1e9,None,0

def show(r): return f'chi2 {r[0]:6.1f}  P2 {r[1][5]:5.0f} d  e2 {math.hypot(r[1][6],r[1][7])**2:.2f}  m3 {10**r[1][11]:.2f} Msun  mutual inclination {mj(r[1]):4.0f} deg  e1 {math.hypot(r[1][1],r[1][2]):.3f}  i1 {math.degrees(math.acos(r[1][4])):.2f}  R {r[1][12]:.2f}'
def run(fn,jobs):
    t=time.time();out=[]
    with mp.Pool(4) as pool:
        for r in pool.imap_unordered(fn,jobs):
            if r[-1] is not None and None not in r: out.append(r)
            if time.time()-t>BUDGET: pool.terminate();break
    return out
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'free'
    if mode=='free':
        b=np.array(BEST['p']);idx=[0,1,2,3,4,12]
        def f0(q): p=b.copy();p[idx]=q;p[11]=-9;return res(p)
        z=min((least_squares(f0,np.r_[29.5714,.147,es,-3.1,ci,3.2],x_scale=XS[idx],bounds=(LO[idx],HI[idx]),max_nfev=40) for es in(-.04,.1,-.1) for ci in(.01,.03)),key=lambda z:z.cost)
        print(f'{len(TT)} times and {len(TT)} T14s; no third body: chi2 {2*z.cost:.1f}',flush=True)
        P=np.exp(np.arange(np.log(300),np.log(3000),.14));out=run(free,[(1000*i+j,p) for i in range(60) for j,p in enumerate(P)])
        out=sorted([(r[0],r[1]) for r in out]);json.dump(out[:60],open(JS,'w'))
        print(f'{len(out)} starts finished; best chi2 {out[0][0]:.1f}; {sum(r[0]<out[0][0]+9 for r in out)} within 9')
        for r in out[:25]: print('  '+show(r))
        k=[r for r in out if r[0]<out[0][0]+9]
        print('within 9 of the best: P2 %.0f-%.0f d, m3 %.2f-%.2f Msun, mutual inclination %.0f-%.0f deg'%(min(r[1][5] for r in k),max(r[1][5] for r in k),min(10**r[1][11] for r in k),max(10**r[1][11] for r in k),min(mj(r[1]) for r in k),max(mj(r[1]) for r in k)))
        r=res(np.array(out[0][1]));n=len(TT);print('best solution, residual/error:');[print(f'  {k_} {t:.3f}  time {a:+.1f}  T14 {c_:+.1f}') for k_,t,a,c_ in zip(K,TT,r[:n],r[n:2*n])]
    elif mode=='flat':
        out=run(flat,[(j,s*7+i,P) for s in range(30) for i,P in enumerate((450,700,1000,1400,2000)) for j in(1,5,10,20)])
        for j in(1,5,10,20):
            for r in sorted([(r[1],r[2]) for r in out if r[0]==j])[:2]: print(f'mutual inclination held under {j} deg: '+show(r))
    else:
        k=[r for r in seeds if r[0]<seeds[0][0]+9];print(len(k),'solutions')
        N=np.arange(37,90)
        for kind,ph in(('A',0),('B',.594)):
            ts=3045.8142+29.57143*(N+ph)
            o=np.array([ev(np.array(r[1]),ts,[kind]*len(ts)) for r in k])
            for i,t in enumerate(ts):
                c=o[:,i];c=c[np.isfinite(c[:,0])]
                if len(c): print(f'{kind} cycle {N[i]} linear {t:.3f}  O-C {np.median(c[:,0]-t)*1440:+.0f} ({(c[:,0].min()-t)*1440:+.0f}..{(c[:,0].max()-t)*1440:+.0f}) min  T14 {np.median(c[:,1])*24:.2f} ({c[:,1].min()*24:.2f}-{c[:,1].max()*24:.2f}) h')

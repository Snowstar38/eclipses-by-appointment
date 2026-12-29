"""R5461 (TIC 187022552): three stars under gravity against its pair's eclipses (QLP, sectors 8 35 62 89) and the crossing of the bright star on 2026 November 26-27 (full-frame images of sector 111), with Gaia DR4's elements as priors.  Pair going round forward or backward: r5461-solutions.json holds three of each, r5461-light.npz the half-hours and ten-minute points near an eclipse.
python3 reviews/duet-findings/triples/r5461.py say    chi2, masses, dates of the crossings, the figure (1 min)
python3 reviews/duet-findings/triples/r5461.py fit SEC   both senses from random starts (4 processes, 8 starts of SEC seconds or one full descent)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,json,time,three_stars as S,t259232393 as M
from scipy.optimize import least_squares
z=np.load(H+'r5461-light.npz');T,F=z['t'],z['f'].astype(float);k='R5461';S.Z={'t'+k:T,'f'+k:F,'e'+k:np.hypot(z['e'],3e-4)}
def speed(q): m=q[0]+q[1]+q[2];a=m**(1/3)*(q[9]/365.25)**(2/3);return 2*np.pi*a*(q[1]+q[2])/m*1.495979e8/(q[9]*86400)/np.sqrt(1-q[11]**2-q[12]**2)
def mean_period(q):
    """from the pair's centre passing in front in 2026 back to 2019: DR4's period is the orbit's mean one, some 0.6 d from the osculating q[9]"""
    R,U,g0=M.path(np.r_[q[:7],q[6],q[6],q[9:]],4372.,1330.,4376.,.05);x=(q[1]*R[:,1,0]+q[2]*R[:,2,0])/(q[1]+q[2])-R[:,0,0];i=np.flatnonzero((x[:-1]*x[1:]<0)&(R[1:,1,2]>0));t=g0+.05*(i-x[i]/(x[i+1]-x[i]));return (t[-1]-t[0])/(len(t)-1)
def pr(q): return np.array([(q[0]-1.5)/.3,(q[4]-S.r1(q[1]))/.05,(q[5]-S.r1(q[2]))/.05,(mean_period(q)-179.276)/.051,(q[10]-4370.74)/.6,(q[11]-.214)/.015,(q[12]-.3706)/.015,q[13]/.0126,q[8]-.5,np.log(q[7]/(q[2]/q[1])**4)/.3,(speed(q)-29.30)/.45,(S.phot(q,.8)-.4196)/.008])
C=S.C[k]=dict(prior=pr,TE=4372.,h=.05,band=0,LO=[.9,.45,.45,1.5,.4,.4,.004,.5,0,178.4,4369.5,.1,.25,-.05,4.03,-.5,-.12,-.12,-.4,-3.3],HI=[2.2,1.,1.,3.5,1.1,1.1,.09,2.,1,181.4,4372.,.33,.5,.05,4.05,1.,.12,.12,.4,3.3],SC=[.05,.03,.03,.05,.03,.03,.002,.05,1,.05,.1,.01,.01,.004,.001,.005,.01,.01,.02,.1]);LO,HI,SC=[np.array(C[n],float) for n in('LO','HI','SC')]
def res(q,s=1.,m=None):
    full=S.Z
    if m is not None: S.Z={n:v[m] for n,v in full.items()}
    try: return S.res(k,q,s)
    finally: S.Z=full
def start(a):
    back,n,TL,base=a;g=np.random.default_rng(100+n);best=(1e99,None);T0=time.time();clip=lambda q:np.clip(q,LO+1e-7,HI-1e-7);cost=lambda q,m:(res(clip(q),2,m).clip(-6,6)**2).sum()
    while time.time()-T0<TL:
        q=np.array(base);q[:3]*=1+g.normal(size=3)*.06;q[4],q[5]=q[1]*1.02,q[2]*1.02;q[3]*=1+g.normal()*.04;q[6]=g.uniform(.015,.03);q[7]=1;q[10]+=g.normal()*.25;q[11]=.214+g.normal()*.01;q[12]=.3706+g.normal()*.01;q[13]=g.normal()*.006;q[18]=g.normal()*.02;q[19]=np.pi*g.choice([-1,1])*.99 if back else g.normal()*.05;q[16]=q[17]=0;P=[]
        for p2 in(4.030,4.034,4.038,4.042):
            for ph in np.arange(0,1,.02): q[14],q[15]=p2,ph;P.append((cost(q,T>4300),p2,ph))
        _,q[14],q[15]=min(P)
        for lo,s,l,nf in((4300,4.,'soft_l1',15),(3700,4.,'soft_l1',15),(2900,3.,'soft_l1',12),(2200,3.,'soft_l1',12),(0,3.,'soft_l1',12),(0,1.,'linear',15)):
            m=T>lo
            if lo in(3700,2900,2200): d=np.linspace(-.006,.006,61);q[14]+=d[int(np.argmin([cost(q+np.eye(20)[14]*x,m) for x in d]))]
            q=clip(least_squares(lambda p:res(p,s,m),clip(q),bounds=(LO,HI),x_scale=SC,loss=l,max_nfev=nf).x)
        v=(res(q)**2).sum()
        if v<best[0]: best=(v,q.tolist())
    return back,best
if __name__=='__main__':
    J=json.load(open(H+'r5461-solutions.json'))
    if sys.argv[1]=='fit':
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as e: R=sorted(e.map(start,[(i%2,i,float(sys.argv[2]),J['forward'][0]) for i in range(8)]),key=lambda w:w[1][0])
        J={n:[[round(v,7) for v in w[1]] for b,w in R if b==i][:3] for i,n in enumerate(('forward','backward'))};json.dump(J,open(H+'r5461-solutions.json','w'),indent=0)
    for n in J:
        for q in np.array(J[n]): r=res(q);x=(T>4370)&(T<4372.3);print(f'{n}: chi2 {(r**2).sum():.0f}, light {(r[:len(T)]**2).sum():.0f} for {len(T)} points, the crossing {(r[:len(T)][x]**2).sum():.0f} for {x.sum()}, lean {M.lean(q):.1f}, mean wide period {mean_period(q):.2f}, speed {speed(q):.1f} km/s  '+' '.join(f'{a}={b:.4g}' for a,b in zip(S.NAMES,q) if a!='-'))
    for n in J:
        E=[S.wide(k,np.array(q),1300,5300) for q in J[n][:2]];print(f'\n{n}: passages (BTJD; second solution)')
        for t,w,d,h in E[0]:
            if d>4: v=[x[0] for x in E[1] if x[1]==w and abs(x[0]-t)<2.5];print(f'  {t:.2f} ({min(v,key=lambda x:abs(x-t),default=np.nan):.2f})  {S.day(t)}  {w}  {d:.1f}%  {h:.0f} h')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    f,a=plt.subplots(1,3,figsize=(14,3.8),facecolor='#fcfcfb')
    for x,(c,h,s) in zip(a,((4371.5,.8,'2026 November 26–27: the pair crosses the star'),(4374.63,.3,'2026 November 30: the pair\'s own eclipse'),(3742.55,.35,'2025 March: the other one'))):
        g=np.arange(c-h,c+h,.003);x.plot((g-c)*24,100*S.light(k,np.array(J['forward'][0]),g,1450,4400)[0],color='#2a78d6',lw=2);m=abs(T-c)<h;x.plot((T[m]-c)*24,100*F[m],'.',color='#0b0b0b',ms=5);x.set_title(s,fontsize=10,loc='left');x.set_xlabel('hours');x.set_facecolor('#fcfcfb');x.grid(color='#e1e0d9',lw=.6);[x.spines[i].set_visible(False) for i in('top','right')]
    a[0].set_ylabel('light (%)');plt.tight_layout();plt.savefig(H+'r5461.png',dpi=100)

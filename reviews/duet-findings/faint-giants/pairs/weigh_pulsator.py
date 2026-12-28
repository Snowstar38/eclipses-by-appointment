"""TIC 61504066 (Gaia DR4 2949272716964862720): a red giant that hides a pulsating star every 37.07 days, weighed by the pulses and the eclipses.
weigh_pulsator.py fetch    QLP's light at full cadence (sectors 6, 7, 33, 87), and cubes 110 and 111 through pairs.py newest (GP=.../B)
weigh_pulsator.py waves    the pulsator's frequencies in sector 87
weigh_pulsator.py clock    how late the pulses come round the orbit: k = their delay over the giant's (81.2 s), in quadrature a check that should be nought; `visits` gives each visit its own clock error, `quad` one steady change of period
weigh_pulsator.py shape    Roche fit (ellc; needs gfortran) of the eclipses with the pulses taken out, over limb darkening, mass ratio and single visits; then the masses"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,pandas as pd;from scipy.optimize import minimize,least_squares;from concurrent.futures import ProcessPoolExecutor
C=os.path.expanduser('~/.cache/duet-giant-pairs/');RAW=C+'raw/';G=2949272716964862720;TIC=61504066;P,T0,K1,EK=37.06862,1483.1276,47.744,.891;F1,F2=7.02084578,8.85898;HF=[(1,0),(2,0),(3,0),(4,0),(0,1),(1,1),(-1,1),(2,1)];CAD={6:1800,7:1800,33:600,87:200,110:1800,111:1800}
AMP=K1*P*86400/2/np.pi/299792.458     # s: the giant's own light travel
def smooth(t,y,w=.5): n=max(1,int(np.ptp(t)/w));x=(t-t[0])/max(np.ptp(t),.1);X=np.c_[np.ones(len(t)),x,x*x,*[np.cos(np.pi*k*x) for k in range(1,n+1)]];return X@np.linalg.lstsq(X,y,rcond=1e-8)[0]
def fetch():
    import fetch as F;os.makedirs(RAW,exist_ok=True)
    for s in(6,7,33,87): a,f,k=F.parse(F.get(TIC,s));np.savez(RAW+f'{TIC}-{s}.npz',t=a,f=f)
def raw(s):
    z=np.load(RAW+f'{TIC}-{s}.npz' if s<99 else C+f'B/late-{G}-{s}.npz');t,f=z['t'],z['f'];return t,f/np.nanmedian(f)
def load(S):
    """pulses only: light outside the giant's eclipse less all that is slower than half a day"""
    O=[]
    for s in S:
        t,f=raw(s);b=(np.abs((t-T0+P/2)%P-P/2)>1.62)&np.isfinite(f)&(f>.7)&(f<1.2);t,f=t[b],f[b]
        for q in np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>.3)+1):
            if len(q)<60 or np.ptp(t[q])<1: continue
            y=f[q]-smooth(t[q],f[q]);g=np.abs(y)<6*1.4826*np.median(np.abs(y-np.median(y)));O.append((np.full(g.sum(),s),t[q][g],y[g]))
    return [np.concatenate(x) for x in zip(*O)]
def waves():
    s,t,r=load([87]);FQ=np.arange(2,40,.004);F=[];e=r.copy()
    for k in range(10):
        p=np.array([abs(np.exp(-2j*np.pi*q*(t-t[0]))@e) for q in FQ])*2/len(t);j=p.argmax();F.append(FQ[j]);X=np.concatenate([[np.cos(2*np.pi*q*t),np.sin(2*np.pi*q*t)] for q in F]).T;c=np.linalg.lstsq(X,r,rcond=None)[0];e=r-X@c;print(f'{FQ[j]:.3f} a day, {1000*np.hypot(*c[-2:]):.2f} ppt, {p[j]/np.median(p[max(0,j-500):j+500]):.0f} times its surroundings')
def setup():
    global S,t,r,ex,V,co,si,W;S,t,r=load(CAD);ex=np.array([CAD[x] for x in S])/86400;V=np.select([S<8,S==33,S==87],[0,1,2],3);a=2*np.pi*(t-T0)/P;co,si=np.cos(a)*AMP/86400,np.sin(a)*AMP/86400;W=np.full(len(t),500.);e,g=model(F1,F2,.9*co,W,True)
    for u in CAD: W[S==u]=1/(1.4826*np.median(np.abs(e[S==u])))
def model(f1,f2,tau,W,ret=False):
    X=[];x=t-2600-tau
    for a,b in HF: q=a*f1+b*f2;w=np.sinc(q*ex);X+=[w*np.cos(2*np.pi*q*x),w*np.sin(2*np.pi*q*x)]
    X=np.array(X).T;g=np.ones(len(t))
    for _ in range(3):
        c=np.linalg.lstsq(X*(g*W)[:,None],r*W,rcond=None)[0];m=X@c
        for u in CAD: j=S==u;g[j]=(m[j]@r[j])/(m[j]@m[j])      # each sector's own share of other stars' light
    e=r-m*g;return (e,g) if ret else ((e*W)**2).sum()
def job(a):
    kind,rs=a;w=W
    if rs is not None: b=np.floor(t);u=np.unique(b);w=W*np.sqrt(pd.Series(np.random.default_rng(rs).multinomial(len(u),np.ones(len(u))/len(u)),u)[b].values)      # days drawn with replacement
    if kind=='visits': fn=lambda x:model(F1,F2+x[0]*5e-5,x[1]*co+x[2]*si+np.array([0,*x[3:]])[V]/1440,w);x0=[0,.9,0,0,0,0];st=[1,.2,.2,.5,.5,.5]
    else: fn=lambda x:model(F1+x[3]*1e-5,F2+x[0]*5e-5,x[1]*co+x[2]*si+x[4]*((t-2600)/1000)**2/1440,w);x0=[0,.9,0,0,0];st=[1,.2,.2,1,.5]
    if kind=='none': g=fn;fn=lambda x:g([x[0],0,0,x[1],x[2]]);x0=[0,0,0];st=[1,1,.5]
    x0=np.array(x0,float);q=minimize(fn,x0,method='Nelder-Mead',options=dict(xatol=.004,fatol=.05,maxfev=700,initial_simplex=np.vstack([x0,x0+np.diag(st)])));return kind,rs,q.fun,q.x
def clock():
    setup();print(len(t),'frames, noise [ppt]',{u:round(1000/W[S==u][0],1) for u in CAD})
    with ProcessPoolExecutor(4) as p: O=list(p.map(job,[('none',None),('quad',None),('visits',None)]+[(k,i) for k in('quad','visits') for i in range(20)]))
    print(f'no swing: chi2 {O[0][2]:.0f}; with it {O[1][2]:.0f} (one steady change of period), {O[2][2]:.0f} (visits free)')
    for k in('quad','visits'):
        x=next(o[3] for o in O if o[0]==k and o[1] is None);b=np.array([o[3] for o in O if o[0]==k and o[1] is not None]);print(k,'k = %.2f +- %.2f, in quadrature %.2f +- %.2f'%(x[1],b[:,1].std(),x[2],b[:,2].std()),'; clock' if k=='quad' else '; visits off by [min]',np.round(x[3:],2))
        if k=='quad': print('   period grows by %.1e of itself a year'%(2*x[4]/1440/1e6*365.25))
LD=.5;Q=1.22
def light():
    D=[]
    for s in(6,7,33,87):
        t,f=raw(s);ph=(t-T0)/P;off=np.abs((ph+.5)%1-.5)*P;tau=.82*AMP/86400*np.cos(2*np.pi*ph)
        for q in np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>.9)+1):
            if np.ptp(t[q])<2: continue
            X=np.concatenate([[np.cos(2*np.pi*(a*F1+b*F2)*(t[q]-tau[q])),np.sin(2*np.pi*(a*F1+b*F2)*(t[q]-tau[q]))] for a,b in HF if (a,b)not in((4,0),(2,1))]).T*np.interp(off[q],[1.,1.6],[0,1])[:,None];x=(t[q]-t[q][0])/np.ptp(t[q]);B=np.array([np.cos(np.pi*k*x) for k in range(max(3,int(np.ptp(t[q])/.6)))]).T;c=np.linalg.lstsq(np.c_[X,B],f[q],rcond=1e-9)[0];y=f[q]-X@c[:X.shape[1]]
            j=np.floor(t[q]/.06).astype(int);u,st=np.unique(j,return_index=True);m=np.diff(np.r_[st,len(j)]);w=m>=.5*np.median(m);D.append((s,(np.add.reduceat(t[q],st)/m)[w],(np.add.reduceat(y,st)/m)[w]))
    return D
def res(p,D):
    """p: radii of giant and pulsator over the orbit, tilt, surface brightness ratio, gravity darkening, heating, clock error, other stars' light in sectors 6-7 and 33 against 87"""
    import ellc;R=[]
    for s,t,y in D:
        try: m=ellc.lc((t-T0-p[6])/P+.5,radius_1=p[0],radius_2=p[1],sbratio=p[3],incl=p[2],t_zero=0,period=1,q=Q,shape_1='roche',shape_2='sphere',ld_1='quad',ld_2='lin',ldc_1=[LD,.15],ldc_2=.35,gdc_1=p[4],heat_1=p[5],grid_1='default',grid_2='default',verbose=0)
        except Exception: return np.full(sum(len(d[1]) for d in D),1e3)
        m=m/np.nanmedian(m);d={6:p[7],7:p[7],33:p[8],87:0}[s];m=(m+d)/(1+d);A=np.c_[m,m*(t-t.mean())/10];R.append((y-A@np.linalg.lstsq(A,y,rcond=None)[0])/.0015)
    return np.nan_to_num(np.concatenate(R),nan=1e3)
def go(a):
    global Q,LD;x0,Q,LD,D=a;return least_squares(res,x0,args=(D,),bounds=([.12,.01,65,.5,0,0,-.2,-.3,-.3],[.36,.12,90,40,1.5,3,.2,.6,.6]),loss='soft_l1',f_scale=2,x_scale=[.01,.003,1,1,.1,.3,.02,.05,.05],diff_step=1e-3,max_nfev=25)
def shape():
    D=light();x=[.27,.03,79,11,.3,.5,0,.05,0];J=[('standard',(x,1.22,.5,D)),('other start',([.32,.036,74,11,.5,.5,0,.05,0],1.22,.5,D)),('less limb darkening',(x,1.22,.35,D)),('more',(x,1.22,.65,D)),('mass ratio 1.05',(x,1.05,.5,D)),('mass ratio 1.45',(x,1.45,.5,D))]+[(f'only sectors {k}',(x[:7]+[0,0],1.22,.5,[d for d in D if d[0] in k])) for k in((6,7),(33,),(87,))]
    with ProcessPoolExecutor(4) as p: O=list(p.map(go,[j[1] for j in J]))
    for (n,_),q in zip(J,O): print(f'{n:22s} cost {q.cost:6.0f}  R_giant/a {q.x[0]:.3f}  R_pulsator/a {q.x[1]:.4f}  tilt {q.x[2]:.1f}  brightness ratio {q.x[3]:.2f}  gravity darkening {q.x[4]:.2f}')
    r=np.random.default_rng(1);n=20000;k=r.normal(.82,.08,n);i=np.radians(r.normal(79.9,.5,n));f=1.0361e-7*r.normal(K1,EK,n)**3*P;M2=f*(1+k)**2/np.sin(i)**3;M1=k*M2;a=215.03*((M1+M2)*(P/365.25)**2)**(1/3);r2=r.normal(.054,.0015,n)
    for nm,v in(('giant [Msun]',M1),('pulsator [Msun]',M2),('giant [Rsun]',a*r.normal(.258,.006,n)),('pulsator [Rsun]',a*r2),('pulsation constant [d]',.142433*np.sqrt(M2/(a*r2)**3))): print(f'{nm:24s} {np.median(v):.3g} +- {v.std():.2g}')
if __name__=='__main__': globals()[sys.argv[1]]()

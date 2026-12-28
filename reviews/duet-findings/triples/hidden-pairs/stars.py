"""Three stars fitted to all the eclipses of five triples that crossings.py turned up: R5074 and R5143 (published before; here a blind test of the method), R5554, R5563 (two readings: b, the third star is behind the pair at BTJD 3365; without b, in front) .
Stars 1 and 2 are the pair, star 3 the wide companion; integrator, discs and parameters are a73_photodyn.py's, overlaps r4920_photodyn.py's.  Light: light.npz, cut by `data` from QLP's raw flux (crossings.py's cache): each crossing whole, and two to six of the
pair's own eclipses a sector, each window with its own line, each sector with its own depth factor (prior 1 +- 0.03).  Soft-l1 loss.  Priors: Gaia's e and K (R5563: its photocentre's size and period), radii near the main sequence for the pair.
  data                      writes light.npz
  search NAME SEC SEED STAGES   random starts on the first stage's sectors, then the other stages after a scan of the pair's period; e.g. search R5554 60 1 '[[71,72],[87],[33]]'
  refine NAME SEC           shakes and refits the best (both add to ~/.cache/duet-hidden-fits/NAME.json)
  free NAME SEC             the same with Gaia's e and K left out, saved nowhere
  save, show, forecast, figure    from solutions.json
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/stars.py STEP   (needs numba, SciPy)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,time,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'..')
import a73_photodyn as A,r4920_photodyn as B
from multiprocessing import Pool
from scipy.optimize import least_squares
NM=A.NM;FT=os.path.expanduser('~/.cache/duet-hidden-fits/');os.makedirs(FT,exist_ok=True);FREE=False
C={ # tic, P1 T1 of the pair, P2, Tc2 (star 3 nearest us; `sup`: farthest), e and K of Gaia, integration's middle, crossings, or light that shows none where one could fall (sector, from, to, order of baseline), first guess of m3 M1 M2 R1 R2 R3 L2 L3, own eclipses a sector and kind
 'R5074':dict(tic=403916758,P1=1.1337248,T1=2917.39836,P2=70.9968,Tc2=2890.0,e2=(.0044,.02),K3=(37.521,.6),T0=2700.,ev=[(24,1965.3,1968.35,1),(25,2000.4,2004.5,1),(58,2888,2892,1),(59,2925.05,2928,1),(79,3455.9,3460,1),(85,3633.2,3636.,1)],g=[1.4,.95,.9,.9,.85,6.,.01,.98],nin=4),
 'R5143':dict(tic=37743815,P1=.9070704,T1=2220.15465,P2=68.76045,Tc2=2224.3,e2=(.326,.03),K3=(45.477,1.),T0=2500.,ev=[(6,1468.2,1471.5,1),(33,2222.6,2226.,1),(87,3666.8,3669.5,1)],g=[1.3,1.0,.65,1.0,.65,5.,.012,.92],nin=6),
 'R5554':dict(tic=139677925,P1=7.7351529,T1=3261.5171,P2=412.50,Tc2=3257.9,e2=(.3921,.04),K3=(28.502,1.),T0=3260.,ev=[(71,3249.8,3259.6,1),(87,3669.7,3674.5,1)],g=[1.3,1.1,.7,1.2,.7,8.,.008,.915],nin=3),
 'R5563':dict(tic=230668688,P1=8.4262527,T1=2815.31148,P2=205.55,Tc2=3365.1,e2=(.1446,.03),K3=(25,20.),T0=3340.,ev=[(75,3363.2,3367.5,1),(15,1711.35,1719.6,1),(15,1722.9,1724.,1),(15,1725.,1733.3,2),(41,2437.5,2446.6,2)],g=[1.1,.9,.8,1.1,.8,1.1,.25,.45],nin=3)}
C['R5563b']=dict(C['R5563'],sup=True)
def data():
    import crossings as K;Z={}
    for n,Q in C.items():
        if n=='R5563b': continue
        d=K.star(Q['tic']);O=[];g=0;P,T1=Q['P1'],Q['T1']
        def add(s,m,o,kind):
            nonlocal g
            c,t,f=d[s];t,f=t[m],f[m].astype(float);dt=np.median(np.diff(t));bw=max(dt,.00695);b=np.floor((t-t[0])/bw+1e-6).astype(int);N=np.bincount(b);k=N>0;tt=(np.bincount(b,t)/np.maximum(N,1))[k];ff=(np.bincount(b,f)/np.maximum(N,1))[k];ff/=np.median(ff[-max(5,len(ff)//6):])
            if len(tt)<8: return
            sd=max(np.median(np.abs(np.diff(ff,2))/6**.5*1.4826),6e-4);md=np.array([np.median(ff[max(0,i-3):i+4]) for i in range(len(ff))]);ok=np.abs(ff-md)<max(8*sd,.012);v=np.full(len(tt),1.);O.append(np.c_[tt,ff,v*sd,v*max(dt,bw),v*g,v*o,v*kind,v*s][ok]);g+=1
        for s,lo,hi,o in Q['ev']: t=d[s][1];add(s,(t>lo)&(t<hi),o,1)
        for s,(c,t,f) in sorted(d.items()):
            for ph in(0,.5 if n!='R5554' else .4465):
                L=[k for k in range(int((t[0]-T1)/P-1),int((t[-1]-T1)/P)+2) if (np.abs(t-(T1+(k+ph)*P))<.06).sum()>(4 if s<27 else 12) and not any(e[0]==s and e[1]-.3<T1+(k+ph)*P<e[2]+.3 for e in Q['ev'])]
                if L:
                    for k in [L[i] for i in np.unique(np.linspace(0,len(L)-1,Q['nin']).astype(int))]: add(s,np.abs(t-(T1+(k+ph)*P))<(.16 if P<2 else .45),1,0)
        Z[n]=np.concatenate(O)
    np.savez_compressed(H+'light.npz',**Z);print({k:v.shape for k,v in Z.items()})
def setup(n):
    global N_,Q,T,Y,S,S0,EX,W,GR,LO,HI,XS,DX,HH,FW,BK
    N_=n;Q=C[n];a=np.load(H+'light.npz')[n.rstrip('b')];T,Y,S,EX,W=a[:,0],a[:,1],a[:,2].copy(),a[:,3],a[:,4].astype(int);S0=S.copy();GR=[];P,T1=Q['P1'],Q['T1']
    for w in np.unique(W): i=np.where(W==w)[0];x=(T[i]-T[i].mean())/max(np.ptp(T[i]),1e-3);GR.append((i,np.vander(x,int(a[i[0],5])+1),a[i[0],6],a[i[0],7]))
    A.T0R=B.TR=Q['T0'];HH=P/16;FW=T.max()-Q['T0']+1;BK=Q['T0']-T.min()+1;P2,Tc=Q['P2'],Q['Tc2'];z=.012 if '5563' in n else .004
    LO=np.array([P*(1-3e-3),T1-.2-.03*P,-.4,-.4,68,P2*(1-z),Tc-1.5,-.8,-.8,84,-60,.3,.15,.1,.15,.1,1.,.0003,.6 if '5563' not in n else .3]);HI=np.array([P*(1+3e-3),T1+.2+.03*P,.4,.4,112,P2*(1+z),Tc+1.5,.8,.8,96,60,8,4,4,5,5,40,.25 if '5563' not in n else .5,.998])
    XS=np.array([1e-5*P,.004,.005,.02,.5,.01,.03,.02,.02,.1,2,.08,.05,.05,.04,.04,.2,.002,.004]);DX=np.array([2e-7*P,1e-4,1e-4,5e-4,.02,2e-4,5e-4,3e-4,3e-4,.004,.04,.004,.004,.004,.003,.003,.01,2e-4,3e-4])
def raw(p,t=None,ex=None):
    x,v,m=A.state(p,Q.get('sup',False));t=T if t is None else t;ex=EX if ex is None else ex;f,b=max(FW,t.max()-Q['T0']+1),max(BK,Q['T0']-t.min()+1)
    K=(*A.track(x,v,m,HH,int(f/HH)+2),*A.track(x,v,m,-HH,int(b/HH)+2));return B.light(t,ex,K[0],K[1],Q['T0'],HH,K[2],K[3],np.array(p[14:17])*A.RS,np.array([1-p[17]-p[18],p[17],p[18]]))
def fitted(p,back=False):
    r=raw(p);o=np.empty(len(r));m=r.copy();SC={}
    for it in(0,1):
        B_=np.empty(len(r))
        for i,V,_,_ in GR: M=V*m[i][:,None]/S[i][:,None];c=np.linalg.lstsq(M,Y[i]/S[i],rcond=None)[0];B_[i]=V@c
        if it: break
        for s in set(g[3] for g in GR):
            i=np.concatenate([g[0] for g in GR if g[3]==s]);a=r[i]-1;w=1/S[i]**2;c=(np.sum(w*a*(Y[i]/B_[i]-1))+1/.03**2)/(np.sum(w*a*a)+1/.03**2);SC[s]=c;m[i]=1+c*a
    o=B_*m;return (o,r,SC) if back else (o,m)
ms=lambda M:M**.9 if M<1.05 else M**1.25
def k3(p): m3,M1,M2=p[11:14];e=math.hypot(p[7],p[8]);return 212.9*(p[5]/1)**(-1/3)*(M1+M2)*math.sin(math.radians(p[9]))/(m3+M1+M2)**(2/3)/math.sqrt(1-e*e)
def pc(p): return ((p[11]+p[12]+p[13])*(p[5]/365.25)**2)**(1/3)*((p[12]+p[13])/(p[11]+p[12]+p[13])-(1-p[18]))
def prior(p):
    e=math.hypot(p[7],p[8]);return np.array([0 if FREE else (e-Q['e2'][0])/Q['e2'][1],0 if FREE else (k3(p)-Q['K3'][0])/Q['K3'][1],(p[14]/ms(p[12])-1)/.35,(p[15]/ms(p[13])-1)/.2,p[2]/(.02 if Q['P1']<3 else .3),p[3]/(.02 if Q['P1']<3 else .3),p[10]/20.,*((((p[12]/p[11]-.8)/.1,(p[5]-Q['P2']*1.002)/.6,(pc(p)-.366)/.015) if Q['tic']==230668688 else ()))])
def res(p):
    m,r=fitted(p);s=np.hypot(S,.004*(1-r)+3e-4);z=(Y-m)/s;return np.r_[z,prior(p)]
def jac(x): f=res(x);return np.array([(res(x+d*np.eye(19)[i])-f)/d for i,d in enumerate(np.where(x+DX<HI,DX,-DX))]).T
def solve(x,n): return least_squares(res,np.clip(x,LO+1e-9,HI-1e-9),jac=jac,bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=3.,max_nfev=n)
def start(rg):
    g=np.array(Q['g'])*np.exp(rg.normal(0,[.2,.25,.25,.2,.2,.3,.3,0]));e=max(1e-3,rg.normal(*Q['e2']));w=rg.uniform(0,2*np.pi);q=Q['P1'];h,k=(0,0) if q<3 else (rg.choice([-1,1])*rg.uniform(.05,.12),rg.choice([-1,1])*rg.uniform(.1,.3)) if q<8 else (rg.normal(0,.005),rg.uniform(-.07,.07))
    return np.r_[q,Q['T1'],h,k,90+rg.normal(0,4),Q['P2'],Q['Tc2']+rg.normal(0,.2),e*math.cos(w),e*math.sin(w),90+rg.normal(0,1.5),rg.normal(0,8),g]
def show(x):
    z=res(x);return ' '.join('%s %.5g'%q for q in zip(NM,x))+'  K3 %.1f e2 %.3f tilt %.1f chi2 %.0f/%d, crossings %s'%(k3(x),math.hypot(x[7],x[8]),B.tilt(x),(z**2).sum(),len(T),[f'{int(s)}:{(z[i]**2).mean():.1f}' for i,_,k,s in GR if k])
def only(secs):
    for i,V,k,s in GR: S[i]=S0[i] if s in secs else 1e3
def staged(a):
    n,sd,sec,order=a;setup(n);rg=np.random.default_rng(sd);t0=time.time();P=[];w=1. if n=='R5554' else .5 if '5563' in n else .1;only(order[0])
    while time.time()-t0<sec*.45:
        try: r=solve(start(rg),12);P.append((r.cost,r.x))
        except Exception: pass
    P=[z[1] for z in sorted(P,key=lambda z:z[0])[:2]]
    for st in range(1,len(order)+1):
        only(sum(order[:st],[]));X=[solve(x,25).x for x in P]
        if st==len(order): return min(((res(x)**2).sum(),x.tolist()) for x in X)
        only(sum(order[:st+1],[]));K=sorted(((np.minimum(res(np.r_[x[0]+d*w,x[1:]])**2,30).sum(),x[0]+d*w,j) for j,x in enumerate(X) for d in np.linspace(-.04,.04,81)));P=[]
        for c,p,j in K:
            if all(abs(p-q[0])>.0021*w for q in P): P.append(np.r_[p,X[j][1:]])
            if len(P)==3: break
def shake(a):
    global FREE
    n,x,sd,sec,FREE=a;setup(n);rg=np.random.default_rng(sd);t0=time.time();b=None
    while time.time()-t0<sec:
        try: r=solve(np.array(b.x if b is not None else x)+(rg.normal(0,1.5,19)*XS if b is not None or sd%4 else 0),10)
        except Exception: continue
        if b is None or r.cost<b.cost: b=r
    return 2*b.cost,b.x.tolist()
load=lambda n:json.load(open(FT+n+'.json')) if os.path.exists(FT+n+'.json') else []
sol=lambda n:np.array(json.load(open(H+'solutions.json'))[n])
def errors(x,N=300):
    """from the curvature of the fit, widened by the scatter left; the scale of the masses is not in it"""
    f=res(x);J=jac(x)/np.sqrt(np.sqrt(1+(f/3)**2))[:,None];w,V=np.linalg.eigh(np.linalg.pinv(J.T@J));k=max(1,(f[:len(T)]**2).clip(0,16).mean())**.5;D=[x+k*(V*np.sqrt(np.clip(w,0,None)))@z for z in np.random.default_rng(0).normal(size=(N,19))]
    q=lambda p:dict(m3=p[11],M1=p[12],M2=p[13],R3=p[16],R1=p[14],R2=p[15],pair_over_star3=(p[12]+p[13])/p[11],e2=math.hypot(p[7],p[8]),K3=k3(p),tilt=B.tilt(p),L3=p[18]);a=q(x);Z=[q(np.clip(p,LO,HI)) for p in D];return '; '.join('%s %.3g +- %.2g'%(c,a[c],np.std([z[c] for z in Z])) for c in a)
iso=lambda t:str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ')
def forecast():
    for n,cut in(('R5554',.045),('R5563b',.16),('R5563',.16)):
        setup(n);x=sol(n);t=np.arange(4400,4830,.01);d=1-raw(x,t,np.full(len(t),.007));e=np.where(np.diff((d>cut).astype(int)))[0];e=e[:len(e)//2*2];print(n,'light down by more than %.3f:'%cut);last=None
        for i,k in zip(e[::2],e[1::2]): print('   ',iso(t[i]),'to',iso(t[k]),'deepest %.3f at %s'%(d[i:k+1].max(),iso(t[i+d[i:k+1].argmax()])))
    setup('R5554');x=sol('R5554');print('R5554, depth of the pair\'s two eclipses (ppt) by year:')
    for y in range(2019,2036):
        t0=(y-2014.94)*365.25
        for g in(0,40):
            t=np.arange(t0+g,t0+g+16,.01);d=1e3*(1-raw(x,t,np.full(len(t),.007)))
            if d.max()<45: i=d.argmax();k=np.abs((t-t[i]+3.87)%7.735-3.87)>1;print('   ',y,'%.1f %.1f'%(d[i],d[k].max()));break
def figure():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;import crossings as K
    f,ax=plt.subplots(3,3,figsize=(15,9.5));ax=ax.ravel();k=0
    for n,ev in(('R5554',(71,87)),('R5563b',(75,)),('R5349',(37,64)),('R5143',(33,87)),('R5074',(58,85))):
        if n!='R5349': setup(n);x=sol(n);m,r,sc=fitted(x,True)
        for s in ev:
            a=ax[k];k+=1
            if n=='R5349': c,t,y=K.star(91997534)[s];w=np.abs(t-{37:2309.67,64:3052.65}[s])<.9;b=np.floor(t[w]*96);u=np.unique(b);a.plot([t[w][b==q].mean() for q in u],[y[w][b==q].mean() for q in u],'.',color='#2a78d6',ms=5);a.set_title(f'R5349, sector {s} (not solved)',fontsize=10);continue
            i=[g[0] for g in GR if g[2] and g[3]==s][0];base=m[i]/(1+sc[s]*(r[i]-1));a.plot(T[i],Y[i]/base,'.',color='#2a78d6',ms=3);a.plot(T[i],m[i]/base,color='#0b0b0b',lw=1);a.set_title(f"{n.rstrip('b')}, sector {s}",fontsize=10)
            if s==71: a.set_xlim(3254.8,3259.7)
            if n=='R5554' and s==87: a.set_xlim(3669.7,3672.6)
    for a in ax: a.set_xlabel('BTJD (d)',fontsize=8);a.tick_params(labelsize=8)
    plt.tight_layout();plt.savefig(H+'crossings.png',dpi=100)
if __name__=='__main__':
    st=sys.argv[1]
    if st in('data','forecast','figure'): globals()[st]()
    elif st=='save': json.dump({n:load(n)[0][1] for n in C if load(n)},open(H+'solutions.json','w'),indent=0)
    elif st=='show':
        for n in C: setup(n);x=sol(n);print(n,show(x));print('   ',errors(x))
    else:
        n,sec=sys.argv[2],float(sys.argv[3])
        with Pool(4) as p: R=sorted(p.map(staged,[(n,int(sys.argv[4])+i,sec,json.loads(sys.argv[5])) for i in range(4)],chunksize=1)) if st=='search' else sorted(p.map(shake,[(n,load(n)[i%min(2,len(load(n)))][1],100+i,sec,st=='free') for i in range(4)],chunksize=1))
        if st!='free': json.dump(sorted(load(n)+[list(r) for r in R])[:40],open(FT+n+'.json','w'))
        setup(n);print(st,n);[print('%.0f'%c,show(np.array(b))) for c,b in R]

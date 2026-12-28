"""R5223 (TIC 6504623): three stars fitted to its TESS light (sectors 43-45 and 71, with the pair's crossing of the giant's face at BTJD 3258.3) and to all its ZTF light (2018-24: the pair's eclipses come and go, and the giant hides the pair on BTJD 3327.7).
Star 1 and star 2 are the pair, near twins whose eclipses alternate every 1.317 d on a 2.634-d orbit; star 3 is the giant.  Integrator, discs and parameters are a73_photodyn.py's, overlaps r4920_photodyn.py's; the shares of light of stars 2 and 3 are free in TESS, g and r.  Gaia's e and K are priors.
  data            r5223-light.npz from QLP's raw flux (crossings.py's cache) and ZTF DR23 (../ztf/ztf_fast.py)
  search SEC SEED random starts;   refine SEC   shaken refits;   blind SEC   the same with ZTF's deep drop of BTJD 3327.7 left out, then foretold   (4 cores; ~/.cache/duet-hidden-fits/R5223*.json)
  scale SEC      the best fit with other masses, and mirrored, refitted
  save, show, orbits (60 yr of tilts and shapes), forecast, figure     from r5223-solution.json (two solutions: the pair's plane leaning either way)
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/r5223.py STEP   (needs numba, SciPy)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,time,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'..')
import a73_photodyn as A,r4920_photodyn as B
from multiprocessing import Pool
from scipy.optimize import least_squares
T0=3290.;A.T0R=B.TR=T0;P,E0=1.316973,2528.7605;P1=2*P;HH=P1/16;FT=os.path.expanduser('~/.cache/duet-hidden-fits/');os.makedirs(FT,exist_ok=True)   # P: from one eclipse to the next; the pair's orbit is twice that
NM=A.NM+['L2g','L3g','L2r','L3r'];N=len(NM)
def data():
    import crossings as K,glob,pandas as pd;O=[];g=0
    def add(t,f,b,o,s,bw):
        nonlocal g
        j=np.floor((t-t[0])/bw+1e-6).astype(int);n=np.bincount(j);k=n>0;q=lambda v:np.array([np.median(v[j==i]) for i in np.where(k)[0]]);tt,ff=(np.bincount(j,t)/np.maximum(n,1))[k],q(f);sd=max(np.median(np.abs(np.diff(ff,2)))/6**.5*1.4826,6e-4);O.append(np.c_[tt,ff/np.median(ff[-6:]),np.full(len(tt),sd),np.full(len(tt),bw),np.full(len(tt),g),np.full(len(tt),o),np.full(len(tt),0),np.full(len(tt),s)]);g+=1
    for s,(c,t,f) in sorted(K.star(6504623).items()):
        f=f.astype(float)
        if s==71:
            for a,b in((3235.5,3240.6),(3240.7,3246.5),(3249.7,3252.9),(3253.55,3259.56)): m=(t>a)&(t<b);add(t[m],f[m],0,1,s,.0208)
            continue
        n=np.arange(math.ceil((t[0]-E0)/P),(t[-1]-E0)/P).astype(int);n=[i for i in n if (np.abs(t-E0-i*P)<.33).sum()>85 and np.abs(t-E0-i*P).min()<.01 and abs(E0+i*P-2486)>1.5]
        for i in np.array(n)[np.linspace(0,len(n)-1,5).astype(int)]: m=np.abs(t-E0-i*P)<.33;add(t[m],f[m],0,1,s,.0208)
    if not glob.glob(os.path.expanduser('~/.cache/duet-ztf-giants/r5223*')): sys.path.insert(0,H+'../../ztf');import ztf_fast;ztf_fast.fetch(pd.DataFrame(dict(source_id=[3401590738107177472],ra=[80.88291139765556],dec=[19.548667118328147],tag=['x'])),'r5223',1)
    d=pd.read_parquet(sorted(glob.glob(os.path.expanduser('~/.cache/duet-ztf-giants/r5223*')))[0]);d['band']=d.band.astype(str)
    for (o,b),q in d.groupby(['obj','band']):
        y=10**(-.4*(q.mag-q.mag.median()));ph=np.abs(((q.t-E0)/P+.5)%1-.5);out=(ph>.13)&(np.abs(q.t-3327.7)>1);sd=1.4826*np.median(np.abs(y[out]-1));k=(y<1+4*sd)&((y>1-5*sd)|~out|(np.abs(q.t-3327.7)<1));O.append(np.c_[q.t,y,np.full(len(q),sd),np.full(len(q),.0004),np.full(len(q),g),np.zeros(len(q)),np.full(len(q),1 if b.endswith('g') else 2),np.zeros(len(q))][k]);g+=1
    Z=np.concatenate(O);np.savez_compressed(H+'r5223-light.npz',Z=Z);print(Z.shape,[(int(i),int((Z[:,4]==i).sum()),round(float(Z[Z[:,4]==i,2][0]),4)) for i in range(g)])
def setup():
    global T,Y,S,EX,BD,GR,LO,HI,XS,DX
    a=np.load(H+'r5223-light.npz')['Z'];T,Y,S,EX=a[:,0],a[:,1],a[:,2].copy(),a[:,3];BD=a[:,6].astype(int);GR=[]
    for w in np.unique(a[:,4]): i=np.where(a[:,4]==w)[0];x=(T[i]-T[i].mean())/np.ptp(T[i]);GR.append((i,np.vander(x,int(a[i[0],5])+1),int(a[i[0],7])))
    LO=np.array([P1-.03,3255.65,-.05,-.05,50,98.,3326.5,-.6,-.6,82,-200,.4,.4,.15,.5,.2,2,0,.3]+[0,.2]*2,float);HI=np.array([P1+.03,3255.85,.05,.05,130,100.,3328.8,.6,.6,98,200,8,5,4,4.5,4,16,.45,.97]+[.45,.97]*2)
    XS=np.array([1e-6,.004,.003,.003,.7,.02,.05,.02,.02,.2,1.,.1,.08,.06,.05,.05,.2,.004,.005]+[.004,.005]*2);DX=np.array([2e-8,1e-4,1e-4,1e-4,.02,5e-4,5e-4,3e-4,3e-4,.004,.04,.004,.004,.004,.003,.003,.01,2e-4,3e-4]+[2e-4,3e-4]*2)
def tr(p,lo,hi): x,v,m=A.state(p[:19],False);return (*A.track(x,v,m,HH,int((hi-T0)/HH)+4),*A.track(x,v,m,-HH,int((T0-lo)/HH)+4))
def raw(p,t=None,ex=None,bd=None,K=None):
    t,ex,bd=(T,EX,BD) if t is None else (t,ex,bd);K=K or tr(p,min(t.min(),T0-5)-1,max(t.max(),T0+5)+1);r=np.empty(len(t));R=np.array(p[14:17])*A.RS
    for b,(l2,l3) in enumerate(((p[17],p[18]),(p[19],p[20]),(p[21],p[22]))):
        i=bd==b
        if i.any(): r[i]=B.light(t[i],ex[i],K[0],K[1],T0,HH,K[2],K[3],R,np.array([1-l2-l3,l2,l3]))
    return r
def fitted(p,back=False):
    r=raw(p);m=r.copy();SC={}
    def base(m):
        o=np.empty(len(m))
        for i,V,_ in GR: M=V*m[i][:,None]/S[i][:,None];o[i]=V@np.linalg.lstsq(M,Y[i]/S[i],rcond=None)[0]
        return o
    b=base(m)
    for s in(43,44,45,71): i=np.concatenate([g[0] for g in GR if g[2]==s]);a=r[i]-1;w=1/S[i]**2;c=(np.sum(w*a*(Y[i]/b[i]-1))+1/.03**2)/(np.sum(w*a*a)+1/.03**2);SC[s]=c;m[i]=1+c*a
    b=base(m);return (b*m,m,b) if back else (b*m,m)
def k3(p): m3,M1,M2=p[11:14];e=math.hypot(p[7],p[8]);return 212.9*p[5]**(-1/3)*(M1+M2)*math.sin(math.radians(p[9]))/(m3+M1+M2)**(2/3)/math.sqrt(1-e*e)
PRO=float(os.environ.get('PRO','.7'));PW=float(os.environ.get('PW','1'));G_=(.3426,.0805,46.45,4.0)
def prior(p): e=math.hypot(p[7],p[8]);return PW*np.array([max(0,math.log(p[13]/p[12]))/.1,(e-G_[0])/G_[1],(k3(p)-G_[2])/G_[3],p[2]/.01,p[3]/.01,((math.degrees(math.atan2(p[8],p[7]))-37.03+180)%360-180)/14.93])
def res(p): m,r=fitted(p);return np.r_[(Y-m)/np.hypot(S,.006*(1-r)*(BD==0)+.03*(1-r)*(BD>0)),prior(p)]
def jac(x): f=res(x);return np.array([(res(x+d*np.eye(N)[i])-f)/d for i,d in enumerate(np.where(x+DX<HI,DX,-DX))]).T
def solve(x,n): return least_squares(res,np.clip(x,LO+1e-9,HI-1e-9),jac=jac,bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=3.,max_nfev=n)
def clock(p):
    """the pair's period turned until its eclipse 276 cycles before T1 falls at E0"""
    p=p.copy()
    for _ in range(4):
        K=tr(p,E0-3,T0+3);X=K[2];d=X[:,1,:]-X[:,0,:];t=T0-HH*np.arange(len(X));z=np.where((d[1:,0]*d[:-1,0]<0)&(d[1:,2]<0))[0];u=d[z,0]/(d[z,0]-d[z+1,0]);c=t[z]-HH*u;c=c[c<p[1]+.3]
        if len(c)<277: return p
        p[0]+=(c[276]-E0)/276
    return p
def apsis(q,x,e):
    """e cos w, e sin w that put star 3 nearest us a share x of the orbit after it was farthest"""
    M=lambda nu:(lambda E:E-e*math.sin(E))(2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2)));W=np.radians(np.arange(-80,90,.5));d=[((M(1.5*math.pi-w)-M(.5*math.pi-w))/2/math.pi)%1-x for w in W];w=W[np.argmin(np.abs(d)+.002*np.abs(W-.65))];return e*math.cos(w),e*math.sin(w)
def start(rg):
    m3=rg.uniform(1.3,3.5);M1=rg.uniform(1.1,1.9);M2=M1*rg.uniform(.85,1.);q=rg.uniform(98.7,99.3);tc=3327.75+rg.uniform(-.1,.1);s=rg.choice([-1,1]);h,k=apsis(q,(tc-3258.35)/q,rg.uniform(.22,.45));lg,lr,lt=.52,.58,.64
    return clock(np.array([P1,3255.745,0,0,90+s*rg.uniform(11,18),q,tc,h,k,90+rg.normal(0,1.),(rg.uniform(8,45) if rg.random()<PRO else rg.uniform(120,170))*-s,m3,M1,M2,rg.uniform(1.2,2),rg.uniform(1.2,2),rg.uniform(4.5,8),(1-lt)/2.05,lt,(1-lg)/2.05,lg,(1-lr)/2.05,lr]))
def cost(x): return np.minimum(np.abs(res(x)),6).sum()
def search(a):
    sd,sec=a;setup();rg=np.random.default_rng(sd);t0=time.time();L=[]
    while time.time()-t0<sec*.35: x=start(rg);L.append((cost(x),x))
    L.sort(key=lambda z:z[0]);o=[];k=0
    while time.time()-t0<sec and k<len(L):
        try: r=solve(clock(L[k][1]),14);o.append((2*r.cost,r.x.tolist()))
        except Exception: pass
        k+=1
    return sorted(o)
def shake(a):
    x,sd,sec=a;setup();rg=np.random.default_rng(sd);t0=time.time();b=None
    while time.time()-t0<sec:
        try: r=solve(np.array(b.x if b is not None else x)+(rg.normal(0,1.5,N)*XS if b is not None or sd%4 else 0),12)
        except Exception: continue
        if b is None or r.cost<b.cost: b=r
    return 2*b.cost,b.x.tolist()
F=lambda t='':FT+f'R5223{t}.json'
load=lambda t='':json.load(open(F(t))) if os.path.exists(F(t)) else []
def show(x): z=res(np.array(x));i=T>3257.7;q=i&(BD==0);return ' '.join('%s %.5g'%v for v in zip(NM,x))+'  K3 %.1f e2 %.3f tilt %.1f chi2 %.0f/%d crossing %.2f z3327 %s'%(k3(x),math.hypot(x[7],x[8]),B.tilt(x),(z**2).sum(),len(T),(z[:len(T)][q]**2).mean(),np.round(z[:len(T)][np.abs(T-3327.76)<.3],1))
DROP=None
def drop(w):
    """the light at T > w[0] and < w[1] no longer counts"""
    global DROP;DROP=w
    if w: S[(T>w[0])&(T<w[1])]=1e4
def scaled(a):
    """the best fit with its masses scaled (radii by the cube root), mirrored or with the pair's sense of turning reversed, and refitted"""
    x,f,mir,sec,w=a;setup();drop(w);x=np.array(x);x[11:14]*=f;x[14:17]*=f**(1/3)
    if mir&1: x[4],x[10]=180-x[4],-x[10]          # the pair's plane mirrored, the wide one kept
    if mir&2: x[4],x[10]=180-x[4],x[10]+(180 if x[10]<0 else -180)   # same line, turning the other way
    x=clock(x);t0=time.time();b=None;rg=np.random.default_rng(int(f*100)+mir)
    while time.time()-t0<sec:
        try: r=solve(x if b is None else b.x+rg.normal(0,1,N)*XS,14)
        except Exception: break
        if b is None or r.cost<b.cost: b=r
        elif b.cost>4000: break
    return (2*b.cost,b.x.tolist()) if b is not None else (9e9,x.tolist())
JS=H+'r5223-solution.json'
sol=lambda:[np.array(x) for x in json.load(open(JS))['solutions']]
iso=lambda t:str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ')
def errors(x,n=300):
    """from the curvature of the fit, widened by the scatter left"""
    f=res(x);J=jac(x)/np.sqrt(np.sqrt(1+(f/3)**2))[:,None];w,V=np.linalg.eigh(np.linalg.pinv(J.T@J));k=max(1,(f[:len(T)]**2).clip(0,16).mean())**.5
    q=lambda p:dict(m3=p[11],M1=p[12],M2=p[13],R1=p[14],R2=p[15],R3=p[16],pair_over_giant=(p[12]+p[13])/p[11],e2=math.hypot(p[7],p[8]),K3=k3(p),tilt=B.tilt(p),i2=p[9]);a=q(x);Z=[q(np.clip(x+k*(V*np.sqrt(np.clip(w,0,None)))@z,LO,HI)) for z in np.random.default_rng(0).normal(size=(n,N))]
    return '; '.join('%s %.3g +- %.2g'%(c,a[c],np.std([z[c] for z in Z])) for c in a)
def spans(x,lo,hi,cut,bd=2):
    t=np.arange(lo,hi,.01);d=1-raw(x,t,np.full(len(t),.007),np.full(len(t),bd,int));w=d>cut;e=np.where(np.diff(np.r_[0,w.astype(int),0]))[0];return [(t[a],t[b-1],d[a:b].max(),t[a+d[a:b].argmax()]) for a,b in zip(e[::2],e[1::2])]
def forecast():
    for n,x in enumerate(sol()):
        print('solution',n+1);print('  the pair\'s eclipses, share of the red light, by year:',' '.join(f'{y}:{min(max([0]+[z[2] for z in spans(x,(y-2014.94)*365.25+g,(y-2014.94)*365.25+g+5.3,.001) if z[1]-z[0]<.4]) for g in(-14,0,14)):.3f}' for y in range(2012,2062)))
        print('  crossings (red light, down by 1% or more for over 0.4 d, or by 3%, while the pair does not eclipse):')
        for a,b,d,c in spans(x,4400,5700,.01): print('    ',iso(a),'to',iso(b),'deepest %.3f at %s'%(d,iso(c)))
def orbits():
    """tilt and shape of both orbits over 60 yr, point masses"""
    for n,x in enumerate(sol()):
        X,V,_=[*A.track(*(lambda s:(s[0],s[1],s[2]))(A.state(x[:19],False)),HH,int(60*365.25/HH)),0];m=x[[12,13,11]]
        def el(r,v,mu): h=np.cross(r,v);R=np.linalg.norm(r,axis=1);e=np.cross(v,h)/mu-r/R[:,None];return h/np.linalg.norm(h,axis=1)[:,None],np.linalg.norm(e,axis=1)
        h1,e1=el(X[:,1]-X[:,0],V[:,1]-V[:,0],A.G*(m[0]+m[1]));c=(m[0]*X[:,0]+m[1]*X[:,1])/(m[0]+m[1]);cv=(m[0]*V[:,0]+m[1]*V[:,1])/(m[0]+m[1]);h2,e2=el(X[:,2]-c,V[:,2]-cv,A.G*m.sum());k=int(365.25/HH)
        t=np.degrees(np.arccos((h1*h2).sum(1)));print('solution',n+1,'\n  year:tilt/e_pair/e_wide/i_pair/i_wide',' '.join('%d:%.1f/%.3f/%.3f/%.0f/%.1f'%(2023.95+y,*(np.median(q[y*k:y*k+k]) for q in(t,e1,e2)),*(np.degrees(np.arccos(np.median(q[y*k:y*k+k,2]))) for q in(h1,h2))) for y in range(0,60,3)))
def figure():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    setup();X=sol();x=X[0];m,r,b=fitted(x,True);f,ax=plt.subplots(2,2,figsize=(14,8.5));ax=ax.ravel();c1,c2,k='#2a78d6','#1f8a4c','#0b0b0b';i=[g[0] for g in GR if g[2]==71][3]
    ax[0].plot(T[i],Y[i]/b[i],'.',color=c1,ms=4);ax[0].plot(T[i],r[i],color=k,lw=1.2);ax[0].set_title('The pair crosses the giant, TESS, Oct-Nov 2023',fontsize=10);ax[0].set_xlabel('BTJD (d)');ax[0].set_ylabel('light')
    t=np.arange(3325,3330.5,.01)
    for bd,c,n in((1,c2,'green'),(2,'#c2410c','red')): q=(BD==bd)&(np.abs(T-3327.75)<2.8);ax[1].errorbar(T[q],Y[q]/b[q],S[q],fmt='o',color=c,ms=5,label=f'ZTF, {n}');ax[1].plot(t,raw(x,t,np.full(len(t),.007),np.full(len(t),bd,int)),color=c,lw=1)
    ax[1].legend(fontsize=8);ax[1].set_title('69 days on, the giant hides part of the pair (two nights of ZTF)',fontsize=10);ax[1].set_xlabel('BTJD (d)')
    y=np.arange(2015,2060,.2);z=[min(max([0]+[q[2] for q in spans(x,(v-2014.94)*365.25+g,(v-2014.94)*365.25+g+5.3,.0005) if q[1]-q[0]<.4]) for g in(-14,0,14)) for v in y];ax[2].plot(y,100*np.array(z),color=k,lw=1.2,label="depth of the pair's eclipses, model")
    ph=np.abs(((T-E0)/P+.5)%1-.5)<.012;q=ph&(BD==2)&(T<3300);ax[2].plot(2014.94+T[q]/365.25,100*(1-Y[q]/b[q]),'o',color='#c2410c',ms=5,label='ZTF red, within 23 min of mid-eclipse');ax[2].legend(fontsize=8);ax[2].set_title('Eclipse seasons of the pair',fontsize=10);ax[2].set_ylabel('per cent of the red light');ax[2].set_xlabel('year')
    j=[g[0] for g in GR if g[2]==44][2];ax[3].plot(T[j],Y[j]/b[j],'.',color=c1,ms=5,label='sector 44, late 2021');ax[3].plot(T[j],r[j],color=k,lw=1);q=(np.abs(T-3241.25)<.33)&(BD==0);ax[3].plot(T[q]-3241.25+T[j].mean(),Y[q]/b[q]-.03,'.',color='#c2410c',ms=5,label='sector 71, late 2023 (lowered by 3%)');ax[3].plot(T[q]-3241.25+T[j].mean(),r[q]-.03,color=k,lw=1);ax[3].legend(fontsize=8);ax[3].set_title('One eclipse of the pair, two years apart',fontsize=10);ax[3].set_xlabel('days')
    for a in ax: a.tick_params(labelsize=8);a.spines[['top','right']].set_visible(False)
    plt.tight_layout();plt.savefig(H+'r5223.png',dpi=95)
if __name__=='__main__':
    st=sys.argv[1]
    if st=='data': data()
    elif st in('search','refine'):
        sec=float(sys.argv[2]);L=load()
        with Pool(4) as p: R=[z for r in p.map(search,[(int(sys.argv[3])+i,sec) for i in range(4)]) for z in r] if st=='search' else p.map(shake,[(L[i%3][1],100+i,sec) for i in range(4)])
        json.dump(sorted(L+[list(r) for r in R])[:60],open(F(),'w'));setup();[print('%.0f'%c,show(np.array(x))) for c,x in sorted(R)[:5]]
    elif st in('scale','blind'):
        L=load();J=[(L[0][1],f,m,float(sys.argv[2]),(3327,3328.5) if st=='blind' else None) for f,m in(((.62,0),(.8,0),(.9,1),(1.,2)) if st=='scale' else((1.,0),(.8,0),(1.,1),(.8,1)))]
        with Pool(4) as p: R=p.map(scaled,J)
        if st=='scale': json.dump(sorted(L+[list(r) for r in R])[:60],open(F(),'w'))
        else: json.dump(sorted(R),open(F('-blind'),'w'))
        setup();[print(j[1:3],'%.0f'%c,show(np.array(x))) for (c,x),j in zip(R,J)]
        if st=='blind': x=np.array(sorted(R)[0][1]);i=np.abs(T-3327.76)<.3;print('BTJD, foretold and seen light:',np.round(np.c_[T[i],raw(x)[i],Y[i]],3).tolist())
    elif st=='save':   # the best fit of each family: the pair's plane leaning one way or the other, with Gaia's K
        L=[z for z in load() if z[0]<2500];a,b=[next(z for z in L if (z[1][4]<90)==u) for u in(True,False)];bl=json.load(open(F('-blind')))[0];json.dump(dict(cost=[a[0],b[0]],solutions=[a[1],b[1]],blind=bl[1]),open(JS,'w'),indent=0)
    elif st=='show':
        setup()
        for x in sol(): print(show(x));print('   ',errors(x))
        x=np.array(json.load(open(JS))['blind']);i=np.abs(T-3327.76)<.3;print('fitted without BTJD 3327-3328.5: BTJD, foretold, seen light',np.round(np.c_[T[i],raw(x)[i],Y[i]],3).tolist())
    elif st in('forecast','orbits','figure'): globals()[st]()

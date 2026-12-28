"""What sits inside the dark discs round the partners of Gaia DR4's lobe-filling giants: the light that goes out when the giant stands in front of its partner, and the edges of that eclipse in TESS.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/heavy_disc.py <step>):
  fetch    ZTF nights, NEOWISE visits and TESS (QLP) light near that place for the disc giants with a mass function over 0.7 Msun: heavy-disc-light.csv.gz, which every later step reads
  clocks   each star's period from ZTF's own light, the light lost with the partner hidden (a trapezoid on a cubic) and the same at two places a quarter orbit off: heavy-disc-stars.csv
  edges    the walls of the eclipse in TESS: when, how long and how deep: heavy-disc-edges.csv
  pixels   which star the light comes from: TESS's images of 4309152855728486272 before and after the wall (sector 80)
  fit STAR T K1 R SR STEPS TAG [cores] [START]   giant, disc and hidden star together (disc_model.py; an ensemble sampler); R +- SR (as a share) is the giant's radius from its light, 0 for none; keeps ~/.cache/duet-heavy-disc/TAG.npz; START, an earlier TAG, goes on from there
  say TAG ...   what a fit gives
  star     what a hydrogen-burning star of the partner's mass would add to the giant's light, against what is seen; and what a black hole's disc would need
  verdicts what this adds to heavy-partners.csv
  show     heavy-disc.png"""
import os;os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import sys,io,time,urllib.request,urllib.error,numpy as np,pandas as pd;from scipy.optimize import least_squares,brentq;from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-heavy-disc/');os.makedirs(C,exist_ok=True);sys.path[:0]=[H,H+'../ztf',H+'../infrared',H+'../novelty'];import disc_model as M
HEAVY,TWIN,BG=4309152855728486272,1978157487242562816,3430457002856349952;NAME={HEAVY:'heavy',TWIN:'twin',BG:'BG Gem',448509553389134848:'NY Cam'};KEY={v:k for k,v in NAME.items()}
TIC={HEAVY:206413262,TWIN:421233598,BG:79963210,448509553389134848:316247089,1964815429034864128:167404195,2929329603266339200:80710386,4505529824353697024:329826632,3070318364377189248:178651062,5618895161187660800:456870185,4472762247521413248:324905143,2239674644270322048:230010525}
SECT={HEAVY:[80],TWIN:[15,56,76],BG:[45,72],2929329603266339200:[87],3070318364377189248:[88],4472762247521413248:[80],2239674644270322048:[14,20,25,74,81]}
QLP='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
def stars(): d=pd.concat([pd.read_csv(H+f) for f in('wide-giants-pool.csv.gz','close-giants-pool.csv.gz')]).drop_duplicates('source_id').set_index('source_id').loc[list(TIC)];d['fm']=1.0361e-7*d.k1**3*d.period*(1-d.eccentricity**2)**1.5;return d
def place(r):
    """BTJD at which DR4's orbit has the giant in front of its partner"""
    e,n=r.eccentricity,1.5*np.pi-np.radians(r.arg_periastron);E=2*np.arctan2(np.sqrt(1-e)*np.sin(n/2),np.sqrt(1+e)*np.cos(n/2));return r.t_periastron+936.875+((E-e*np.sin(E))/2/np.pi)%1*r.period
def light(): return pd.read_csv(H+'heavy-disc-light.csv.gz')
wrap=lambda p:(p+.5)%1-.5
def fetch():
    import ztf_lc as Z,neowise as N;from astropy.io import fits;d=stars();O=[]
    for i,r in d.iterrows():
        for q in Z.lightcurves(r.ra,r.dec,1.5):
            if q['filter'] in 'gr': m=q['mag']-np.median(q['mag']);O.append(pd.DataFrame(dict(source_id=i,band=q['filter'],t=q['t'],f=10**(-.4*m))))
        for s in SECT.get(i,[]):
            x=f'{TIC[i]:016d}';b=None
            for v in('01','02'):
                try: b=urllib.request.urlopen(QLP+f"s{s:04d}/{'/'.join(x[k:k+4] for k in(0,4,8,12))}/hlsp_qlp_tess_ffi_s{s:04d}-{x}_tess_v{v}_llc.fits",timeout=60).read();break
                except urllib.error.HTTPError: pass
            a=fits.open(io.BytesIO(b))[1].data;k=(a['QUALITY']==0)&np.isfinite(a['SAP_FLUX']);t,f=a['TIME'][k].astype(float),a['SAP_FLUX'][k].astype(float);p=wrap((t-place(r))/r.period);k=np.abs(p)<.13;O.append(pd.DataFrame(dict(source_id=i,band=f'T{s}',t=t[k],f=f[k]/np.median(f[k]))))
        print(i,len(O),flush=True)
    a=pd.concat(O);a['n']=np.where(a.band.isin(['g','r']),np.floor(a.t-.2),np.floor(a.t/.02083));a=a.groupby(['source_id','band','n']).agg(t=('t','mean'),f=('f','median')).reset_index().drop(columns='n')
    w=N.fetch([HEAVY,TWIN,BG],8,d.rename(columns=dict(ra='ra_deg',dec='dec_deg')));w=w[w.w2mpro.notna()].assign(n=lambda x:np.floor(x.btjd/1.5));w=w.groupby(['row_id','n']).agg(t=('btjd','mean'),m=('w2mpro','median'),k=('w2mpro','size')).reset_index();w=w[w.k>1];w['f']=10**(-.4*(w.m-w.groupby('row_id').m.transform('median')))
    a=pd.concat([a,w.rename(columns=dict(row_id='source_id'))[['source_id','t','f']].assign(band='w2')]).sort_values(['source_id','band','t']);a['t']=a.t.round(4);a['f']=a.f.round(5);a[['source_id','band','t','f']].to_csv(H+'heavy-disc-light.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(a.groupby(['source_id','band']).size().unstack().to_string())
# ---- the clocks and what goes out
SG=dict(g=.04,r=.022)
def period(a):
    i,r,z=a;P=r.period;w=max(6*(0 if np.isnan(r.period_error) else r.period_error)/P,.004);Ps=P*(1+np.linspace(-w,w,241));D=[]
    for b,g in z[z.band.isin(['g','r'])].groupby('band'): g=g.sort_values('t');m=-2.5*np.log10(g.f.values);D.append((g.t.values,m,1.4826*np.median(np.abs(np.diff(m)))/1.414+.004))
    def cost(p):
        c=0
        for t,m,e in D:
            x=2*np.pi*(t-2300)/p;A=np.column_stack([np.ones(len(t))]+[f(k*x) for k in range(1,9) for f in(np.cos,np.sin)]);k=np.ones(len(t),bool)
            for _ in range(2): q=(m-A@np.linalg.lstsq(A[k],m[k],rcond=None)[0])/e;k=np.abs(q)<5
            c+=np.minimum(q*q,25).sum()
        return c
    v=np.array([cost(p) for p in Ps]);j=v.argmin();lo,hi=max(0,j-5),j+6;q=np.polyfit(Ps[lo:hi]-Ps[j],v[lo:hi],2);n=sum(len(d[0]) for d in D);return i,Ps[j]-np.clip(q[1]/2/q[0],-2*(Ps[1]-Ps[0]),2*(Ps[1]-Ps[0])),(v[j]/n/max(q[0],1e-9))**.5
trap=lambda x,c,w,s:np.clip((w/2-np.abs(x-c))/s+.5,0,1)
def lost(D):
    """trapezoid times cubic, one place and shape for the bands: chi2 gained over the cubics alone, middle, width at half depth, slope, share lost a band"""
    m=len(D);A=[np.stack([x**j for j in range(4)],1) for _,x,_ in D];mod=lambda p,k:(A[k]@p[3+5*k:7+5*k])*(1-p[7+5*k]*trap(D[k][1],p[0],p[1],p[2]));res=lambda p:np.concatenate([(D[k][2]-mod(p,k))/SG[D[k][0]] for k in range(m)]);l0=[np.linalg.lstsq(A[k],D[k][2],rcond=None)[0] for k in range(m)]
    c0=sum(least_squares(lambda w:(D[k][2]-A[k]@w)/SG[D[k][0]],l0[k],loss='soft_l1').cost for k in range(m));B=None
    for c in(-.02,0,.02):
        for w in(.03,.06):
            for s in(.005,.03):
                x0=np.r_[c,w,s,np.concatenate([np.r_[l0[k],.08] for k in range(m)])];v=least_squares(res,x0,loss='soft_l1',x_scale=np.r_[.01,.01,.01,np.tile([.1,1,5,20,.1],m)],bounds=(np.r_[-.045,.012,.002,np.tile([-9,-99,-999,-9999,-.3],m)],np.r_[.045,.1,.08,np.tile([9,99,999,9999,.9],m)]))
                if B is None or v.cost<B.cost: B=v
    return 2*(c0-B.cost),B.x
def clock(a):
    i,r,z=a;_,P,e=period(a);T=place(r);o=dict(source_id=i,tic=TIC[i],G=r.g,fm=r.fm,K1=r.k1,P=P,P_err=e,T_front=T);rng=np.random.default_rng(1)
    def near(c): return [(b,x[k],g.f.values[k]) for b,g in z[z.band.isin(['g','r'])].groupby('band') for x in[wrap((g.t.values-T)/P-c)] for k in[np.abs(x)<.13]]
    D=near(0);c,p=lost(D);S=np.array([lost([(b,x[j],f[j]) for b,x,f in D for j in[rng.integers(0,len(x),len(x))]])[1] for _ in range(16)]);e=S.std(0);o.update(gain=c,middle=p[0],width=p[1],slope=p[2],lost_g=p[7],lost_g_err=e[7],lost_r=p[12],lost_r_err=e[12],gain_off1=lost(near(.25))[0],gain_off2=lost(near(-.25))[0]);return o
def clocks():
    d=stars();z=light()
    with Pool(4) as p: O=p.map(clock,[(i,r,z[z.source_id==i]) for i,r in d.iterrows()],chunksize=1)
    o=pd.DataFrame(O).sort_values('fm',ascending=False);o.round(4).to_csv(H+'heavy-disc-stars.csv',index=False,lineterminator='\n');print(o.round(3).to_string(index=False))
# ---- the walls in TESS
WALL=[(HEAVY,80,-.022,.03,.0102,1),(TWIN,15,-.052,.001,-.0237,-1),(TWIN,56,-.048,.003,-.0236,-1),(TWIN,76,-.044,.006,-.0225,-1),(4472762247521413248,80,-.055,-.018,-.044,-1),(2929329603266339200,87,-.012,.045,.012,1),(2239674644270322048,14,-.075,-.015,-.044,-1),(2239674644270322048,20,-.075,-.015,-.044,-1),(2239674644270322048,25,-.075,-.015,-.044,-1),(2239674644270322048,25,.01,.065,.037,1),(2239674644270322048,74,-.075,-.015,-.044,-1),(2239674644270322048,81,.01,.065,.038,1)]
def wall(t,f,tm,sg,deg):
    X=np.stack([(t-t.mean())**k for k in range(deg+1)],1);s=np.median(np.abs(np.diff(f)))*1.4826/1.414;mod=lambda p:(X@p[3:])*(1-p[2]*(1-M.seg(sg*(t-p[0])/p[1])))
    B=min((least_squares(lambda p:(f-mod(p))/s,np.r_[tm+dt,w,.04,1,np.zeros(deg)],loss='soft_l1',bounds=(np.r_[tm-1,.02,-.2,np.full(deg+1,-5)],np.r_[tm+1,1.5,.5,np.full(deg+1,5)]),x_scale=np.r_[.1,.1,.02,np.full(deg+1,.05)]) for dt in(-.3,0,.3) for w in(.15,.45)),key=lambda v:v.cost);r=(f-mod(B.x))/s;n=max(1,int(.25/np.median(np.diff(t))));m=len(r)//n;red=max(1,r[:m*n].reshape(m,n).mean(1).std()*n**.5);return B.x,np.sqrt(np.diag(np.linalg.inv(B.jac.T@B.jac)))*red,mod
def edges():
    z=light();s=pd.read_csv(H+'heavy-disc-stars.csv').set_index('source_id');O=[]
    for i,k,a,b,c,sg in WALL:
        g=z[(z.source_id==i)&(z.band==f'T{k}')];T,P=s.T_front[i],s.P[i];n=round((g.t.median()-T)/P-(a+b)/2);t0=T+n*P;g=g[(g.t>t0+a*P)&(g.t<t0+b*P)]
        for deg in(1,2) if i in(HEAVY,TWIN) else (2,): p,e,_=wall(g.t.values,g.f.values,t0+c*P,sg,deg);O.append(dict(source_id=i,sector=k,edge='out' if sg>0 else 'in',baseline=deg,mid_btjd=p[0],mid_err=e[0],phase=(p[0]-t0)/P,half_length_d=p[1],half_err=e[1],lost_T=p[2],lost_err=e[2]))
    o=pd.DataFrame(O);o.round(4).to_csv(H+'heavy-disc-edges.csv',index=False,lineterminator='\n');print(o.round(4).to_string(index=False))
def pixels():
    import tess_cube as TC;r0,c0,n=120,1792,17;d=TC.cached_cutout(80,2,4,r0,c0,n,'heavy-disc');t=(d['TSTART']+d['TSTOP'])/2;f=d['flux'].astype(float);ok=(d['DQUALITY']==0)&np.isfinite(f).all((0,1));w=lambda a,b:f[:,:,ok&(t>a)&(t<b)].mean(2);D=w(3484.1,3484.52)-w(3482.,3483.);D-=np.median(np.r_[D[0],D[-1],D[:,0],D[:,-1]]);m=np.median(f[:,:,ok],2);m-=np.percentile(m,10);y,x=np.mgrid[5:9,7:11];s=(slice(5,9),slice(7,11));c=lambda I:(np.clip(I[s],0,None)*y).sum()/np.clip(I[s],0,None).sum(),lambda I:(np.clip(I[s],0,None)*x).sum()/np.clip(I[s],0,None).sum()
    print('sector 80, camera 2, CCD 4: light after the wall (BTJD 3484.10-3484.52) less before it (3482.0-3483.0), electrons/s');print(D[3:12,4:13].round(0).astype(int));print('the star itself, sector median');print(m[3:12,4:13].round(0).astype(int));print('centre of the star (row, column of the cutout) %.2f %.2f, of the light that came back %.2f %.2f'%(c[0](m),c[1](m),c[0](D),c[1](D)));print('share of the star\'s light that came back, within its own pixels: %.3f'%(D[6:9,8:10].sum()/m[6:9,8:10].sum()))
# ---- giant, disc and star together
PAR='log_q inc fill Rd H Rs shift beta star_g star_r star_w2 rim_g rim_r rim_w2 shift0'.split()     # star_*: the hidden star's light over the giant's; rim_*: brightness of the disc's edge over the giant's; shift: the crossing's middle, shift0: the hiding's
LO=np.array([-.5,60,.5,.05,.002,.002,-.05,0,0,0,0,0,0,0,-.04]);HI=np.array([1.6,90,1,.6,.2,.09,.06,.35,1.5,1.5,1,1.5,1.5,1.5,.04]);PH=np.r_[np.linspace(0,.09,13),np.linspace(.11,.36,9),np.linspace(.38,.5,13)];SF=dict(g=.05,r=.028,w2=.022)
CON={HEAVY:dict(out=(.0091,.0010),half=(.45,.10)),TWIN:dict(into=(-.0230,.0008),out=(.0400,.0010),half=(.15,.03))}       # the walls: heavy-disc-edges.csv, the twin's way out from ZTF
def init(i,T,K,R,SR):
    global D,A
    r=stars().loc[i];P=pd.read_csv(H+'heavy-disc-stars.csv').set_index('source_id').P[i];z=light();z=z[(z.source_id==i)&z.band.isin(['g','r','w2'])];D=[(b,((g.t.values-place(r))/P)%1,-2.5*np.log10(g.f.values)) for b,g in z.groupby('band')];A=dict(i=i,T=T,K=K,R=R,SR=SR,P=P,KS=2*np.pi*6.957e5/(P*86400))
def size(x): q=10**x[0];return A['K']/A['KS']*(1+1/q)/np.sin(np.radians(x[1]))       # the separation, Rsun
def parts(x):
    G=M.geometry(10**x[0],x[1],x[2],x[3],x[4],PH);n=G['proj']/(np.pi*G['Rv']**2);return G,{b:(M.giant(G,b,A['T'],x[7])+x[S]*n*G['rim'],x[L]) for b,L,S in(('g',8,11),('r',9,12),('w2',10,13))}
def curve(G,o,x,p,b): return -2.5*np.log10(np.interp(np.abs(wrap(p-x[6])),PH,o[b][0])+o[b][1]*M.seg(-np.interp(np.abs(wrap(p-x[14])),M.FP,G['d'],right=-1.)/x[5]))
def walls(G,x):
    d=G['d']
    if d[0]<=x[5] or d[-1]>=0: return None
    j=np.flatnonzero(d<0)[0];return np.interp(0,[d[j],d[j-1]],[M.FP[j],M.FP[j-1]]),x[5]/((d[j-1]-d[j])/(M.FP[1]-M.FP[0]))*A['P']
def lnp(x):
    if (x<LO).any() or (x>HI).any(): return -np.inf
    G,o=parts(x);c=((x[7]-.12)/.08)**2
    for b,p,m in D:
        y=curve(G,o,x,p,b);k=np.median(m-y)
        for _ in range(2): w=np.abs(m-y-k)<3*SF[b];k=(m-y-k)[w].mean()+k
        c+=2*(np.sqrt(1+((m-y-k)/SF[b])**2)-1).sum()
    W=CON[A['i']];e=walls(G,x)
    if e is None: c+=200+1e3*max(0,x[5]-G['d'][0])
    else: c+=((e[0]+x[14]-W['out'][0])/W['out'][1])**2+((e[1]-W['half'][0])/W['half'][1])**2+(((-e[0]+x[14]-W['into'][0])/W['into'][1])**2 if 'into' in W else 0)
    if A['R']: c+=(np.log(size(x)*G['Rv']/A['R'])/A['SR'])**2
    return -.5*c
def fit(v):
    a=(KEY[v[0]],float(v[1]),float(v[2]),float(v[3]),float(v[4]));steps,tag=int(v[5]),v[6];rng=np.random.default_rng(3);W=48;n=len(LO);t0=time.time()
    with Pool(int(v[7]) if len(v)>7 else 4,init,a) as pool:
        U=rng.uniform;s0=-.006 if a[0]==HEAVY else .007;X=np.array([np.r_[U(0,1.1),U(78,89.5),U(.75,.98),U(.38,.48),U(.01,.08),U(.005,.03),.007,U(.03,.2),U(.05,.3),U(.03,.2),U(0,.1),U(0,.3,3),s0] for _ in range(W*6)])
        if len(v)>8: z=np.load(C+v[8]+'.npz');k=len(z['X'])//2;l=z['L'][k:].ravel();j=rng.choice(np.flatnonzero(l>l.max()-9),W*6);X=np.clip(z['X'][k:].reshape(-1,n)[j]+rng.normal(0,.15,(W*6,n))*z['X'][k:].std((0,1)),LO+1e-6,HI-1e-6)
        L=np.array(pool.map(lnp,X,8));j=np.argsort(-L)[:W];X,L=X[j],L[j];Z,Y=[],[]
        for it in range(steps):
            for h in(0,1):
                u,b=np.arange(h,W,2),np.arange(1-h,W,2)
                if it%2: r=np.array([rng.choice(b,2,False) for _ in u]);g=1. if it%10==1 else 1.19/np.sqrt(2*n);N=X[u]+g*(X[r[:,0]]-X[r[:,1]])+rng.normal(0,1e-4,(len(u),n))*(HI-LO);q=0
                else: r=rng.choice(b,len(u));z=(1+rng.random(len(u)))**2/2;N=X[r]+z[:,None]*(X[u]-X[r]);q=(n-1)*np.log(z)
                m=np.array(pool.map(lnp,N,6));ok=np.log(rng.random(len(u)))<q+m-L[u];X[u[ok]]=N[ok];L[u[ok]]=m[ok]
            Z.append(X.copy());Y.append(L.copy())
            if it%100==99: print(it+1,round(time.time()-t0),'s',round(L.max(),1),round(np.median(L),1),flush=True)
    np.savez(C+tag+'.npz',X=np.array(Z),L=np.array(Y),a=np.array(a[1:]),i=a[0])
def summary(tag,thin=9):
    z=np.load(C+tag+'.npz');i=int(z['i']);init(i,*z['a']);n=len(z['X']);X=z['X'][n//2:].reshape(-1,len(LO));L=z['L'][n//2:].reshape(-1);k=L>L.max()-25;X,L=X[k][::thin],L[k][::thin];q=10**X[:,0];a=size(X.T);Rv=np.array([M.surface(u,f,20,40)[4] for u,f in zip(q,X[:,2])]);Mt=(a/215.03)**3/(A['P']/365.25)**2
    o=pd.DataFrame(X,columns=PAR).assign(q=q,a=a,R_giant=Rv*a,M_giant=Mt/(1+q),M_star=Mt*q/(1+q),R_star=X[:,5]*a,R_disc=X[:,3]*a,H_disc=X[:,4]*a,tilt_over_rim=np.degrees(np.arctan(X[:,4]/X[:,3])));return i,o,X[L.argmax()],L.max()
def say(tags):
    for t in tags:
        i,o,x,l=summary(t);print(f"\n{t}: {NAME[i]}, T {A['T']:.0f} K, K1 {A['K']}, giant's radius {A['R'] or 'free'}; best ln p {l:.1f}; 16, 50, 84%");print(o[['M_star','M_giant','R_giant','R_star','a','inc','q','fill','R_disc','H_disc','tilt_over_rim','star_g','star_r','star_w2','beta']].quantile([.16,.5,.84]).T.round(3).to_string())
# ---- what a star would show
ZAMS=np.array([[1,.7,.89],[1.5,4.8,1.45],[2,16,1.65],[3,80,2.0],[4,240,2.35],[5,540,2.65],[7,1800,3.2],[9,4100,3.75],[10,5700,4.0],[12,1.0e4,4.4],[15,1.95e4,5.0],[20,4.4e4,6.0]])     # mass, light, radius of a star at the start of its hydrogen burning
BC=np.array([[3800,-1.35,1.45],[4000,-1.02,1.32],[4250,-.75,1.18],[4500,-.55,1.05],[4750,-.40,.96],[5000,-.28,.87],[5500,-.14,.68],[6000,-.06,.53],[7000,.01,.33],[8000,0,.19],[9000,-.08,.06],[10000,-.27,-.02],[12000,-.65,-.09],[15000,-1.2,-.16],[18000,-1.65,-.20],[21000,-2.05,-.23],[25000,-2.5,-.26],[30000,-3.0,-.29]])     # temperature, bolometric correction, B-V
def zams(m): l,r=(np.exp(np.interp(np.log(m),np.log(ZAMS[:,0]),np.log(ZAMS[:,k]))) for k in(1,2));return l,r,5772*(l/r**2)**.25
def absolute(L,T): bc,bv=(np.interp(np.log(T),np.log(BC[:,0]),BC[:,k]) for k in(1,2));V=4.74-2.5*np.log10(L)-bc;return V+.6*bv-.1,V-.42*bv+.11     # g, r
def due(f,P,T1,m1,R1=None):
    """partner's mass and the light of a newborn star of that mass over the giant's, green and red"""
    m2=brentq(lambda x:x**3/(x+m1)**2-f,.05,90);R1=R1 or ((m1+m2)*(P/365.25)**2)**(1/3)*215.03*M.egg(m2/m1);l,r,T=zams(m2);g,h=zip(absolute(R1**2*(T1/5772)**4,T1),absolute(l,T));return m2,R1,10**(-.4*(g[1]-g[0])),10**(-.4*(h[1]-h[0]))
T1={HEAVY:6000,TWIN:4600,BG:4500,448509553389134848:4000,1964815429034864128:4700,2929329603266339200:5000,4505529824353697024:5200,3070318364377189248:5000,5618895161187660800:4500,4472762247521413248:4200,2239674644270322048:4900}
def star():
    s=pd.read_csv(H+'heavy-disc-stars.csv').set_index('source_id');print('A newborn star of the partner\'s mass over the giant\'s light (giant full, 0.5-5 Msun, temperatures good to some 10%), and what is seen to go out, as shares of the giant\'s own light');print('%-20s %5s %11s %13s %13s %12s %12s'%('Gaia DR3','f(M)','partner','due, green','due, red','seen, green','seen, red'))
    for i,r in s.iterrows():
        e=np.array([due(r.fm,r.P,T1[i],m) for m in(.5,1,2,3,5)]);S=lambda v:v/(1-v);print('%-20s %5.2f %4.1f - %4.1f %5.2f - %5.2f %5.2f - %5.2f %12.2f %12.2f'%(i,r.fm,e[:,0].min(),e[:,0].max(),e[:,2].min(),e[:,2].max(),e[:,3].min(),e[:,3].max(),S(r.lost_g),S(r.lost_r)),'' if r.gain>50 else '(no eclipse beyond the noise in ZTF)')
    c=pd.read_csv(H+'heavy-disc-edges.csv')
    for tag in[t for t in('heavy-6000','heavy-7500','twin-4600') if os.path.exists(C+t+'.npz')]:
        i,o,_,_=summary(tag);T=A['T'];k=(o.R_star/o.R_giant)**2;tw=c[(c.source_id==i)&(c.baseline==1)].lost_T.mean();print(f'\n{tag}: surface temperature of the hidden star, from its light over the giant\'s and the size its walls give (black bodies; whole disc in sight, half of it)')
        for b,sh in(('g',o.star_g),('r',o.star_r),('T',pd.Series(tw/(1-tw),index=o.index))):
            v=[]
            for part in(1,.5): B=sh/k/part*M.planck(M.UM[b],T);v.append(np.percentile(M.HC/M.UM[b]/np.log1p(1/(M.UM[b]**5*B)),[16,50,84]).round(-2).astype(int))
            print('  ',b,'share %.3f'%sh.median(),*v)
    for m in(8.5,10):
        v=[np.array(absolute(*zams(k)[::2])) for k in(m,m/2)];q=2*10**(-.4*(v[1]-v[0]));print(f'\nTwo equal stars in place of one of {m} Msun: {q[0]:.2f} of its green and {q[1]:.2f} of its red light, each {zams(m/2)[1]:.1f} Rsun wide in radius (one: {zams(m)[1]:.1f})')
    m,R,T=9,3.5*6.957e10,15000;sb=5.67e-5;W=8*np.pi*sb*R**3*T**4/(3*6.674e-8*m*1.989e33);print(f'\nA disc round a black hole of {m} Msun as hot as {T} K at 3.5 Rsun: fed at {W*3.156e7/1.989e33:.1e} Msun/yr if by its own friction, {.1*W*8.988e20:.0e} erg/s at the hole (its Eddington limit {1.26e38*m:.0e}); if lit from the hole, with 5% of the light caught, {4*np.pi*R**2*sb*T**4/.05:.0e} erg/s')
def verdicts():
    h=pd.read_csv(H+'heavy-partners.csv',dtype=str);k=h.source_id.astype('int64');h.loc[k.isin([HEAVY,TWIN]),'verdict']='dark disc with a hot star in it';h.loc[k==2929329603266339200,'verdict']='hidden star eclipsed';h.to_csv(H+'heavy-partners.csv',index=False,lineterminator='\n');print(h.verdict.value_counts().to_string())
GRN,RED,INK,DISC='#2a7f4f','#b5352c','#222222','#8a6d3b'
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;from matplotlib.patches import Ellipse,Circle
    i,o,x,_=summary('heavy-6000');G,cu=parts(x);z=light();S=pd.read_csv(H+'heavy-disc-stars.csv').set_index('source_id');fig=plt.figure(figsize=(14,12.5));gs=fig.add_gridspec(3,6,height_ratios=[.8,1.35,1.05],hspace=.34,wspace=1.0)
    qv=o.median(numeric_only=True)
    for k,(ph,t) in enumerate(((0.,'The giant hides the star'),(.25,'Side by side'),(.5,'The disc crosses the giant'))):
        a=fig.add_subplot(gs[0,2*k:2*k+2]);a.set_facecolor('#0c1020');X,N,_,_,Rv=M.surface(10**x[0],x[2],700,160);l=M.sight(ph,np.radians(x[1]));ex=np.array([l[1],-l[0],0]);ex=np.array([0,1,0]) if np.hypot(l[0],l[1])<1e-6 else ex/np.linalg.norm(ex);ey=np.cross(l,ex);ey=ey if ey[2]>0 else -ey;v=N@l>0;c=np.array([1,0,0]);u0,v0=c@ex,c@ey;tilt=np.cos(np.radians(x[1]));Rd,Hd=x[3],x[4]
        def disc(zo):
            t=np.linspace(0,np.pi,60);a.fill(np.r_[u0+Rd*np.cos(t),u0-Rd*np.cos(t)],np.r_[v0+Hd+Rd*tilt*np.sin(t),v0-Hd-Rd*tilt*np.sin(t)],color=DISC,zorder=zo,lw=0);a.add_patch(Ellipse((u0,v0+Hd),2*Rd,2*Rd*tilt,color='#c9a468',zorder=zo+.1,lw=0));a.add_patch(Circle((u0,v0+Hd*.3),x[5]*1.0,color='#bfe0ff',zorder=zo+.2,lw=0));a.plot([u0],[v0+Hd*.3],'o',ms=13,color='#7fb8ff',alpha=.25,zorder=zo+.15,mew=0)
        disc(1 if ph==0 else 4);a.plot([0],[0],'o',ms=5,color='#fde9a0',zorder=2.9);a.scatter(X[v]@ex,X[v]@ey,s=4,c=(N[v]@l),cmap='YlOrBr_r',vmin=-.6,vmax=1.5,zorder=3,lw=0);a.set_aspect('equal');a.set_xlim((-.62,.62) if k!=1 else (-1.55,.45) if u0<0 else (-.45,1.55));a.set_ylim(-.35,.35) if k!=1 else a.set_ylim(-.56,.56);a.set_xticks([]);a.set_yticks([]);a.set_title(t,fontsize=11.5)
    a=fig.add_subplot(gs[1,:4]);T,P=S.T_front[i],S.P[i];pg=np.linspace(-.25,.75,800)
    for b,col,dy,nm in(('g',GRN,0,'green'),('r',RED,.42,'red'),('w2','#7a4fa3',.80,'infrared')):
        g=z[(z.source_id==i)&(z.band==b)];p=((g.t-T)/P+.25)%1-.25;m=-2.5*np.log10(g.f.values);y=curve(G,cu,x,p.values,b);k0=np.median(m-y);a.plot(p,m-k0+dy,'.',c=col,ms=3.5 if b!='w2' else 8,alpha=.75);a.plot(pg,curve(G,cu,x,pg,b)+dy,'-',c=INK,lw=1.1);a.text(.30,curve(G,cu,x,np.array([.27]),b)[0]+dy+(.16 if b=='g' else .115),nm,color=col,fontsize=10.5,va='center',ha='center')
    a.invert_yaxis();a.set_xlim(-.25,.75);a.set_xlabel('turns of the 95.95-day orbit');a.set_ylabel('magnitudes, shifted apart');a.axvspan(-.031,.0145,color='#7fb8ff',alpha=.18,lw=0);a.annotate('the blue star\ngoes out',(-.020,.10),(-.2,.17),fontsize=10,arrowprops=dict(arrowstyle='-',lw=.8));a.text(.5,-.05,'the disc covers\npart of the giant',ha='center',fontsize=10)
    a=fig.add_subplot(gs[1,4:]);g=z[(z.source_id==i)&(z.band=='T80')&(z.t>3479.8)&(z.t<3484.7)];w,_,mod=wall(g.t.values,g.f.values,3483.6,1,1);f0=w[3]*(1-w[2]);a.plot(g.t-3480,g.f/f0,'.',c='#444',ms=4);tt=np.linspace(g.t.min(),g.t.max(),300);a.plot(tt-3480,(w[3]+w[4]*(tt-g.t.mean()))*(1-w[2]*(1-M.seg((tt-w[0])/w[1])))/f0,'-',c=RED,lw=1.6);a.set_xlabel('days (TESS, June 2024)');a.set_title('Coming back out from behind the giant',fontsize=11.5);a.set_ylabel('light');a.text(.25,1.018,'all of it hidden',fontsize=10);a.annotate('about a day for\nits whole width',(3.6,1.028),(1.25,1.042),fontsize=10,arrowprops=dict(arrowstyle='-',lw=.8))
    a=fig.add_subplot(gs[2,:3]);s=S.sort_values('fm',ascending=False);yy=np.arange(len(s))[::-1]
    for y,(j,r) in zip(yy,s.iterrows()): e=[due(r.fm,r.P,T1[j],m)[2] for m in(.5,1,2,3,5)];a.plot([min(e),max(e)],[y,y],'-',c='#b8c4d6',lw=8,solid_capstyle='butt');v=r.lost_g/(1-r.lost_g);ok=r.gain>50 or j==2239674644270322048;a.plot([max(v,.012) if ok else max(v,.03)],[y],'o' if ok else '<',c=GRN if ok else '#999',ms=8,mfc=GRN if ok else 'none')
    a.set_xscale('log');a.set_xticks([.02,.05,.1,.2,.5,1,2],['2%','5%','10%','20%','50%','100%','200%']);a.minorticks_off();a.set_yticks(yy,[{HEAVY:'the heavy one',TWIN:"BG Gem's twin"}.get(j,NAME.get(j,str(j)[:7]+'…')) for j in s.index],fontsize=9);a.set_xlabel("hidden light over the giant's, green");a.set_title('Seen going out (dots) against a new star of the partner’s mass (bars)',fontsize=11);a.spines[['top','right']].set_visible(False)
    a=fig.add_subplot(gs[2,3:]);j=TWIN;r=S.loc[j]
    for b,col,dy in(('g',GRN,0),('r',RED,.3)): g=z[(z.source_id==j)&(z.band==b)];p=wrap((g.t-r.T_front)/r.P);k=np.abs(p)<.12;a.plot(p[k],-2.5*np.log10(g.f[k])+dy,'.',c=col,ms=4)
    a.invert_yaxis();a.axvspan(-.0236,.0400,color='#7fb8ff',alpha=.18,lw=0);a.set_title("BG Geminorum's twin hides a hot star too",fontsize=11.5);a.set_xlabel('turns of its 44.42-day orbit');a.set_ylabel('magnitudes, shifted apart')
    fig.savefig(H+'heavy-disc.png',dpi=110,bbox_inches='tight')
if __name__=='__main__':
    pd.set_option('display.width',250);v=sys.argv[1:]
    dict(fetch=fetch,clocks=clocks,edges=edges,pixels=pixels,star=star,verdicts=verdicts,show=show,fit=lambda:fit(v[1:]),say=lambda:say(v[1:]))[v[0]]()

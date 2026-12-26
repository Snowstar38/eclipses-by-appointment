"""Impact parameter, radius ratio and scaled orbit of each row in sample.csv from its QLP eclipses, and the companion's surface gravity from them and Gaia's K1:
g2 = (2 pi / P) sqrt(1 - e^2) K1 / ((R2/a)^2 sin i), which needs no mass, radius, temperature or distance of the host (Southworth et al. 2004).
QLP SAP flux (raw aperture light), at most eight sectors of 56-95 (200 s) and, where there are fewer than six, sectors 27-55 (10 min). Every whole primary is
centred by itself on a trapezoid, divided by a line through its shoulders, scaled to the row's median depth sector by sector and stacked in bins of T14/60.
Model: a quadratically limb-darkened disc crossed by a dark one, smeared over the exposure; k, speed, u1, u2 (priors +-0.08 about the host temperature's values)
and a quadratic baseline fitted on a grid of impact parameters 0-1.3; companion light from the tabled second eclipse. The chi2 is divided by the reduced
chi2 and by the 5-bin correlated-noise factor squared, and every quantity is averaged over b with a flat prior. Writes fits.csv (or argv[2] for the rows in argv[1]).
Run from the repository root:  python3 reviews/duet-findings/masses/companions/eclipse_fit.py   (downloads about 4,100 files, then 10 min on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,math,glob,warnings,numpy as np,pandas as pd
os.environ['OMP_NUM_THREADS']='1'
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
from multiprocessing import Pool
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));RT=os.path.join(H,'..','..','..','..');sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import qlp
NB=160;x_=(np.arange(NB)+.5)/NB;mu=np.sqrt(1-x_**2)
def loss(z,k,u1,u2):
    W=x_*(1-u1*(1-mu)-u2*(1-mu)**2);W=W/W.sum();z=np.abs(z)[:,None];r=x_[None,:]
    c=(r*r+z*z-k*k)/np.maximum(2*r*z,1e-9);h=.5/NB
    f=np.where(z+r<=k,1.,np.where((z>=r+k)|(r>=z+k),0.,np.arccos(np.clip(c,-1,1))/np.pi));return (f*W).sum(1)
cg=.5*(1-np.cos(np.linspace(0,np.pi,64)))
def tr(t,k,b,v,u1,u2,sm):      # t, sm in hours
    lo=abs(1-k);zg=np.r_[np.linspace(0,lo,40)[:-1],lo+(1+k-lo)*cg];lg=loss(zg,k,u1,u2)
    return sum(np.interp(np.hypot(b,v*(t+d*sm)),zg,lg,right=0.) for d in(-.4,-.2,0,.2,.4))/5
def trap(x,c,w,ing,d): return -d*np.clip((w/2-np.abs(x-c))/np.maximum(ing*w,1e-4),0,1)
S=pd.read_csv(os.path.join(H,'sample.csv')).set_index('row_id')
E={}
for f in sorted(glob.glob(os.path.join(RT,'reviews','2026-12-*','host-stars.csv'))):
    d=pd.read_csv(f)
    for r in d.itertuples(): E[int(r.tic)]=(r.epoch_btjd,r.period_days,getattr(r,'duration_h',np.nan))
USE={};PROFILE=False
def load(tic):
    L=[]
    for p in sorted(glob.glob(f'{qlp.CACHE}/{tic:016d}_*.fits')):
        try:
            h=fits.open(p);d=h[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)
            s=int(os.path.basename(p).split('_')[1]);t,f=t[ok],f[ok]
            if tic in USE and s not in USE[tic]: continue
            if len(t)>300: L.append((s,t,f/np.median(f)))
        except Exception: pass
    return L
def flat(t,f,win):
    dt=np.median(np.diff(t));n=int(win/dt)|1;n=min(n,len(f)//2|1);return f/median_filter(f,n,mode='nearest')-1
def phase_search(L,P,durs):
    best=(0,None,None)
    T=np.concatenate([a[1] for a in L]);F=np.concatenate([flat(a[1],a[2],1.6 if P>4 else .45*P) for a in L]);ph=(T%P)
    n=int(np.clip(P*24*4,60,4000));b=np.floor(ph/P*n).astype(int)%n;c=np.bincount(b,minlength=n);s=np.bincount(b,F,minlength=n)
    for d in durs:
        w=max(1,int(round(d/24/P*n)))
        cs=np.convolve(np.r_[c[-w:],c,c[:w]],np.ones(w),'same')[w:-w];ss=np.convolve(np.r_[s[-w:],s,s[:w]],np.ones(w),'same')[w:-w]
        z=np.where(cs>0,-ss/np.sqrt(np.maximum(cs,1)),0);i=z.argmax()
        if z[i]>best[0]: best=(z[i],(i+.5)/n*P,d)
    return best
def fetch(ids):
    J=[]
    for r in ids:
        x=[int(q) for q in str(S.secs[r]).split() if q!='nan'];a=[q for q in x if 56<=q<96 and q!=80][-8:];b=[q for q in x if 27<=q<56][-(6-len(a)):] if len(a)<6 else [];J+=[(int(S.tic[r]),q) for q in a+b];USE[int(S.tic[r])]=set(a+b)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(40) as p: list(p.map(lambda a:qlp.get(*a),J))
def job(rid):
    try: return job_(rid)
    except Exception as e: return dict(row_id=rid,note='error '+repr(e)[:80])
def job_(rid):
    r=S.loc[rid];tic=int(r.tic);L=load(tic)
    if not L: return dict(row_id=rid,note='no light curve')
    P=r.eclipse_period_d;ep=E.get(tic);dur=r.dur if np.isfinite(r.dur) else (ep[2] if ep else np.nan)
    if ep: T0=ep[0];P=ep[1]
    else:
        # phase from each block of neighbouring sectors
        z,p0,d0=phase_search([a for a in L if abs(a[0]-L[-1][0])<=2],P,[dur] if np.isfinite(dur) else [2,3,4.5,6.5,9])
        if p0 is None: return dict(row_id=rid,note='no phase')
        tm=np.median(L[-1][1]);T0=p0+P*round((tm-p0)/P)
        if not np.isfinite(dur): dur=d0
    if not np.isfinite(dur): dur=5.
    w=dur/24;sh=(w,.18,r.d1);EV=[]
    slop=lambda t:max(.6*w,.1 if not ep else .06)
    for it in range(2):
        EV=[];pr=None
        for s,t,f in L:
            sm=np.median(np.diff(t));
            for n in range(math.floor((t[0]-T0)/P),math.ceil((t[-1]-T0)/P)+1):
                c=T0+n*P;m=np.abs(t-c)<sh[0]*1.1+slop(t)+.03
                if m.sum()*sm<.8*2*(sh[0]*1.1+slop(t)) or m.sum()<12: continue
                x,y=t[m]-c,f[m];y=y/np.median(y);B0=np.c_[np.ones(len(x)),x/w]
                def q(p,full=False):
                    B=B0*(1+trap(x,p[0],sh[0]*(p[2] if it==0 else 1),sh[1],p[1]))[:,None];co,*_=np.linalg.lstsq(B,y,rcond=None);R=(y-B@co);return (R,co) if full else R
                st=[c0 for c0 in np.linspace(-slop(t),slop(t),9)];g=[((q([c0,sh[2],1])**2).sum(),c0) for c0 in st];c0=min(g)[1]
                z=least_squares(q,[c0,sh[2],1],x_scale=[.01,.1*sh[2],.1],bounds=([-1.3*slop(t),0,.4],[1.3*slop(t),.9,1.8]),loss='soft_l1',f_scale=max(1e-4,1.5*np.median(np.abs(np.diff(y)))))
                R,co=q(z.x,True);sd=1.4826*np.median(np.abs(R));EV.append((s,n,c+z.x[0],z.x[1],z.x[2],sd,sm))
        if not EV: return dict(row_id=rid,note='no whole eclipse')
        e=np.array(EV);md=np.median(e[:,3]);good=(e[:,3]>.6*md)&(e[:,3]<1.6*md)&(e[:,5]<4*np.median(e[:,5]));e=e[good]
        if len(e)==0 or md<3e-4: return dict(row_id=rid,note='no depth')
        if it==0:
            # refine shape from a stack
            X=[];Y=[]
            for s,t,f in L:
                for a in e[e[:,0]==s]:
                    m=np.abs(t-a[2])<1.2*w+.05;x=t[m]-a[2];y=f[m];o=np.abs(x)>.62*w*a[4]
                    if (o&(x<0)).sum()<3 or (o&(x>0)).sum()<3: continue
                    y=y/np.polyval(np.polyfit(x[o],y[o],1),x);X.append(x);Y.append(y)
            if not X: return dict(row_id=rid,note='no stack')
            x,y=np.concatenate(X),np.concatenate(Y)
            z=min((least_squares(lambda p:y-p[3]*(1+trap(x,0,p[0],p[1],p[2])),[w*q0,i0,md,1],x_scale=[.1*w,.05,.1*md,.001],bounds=([.3*w,.01,0,.9],[2*w,.5,.9,1.1]),loss='soft_l1',f_scale=1.5*np.median(e[:,5])) for q0 in(.8,1.1) for i0 in(.08,.3)),key=lambda q:q.cost)
            sh=(z.x[0],z.x[1],z.x[2]);w=sh[0]
            if len(e)>1:
                n=e[:,1];cc=np.polyfit(n,e[:,2],1) if np.ptp(n)>0 else None
                if cc is not None: 
                    res=np.abs(e[:,2]-np.polyval(cc,n));
                    if np.median(res)<.03: P,T0=cc[0],cc[1]
    # stack by cadence, each sector's depth scaled to the median
    ds={s:np.median(e[e[:,0]==s,3]) for s in set(e[:,0])};dm=np.median(e[:,3]);G=[]
    for lo,hi in((0,.004),(.004,.01)):
        X=[];Y=[];W=[]
        for s,t,f in L:
            sm=np.median(np.diff(t))
            if not lo<=sm<hi or s not in ds: continue
            for a in e[e[:,0]==s]:
                m=np.abs(t-a[2])<1.1*w+.04;x=t[m]-a[2];y=f[m];o=np.abs(x)>.55*w
                if (o&(x<0)).sum()<3 or (o&(x>0)).sum()<3: continue
                y=y/np.polyval(np.polyfit(x[o],y[o],1),x);y=1+(y-1)*dm/ds[s];X.append(x*24);Y.append(y);W.append(np.full(len(x),1/max(a[5],1e-5)**2))
        if not X: continue
        x,y,W=map(np.concatenate,(X,Y,W));bw=w*24/60 if hi<.005 else w*24/40;b=np.floor(x/bw).astype(int);u=np.unique(b);P_=[]
        for j in u:
            m=b==j;yy=y[m];ww=W[m]
            if m.sum()<2: continue
            md_=np.median(yy);g=np.abs(yy-md_)<4*1.4826*np.median(np.abs(yy-md_))+1e-6;W1=ww[g].sum();P_.append(((x[m][g]*ww[g]).sum()/W1,(yy[g]*ww[g]).sum()/W1,W1**-.5))
        A=np.array(P_)
        if len(A)>12: G.append((A,24*(200/86400 if hi<.005 else 600/86400)))
    if not G: return dict(row_id=rid,note='no profile')
    if PROFILE: return dict(row_id=rid,G=G,w=w,dm=dm,l2=r.d2 if np.isfinite(r.d2) else 0.,P=P,n=len(e))          # masses/limb-darkening takes the folded eclipse from here
    Te=r.Teff;U1=float(np.interp(Te,[3800,4500,5000,6000,7000,8000],[.40,.46,.40,.28,.20,.16]));U2=float(np.interp(Te,[3800,4500,5000,6000,7000,8000],[.20,.16,.20,.28,.32,.33]))
    l2=r.d2 if np.isfinite(r.d2) else 0.
    es=r.gaia_eccentricity*math.sin(math.radians(r.w)) if np.isfinite(r.w) else 0.;ec=r.gaia_eccentricity;KF=dict(row_id=rid)
    def lin(A,m):
        B=np.c_[np.ones(len(A)),A[:,0]/(12*w),(A[:,0]/(12*w))**2]*(1-m)[:,None]/A[:,2:3];yy=A[:,1]/A[:,2];co,*_=np.linalg.lstsq(B,yy,rcond=None);return yy-B@co
    def res(p,b,sc=1.):
        k,v,u1,u2=p;o=[lin(A,tr(A[:,0],k,b,v,u1,u2,sm)/(1+l2))/sc for A,sm in G];return np.r_[np.concatenate(o),(u1-U1)/.08,(u2-U2)/.08]
    N=sum(len(A) for A,_ in G);k0=math.sqrt(dm/1.15)
    def run(b,p0,sc=1.):
        z=least_squares(res,p0,args=(b,sc),x_scale=[.01,.02*p0[1],.05,.05],bounds=([.005,.01,-.2,-.2],[1.4,50,1.2,1.2]),max_nfev=25);return z
    grid=np.r_[np.arange(0,.7,.1),np.arange(.7,1.3001,.05)];Z=[];p0=None
    for b in grid:
        if b>=1+k0*1.3: break
        cand=[[k0/(1 if b<.8 else 1-.0),2*math.sqrt(max((1+k0)**2-b*b,.05))/(w*24),U1,U2]]
        if p0 is not None: cand=[p0]+(cand if b in(grid[4],grid[9]) else [])
        z=min((run(b,c) for c in cand),key=lambda q:q.cost);p0=list(z.x);Z.append((b,z))
    c=np.array([2*z.cost for _,z in Z]);dof=N-3*len(G)-3;rc=max(1,c.min()/dof)
    # correlated noise: residuals of the best fit in 5-point means
    bi=c.argmin();rr=[];
    k,v,u1,u2=Z[bi][1].x
    for A,sm in G: q=lin(A,tr(A[:,0],k,Z[bi][0],v,u1,u2,sm)/(1+l2));q=q/np.std(q);n5=len(q)//5;rr.append(q[:n5*5].reshape(-1,5).mean(1)*5**.5)
    beta=max(1,np.std(np.concatenate(rr)));sc=(rc)*beta**2
    b=np.array([q for q,_ in Z]);X=np.array([z.x for _,z in Z]);cc=(c-c.min())/sc
    # internal widths at fixed b
    J=Z[bi][1].jac;C=np.linalg.pinv(J.T@J)*sc;sk,sv=math.sqrt(C[0,0]),math.sqrt(C[1,1])
    fb=np.linspace(0,b[-1],400);ci=np.interp(fb,b,cc);k_=np.interp(fb,b,X[:,0]);v_=np.interp(fb,b,X[:,1]);aR=v_*P*24/(2*np.pi)*math.sqrt(1-ec**2)/(1+es)
    cosi=np.minimum(fb*(1+es)/(1-ec**2)/aR,.99);sini=np.sqrt(1-cosi**2);r2=k_/aR;K=r.gaia_K1_kms*1e5
    lg=np.log10(2*np.pi/(P*86400)*math.sqrt(1-ec**2)*K/(r2**2*sini));rho=3*np.pi/(6.6743e-8*(P*86400)**2)*aR**3/1.41
    def st(q,w_): w_=w_/w_.sum();m=(w_*q).sum();return m,math.sqrt((w_*(q-m)**2).sum())
    pw=np.exp(-ci/2)*sini;out=dict(row_id=rid,note='ok',P=P,T0=T0,n_ecl=len(e),n_sec=len(ds),T14_h=w*24,depth=dm,depth_scatter=1.4826*np.median(np.abs(np.array(list(ds.values()))/dm-1)),red_chi2=c.min()/dof,chi2=c.min(),dof=dof,beta=beta,b_best=b[bi],esinw=es,sig_k=sk,sig_v=sv/X[bi,1])
    for nm,q in(('b',fb),('k',k_),('aR',aR),('lg',lg),('lrho',np.log10(rho)),('sini',sini)): out[nm],out[nm+'_e']=st(q,pw)
    out['f_ing']=sh[1];return out
if __name__=='__main__':
    ids=sys.argv[1].split(',') if len(sys.argv)>1 else list(S.index);out=sys.argv[2] if len(sys.argv)>2 else os.path.join(H,'fits.csv')
    fetch(ids);O=[]
    with Pool(4) as p:
        for i,o in enumerate(p.imap_unordered(job,ids,chunksize=4)):
            O.append(o)
    d=pd.DataFrame(O).set_index('row_id').loc[ids].reset_index();d.round(6).to_csv(out,index=False,lineterminator='\n');print(d.note.str[:40].value_counts())
    if len(ids)<40: print(d.drop(columns=['note']).round(3).T.to_string())

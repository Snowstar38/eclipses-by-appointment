"""Pulses of lensed light on Gaia's own dates.  lens.py asks for a lone brightening anywhere; here every sector of a star is added up along DR4's orbit: at each trial of period and date within 2.5 times 1.5 of their errors, a pulse of the forecast height is weighed against none, and the weights are averaged over the trials.  An orbit from astrometry alone leaves two candidate dates a turn, and both are tried.
The light under each trial is measured against a parabola through both shoulders, so starspots do not hide a pulse.  Controls: the same dates shifted by 0.09 to 0.44 of a turn, and the light upside down.  `inject` puts a pulse on each star at a drawn date and counts what comes back.
python3 reviews/duet-findings/white-dwarfs/lens_dates.py elements <lens-elements.csv of the house>   -> lens-dates.csv
python3 reviews/duet-findings/white-dwarfs/lens_dates.py fetch    (after lens.py fetch; 1 min: QLP light where TESS-SPOC has none; plus full-frame cut-outs of the 200 best star-sectors without either, 12 min)
python3 reviews/duet-findings/white-dwarfs/lens_dates.py search > reviews/duet-findings/white-dwarfs/lens-dates-output.txt ; ... inject >> the same   (20 s each)"""
import os,sys,io,pickle,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1';import numpy as np,pandas as pd,numba as nb,urllib3
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor;from scipy.stats import norm
H=os.path.dirname(os.path.abspath(__file__))+'/';D=os.path.expanduser('~/.cache/duet-lens/');PM=None;_E=None;SH=[0,.09,.16,.23,.3,.37,.44]
def E():
    global _E
    if _E is None:
        q=pd.read_csv(H+'lens-sample.csv').set_index('tic');e=pd.read_csv(H+'lens-dates.csv').set_index('tic').join(q[['m1','m2_dark','R1','pulse_ppm','hours','Tmag','ra','dec']]);aR=4.2*e.period**(2/3)*(e.m1+e.m2_dark)**(1/3)/e.R1
        e['s0']=np.hypot(1.5/e.significance*e.period/2/np.pi,e.eccentricity_error*e.period/2/np.pi);c,s=np.cos(np.radians(e.inclination))*aR,np.sin(np.radians(e.inclination))*np.radians(e.inclination_error.clip(lower=.05))*aR;e['pb']=norm.cdf((1-c)/s)-norm.cdf((-1-c)/s);_E=e   # pb: chance that the white dwarf crosses the star
    return _E
@nb.njit(cache=True)
def poly(t,f,T,W,g):
    n=len(g);y=np.full(n,np.nan);s=np.full(n,np.nan);r=np.full(n,np.nan)
    for i in range(n):
        c=g[i];a=np.searchsorted(t,c-.58*T-W);b=np.searchsorted(t,c+.58*T+W);L=.58*T+W
        M=np.zeros((3,3));v=np.zeros(3);nl=0;nr=0;ni=0;si=0.
        for j in range(a,b):
            x=(t[j]-c)/L;ax=abs(t[j]-c)
            if ax>.58*T:
                p=(1.,x,x*x)
                for k in range(3):
                    v[k]+=p[k]*f[j]
                    for l in range(3): M[k,l]+=p[k]*p[l]
                if x<0: nl+=1
                else: nr+=1
            elif ax<.5*T: ni+=1
        if nl<.7*W*48 or nr<.7*W*48 or ni<.8*T*48: continue
        q=np.linalg.solve(M,v);sn=0.;so=0.;no=0
        for j in range(a,b):
            x=(t[j]-c)/L;d=f[j]-(q[0]+q[1]*x+q[2]*x*x);ax=abs(t[j]-c)
            if ax<.5*T: sn+=d;si+=d*d
            elif ax>.58*T: so+=d*d;no+=1
        y[i]=sn/ni;s[i]=np.sqrt(so/(no-3));r[i]=np.sqrt(max(si/ni-(sn/ni)**2,0))/s[i]
    return y,s,r
def box(t,f,T):
    W=max(.7*T,.4);g=np.arange(t[0]+T/2+.3,t[-1]-T/2-.3,1/24.);y,s,r=poly(t,f,T,W,g);k=np.isfinite(y);return g[k],y[k],s[k],r[k]

def qlp(a):
    from astropy.io import fits
    i,s=a;t=f'{int(i):016d}'
    for v in((2,1) if 74<=s<=79 else (1,)):
        u=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[:4]}/{t[4:8]}/{t[8:12]}/{t[12:]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v{v:02d}_llc.fits'
        for _ in range(4):
            try:
                r=PM.request('GET',u,timeout=40)
                if r.status in(200,403,404): break
            except Exception: r=None
        if r is not None and r.status==200: break
    else: return None
    d=fits.open(io.BytesIO(r.data))[1].data;ok=np.isfinite(d['TIME'])&np.isfinite(d['SAP_FLUX'])&((d['QUALITY']&~4096)==0)
    if ok.sum()<200: return None
    k=np.floor(d['TIME'][ok]*48).astype(int);c=np.flatnonzero(np.diff(k))+1;return i,s,np.array([[np.nanmedian(v) for v in np.split(d[n][ok].astype(float),c)] for n in('TIME','SAP_FLUX','SAP_FLUX','SAP_X','SAP_Y')])
def job(L):
    global PM;PM=urllib3.PoolManager(maxsize=16,num_pools=1,retries=False)
    with ThreadPoolExecutor(12) as p: return [r for r in p.map(qlp,L) if r]
def star(a):
    i,LL=a
    if i not in E().index: return []
    r=E().loc[i];T=r.hours/24;P=[]
    for (_,s,(t,f,sap,c1,c2)) in LL:
        if len(t)<300: continue
        f=f/np.nanmedian(f)
        for iu,u in enumerate((.6,.8,.98)):
            g,y,sc,rat=box(t,f,u*T)
            if len(g)<50: continue
            e=max(1.48*np.median(abs(y-np.median(y))),np.quantile(abs(y),.9)/1.645,50e-6);loc=np.maximum(e,e*sc/np.median(sc));y=np.where(rat<1.8,y,0);e=np.where(rat<1.8,loc,loc*3)
            P.append((iu,s,g,y,e))
    if not P: return []
    out=[]
    dp=np.linspace(-2.5,2.5,21);d0=np.linspace(-2.5,2.5,41);DP,D0=np.meshgrid(dp*r.period_error*1.5,d0*r.s0*1.5,indexing='ij');pr=np.exp(-.5*(dp[:,None]**2+d0[None]**2));pr/=pr.sum()
    for sh in SH:
        for w,(k,c0) in zip(((.5,.5) if 'mirror' in str(r.omega_sign) else (1,)),(('a',r.conj_a_btjd),('b',r.conj_b_btjd))):
            best={}
            for iu in range(3):
                nu=np.zeros_like(DP);de=np.zeros_like(DP);n=np.zeros_like(DP)
                for (j,s,g,y,e) in P:
                    if j!=iu: continue
                    for N in range(int((g[0]-c0-60)//r.period)-1,int((g[-1]-c0+60)//r.period)+2):
                        tc=c0+sh*r.period+D0+N*(r.period+DP)
                        q=np.searchsorted(g,tc);q=np.clip(q,0,len(g)-1);ok=abs(g[q]-tc)<.06
                        if not ok.any(): continue
                        ee=np.broadcast_to(e,g.shape)[q];nu+=np.where(ok,y[q]/ee**2,0);de+=np.where(ok,1/ee**2,0);n+=ok
                best[iu]=(nu,de,n)
            for hh in(1,-1):
                BF=0;m=(-9,)
                for iu,(nu,de,n) in best.items():
                    A=hh*r.pulse_ppm*.93e-6
                    F=np.divide(nu,de,out=np.zeros_like(nu),where=de>0)/(A)
                    l=A*nu-A*A*de/2;l=np.where((F>.5)&(F<1.5),np.minimum(l,80),np.minimum(l,0));BF+=(pr*np.exp(l)).sum()/3
                    v=np.where(de>0,l+np.log(pr),-99);j=np.unravel_index(v.argmax(),v.shape)
                    if v[j]>m[0]: z=hh*nu[j]/max(de[j],1e-9)**.5;m=(v[j],z,F[j]*r.pulse_ppm,n[j],r.period+DP[j],c0+D0[j],iu,A*A*de[j])
                cov=(pr*(best[0][1]>0)).sum();fs=(pr*np.sqrt(best[0][1])).sum()*r.pulse_ppm*.93e-6;out.append((i,sh,k,hh,w,r.pb,np.log(1-r.pb+r.pb*BF),np.log(max(BF,1e-9)),cov,fs,*m[1:]))
    return out
def inject_one(a):
    i,L=a
    if i not in E().index: return None
    r=E().loc[i];g=np.random.default_rng(int(i)%2**31);o=[]
    for _ in range(3):
        k='a' if ('mirror' not in str(r.omega_sign) or g.uniform()<.5) else 'b';P=r.period+g.normal()*r.period_error;c0=(r.conj_a_btjd if k=='a' else r.conj_b_btjd)+g.normal()*r.s0;b=g.uniform(0,1);T=r.hours/24*np.sqrt(max(1-b*b,.02));M=[];hit=0
        for (i_,s,D) in L:
            D=D.copy();n=np.round((np.nanmean(D[0])-c0)/P)
            for m in(n-1,n,n+1):
                x=abs(D[0]-c0-m*P)<T/2;hit+=x.sum();md=np.nanmedian(D[1]);D[1][x]+=md*r.pulse_ppm*.93e-6
            M.append((i_,s,D))
        if hit<5: o.append(-9);continue
        d=[z for z in star((i,M)) if z[1]==0 and z[3]==1];o.append(max(z[7] for z in d) if d else -9)
    return i,r.pb,np.mean(np.array(o)>4)

def elements(p):
    e=pd.read_csv(p);e=e[e.tic.notna()].sort_values('significance').drop_duplicates('tic',keep='last');e[['source_id','tic','significance','period','period_error','eccentricity','eccentricity_error','inclination','inclination_error','conj_a_btjd','conj_b_btjd','omega_sign']].sort_values('tic').to_csv(H+'lens-dates.csv',index=False,lineterminator='\n')
def plan():
    from tess_stars2px import tess_stars2px_function_entry as tp
    e=E();e=e[e.pb>.03];z=tp(e.index.values,e.ra.values,e.dec.values);d=pd.DataFrame(dict(tic=z[0],sector=z[3]));d=d[d.sector.between(1,110)].join(e,on='tic');A=pickle.load(open(D+'spoc.pkl','rb'));m={}
    for a in A: m.setdefault(a[1],[]).append((a[2][0][0],a[2][0][-1]))
    k=sorted(m);b=np.interp(range(1,99),k,[min(x[0] for x in m[s]) for s in k]);b=np.r_[b,b[-1]+27*np.arange(1,14)];lo=b[d.sector.values-1]+.5;c=0;mir=d.omega_sign.str.contains('mirror').values
    for w,x in((np.where(mir,.5,1),d.conj_a_btjd.values),(np.where(mir,.5,0),d.conj_b_btjd.values)): P=d.period.values;tc=x+np.round((lo+12-x)/P)*P;s=1.5*np.hypot(d.s0,(tc-936)/P*d.period_error);c=c+w*(norm.cdf((lo+24-tc)/s)-norm.cdf((lo-tc)/s))
    F=15000*10**(-.4*(d.Tmag-10));n=1.3e6*np.sqrt(F*1800+432000)/(F*1800);sn=d.pulse_ppm*.93/np.hypot(n*np.sqrt(1.5/(d.hours*1.7)),200);d['y']=d.pb*c*(sn>4);h={(a[0],a[1]) for a in A};return d[[(i,s) not in h for i,s in zip(d.tic,d.sector)]].sort_values('y',ascending=False)
def cube(a):
    sys.path.insert(0,H+'../triples/compact');import psf;i,s,ra,de=a
    try: psf.frames(str(i),s,ra,de);t,y=psf.star(str(i),s,ra,de,30);k=np.isfinite(y)&(y>0);return i,s,np.array([t[k],y[k],y[k],0*y[k],0*y[k]])
    except Exception: return None
def fetch():
    q=plan();a=q[(q.sector<=98)&(q.y>.0005)];L=[(int(i),int(s)) for i,s in zip(a.tic,a.sector)]
    with ProcessPoolExecutor(4) as p: O=[y for x in p.map(job,[L[i::60] for i in range(60)]) for y in x]
    h={(o[0],o[1]) for o in O};a=q[[(i,s) not in h for i,s in zip(q.tic,q.sector)]&((q.sector>98)|(q.Tmag>13.5))].head(200)
    with ProcessPoolExecutor(6) as p: C=[c for c in p.map(cube,[(int(r.tic),int(r.sector),r.ra,r.dec) for r in a.itertuples()]) if c]
    pickle.dump(O+C,open(D+'more.pkl','wb'));print(len(O),'star-sectors from QLP,',len(C),'from the full frames')
def stars():
    G={}
    for a in pickle.load(open(D+'spoc.pkl','rb'))+pickle.load(open(D+'more.pkl','rb')): G.setdefault(a[0],[]).append(a)
    return [(i,L) for i,L in G.items() if i in E().index]
def search():
    G=stars()
    with ProcessPoolExecutor(4) as p: O=[y for x in p.map(star,G,chunksize=20) for y in x]
    d=pd.DataFrame(O,columns='tic shift conj sign w pb lnpost lnBF cov fsn z ppm passes P T0 iu info'.split());k=d.pb>.02;t=d['shift']==0;print(len(G),'stars,',sum(len(L) for _,L in G),'star-sectors; ln of the weight for a pulse against none, pulses up | light upside down; on Gaia\'s dates, and the mean of six shifted sets')
    for th in(1,2,3,4,6): n=lambda a,h:(a&k&(d.sign==h)&(d.lnBF>th)).sum();print(f'  over {th}: {n(t,1)} | {n(t,-1)};  shifted {n(~t,1)/6:.1f} | {n(~t,-1)/6:.1f}')
    c=d[t&(d.sign==1)].sort_values('lnpost',ascending=False).head(8)[['tic','conj','pb','lnBF','z','ppm','passes','P','T0']].join(E()[['period','period_error','pulse_ppm','hours','Tmag']],on='tic').round(4);print(c.to_string(index=False))
def inject():
    global SH;SH=[0];G=stars()
    with ProcessPoolExecutor(4) as p: R=[x for x in p.map(inject_one,G,chunksize=15) if x]
    d=pd.DataFrame(R,columns=['tic','pb','back']);d['y']=d.pb*d.back;print(f'pulses put in, one a star, three draws: {100*d.back.mean():.1f}% come back over 4; times each star\'s chance of a crossing: {d.y.sum():.2f} lensing stars expected, {d[d.tic!=272090787].y.sum():.2f} besides TIC 272090787')
if __name__=='__main__': globals()[sys.argv[1]](*sys.argv[2:])

"""One-off brightenings of the stars of lens-sample.csv (partners of a white dwarf's weight within 3.5 deg of edge-on): a white dwarf in front adds 2 (R_E/R1)^2 of light, less what it covers.
TESS-SPOC full-frame light (PDCSAP, half-hour medians); a box of 0.65-1 times the longest crossing against a line through both shoulders, brightening and, as the control, dimming.  `cen` is how far the star's centre of light moves or slides during it, in widths: an asteroid crossing the aperture slides it.
python3 reviews/duet-findings/white-dwarfs/lens.py fetch    (network, 5 min -> ~/.cache/duet-lens/spoc.pkl)
python3 reviews/duet-findings/white-dwarfs/lens.py search > reviews/duet-findings/white-dwarfs/lens-output.txt    (20 s; writes lens-events.csv).  Needs tess-point 0.9.5.post1."""
import os,sys,io,pickle,warnings;warnings.filterwarnings('ignore');import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';D=os.path.expanduser('~/.cache/duet-lens/');os.makedirs(D,exist_ok=True);C=('TIME','PDCSAP_FLUX','SAP_FLUX','MOM_CENTR1','MOM_CENTR2');PM=None;Q=pd.read_csv(H+'lens-sample.csv').set_index('tic')
def one(a):
    from astropy.io import fits
    i,s=a;t=f'{int(i):016d}';u=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tess-spoc/s{s:04d}/target/{t[:4]}/{t[4:8]}/{t[8:12]}/{t[12:]}/hlsp_tess-spoc_tess_phot_{t}-s{s:04d}_tess_v1_lc.fits'
    for _ in range(4):
        try:
            r=PM.request('GET',u,timeout=40)
            if r.status in(403,404): return None
            if r.status==200: break
        except Exception: pass
    else: return None
    d=fits.open(io.BytesIO(r.data))[1].data;ok=np.isfinite(d['TIME'])&np.isfinite(d['PDCSAP_FLUX'])&(d['QUALITY']==0)
    if ok.sum()<200: return None
    k=np.floor(d['TIME'][ok]*48).astype(int);c=np.flatnonzero(np.diff(k))+1;return i,s,np.array([[np.nanmedian(v) for v in np.split(d[n][ok].astype(float),c)] for n in C])
def job(L):
    global PM;import urllib3;PM=urllib3.PoolManager(maxsize=16,num_pools=1,retries=False)
    with ThreadPoolExecutor(12) as p: return [r for r in p.map(one,L) if r]
def fetch():
    from tess_stars2px import tess_stars2px_function_entry as tp
    q=Q[Q.Tmag<13.6];z=tp(q.index.values,q.ra.values,q.dec.values);L=[(int(i),int(s)) for i,s in zip(z[0],z[3]) if 0<s<=98]
    with ProcessPoolExecutor(4) as p: O=[y for x in p.map(job,[L[i::160] for i in range(160)]) for y in x]
    pickle.dump(O,open(D+'spoc.pkl','wb'));print(len(O),'of',len(L),'star-sectors')
def box(t,f,T):
    g=np.arange(t[0]+T/2+.3,t[-1]-T/2-.3,1/24.);W=max(.6*T,.35);cs=[np.r_[0,np.cumsum(v)] for v in(f,t,f*f)]
    def m(a,b): i,j=np.searchsorted(t,a),np.searchsorted(t,b);N=np.maximum(j-i,1);return [(c[j]-c[i])/N for c in cs]+[j-i]
    x,l,r=m(g-T/2,g+T/2),m(g-.58*T-W,g-.58*T),m(g+.58*T,g+.58*T+W);ok=(x[3]>.85*T*48)&(l[3]>.75*W*48)&(r[3]>.75*W*48);y=x[0]-(l[0]+(r[0]-l[0])*(x[1]-l[1])/np.maximum(r[1]-l[1],.1));var=lambda v:np.maximum(v[2]-v[0]**2,0)
    return g[ok],y[ok],(r[0]-l[0])[ok],np.sqrt(var(x)/np.maximum((var(l)+var(r))/2,1e-18))[ok]
def scan(a):
    i,s,(t,f,sap,c1,c2)=a;T=Q.hours[i]/24;R=[]
    if len(t)<300: return []
    f=f/np.nanmedian(f)
    for u in(.65,.85,1.):
        g,y,sl,rat=box(t,f,u*T)
        if len(g)<100: continue
        e=max(1.48*np.median(abs(y-np.median(y))),np.quantile(abs(y),.9)/1.645)
        for sg in(1,-1):
            z=sg*y/e;j=int(np.argmax(z));far=abs(g-g[j])>1.5*T;x=t-g[j];b=(abs(x)<1.6*T)&(abs(x)>.55*T);n=abs(x)<.5*T
            if b.sum()<8 or n.sum()<5: continue
            cen=0
            for c in(c1,c2): r=c-np.polyval(np.polyfit(x[b],c[b],1),x);se=1.48*np.median(abs(r[b]-np.median(r[b])));cen+=(r[n].mean()/se)**2*n.sum()+(r[n]@x[n]/se)**2/(x[n]@x[n])
            w=sap/np.nanmedian(sap);R.append((i,s,sg,g[j],sg*y[j]*1e6,z[j],z[far].max() if far.any() else 0,abs(sl[j])*1e6,rat[j],sg*(np.nanmean(w[n])-np.nanmean(w[b]))*1e6,cen**.5))
    return [max((r for r in R if r[2]==h),key=lambda r:r[5]) for h in(1,-1) if any(r[2]==h for r in R)]
def search():
    A=pickle.load(open(D+'spoc.pkl','rb'))
    with ProcessPoolExecutor(4) as p: R=[y for x in p.map(scan,A,chunksize=40) for y in x]
    r=pd.DataFrame(R,columns='tic sector sign btjd ppm z next_z slope ratio sap cen'.split()).join(Q[['source_id','period','eccentricity','inclination','m2_dark','pulse_ppm','hours','Tmag']],on='tic');r['f']=r.ppm/r.pulse_ppm
    print(len(A),'star-sectors of',len({a[0] for a in A}),'stars');k=(r.slope<.5*r.ppm)&(r.ratio<1.8)&(r['sap']>.4*r.ppm)&r.f.between(.4,1.5)
    for z,n in((4.5,1.4),(5,1.5)): print(f'over {z} widths and {n} times the next, 0.4-1.5 of the forecast: '+'; '.join(f'{l} {(k&(r.sign==h)&(r.z>z)&(r.z>n*r.next_z)).sum()}, centre of light steady in {(k&(r.sign==h)&(r.z>z)&(r.z>n*r.next_z)&(r.cen<5)).sum()}' for h,l in((1,'brighter'),(-1,'dimmer'))))
    c=r[(r.sign==1)&(r.z>4.2)&(r.z>1.35*r.next_z)&(r.slope<.6*r.ppm)&(r.ratio<2)&(r['sap']>.35*r.ppm)&r.f.between(.4,2)].sort_values('z',ascending=False).drop(columns=['sign','slope','ratio','sap']).round(3);c.to_csv(H+'lens-events.csv',index=False,lineterminator='\n');print(c.to_string(index=False))
if __name__=='__main__': globals()[sys.argv[1]]()

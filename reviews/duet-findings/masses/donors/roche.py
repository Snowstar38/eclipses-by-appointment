"""Roche light-curve fits (ellc) of short-period rows whose light outside eclipse swings far more than Gaia's K1 and a main-sequence companion allow, and dips deepest
around the shallow eclipse: does the companion fill its Roche lobe, and what does it weigh?
Light: QLP SAP flux (up to eight sectors), folded on the row's ephemeris; each spacecraft orbit divided by a polynomial fitted together with six harmonics and the eclipses'
bins; 40-s to 30-min frames averaged in 160 phase bins (0.35 of them within the primary eclipse); errors from the sector-to-sector scatter of the bins, 0.5 ppt floor (a third of the scatter
is shared by all bins: spots); every chi2 is divided by the best fit's reduced chi2 where that is over 1.
Model: both stars Roche-shaped, circular orbit, star 1 the hot star eclipsed at phase 0. Free: r1 = R1/a, fill = r2 over its Roche lobe radius (Eggleton), inclination, q = M2/M1,
surface-brightness ratio, reflection coefficient on star 2, a small phase shift; a constant and a sine (beaming, spots) are solved linearly. Limb darkening quadratic,
gravity darkening from blackbodies in the TESS band (star 1 radiative over 7,200 K, star 2 convective). Gaia's K1 ties the scale: a1 = K1 P sqrt(1-e^2) / (2 pi sin i), a = a1 (1+q)/q, Kepler;
the hot star's mass so found is held to the main sequence's at its Gaia temperature (table MS) within 20% ('tied'), or left free ('free').
Run from the repository root:  python3 reviews/duet-findings/masses/donors/roche.py R3350 R3282 ...   (about 1 min per row and core; appends to fits/<row>.json)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,json,warnings,numpy as np,pandas as pd,ellc
from astropy.io import fits
from scipy.optimize import least_squares
from multiprocessing import Pool
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import qlp
W=pd.read_csv(os.path.join(H,'..','beaming','sweep-all.csv')).set_index('row_id');K=pd.read_csv(os.path.join(H,'..','..','triples','k1-test.csv')).set_index('row_id')
CAT=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),low_memory=False).set_index('row_id')
def rl(q): x=q**(1/3);return .49*x*x/(.6*x*x+np.log(1+x))          # lobe of star 2, q = M2/M1
def gd(T,b): x=1.4388e4/(.7865*T);return x/(1-np.exp(-x))/4*b*4      # T ~ g^b
def curve(r,w):
    """phase, flux, error of the folded light; w = half width kept as eclipse (phase)"""
    x=W.loc[r];P,T0=x.P,x['T0'];from_=[]
    import glob
    E=np.r_[np.linspace(-.5,-1.3*w,53)[:-1],np.linspace(-1.3*w,1.3*w,57)[:-1],np.linspace(1.3*w,.5,53)];nb=len(E)-1;L=[]
    fs=sorted(glob.glob(f'{qlp.CACHE}/{int(x.tic):016d}_*.fits'))
    fs=[f for f in fs if int(os.path.basename(f).split('_')[1])<99 and os.path.getsize(f)>0][-8:]
    for p in fs:
        try: d=fits.open(p)[1].data
        except Exception: continue
        q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok]
        if len(t)<300: continue
        g=np.r_[0,np.where(np.diff(t)>.8)[0]+1,len(t)];T=[];Y=[]
        for u,v in zip(g[:-1],g[1:]):
            if v-u<50: continue
            k=(t[u:v]>t[u]+.4)&(t[u:v]<t[v-1]-.3);tt,ff=t[u:v][k],f[u:v][k]
            if len(tt)<50 or np.ptp(tt)<max(3,P): continue
            ph=((tt-T0)/P+.5)%1-.5;b=np.clip(np.searchsorted(E,ph,'right')-1,0,nb-1);z=(tt-tt.mean())/6;deg=2 if P<5 else 1;pl=np.ones(len(tt));y=ff/np.median(ff)
            n_=len(tt);A=np.zeros((n_,nb+deg));A[np.arange(n_),b]=1
            for j in range(deg): A[:,nb+j]=z**(j+1)
            k=np.ones(n_,bool);use=np.bincount(b,minlength=nb)>0;cols=np.r_[np.where(use)[0],nb+np.arange(deg)];A=A[:,cols]
            for _ in range(4):                        # bins and polynomial together
                N=A[k].T@A[k]+1e-9*np.eye(A.shape[1]);co=np.linalg.solve(N,A[k].T@y[k]);r_=y-A@co;s=1.4826*np.median(np.abs(r_[k]));k=np.abs(r_)<4*s
            pl=1+sum(co[-deg+j]*z**(j+1) for j in range(deg))
            T.append(ph[k]);Y.append((y/pl)[k])
        if T: ph=np.concatenate(T);y=np.concatenate(Y);b=np.clip(np.searchsorted(E,ph,'right')-1,0,nb-1);c=np.bincount(b,minlength=nb);m=np.bincount(b,y,minlength=nb)/np.maximum(c,1);m[c<2]=np.nan;L.append(m/np.nanmedian(m))
    L=np.array(L);c=.5*(E[1:]+E[:-1]);n=np.isfinite(L).sum(0);y=np.nanmean(L,0);s=np.nanstd(L,0,ddof=1) if len(L)>1 else np.full(nb,1e-3)
    sm=np.sqrt(np.nanmedian(s**2));e=np.sqrt(.5*np.nan_to_num(s**2,nan=sm**2)+.5*sm**2)/np.sqrt(np.maximum(n,1));k=n>0;return c[k],y[k],np.hypot(e[k],5e-4),len(L)
def model(p,ph,T1,vary=None):
    r1,fill,inc,q,sb,heat,sh=p;r2=fill*rl(q);T2=min(max(4500.,T1*.6),6000.)
    ld1,ld2=([.17,.27] if T1>7200 else [.24,.29]),[.40,.22]
    return ellc.lc(ph-sh,radius_1=r1,radius_2=r2,sbratio=sb,incl=inc,t_zero=0,period=1,q=q,shape_1='roche',shape_2='roche',ld_1='quad',ld_2='quad',ldc_1=ld1,ldc_2=ld2,
        gdc_1=gd(T1,.25 if T1>7200 else .1),gdc_2=gd(T2,.08),heat_2=heat,grid_1='sparse',grid_2='sparse',verbose=0)
def lin(m,ph,y,e):
    A=np.column_stack([m,m*np.sin(2*np.pi*ph)])/e[:,None];c=np.linalg.lstsq(A,y/e,rcond=None)[0];return y/e-A@c,c
MS=np.array([[5200,.85],[5800,1.0],[6200,1.2],[6600,1.35],[7000,1.5],[7500,1.65],[8000,1.8],[8500,1.95],[9000,2.1],[10000,2.4]])
LO=np.array([.02,.15,55,.03,.005,0,-.01]);HI=np.array([.6,.999,90,1.2,1.2,3,.01])
SC=[1.]
def fit(ph,y,e,T1,fix={},starts=None,tie=None):
    best=None;free=[i for i in range(7) if i not in fix]
    def R(x):
        p=np.empty(7);p[free]=x
        for i,v in fix.items(): p[i]=v
        try: m=model(p,ph,T1)
        except Exception: return np.full(len(y),50.)
        if not np.all(np.isfinite(m)) or (m<=0).any(): return np.full(len(y),50.)
        z=lin(m,ph,y,e)[0]
        return np.r_[z,(np.log(phys(p,*tie)[0]/np.interp(T1,*MS.T))/.2*SC[0])] if tie else z
    for s in starts or [[r1,f,i,q,.15,.5,0] for r1 in(.18,.28) for f,q in((.97,.12),(.97,.3),(.7,.3)) for i in(62.,72.)]:
        try: z=least_squares(R,np.clip(np.array(s,float)[free],LO[free]+1e-4,HI[free]-1e-4),bounds=(LO[free],HI[free]),x_scale=np.array([.05,.1,3,.1,.1,.3,.002])[free],diff_step=1e-3,max_nfev=60,loss='soft_l1',f_scale=3)
        except Exception: continue
        c=float((np.minimum(z.fun**2,1e4)).sum())
        if best is None or c<best[0]: p=np.empty(7);p[free]=z.x;[p.__setitem__(i,v) for i,v in fix.items()];best=(c,p)
    return best
def phys(p,P,K1):
    r1,fill,inc,q=p[:4];a1=K1*P*86400/(2*np.pi)/np.sin(np.radians(inc));a=a1*(1+q)/q/6.957e5;M=a**3/(P/365.25)**2/215.03**3;return M/(1+q),M*q/(1+q),r1*a,fill*rl(q)*a,a
def job(r):
    try:
        x=W.loc[r];T1=float(K.Teff[r]) if r in K.index else 8000.;w=float(pd.to_numeric(CAT.primary_duration_h[r],errors='coerce'))/24/x.P/2;w=w if w==w and w>.005 else .04
        ph,y,e,ns=curve(r,w);has=x.K1==x.K1;tie=(x.P,x.K1*np.sqrt(1-min(x.e if x.e==x.e else 0,.0)**2)) if has else None
        b=fit(ph,y,e,T1,tie=tie);SC[0]=1.;sc=max(1,b[0]/(len(ph)-9))**.5;e=e*sc;b=fit(ph,y,e,T1,starts=[list(b[1])],tie=tie)
        out=dict(row_id=r,P=x.P,K1=x.K1,T1=T1,n_sec=ns,n=len(ph),scale=sc,chi2=b[0],p=list(map(float,b[1])),err_ppt=float(np.median(e)*1e3))
        m=model(b[1],ph,T1);res,c=lin(m,ph,y,e);out['rms_ppt']=float(1.4826*np.median(np.abs(res*e))*1e3);out['sine_ppt']=float(c[1]/c[0]*1e3);out['fill_scan']={}
        for f in(.4,.6,.75,.85,.92,.97,.999):
            z=fit(ph,y,e,T1,{1:f},[list(b[1]),[.22,f,70,.2,.15,.5,0]],tie);out['fill_scan'][f]=[z[0],float(z[1][3]),float(z[1][0])] if z else None
        z=fit(ph,y,e,T1,starts=[list(b[1]),[.22,.97,68,.12,.15,.5,0]]);out['free']=[z[0]]+list(map(float,z[1]))
        if has: out['phys']=list(map(float,phys(b[1],*tie)));out['phys_free']=list(map(float,phys(z[1],*tie)))
        os.makedirs(os.path.join(H,'fits'),exist_ok=True);json.dump(out,open(os.path.join(H,'fits',r+'.json'),'w'))
        np.savetxt(os.path.join(H,'fits',r+'.txt'),np.column_stack([ph,y/c[0],e/c[0],(y/e-res)*e/c[0]]),fmt='%.6f',header='phase flux err model')
        return out
    except Exception as ex: return dict(row_id=r,note=repr(ex)[:200])
if __name__=='__main__':
    with Pool(4) as p:
        for o in p.imap_unordered(job,sys.argv[1:]):
            if 'note' in o: print(o,flush=True);continue
            r1,f,i,q,sb,h,s=o['p'];print(f"{o['row_id']} P {o['P']:.3f} K1 {o['K1']} T1 {o['T1']:.0f} | chi2 {o['chi2']:.0f}/{o['n']-9} scale {o['scale']:.1f} rms {o['rms_ppt']:.2f} ppt | r1 {r1:.3f} fill {f:.3f} i {i:.1f} q {q:.3f} sb {sb:.3f} heat {h:.2f} | fill:chi2 "+' '.join(f'{k}:{v[0]:.0f}(q{v[1]:.2f})' for k,v in o['fill_scan'].items() if v)+(' | M1 %.2f M2 %.3f R1 %.2f R2 %.2f a %.1f'%tuple(o['phys']) if 'phys' in o else '')+f" | free chi2 {o['free'][0]:.0f} fill {o['free'][2]:.2f} q {o['free'][4]:.2f}"+(' M1 %.2f M2 %.2f'%tuple(o['phys_free'][:2]) if 'phys_free' in o else ''),flush=True)

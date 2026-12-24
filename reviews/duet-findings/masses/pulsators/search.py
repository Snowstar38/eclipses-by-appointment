"""Pulsations of the hot hosts: every catalogue row under 40 d whose host is 6,300 K or hotter in Gaia DR3 (triples/k1-test.csv, gaia-hosts.csv, and the lobe-filling pairs of masses/donors), on QLP's 200-s SAP light
(sectors 56-98 but 80; 10-min sectors 27-55 where there is none, peaks under 65 c/d). Both eclipses are cut out, the light folded on the orbit (120 bins, each sector) taken out where the period is under 6 d, each spacecraft orbit divided by a 0.4-d running median, 4.5-sigma clip.
Amplitude spectrum 5-100 c/d per sector (least-squares sines on a fast-Fourier grid); a peak counts at 5.5 times the mean amplitude within 5 c/d of it in one sector and at 4 times it, within 0.06 c/d, in another
(or 7 where only one sector exists). Peaks within 0.03 c/d (one sector's resolution) of a multiple of the orbital frequency
are not counted where the period is under 6 d. Up to six frequencies, taken out one by one from the sector with the highest peak. Writes pulsators.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/search.py > reviews/duet-findings/masses/pulsators/search-output.txt   (network, about 1 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,warnings,numpy as np,pandas as pd
from astropy.io import fits
from scipy.ndimage import median_filter
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as S2P
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');sys.path.insert(0,os.path.join(D,'long-orbits'));import qlp;warnings.filterwarnings('ignore')
T=pd.read_csv(os.path.join(D,'..','..','catalogue','systems-table.csv'),low_memory=False).set_index('row_id');K=pd.read_csv(os.path.join(D,'triples','k1-test.csv')).set_index('row_id');W=pd.read_csv(os.path.join(H,'..','beaming','sweep-all.csv')).set_index('row_id');C=pd.read_csv(os.path.join(H,'..','companions','companions.csv')).set_index('row_id');N=pd.read_csv(os.path.join(H,'..','donors','donors.csv')).set_index('row_id')
g_=pd.read_csv(os.path.join(H,'gaia-hosts.csv')).set_index('row_id');g_['Teff']=g_.teff_gspphot.fillna(g_.rv_template_teff);TE=pd.concat([K.Teff,g_.Teff]);TE=TE[~TE.index.duplicated()]
I=[r for r in TE.index if TE[r]>=6300 and T.eclipse_period_d[r]<40]+[r for r in N.index if not TE.get(r,0)>=6300];num=lambda v:pd.to_numeric(v,errors='coerce')
def files(r): _,_,_,s,*_=S2P(0,float(T.ra_deg[r]),float(T.dec_deg[r]));a=[int(q) for q in s if 56<=q<=98 and q!=80];return a[-5:] if a else [int(q) for q in s if 27<=q<56][-3:]
def spec(t,y,fmax,os_=6):
    df=1/np.ptp(t)/os_;n=int(2**np.ceil(np.log2(4*fmax/df)));dt=1/(n*df);i=np.floor((t-t[0])/dt).astype(int);g=np.bincount(i,y-y.mean(),minlength=n)[:n];F=np.fft.rfft(g)*2/len(t);f=np.arange(len(F))*df;k=(f>=5)&(f<=fmax);return f[k],np.abs(F)[k]
def sn(f,a,j): k=(np.abs(f-f[j])<2.5);return a[j]/a[k].mean()
def load(r,s):
    tic=int(T.tic[r]);p=qlp.get(tic,s)
    if p is None: return None
    try: d=fits.open(p)[1].data
    except Exception: return None
    q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok]
    if len(t)<500: return None
    P=float(T.eclipse_period_d[r]);T0=C.T0[r] if r in C.index else W['T0'][r] if r in W.index else None
    if T0 is not None:
        P=C.P[r] if r in C.index else W.P[r];w=num(T.primary_duration_h[r])/24;w=w if w==w else (C.T14_h[r]/24 if r in C.index else .1*P);w=min(w,.2*P);u=(t-T0)/P;ph2=.5 if P<5 else None
        m=np.abs(u-np.round(u))*P>.6*w+.02
        if ph2: m&=np.abs(u-.5-np.round(u-.5))*P>.6*w+.02
        t,f=t[m],f[m]
        if P<6:
            f=f/np.median(f);G=np.r_[0,np.where(np.diff(t)>.8)[0]+1,len(t)]
            for a,b in zip(G[:-1],G[1:]):
                if b-a>50: f[a:b]/=np.polyval(np.polyfit(t[a:b]-t[a],f[a:b],2),t[a:b]-t[a])
            ph=(t-T0)/P%1;b=(ph*120).astype(int);B_=np.array([np.median(f[b==k]) if (b==k).sum()>3 else np.nan for k in range(120)]);k=np.isfinite(B_);f=f/np.interp(ph,(np.where(k)[0]+.5)/120,B_[k],period=1)
    g=np.r_[0,np.where(np.diff(t)>.3)[0]+1,len(t)];A=[];B=[];dt=np.median(np.diff(t));n=int(.4/dt)|1
    for a,b in zip(g[:-1],g[1:]):
        if b-a<2*n: continue
        y=f[a:b]/median_filter(f[a:b],n,mode='nearest')-1;k=np.ones(b-a,bool);k[:n//2]=k[-(n//2):]=False;A.append(t[a:b][k]);B.append(y[k])
    if not A: return None
    t,y=np.concatenate(A),np.concatenate(B);s_=1.4826*np.median(np.abs(y));k=np.abs(y)<4.5*s_
    return (t[k],y[k]*1e3,dt) if k.sum()>400 else None
def job(a):
    r,S=a;L={s:x for s in S for x in [load(r,s)] if x}
    if not L: return None
    fm=min(100. if min(x[2] for x in L.values())<.004 else 65.,100.);Z={s:spec(x[0],x[1],fm) for s,x in L.items()};out=dict(row_id=r,n_sec=len(L),noise=float(np.median([z[1].mean() for z in Z.values()])))
    best=max(Z,key=lambda s:max(sn(*Z[s],j) for j in [Z[s][1].argmax()]));t,y,_=L[best];y=y.copy();Fr=[]
    for _ in range(6):
        f,am=spec(t,y,fm);j=am.argmax();q=sn(f,am,j)
        if q<5: break
        oth=[max([sn(z[0],z[1],i) for i in np.where(np.abs(z[0]-f[j])<.06)[0]]+[0]) for s,z in Z.items() if s!=best];Fr.append((f[j],am[j],q,max(oth) if oth else np.nan))
        X=np.column_stack([np.sin(2*np.pi*f[j]*t),np.cos(2*np.pi*f[j]*t),np.ones(len(t))]);y=y-X@np.linalg.lstsq(X,y,rcond=None)[0]
    P=float(T.eclipse_period_d[r]);Fr=[x for x in Fr if P>=6 or abs(x[0]-round(x[0]*P)/P)>.03]
    good=[x for x in Fr if (x[2]>5.5 and x[3]>4) or (len(L)==1 and x[2]>7)];out.update(sector=best,n_good=len(good),freqs=' '.join(f'{x[0]:.3f}' for x in good),amps=' '.join(f'{x[1]:.2f}' for x in good),snr=max([x[2] for x in good],default=np.nan));return out
if __name__=='__main__':
    with Pool(4) as p: F=p.map(files,I,chunksize=10)
    with ThreadPoolExecutor(60) as p: list(p.map(lambda a:qlp.get(*a),[(int(T.tic[r]),s) for r,f in zip(I,F) for s in f]))
    with Pool(4) as p: z=pd.DataFrame([x for x in p.map(job,list(zip(I,F)),chunksize=4) if x])
    z['Teff']=[TE.get(r,np.nan) for r in z.row_id];z['P']=[T.eclipse_period_d[r] for r in z.row_id];z['tic']=[T.tic[r] for r in z.row_id];z['Tmag']=[num(T.tess_mag[r]) for r in z.row_id];z['donor']=[N.cls.get(r,'') for r in z.row_id];z['R1']=[K.R1.get(r,np.nan) for r in z.row_id]
    z.round(4).to_csv(os.path.join(H,'pulsators.csv'),index=False,lineterminator='\n');g=z[z.n_good>0];print(f'{len(z)} hosts searched, median noise {z.noise.median():.3f} ppt; {len(g)} pulsate')
    for a,b in((0,6500),(6500,7000),(7000,7500),(7500,8500),(8500,2e4)): q=z[z.Teff.between(a,b-.01)];print(f'  {a}-{b:.0f} K: {(q.n_good>0).sum()} of {len(q)}')
    q=z[z.donor=='lobe-filling'];print(f'  beside a lobe-filling companion: {(q.n_good>0).sum()} of {len(q)}')
    q=z[(z.P<6)&z.Teff.between(6900,1e4)];a,b=q[q.donor=='lobe-filling'],q[q.donor==''];from_=__import__('scipy.stats',fromlist=['x']).fisher_exact([[(a.n_good>0).sum(),(a.n_good==0).sum()],[(b.n_good>0).sum(),(b.n_good==0).sum()]]);print(f'  6,900-10,000 K under 6 d: beside a lobe-filling companion {(a.n_good>0).sum()} of {len(a)}, the rest {(b.n_good>0).sum()} of {len(b)} (Fisher p {from_[1]:.3f}); median noise {a.noise.median():.3f} and {b.noise.median():.3f} ppt')
    print(g.sort_values('snr',ascending=False)[['row_id','tic','P','Teff','R1','Tmag','donor','n_sec','sector','n_good','snr','freqs','amps']].round(2).to_string(index=False))

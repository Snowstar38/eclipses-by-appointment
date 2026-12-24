"""The harmonics of harmonics.py for every catalogue row with an eclipse period under 12 d (T < 13.5), Gaia velocity or none: ephemeris from the house's host-stars.csv
files where there is one, else from the light curve (deepest repeated dip). QLP SAP flux, the last eight sectors to 98; the eclipse cut is the tabled duration
(or 0.1 P). Writes sweep-all.csv, one line per row: medians over sectors, their scatter, the number of sectors.
Run from the repository root:  python3 reviews/duet-findings/masses/beaming/sweep_all.py [k n]   (part k of n; network)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,glob,warnings,numpy as np,pandas as pd
A=sys.argv[1:];sys.argv=sys.argv[:1]
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from astropy.io import fits
import harmonics as M
from tess_stars2px import tess_stars2px_function_entry as S2P
H=M.H;RT=os.path.join(H,'..','..','..','..');warnings.filterwarnings('ignore')
T=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv'),low_memory=False)
for c in('primary_duration_h','primary_depth_ppt','secondary_depth_ppt','tess_mag','gaia_K1_kms','gaia_eccentricity'): T[c]=pd.to_numeric(T[c],errors='coerce')
T=T[(T.eclipse_period_d<12)&~(T.tess_mag>13.5)].reset_index(drop=True)
E={}
for f in sorted(glob.glob(os.path.join(RT,'reviews','2026-1*','host-stars.csv'))):
    d=pd.read_csv(f,low_memory=False);p=d.get('period_days',d.get('adopted_period_days'));e=d.get('epoch_btjd',d.get('adopted_epoch_btjd'))
    for t,a,b in zip(d.tic,p,e):
        if a==a and b==b: E.setdefault(int(t),[]).append((float(a),float(b)))
def files(i):
    r=T.loc[i];_,_,_,s,*_=S2P(0,r.ra_deg,r.dec_deg);return [int(q) for q in s if q<=98 and q!=80][-8:]
def job(a):
    i,ss=a;r=T.loc[i];P=float(r.eclipse_period_d);L=[]
    for s in ss:
        try:
            p=M.qlp.get(int(r.tic),s)
            if p is None: continue
            d=fits.open(p)[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok]
            if len(t)<300: continue
            g=np.r_[0,np.where(np.diff(t)>.8)[0]+1,len(t)]
            for u,v in zip(g[:-1],g[1:]):
                k=(t[u:v]>t[u]+.4)&(t[u:v]<t[v-1]-.3)
                if k.sum()>50 and np.ptp(t[u:v][k])>max(4,.7*P): L.append((s,t[u:v][k],f[u:v][k]/np.median(f[u:v][k])))
        except Exception: pass
    if not L: return None
    ep=[x for x in E.get(int(r.tic),[]) if abs(x[0]/P-1)<1e-3];src='table'
    if ep: P,T0=ep[-1]
    else:
        # deepest dip of the last sectors' fold, lightly flattened
        lt=[x for x in L if x[0]>=L[-1][0]-2];t=np.concatenate([x[1] for x in lt]);y=np.concatenate([x[2] for x in lt]);n=int(np.clip(P*24*3,24,400));b=np.floor(t/P%1*n).astype(int)%n
        z=np.array([np.median(y[b==k]) if (b==k).any() else 1 for k in range(n)]);z=np.convolve(np.r_[z[-1],z,z[0]],np.ones(3)/3,'valid');T0=(z.argmin()+.5)/n*P+P*round(np.median(t)/P);src='fold'
    w=(r.primary_duration_h/24 if r.primary_duration_h==r.primary_duration_h else .1*P);w=min(w,.25*P);out=[]
    for s in sorted({x[0] for x in L}):
        TT=[];Y=[];O=[]
        for j,x in enumerate([x for x in L if x[0]==s]):
            u=((x[1]-T0)/P);a=np.abs(u-np.round(u))*P;b=np.abs(u-.5-np.round(u-.5))*P;m=(a>.58*w+.02)&(b>.58*w+.02)
            if m.sum()<40: continue
            tt,ff=M.bins(x[1][m],x[2][m]);TT.append(tt);Y.append(ff-1);O.append(np.full(len(tt),j))
        if not TT: continue
        TT,Y,O=map(np.concatenate,(TT,Y,O))
        if len(TT)<80: continue
        c,e,sd,n=M.fit(TT,Y,O,P,T0,1 if P>6 else 2);out.append((*c,sd))
    if not out: return None
    o=np.array(out);md=np.median(o,0);sc=1.4826*np.median(np.abs(o-md),0) if len(o)>2 else np.ptp(o,0) if len(o)==2 else np.full(7,np.nan)
    return dict(row_id=r.row_id,tic=r.tic,conf=r.confidence,P=P,T0=T0,src=src,n_sec=len(o),K1=r.gaia_K1_kms,e=r.gaia_eccentricity,depth=r.primary_depth_ppt,depth2=r.secondary_depth_ppt,**dict(zip(('s1','c1','s2','c2','s3','c3','rms'),md)),**dict(zip(('ds1','dc1','ds2','dc2'),sc)))
if __name__=='__main__':
    k,n=(int(A[0]),int(A[1])) if len(A)==2 else (0,1);I=list(T.index[k::n])
    with Pool(2) as p: F=p.map(files,I,chunksize=20)
    J=[(int(T.tic[i]),s) for i,f in zip(I,F) for s in f]
    with ThreadPoolExecutor(30) as p: list(p.map(lambda a:M.qlp.get(*a),J))
    with Pool(2) as p: z=pd.DataFrame([x for x in p.map(job,list(zip(I,F)),chunksize=8) if x])
    z.round(5).to_csv(os.path.join(H,'sweep-all.csv' if n==1 else f'sweep-part{k}.csv'),index=False,lineterminator='\n');print(k,len(I),len(z))

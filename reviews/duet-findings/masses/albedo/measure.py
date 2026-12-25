"""Every catalogue row of beaming/sweep-all.csv under 4 d, sector by sector on QLP SAP flux: sine and cosine of the orbit, its half and its third outside eclipse
(1 = primary eclipse at phase 0; also at 0.83 and 1.21 P, where nothing should repeat) in ppm, and the depth of both eclipses. Writes measured.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/albedo/measure.py   (network; about 1 min)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','beaming')]
import harmonics as M;from concurrent.futures import ThreadPoolExecutor;from multiprocessing import Pool;from astropy.io import fits
from tess_stars2px import tess_stars2px_function_entry as S2P
T=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id')
s=pd.read_csv(os.path.join(H,'..','beaming','sweep-all.csv'));s=s[s.P<4].reset_index(drop=True)
dur=pd.to_numeric(T.primary_duration_h,errors='coerce');N=int(os.environ.get('NS',12))
def files(i):
    r=T.loc[s.row_id[i]];_,_,_,q,*_=S2P(0,r.ra_deg,r.dec_deg);return [int(z) for z in q if z<=98 and z!=80][-N:]
def job(a):
    i,ss=a;x=s.loc[i];P,T0=x.P,x['T0'];w=dur.get(x.row_id);w=w/24 if w==w and w else .12*P;w=min(w,.22*P);L=[]
    for sc in ss:
        try:
            p=M.qlp.get(int(x.tic),sc)
            if p is None: continue
            d=fits.open(p)[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok]
            if len(t)<300: continue
            g=np.r_[0,np.where(np.diff(t)>.8)[0]+1,len(t)]
            for u,v in zip(g[:-1],g[1:]):
                k=(t[u:v]>t[u]+.4)&(t[u:v]<t[v-1]-.3)
                if k.sum()>50 and np.ptp(t[u:v][k])>4: L.append((sc,t[u:v][k],f[u:v][k]/np.median(f[u:v][k])))
        except Exception: pass
    out=[]
    for sc in sorted({l[0] for l in L}):
        seg=[l for l in L if l[0]==sc];TT=[];Y=[];O=[];raw=[]
        for j,(_,t,f) in enumerate(seg):
            u=(t-T0)/P;a=np.abs(u-np.round(u))*P;b=np.abs(u-.5-np.round(u-.5))*P;m=(a>.58*w+.02)&(b>.58*w+.02)
            if m.sum()<40: continue
            tt,ff=M.bins(t[m],f[m]);TT.append(tt);Y.append(ff-1);O.append(np.full(len(tt),j));raw.append((j,t,f))
        if not TT: continue
        TT,Y,O=map(np.concatenate,(TT,Y,O))
        if len(TT)<80: continue
        c,e,sd,n=M.fit(TT,Y,O,P,T0,2);ca=M.fit(TT,Y,O,P*.83,T0,2)[0];cb=M.fit(TT,Y,O,P*1.21,T0,2)[0]
        # eclipse depths: local line from 0.62-1.1 w, both sides
        def dep(ph):
            D=[]
            for j,t,f in raw:
                for k in range(int((t[0]-T0)/P)-1,int((t[-1]-T0)/P)+2):
                    z=t-T0-(k+ph)*P;o=(np.abs(z)>.6*w)&(np.abs(z)<1.1*w+.03);i_=np.abs(z)<max(.12*w,.011)
                    if ((z<0)&o).sum()>=3 and ((z>0)&o).sum()>=3 and i_.sum()>=1:
                        pf=np.polyfit(z[o],f[o],1);D.append(np.mean(np.polyval(pf,z[i_])-f[i_]))
            return (np.median(D),1.25*1.48*np.median(np.abs(D-np.median(D)))/len(D)**.5,len(D)) if len(D) else (np.nan,np.nan,0)
        d1=dep(0);d2=dep(.5);out.append((x.row_id,sc,n,sd,*c,ca[0],ca[1],cb[0],cb[1],*d1,*d2,w))
    return out
if __name__=='__main__':
    print(len(s),flush=True)
    with Pool(4) as p: F=p.map(files,range(len(s)),chunksize=20)
    J=[(int(s.tic[i]),q) for i,f in enumerate(F) for q in f];print(len(J),flush=True)
    def g(a):
        try: M.qlp.get(*a)
        except Exception: pass
    with ThreadPoolExecutor(60) as p: list(p.map(g,J))
    print('got',flush=True)
    with Pool(4) as p: z=[o for L in p.map(job,list(enumerate(F)),chunksize=8) for o in L]
    pd.DataFrame(z,columns='row_id sector n rms s1 c1 s2 c2 s3 c3 s1a c1a s1b c1b d1 d1_e n1 d2 d2_e n2 w'.split()).round(6).to_csv(os.path.join(H,'measured.csv'),index=False,lineterminator='\n');print('done',len(z),flush=True)

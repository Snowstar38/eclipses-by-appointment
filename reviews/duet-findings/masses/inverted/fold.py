"""Depth, length and shape of both eclipses of each row whose velocity star is in front (or unplaced) at the tabled eclipse (sides.csv), on QLP's SAP light.
Each sector's light is divided by a running median (three eclipse lengths or more, eclipses masked), folded on the tabled ephemeris and binned; the tabled eclipse and a box of the same length
searched over Gaia's window (3 sigma) for the other conjunction are measured, with 200 boxes at other phases as the null.  Writes fold.csv and folds.npz.
Run from the repository root:  python3 reviews/duet-findings/masses/inverted/fold.py   (after sides.py; needs tess-point; downloads about 1,700 files, then about 1 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));RT=os.path.join(H,'..','..','..','..');sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import qlp
C=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv')).set_index('row_id')
D=pd.read_csv(os.path.join(H,'sides.csv'));D=D[D.side!='A'].reset_index(drop=True);D['dur']=pd.to_numeric(C.primary_duration_h.reindex(D.row_id).values,errors='coerce')
def lcs(tic):
    for p in sorted(glob.glob(f'{qlp.CACHE}/{tic:016d}_*.fits')):
        try: d=fits.open(p)[1].data
        except Exception: continue
        q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)
        if ok.sum()>300: yield int(os.path.basename(p).split('_')[1]),t[ok],f[ok]
def medf(t,f,use,w):      # running median of the unmasked light on a coarse grid
    g=np.arange(t[0],t[-1]+.1,w/8);tu,fu=t[use],f[use];i0=np.searchsorted(tu,g-w/2);i1=np.searchsorted(tu,g+w/2)
    m=np.array([np.median(fu[a:b]) if b-a>10 else np.nan for a,b in zip(i0,i1)]);k=np.isfinite(m);return np.interp(t,g[k],m[k],left=np.nan,right=np.nan) if k.sum()>1 else np.full(len(t),np.nan)
def one(r):
    P,T0=r.P,r.T0;dur=(r.dur if r.dur==r.dur else 4.)/24;oth='A' if r.side=='B' else 'B';po=(-r[f'd{oth}'])%1;so=max(r[f's{oth}'],.002)
    w=min(max(1.,3.5*dur),.4*P);X,Y,S=[],[],[];ns=0
    for s,t,f in lcs(int(r.tic)):
        ph=((t-T0)/P+.5)%1-.5;po2=((t-T0)/P-po+.5)%1-.5;use=(np.abs(ph)*P>.65*dur)&(np.abs(po2)*P>.65*dur)
        if use.sum()<200: continue
        y=f/medf(t,f,use,w)-1;gap=np.r_[1,np.diff(t)]>.2;edge=np.zeros(len(t),bool)
        for a in t[gap]: edge|=np.abs(t-a)<.15
        k=np.isfinite(y)&~edge;y=y[k];rms=1.4826*np.median(np.abs(y-np.median(y)))
        if rms<=0: continue
        X.append(t[k]);Y.append(y);S.append(np.full(k.sum(),rms));ns+=1
    if not X: return dict(row_id=r.row_id,nsec=0),None
    t,y,s=map(np.concatenate,(X,Y,S));good=np.abs(y)<np.where(y<0,1,8*s);t,y,s=t[good],y[good],s[good];ph=((t-T0)/P)%1;wt=1/s**2
    def box(c,W):
        d=((ph-c+.5)%1-.5)*P;i=np.abs(d)<W/2;o=(np.abs(d)>.75*W)&(np.abs(d)<2*W)
        if i.sum()<8 or o.sum()<8: return np.nan,np.nan,0
        n=len(np.unique(np.round((t[i]-T0)/P-c)));return np.average(y[o],weights=wt[o])-np.average(y[i],weights=wt[i]),1/np.sqrt(wt[i].sum()),n
    W=.8*dur;d1,e1,n1=box(0.,W)
    c=[box(po+x/P,W)+(po+x/P,) for x in np.arange(-min(3*so,.12)*P,min(3*so,.12)*P+1e-9,W/6)];nc=len(c);c=[a for a in c if a[0]==a[0] and a[2]>0]
    nul=np.array([box(x,W)[0] for x in np.linspace(.0,1,240) if min(abs(((x+.5)%1)-.5),abs(((x-po+.5)%1)-.5))*P>1.3*dur]);sd=1.4826*np.nanmedian(np.abs(nul-np.nanmedian(nul))) if len(nul)>10 else np.nan
    ctl=[]
    for off in (.17,.33,.61,.83):      # the same search in windows with no conjunction
        v=[box(po+off+x/P,W) for x in np.arange(-min(3*so,.12)*P,min(3*so,.12)*P+1e-9,W/6) if min(abs(((po+off+x/P+.5)%1)-.5),abs(((off+x/P+.5)%1)-.5))*P>1.3*dur];v=[a[0]/sd for a in v if a[0]==a[0] and a[2]>1]
        if v: ctl.append(max(v))
    m=max(c,key=lambda a:a[0]) if c else (np.nan,np.nan,0,np.nan)
    x=((ph+.5)%1-.5)*P*24;k=np.abs(x)<1.6*dur*24;nb=64;b=((x[k]/(dur*24)/1.6+1)/2*nb).astype(int).clip(0,nb-1);den=np.bincount(b,wt[k],nb);cur=np.where(den>0,np.bincount(b,wt[k]*y[k],nb)/np.maximum(den,1e-9),np.nan)
    return dict(row_id=r.row_id,nsec=ns,d_tab=1e3*d1,e_white=1e3*e1,n_tab=n1,null=1e3*sd,z=d1/sd,d_oth=1e3*m[0],n_oth=m[2],ph_oth=m[3]%1 if c else np.nan,z_oth=m[0]/sd,cover=len(c)/nc,ctl=' '.join(f'{a:.1f}' for a in ctl)),cur
def main():
    from tess_stars2px import tess_stars2px_function_entry as S2
    i,_,_,sec,*_=S2(np.arange(len(D)),C.ra_deg[D.row_id].values,C.dec_deg[D.row_id].values)
    with ThreadPoolExecutor(40) as p: list(p.map(lambda a:qlp.get(*a),[(int(D.tic[a]),int(b)) for a,b in zip(i,sec) if b<=98]))
    with Pool(4) as p: R=p.map(one,[r for _,r in D.iterrows()],chunksize=4)
    F=pd.DataFrame([a for a,_ in R]).round(5);F.to_csv(os.path.join(H,'fold.csv'),index=False);np.savez_compressed(os.path.join(H,'folds.npz'),**{a['row_id']:b.astype(np.float32) for a,b in R if b is not None});print(len(F),'rows folded')
if __name__=='__main__': main()

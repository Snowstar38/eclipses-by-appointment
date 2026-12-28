"""How fast do the giants with filled H-alpha turn?  Steady waves in ZTF DR23's light of the 375 of chromospheres.csv and of giants alike in brightness, temperature and gravity.
Light first: ztf/ztf_fast.py's fetch(sample, 'halpha').  Run from the repository root (30 s):  python3 reviews/duet-findings/spectra/chromosphere_spins.py > reviews/duet-findings/spectra/chromosphere-spins-output.txt"""
import numpy as np,pandas as pd,glob,os,sys
from astropy.timeseries import LombScargle
from multiprocessing import Pool
#sample: chromospheres.csv (kind halpha) and for each the nearest other giant of barium.parquet in 2 G, Teff/100, logg/0.2 (kind like)
SM=os.path.expanduser('~/.cache/duet-desi/halpha/sample.pkl')
def sample():
    t=pd.read_csv(os.path.dirname(os.path.abspath(__file__))+'/chromospheres.csv').assign(kind='halpha');S=pd.read_parquet(os.path.expanduser('~/.cache/duet-desi/barium.parquet'));S=S[~S.source_id.isin(t.source_id)];j=[S.index[((S.g-r.g)**2*4+((S.teff-r.teff)/100)**2+((S.logg-r.logg)/.2)**2).argmin()] for r in t.itertuples()]
    os.makedirs(os.path.dirname(SM),exist_ok=True);pd.concat([t,S.loc[list(dict.fromkeys(j)),['source_id','ra','dec','g','teff','logg']].assign(kind='like')]).to_pickle(SM)
if sys.argv[1:]==['sample']: sample();sys.exit()
Q=pd.read_pickle(os.path.expanduser('~/.cache/duet-desi/halpha/sample.pkl')).set_index('source_id'); Z=pd.concat([pd.read_parquet(f) for f in glob.glob(os.path.expanduser('~/.cache/duet-ztf-giants/halpha-*.parquet'))])
import scipy.fft as sf
DT=.01; NF=2**23; DF=1/(NF*DT); f=np.arange(NF//2+1)*DF; I0=np.searchsorted(f,.006); I1=np.searchsorted(f,2.2)
def one(a):
    s,z=a; T=[];Y=[];W=[]
    for (o,b),q in z.groupby(['obj','band']):
        if len(q)<30: continue
        m=q.mag.values-np.median(q.mag); s0=1.4826*np.median(abs(m)); k=abs(m)<max(8*s0,.6); m=m[k]; T.append(q.t.values[k]);Y.append(m-m.mean()); W.append(np.full(len(m),max(1.4826*np.median(abs(np.diff(m)))/1.41,.008)))
    if not T: return None
    t=np.concatenate(T);y=np.concatenate(Y);w=1/np.concatenate(W)**2; g=np.zeros(NF,'f4'); np.add.at(g,((t-t.min())/DT).astype(int),(w*y)); p=abs(sf.rfft(g,workers=1)[I0:I1])**2/w.sum()
    F=f[I0:I1]; i=np.argpartition(-p,6000)[:6000]; i=i[np.argsort(-p[i])]; best=[]
    for j in i:
        if all(abs(F[j]-x)>.003 for x in best): best.append(F[j])
        if len(best)==4: break
    top=[p[np.searchsorted(F,x)] for x in best]+[0]*4; best+= [np.nan]*4
    c=(t*best[0]*1.0)%1; X=np.c_[np.cos(2*np.pi*c),np.sin(2*np.pi*c)]*np.sqrt(w)[:,None]; h=np.linalg.lstsq(X,y*np.sqrt(w),rcond=None)[0]
    return dict(source_id=s,npts=len(t),fbest=best[0],p1=top[0],p2=top[1],f2=best[1],f3=best[2],amp=np.hypot(*h),rms=1.4826*np.median(abs(y)))
if __name__=='__main__':
    with Pool(4) as p: R=[r for r in p.imap_unordered(one,list(Z.groupby('source_id')),chunksize=4) if r]
    R=pd.DataFrame(R).set_index('source_id').join(Q[['kind','halpha','teff','logg','g','gaia_rv','desi_rv','dr4_period']]); R['P']=1/R.fbest; al=abs(R.P-29.5)<1.5; al|=abs(R.P-1)<.02; al|=R.P>150
    R['ok']=(R.p1>60)&(R.p1>1.25*R.p2)&~al
    print(R.groupby('kind').agg(n=('ok','size'),ok=('ok','sum'),amp=('amp','median'),rms=('rms','median'))); k=R[R.ok&(R.kind=='halpha')]; print('periods',k.P.describe().round(2).to_dict()); print(pd.cut(k.P,[0,1,3,6,10,20,40,80,150]).value_counts(sort=False)); k=k.assign(dv=abs(k.gaia_rv-k.desi_rv)); print('dv>10 by P',k.groupby(pd.cut(k.P,[0,10,20,40,150]),observed=True).dv.agg(['size',lambda x:(x>10).sum()])); print(k[k.dr4_period.notna()][['P','dr4_period','amp']].round(3)); k[['P','amp','p1','p2','g','teff','logg','gaia_rv','desi_rv','dr4_period']].round(4).sort_values('P').to_csv(os.path.dirname(os.path.abspath(__file__))+'/chromosphere-spins.csv')

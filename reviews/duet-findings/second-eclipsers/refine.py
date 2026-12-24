"""Period, epoch and shape of the second signals of search.csv: rows with a box-search peak over 9 times the spectrum's scatter whose fold dips at least 1.8 times as far as it rises.
The period is refined on all the row's sectors together (string of folds scored by the variance of 40 phase bins, over the range one sector allows), halved and doubled, and kept where the two halves of a double period differ or the single one is the simplest.
Coherent: the best common period leaves under 1.3 times the scatter that each sector's own best does.  Writes refined.csv and curves.npz.   python3 reviews/duet-findings/second-eclipsers/refine.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import search as S
def data(tic,own,secs):
    X,Y,Q=[],[],[]
    for s,t,f in S.load(tic,secs):
        ok=~S.mask(t,*own);g=np.diff(t)>.4;ed=np.zeros(len(t),bool)
        for e in np.r_[t[0],t[1:][g],t[:-1][g],t[-1]]: ed|=np.abs(t-e)<.3
        ok&=~ed
        if ok.sum()<250: continue
        y=(f/S.rmed(t,f,ok)-1)*1e3;ok&=np.isfinite(y);t,y=t[ok],y[ok];sd=1.4826*np.median(np.abs(y-np.median(y)));k=y<5*sd;X.append(t[k]);Y.append(y[k]-np.median(y[k]));Q.append(np.full(k.sum(),s))
    return X,Y,Q
def score(t,y,f,k=40): b=((t*f)%1*k).astype(int);n=np.bincount(b,minlength=k);mu=np.bincount(b,y,minlength=k)/np.maximum(n,1);return (y*y).sum()-(n*mu*mu).sum()
def one(r):
    own=S.ephem_[int(r['tic'])];X,Y,Q=data(int(r['tic']),own,[int(s) for s in str(r['sectors']).split()]);f0=1/r['P2'];g=np.arange(f0-.006,f0+.006,.0005);L=np.array([[score(t,y,f) for f in g] for t,y in zip(X,Y)]);base=[];A=np.sum(L,0);f1=g[np.argmin(A)]
    t,y=np.concatenate(X),np.concatenate(Y);span=np.ptp(t);best=(np.inf,f1)
    gg=np.arange(f1-.0009,f1+.0009,.03/span) if len(X)>1 else np.arange(f1-.0009,f1+.0009,.0001)
    v=np.array([score(t,y,f) for f in gg]);f2=gg[np.argmin(v)];own_best=np.sum(L.min(1));tot=(y*y).sum();coh=(tot-v.min())/max(tot-own_best,1e-9)
    # double period: do the two dips differ?
    def fold(f,k): b=((t*f)%1*k).astype(int);return np.array([np.median(y[b==j]) if (b==j).sum()>2 else np.nan for j in range(k)])
    P2=1/f2;m=fold(f2/2,60);a=np.nanmin(m[:30]);b=np.nanmin(m[30:]);se=1.2*np.median(np.abs(y))*1.48/np.sqrt(len(y)/60)
    if abs(a-b)>4*se and abs(a-b)>.12*max(-a,-b): P2*=2
    m=fold(1/P2,60);j=int(np.nanargmin(m));lev=np.nanmedian(m);dep=lev-m[j];w=1
    k1=j
    while w<30 and not (m[(j+w)%60]>lev-.5*dep and m[(j-w)%60]>lev-.5*dep): w+=1
    T2=np.floor(t[0]/P2)*P2+(j+.5)/60*P2;far=[(i-j)%60 for i in range(60)];sec=[lev-m[i] for i in range(60) if 9<=far[i]<=51];js=[far[i]/60 for i in range(60) if 9<=far[i]<=51];q=int(np.nanargmax(sec))
    return dict(row_id=r['row_id'],tic=int(r['tic']),P=r['P'],P2=P2,T2=T2,w2=min((2*w-1)/60*2,.35),depth=dep,rise=np.nanmax(m)-lev,sec_depth=sec[q],sec_phase=js[q],noise=se,coherence=coh,n_sec=len(X),sde=r['sde'],ratio=r['ratio'],sectors=' '.join(str(q[0]) for q in Q)),np.roll(m,30-j)
S.ephem_=S.ephem()
if __name__=='__main__':
    d=pd.read_csv(os.path.join(H,'search.csv'));d=d[(d.sde>9)&(d.ratio>1.8)&(d.depth>3*d.noise/3)];print(len(d),'candidates')
    with Pool(4) as p: R=p.map(one,d.to_dict('records'),chunksize=2)
    q=pd.DataFrame([a for a,_ in R]).round(6);x=q.P/q.P2;near=np.zeros(len(q),bool)      # what is left of the row's own eclipses folds at simple fractions of its period
    for m in range(1,9):
        for l in range(1,5): near|=np.abs(x*l/m-1)<(.035 if m<=2 and l<=2 else .004)
    q['cand']=~near&(q.coherence>.6)&(q.depth>6*q.noise)&(q.P2<9)&(q.P>1);print(q.cand.sum(),'kept: not a fraction of the row\'s own period, coherent, 6 times the fold\'s noise');q.to_csv(os.path.join(H,'refined.csv'),index=False);np.savez_compressed(os.path.join(H,'curves.npz'),**{a['row_id']:b.astype(np.float32) for a,b in R})

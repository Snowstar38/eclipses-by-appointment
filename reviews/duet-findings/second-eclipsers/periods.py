"""Cycle counts of the other second signals (neighbours): every period within 0.002 cycles/d of refined.csv's that folds well on all the row's sectors, the power in the fold (60 phase bins, chi2) and that of the best rival.
A ratio of rival to best under about 0.9 settles the count between sectors; one-sector rows have none to settle.  Writes periods.csv.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/periods.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import refine as R
S=R.S
def one(r):
    X,Y,Q=R.data(int(r['tic']),S.ephem_[int(r['tic'])],[int(s) for s in str(r['sectors']).split()]);w=np.concatenate([np.full(len(y),1.4826*np.median(np.abs(y)))**-2. for y in Y]);t=np.concatenate(X);y=np.concatenate(Y);sp=np.ptp(t);P=r['P2'];nb=60
    fs=np.arange(1/P-.002,1/P+.002,.012/sp);v=np.empty(len(fs))
    for i,f in enumerate(fs): c=(((t-t[0])*f)%1*nb).astype(int);v[i]=(np.bincount(c,w*y,minlength=nb)**2/np.maximum(np.bincount(c,w,minlength=nb),1e-9)).sum()
    j=np.argmax(v);z=v.copy();z[np.abs(fs-fs[j])<.2/sp]=-1;k=np.argmax(z);m=len(X)>1
    return dict(row_id=r['row_id'],P2_refined=P,P2=1/fs[j],step=.012/sp/fs[j]**2,power=v[j],rival_P2=1/fs[k] if m else np.nan,rival_ratio=z[k]/v[j] if m else np.nan,n_sec=len(X))
S.ephem_=S.ephem()
if __name__=='__main__':
    q=pd.read_csv(os.path.join(H,'refined.csv'));k=set(pd.read_csv(os.path.join(H,'second-signals.csv')).row_id);q=q[q.row_id.isin(k)]
    with Pool(4) as p: d=pd.DataFrame(p.map(one,q.to_dict('records'),chunksize=1)).round(6)
    d.to_csv(os.path.join(H,'periods.csv'),index=False);print(d.to_string(index=False))

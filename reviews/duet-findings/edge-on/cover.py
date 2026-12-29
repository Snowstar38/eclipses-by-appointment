"""share of the orbit's phases that TESS saw at least twice (and once)"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import search as S,numpy as np,pandas as pd,numba as nb,pickle
from concurrent.futures import ProcessPoolExecutor
@nb.njit(cache=True)
def cov(t,P,h):
    n=int(P/h)+1;c=np.zeros(n);y=np.full(n,-10**9)
    for x in t:
        u=x/P;N=int(np.floor(u));b=min(int((u-N)*P/h),n-1)
        if y[b]!=N: y[b]=N;c[b]+=1
    return (c>=1).mean(),(c>=2).mean()
def f(a): i,P,t=a;return (i,)+cov(np.concatenate(t),P,.1)
if __name__=='__main__':
    s=S.table();D=S.load();J=[(r.tic,r.period,[x[1] for x in D[r.tic]]) for r in s.itertuples() if r.tic in D]
    pd.DataFrame([f(j) for j in J],columns=['tic','cov1','cov2']).to_parquet(S.W+'cover.parquet')

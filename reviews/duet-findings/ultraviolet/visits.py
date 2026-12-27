"""Every detection of a catalogue star in GALEX's visit images (GAP's photometry of 34,000 visits, 419 million rows, on MAST's public bucket), with up to 40 brighter neighbours of the same visit for comparison.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/visits.py   (about 4 min; writes visits.parquet and comps.parquet in ~/.cache/duet-uv; then reduce.py, fold.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import fsspec,pyarrow.parquet as pq,time,sys,os,numpy as np,pandas as pd
from scipy.spatial import cKDTree
from concurrent.futures import ProcessPoolExecutor
F='stpubdata/galex/gap/galex_metadata/catalog_nd_daostarfinder.parquet'
C=['obj_id','ra','dec','eclipse','xcenter','ycenter']+[f'aperture_{k}_{b}_{a}' for b in 'nf' for a in('12_8','25_6') for k in(('sum','sum_edge','sum_mask'))]
def xyz(r,d): r,d=np.radians(r),np.radians(d); return np.c_[np.cos(d)*np.cos(r),np.cos(d)*np.sin(r),np.sin(d)]
cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).dropna(subset=['ra_deg','dec_deg']).reset_index(drop=True)
T=cKDTree(xyz(cat.ra_deg,cat.dec_deg)); AS=np.radians(1/3600)
def one(i):
    for t in range(4):
        try:
            fs=fsspec.filesystem('s3',anon=True); p=pq.ParquetFile(F,filesystem=fs,pre_buffer=True); d=p.read_row_group(i,columns=C,use_threads=False).to_pandas(); break
        except Exception as e: err=e; time.sleep(2)
    else: return i,None,None
    X=xyz(d.ra.to_numpy(float),d.dec.to_numpy(float)); q,j=T.query(X,distance_upper_bound=9*AS); w=np.flatnonzero(np.isfinite(q))
    m=d.iloc[w].copy(); m['row']=cat.row_id.to_numpy()[j[w]]; m['sep']=q[w]/AS
    e=d.eclipse.to_numpy(); ne=[]
    s=d.aperture_sum_n_12_8.to_numpy(float); s25=d.aperture_sum_n_25_6.to_numpy(float); net=s-(s25-s)/3; ok=np.isfinite(net)&(d.aperture_sum_edge_n_25_6.to_numpy()==0)
    for ec in np.unique(e[w]):
        k=np.flatnonzero((e==ec)&ok&(net>150)); 
        if len(k)<2: continue
        t=cKDTree(X[k])
        for a in w[e[w]==ec]:
            n=[z for z in t.query_ball_point(X[a],np.radians(.2)) if k[z]!=a]
            if len(n)>12: n=sorted(n,key=lambda z:-net[k[z]])[:40]
            x=d.iloc[k[n]][['ra','dec','eclipse','xcenter','ycenter']].copy(); x['net']=net[k[n]]; x['row']=cat.row_id.to_numpy()[j[a]]; ne.append(x)
    return i,m,(pd.concat(ne) if ne else None)
if __name__=='__main__':
    t=time.time(); M=[];N=[];bad=[]
    with ProcessPoolExecutor(4) as ex:
        for i,m,n in ex.map(one,range(419)):
            if m is None: bad.append(i); continue
            M.append(m)
            if n is not None: N.append(n)
            if i%20==0: print(i,sum(map(len,M)),round(time.time()-t),flush=True)
    pd.concat(M).to_parquet((O+'visits.parquet')); pd.concat(N).to_parquet((O+'comps.parquet')); print('done bad',bad,round(time.time()-t),flush=True)

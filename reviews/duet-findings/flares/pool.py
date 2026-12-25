"""Stars with a tabled period of 0.25-15 d (the catalogue, and masses/pulsators/tilted-pool.csv) and the 200-s TESS sectors (56-98) that saw them. Writes pool.csv.
Run from the repository root:  python3 reviews/duet-findings/flares/pool.py   (needs tess-point 0.9.5.post1, 1 min)"""
import os;H=os.path.dirname(os.path.abspath(__file__))
import pandas as pd,numpy as np
from tess_stars2px import tess_stars2px_function_entry as E
R=os.path.join(H,'..','..','..','')
S=pd.read_csv(R+'catalogue/systems-table.csv').drop_duplicates('tic');S['P']=pd.to_numeric(S.eclipse_period_d,errors='coerce')
a=S[(S.P>=.25)&(S.P<=15)][['tic','ra_deg','dec_deg','P','row_id']]
b=pd.read_csv(R+'reviews/duet-findings/masses/pulsators/tilted-pool.csv');b['P']=b.periods_d.astype(str).str.split('[ ;|/]').str[0].astype(float);b['row_id']=''
D=pd.concat([a,b[~b.tic.isin(S.tic)][a.columns]],ignore_index=True)
from concurrent.futures import ProcessPoolExecutor
def f(c): 
    r=E(c[0],c[1],c[2]); return np.array(r[0]),np.array(r[3])
if __name__=='__main__':
    C=[(x.tic.values,x.ra_deg.values,x.dec_deg.values) for x in (D.iloc[i::64] for i in range(64))]
    with ProcessPoolExecutor(4) as p: r=list(p.map(f,C))
    t=np.concatenate([x[0] for x in r]);s=np.concatenate([x[1] for x in r]);k=(s>=56)&(s<=98)
    q=pd.DataFrame(dict(tic=t[k],s=s[k])).groupby('tic').s.apply(lambda v:' '.join(map(str,sorted(set(v)))));D['secs']=D.tic.map(q);D=D[D.secs.notna()]
    D.to_csv(os.path.join(H,'pool.csv'),index=False);print(len(D),(D.row_id!='').sum(),D.secs.str.split().str.len().sum())

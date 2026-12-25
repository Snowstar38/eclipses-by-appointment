"""TIC v8 rows (temperature, radius, mass, contamination) of the stars in measured.csv, from the HATS copy on MAST's public bucket. Writes tic.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/albedo/tic.py   (network; 2 min)"""
import os,sys,time,pandas as pd
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','..','clusters')]
import tic_photometry as Q
Q.C=Q.C+['contratio','logg','lum','e_Teff','plx','e_plx','lumclass']
def one(x):
    for _ in range(3):
        try: return Q.one(x)
        except Exception: time.sleep(1)
if __name__=='__main__':
    T=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),low_memory=False);m=T[T.row_id.isin(pd.read_csv(os.path.join(H,'measured.csv')).row_id)&T.ra_deg.notna()]
    with ThreadPoolExecutor(60) as p: r=list(p.map(one,m[['tic','ra_deg','dec_deg']].itertuples(index=False,name=None)))
    z=pd.concat([x for x in r if x is not None]).drop_duplicates('ID');z.to_csv(os.path.join(H,'tic.csv'),index=False,lineterminator='\n');print(len(m),'rows',len(z),'TIC records')

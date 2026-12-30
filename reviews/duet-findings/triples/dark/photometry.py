"""TIC photometry of the hidden-pair hosts whose DR4 orbit is over 8 times its error, from the HATS copy of the TIC on MAST's bucket -> photometry.csv.  python3 photometry.py  (2 min; needs healpy, pyarrow, aiohttp)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../clusters'];import pandas as pd,tic_photometry as T;from concurrent.futures import ThreadPoolExecutor
def hosts():
    h=pd.concat([pd.read_csv(H+'../../../'+x+'/host-stars.csv',low_memory=False) for x in('2026-12-28-hidden-pairs','2026-12-28-more-hidden-pairs','2026-12-29-fainter-pairs')]).set_index('review_id')
    o=pd.concat([pd.read_csv(H+'../pull/'+f) for f in('orbits.csv.gz','orbits-fainter.csv.gz')]).set_index('review_id')
    d=h.join(o.drop(columns=['tic','gaia_dr4','period_days','outcome']),how='inner');return d[(d.significance>8)&(d.period_ratio>5)&(d.eclipse_period_is_gaia_period!='yes')]
def one(r):
    try: return T.one(r)
    except Exception as e: return None
if __name__=='__main__':
    d=hosts();q=list(d[['tic','ra_deg','dec_deg']].itertuples(index=False,name=None));print(len(q))
    with ThreadPoolExecutor(24) as p: r=list(p.map(one,q))
    miss=[a for a,x in zip(q,r) if x is None];r+=[one(a) for a in miss[:60]];print('missing',sum(x is None for x in r)-len(miss));t=pd.concat([x for x in r if x is not None]).drop_duplicates('ID');t.to_csv(H+'photometry.csv',index=False,lineterminator='\n')

"""Dust, temperature and infrared magnitudes from the TIC for the stars with an FUV magnitude (dust.csv).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/dust.py   (about 6 min)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,pandas as pd,time; sys.path.insert(0,F+'/clusters')
import tic_photometry as T; from concurrent.futures import ProcessPoolExecutor
def f(r):
    for i in range(2):
        try:
            x=T.one(r); 
            if x is not None: return x.iloc[0].to_dict()
        except Exception as e: err=e
    return None
if __name__=='__main__':
    z=pd.read_csv((O+'uv.csv')); q=z[z.fuv_mag.notna()|(z.nuv_magerr<.1)].copy(); q['g']=q.fuv_mag.isna(); q=q.sort_values('g'); t=time.time(); R=[]
    with ProcessPoolExecutor(14) as p:
        for i,(r,x) in enumerate(zip(q.itertuples(),p.map(f,q[['tic','ra','dec']].itertuples(index=False,name=None),chunksize=4))):
            if x: x['row_id']=r.row_id; R.append(x)
            if i%100==99: pd.DataFrame(R).to_csv((O+'ticphot.csv'),index=False); print(i+1,len(R),round(time.time()-t),flush=True)
    pd.DataFrame(R).to_csv((O+'ticphot.csv'),index=False); print('done',len(R),flush=True)

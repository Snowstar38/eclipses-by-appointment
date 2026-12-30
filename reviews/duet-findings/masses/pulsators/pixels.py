"""Where each host's waves come from: their middle on the pixels of a full-frame cube, against the star's place (../../triples/beats/place.py).  Every host that search.py calls pulsating; one or two sectors.
python3 pixels.py -> pixels.csv (some 10 min; downloads cut-outs)"""
import os,sys,re;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../triples/beats',H+'../../long-orbits']
import place,qlp as Q,pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
T=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id')
def job(r):
    t=T.loc[r.row_id];s0=int(r.sector);S=[s for s in range(27,99) if s not in(80,85) and Q.get(int(t.tic),s)];S=([s0] if s0 in S else [])+[s for s in S[::-1] if s!=s0];a=[float(v) for v in r.amps.split()];f=[float(v) for v,q in zip(r.freqs.split(),a) if q>.3*max(a)][:3]
    for s in S[:4]:
        m=re.search(r'from ([\d.]+) pixel.*some ([\d.]+)\)',place.one((int(t.tic),r.row_id,s,f,float(t.ra_deg),float(t.dec_deg))));p=place.psf.CK+f'{int(t.tic)}_{s}.npz'
        if os.path.exists(p): os.remove(p)
        if m: return dict(row_id=r.row_id,sector=s,waves=' '.join(f'{v:.3f}' for v in f),off_px=float(m[1]),err_px=float(m[2]))
    return dict(row_id=r.row_id)
if __name__=='__main__':
    z=pd.read_csv(H+'pulsators.csv')
    with ProcessPoolExecutor(5) as ex: R=pd.DataFrame(list(ex.map(job,[pd.Series(r) for r in z[z.n_good>0].to_dict('records')])))
    R.to_csv(H+'pixels.csv',index=False,lineterminator='\n');print(R.off_px.notna().sum(),'placed;',(R.off_px>.5).sum(),'over half a pixel off:',' '.join(R[R.off_px>.5].row_id))

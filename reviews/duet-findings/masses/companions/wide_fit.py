"""eclipse_fit.py's own fit on wide-sample.csv: every sector 27-95 that watched an eclipse, at most ten a star. Writes wide-fits.csv; `gaia` fetches wide-gaia-dr3.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/companions/wide_fit.py [gaia]   (light about 2 min, fits 8 min on 4 cores; gaia 1 min; `more` fits only the rows that wide-fits.csv lacks)"""
import os,sys,json;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,pandas as pd
s=pd.read_csv(H+'wide-sample.csv');s['dur']=s.dur.fillna(2.6*(s.P/5)**(1/3))
if sys.argv[1:]==['gaia']:
    import gaia_dr3 as D;p=H+'wide-gaia-dr3.csv';o=pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=['source_id'])
    n=D.G.fetch([int(x) for x in s.sid if x not in set(o.source_id)],40);pd.concat([o,n] if len(o) else [n]).drop_duplicates('source_id').sort_values('source_id').to_csv(p,index=False,lineterminator='\n');sys.exit()
import eclipse_fit as F
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
Z={a:(b,c) for a,b,c in json.load(open(H+'../../edge-on/unseen/sectors.json'))}
if os.path.exists(H+'wide-gaia-dr3.csv'):
    g=pd.read_csv(H+'wide-gaia-dr3.csv').drop_duplicates('source_id').set_index('source_id');T=g.teff_gspphot.fillna(g.rv_template_teff);s['Teff']=s.sid.map(T).fillna(5800.)
else: s['Teff']=5800.
OLD=pd.read_csv(H+'wide-fits.csv') if sys.argv[1:]==['more'] else None
if OLD is not None: ALL=list(s.row_id);s=s[~s.row_id.isin(OLD.row_id)]
s=s.assign(eclipse_period_d=s.P,gaia_eccentricity=s.e,gaia_K1_kms=s.K,d2=s.d2).set_index('row_id');F.S=s;F.E={int(r.tic):(r.T0,r.P,r.dur) for r in s.itertuples()};J=[]
for r in s.itertuples():
    k=[]
    for q in str(r.secs).split():
        q=int(q)
        if not(27<=q<=95) or q in(80,85) : continue
        a,b=Z[q];n=np.arange(np.floor((a-r.T0)/r.P),np.ceil((b-r.T0)/r.P)+1);c=r.T0+n*r.P;w=.6*r.dur/24
        if ((c-w>a)&(c+w<b)).any(): k.append(q)
    k=sorted(k,key=lambda q:(q<56,-q))[:10];F.USE[int(r.tic)]=set(k);J+=[(int(r.tic),q) for q in k]
if __name__=='__main__':
    print(len(J),'light curves',flush=True)
    with ThreadPoolExecutor(48) as p: g=list(p.map(lambda a:F.qlp.get(*a),J))
    print(sum(x is not None for x in g),'fetched',flush=True)
    if sys.argv[1:]==['light']: sys.exit()
    with Pool(4) as p: O=list(p.imap_unordered(F.job,list(s.index),chunksize=2))
    d=pd.DataFrame(O).set_index('row_id').reindex(s.index).reset_index();d=d if OLD is None else pd.concat([OLD,d]).set_index('row_id').loc[ALL].reset_index();d.round(6).to_csv(H+'wide-fits.csv',index=False,lineterminator='\n');print(d.note.str[:40].value_counts())

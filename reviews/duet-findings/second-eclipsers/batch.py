"""Extra dips and second periods in one review folder's additions: extra-dips/search.py's single-dip hunt on every QLP sector and search.py's box search on up to eight.
The light is kept in ~/.cache/duet-<tag>.pkl.  Writes <tag>-dips.csv and <tag>-periods.csv.  Run from the repository root:
  python3 reviews/duet-findings/second-eclipsers/batch.py 2026-12-25-edge-on-appointments batch624 > reviews/duet-findings/second-eclipsers/batch624-output.txt   (4 min; the other batch: 2026-12-26-wide-appointments batch294, 2 min)"""
import os,sys,pickle,collections,numpy as np,pandas as pd,importlib.util
os.environ['OMP_NUM_THREADS']='1'
from multiprocessing import Pool
D='reviews/duet-findings/';REV,TAG=sys.argv[1:3];HS=pd.read_csv(f'reviews/{REV}/host-stars.csv');ROWS=set(HS.tic);PK=os.path.expanduser(f'~/.cache/duet-{TAG}.pkl');sys.path.insert(0,D+'second-eclipsers');import search as S
sp=importlib.util.spec_from_file_location('sd',D+'triples/extra-dips/search.py');SD=importlib.util.module_from_spec(sp);sp.loader.exec_module(SD)
E=S.ephem();DD=collections.defaultdict(list)
if not os.path.exists(PK):
    sys.path.insert(0,D+'triples/extra-dips');import search_all as SA
    with Pool(4) as p: R=p.map(SA.where,list(zip(HS.tic,HS.ra_deg,HS.dec_deg)),chunksize=10)
    J=[(int(t),s) for t,v in R for s in v]
    with Pool(4) as p: pickle.dump([x for o in p.imap_unordered(SA.chunk,[J[i:i+120] for i in range(0,len(J),120)]) for x in o],open(PK,'wb'))
for tic,s,t,f in pickle.load(open(PK,'rb')): DD[tic].append((s,t,f.astype(float)))
S.load=lambda tic,secs:iter(sorted((x for x in DD[tic] if x[0] in secs),key=lambda x:x[0]))
def sd1(a): return SD.one(a)
nm=S.C.reset_index().drop_duplicates('tic').set_index('tic').row_id
def bl(k): return S.one((nm[k],k,*E[k],[x[0] for x in sorted(DD[k],key=lambda x:-x[0])[:8]]))
if __name__=='__main__':
    K=[k for k in DD if k in E and k in ROWS]
    with Pool(4) as p:
        R=[x for r in p.imap_unordered(sd1,[(k,[x[0] for x in DD[k]],E[k]) for k in K],chunksize=4) for x in r]
        d=pd.DataFrame(R,columns='tic sector sn time width_h depth_ppt noise_ppt phase rise_sn covered repeats other_max_ppt'.split());d.insert(0,'row_id',d.tic.map(nm))
        d['shared']=[((d.sector==s)&(np.abs(d.time-t)<.15)&(d.tic!=k)).sum() for s,t,k in zip(d.sector,d.time,d.tic)]
        k=d[(d.sn>8)&(d.sn>1.7*d.rise_sn)&(d.shared<3)&(d.covered>=1)].sort_values(['tic','time']).round(3);k.to_csv(D+'second-eclipsers/'+TAG+'-dips.csv',index=False);print(len(k),k.tic.nunique(),flush=True);print(k.drop(columns=['tic','noise_ppt','shared']).to_string(index=False),flush=True)
        B=[x for x in p.imap_unordered(bl,K,chunksize=4) if x]
    b=pd.DataFrame(B).sort_values('sde',ascending=False);b.to_csv(D+'second-eclipsers/'+TAG+'-periods.csv',index=False);b=b[(b.sde>8)&(b.ratio>1.7)];print(b[['row_id','P','P2','sde','n_sec','depth','rise','ratio','width','noise','depths']].round(3).to_string(index=False))

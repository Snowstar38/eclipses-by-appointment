"""The dips worth a look, from dips-raw.csv.gz, placed on the full-frame images with triples/extra-dips/pixels.py.
Kept: over 7 times the box noise and 1.3 times the sector's strongest rise, under 45 ppt, at a phase of the pair covered in another cycle and quiet there, steady background, at most 4 rows with a dip over 8 within 0.15 d; those of triples/extra-dips/events-all.csv are left out (placed there).  Writes vet.csv.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/vet.py [list]   (`list` only counts)"""
import os,sys,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));X=os.path.join(H,'..','triples','extra-dips');sys.path.insert(0,X)
def kept():
    d=pd.read_csv(os.path.join(H,'dips-raw.csv.gz'));top=d.groupby(['tic','sector','kind']).sn.max().unstack().fillna(5.5);d=d.join(top[['rise']].rename(columns={'rise':'opp'}),on=['tic','sector']);d=d[d.kind=='dip'].copy();d['near']=0
    for s,g in d[d.sn>8].groupby('sector'): i=d.index[d.sector==s];d.loc[i,'near']=[(np.abs(g.time.values-t)<.15).sum() for t in d.time[i]]
    e=d[(d.sn>7)&(d.sn>1.3*d.opp)&(d.near<=4)&(d.dbkg.abs()<3)&(d.repeats==0)&(d.depth_ppt<45)&(d.covered>=1)&(d.other_med_ppt.abs()<.25*d.depth_ppt)].copy()
    k=pd.read_csv(os.path.join(X,'events-all.csv'));e['known']=[((k.tic==t)&((k.time-c).abs()<.4)).any() for t,c in zip(e.tic,e.time)];return e
if __name__=='__main__':
    e=kept();print(len(e),'dips in',e.tic.nunique(),'rows;',int(e.known.sum()),'on record');e=e[~e.known]
    if 'list' not in sys.argv:
        import pixels as Q
        with Pool(16) as p: R=p.map(Q.one,[(r.row_id,int(r.sector),r.time,max(r.width_h/24*1.15,.12)) for r in e.itertuples()],chunksize=1)
        pd.DataFrame(R).round(3).to_csv(os.path.join(H,'vet.csv'),index=False)
